"""COMP-05 Finanzas y periodos · API-06 · RF-11 a RF-13; RN-02, RN-09, RN-10 · PANT-04."""
from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.contratos.models import DepositoGarantia
from apps.contratos.views import DatosIncompletos
from apps.cuentas.permisos import RegistraMovimientos
from apps.documentos import servicios as documentos
from apps.propiedades.models import Modalidad, Propiedad
from apps.propiedades.views import Conflicto, visibles_para

from .models import MESES, Egreso, Ingreso, Movimiento, PeriodoMensual
from .serializers import MovimientoEntradaSerializer, MovimientoSerializer

COMPROBANTES = ("pdf", "jpg", "png")   # RN-09, RNF-02
MENSAJE_RF13 = "Adjunte el comprobante (PDF, JPG o PNG, hasta 10 MB): sin comprobante no se guarda (RF-13)."


def propiedades_de(usuario):
    """RN-02: el Administrador y el Contador registran facturas de todas; el Propietario, de las suyas."""
    if usuario.rol == "propietario":
        return visibles_para(usuario)
    return Propiedad.objects.all()


def propiedad_permitida(usuario, propiedad_id):
    prop = get_object_or_404(Propiedad, pk=propiedad_id)
    if not propiedades_de(usuario).filter(pk=prop.pk).exists():
        raise PermissionDenied("No tiene acceso a las finanzas de esta propiedad.")
    return prop


def exigir_abierto(periodo):
    if periodo.cerrado:   # RNF-03: el cierre de mes (RF-19) llega en I2; la regla ya se respeta
        raise Conflicto(f"El periodo {MESES[periodo.mes - 1]} {periodo.anio} está cerrado: no admite cambios.")


def garantias_de(prop):
    datos = []
    for g in (DepositoGarantia.objects.filter(contrato__contrato__propiedad=prop)
              .select_related("contrato__contrato", "contrato__inquilino").order_by("-fecha_recepcion")):
        c = g.contrato.contrato
        datos.append({"id": g.id, "contrato": c.codigo, "inquilino": g.contrato.inquilino.nombre, "monto": str(g.monto),
                      "fecha_recepcion": g.fecha_recepcion, "fecha_devolucion": g.fecha_devolucion,
                      "monto_devuelto": str(g.monto_devuelto) if g.monto_devuelto is not None else None,
                      "motivo_diferencia": g.motivo_diferencia, "comprobante": documentos.uuid_de(g.comprobante_devolucion),
                      "estado_contrato": c.estado_actual()})
    return datos


def libro_de(periodo):
    """Libro del mes (PANT-04): ingresos, egresos, garantías y la utilidad de RN-10."""
    movs = list(Movimiento.objects.filter(periodo=periodo).select_related("ingreso", "egreso"))
    ingresos = [m for m in movs if m.naturaleza == "ingreso"]
    egresos = [m for m in movs if m.naturaleza == "egreso"]
    total_ing = sum((m.monto for m in ingresos), Decimal("0.00"))
    total_egr = sum((m.monto for m in egresos), Decimal("0.00"))
    comision = Decimal("0.00")   # en I1 no hay liquidaciones; en renta tradicional siempre es 0 (RN-10)
    pendientes = [m for m in egresos if m.egreso.estado_pago == Egreso.EstadoPago.PENDIENTE]
    p = periodo.propiedad
    return {
        "periodo": {"id": periodo.id, "anio": periodo.anio, "mes": periodo.mes, "estado": periodo.estado,
                    "cerrado_por": periodo.cerrado_por.get_full_name() if periodo.cerrado_por else None,
                    "fecha_cierre": periodo.fecha_cierre},
        "propiedad": {"id": p.id, "codigo": p.codigo, "nombre": p.nombre, "modalidad": p.modalidad},
        "ingresos": MovimientoSerializer(ingresos, many=True).data,
        "egresos": MovimientoSerializer(egresos, many=True).data,
        "garantias": garantias_de(p),
        "totales": {"ingresos": str(total_ing), "comision": str(comision), "egresos": str(total_egr),
                    "utilidad": str(total_ing - comision - total_egr), "pendientes": len(pendientes),
                    "monto_pendiente": str(sum((m.monto for m in pendientes), Decimal("0.00")))},
    }


@api_view(["GET"])
@permission_classes([RegistraMovimientos])
def propiedades(request):
    """Lista breve de propiedades para elegir en PANT-04 (el Contador no ve fichas ni contratos)."""
    return Response([{"id": p.id, "codigo": p.codigo, "nombre": p.nombre, "modalidad": p.modalidad}
                     for p in propiedades_de(request.user).filter(activa=True).order_by("codigo")])


@api_view(["GET"])
@permission_classes([RegistraMovimientos])
def libro(request, propiedad_id):
    """GET /api/propiedades/<id>/libro/?anio=&mes=: abre el periodo si aún no existe (valor por defecto de RNF-05)."""
    prop = propiedad_permitida(request.user, propiedad_id)
    hoy = timezone.localdate()
    try:
        anio = int(request.query_params.get("anio", hoy.year))
        mes = int(request.query_params.get("mes", hoy.month))
    except ValueError as e:
        raise ValidationError({"periodo": "Año y mes deben ser números."}) from e
    if not (1 <= mes <= 12) or anio < 2026 or (anio, mes) > (hoy.year, hoy.month):
        raise ValidationError({"periodo": "Elija un mes desde enero de 2026 hasta el mes actual."})
    periodo, _ = PeriodoMensual.objects.get_or_create(propiedad=prop, anio=anio, mes=mes)
    return Response(libro_de(periodo))


@api_view(["POST"])
@permission_classes([RegistraMovimientos])
@parser_classes([MultiPartParser, FormParser])
def movimientos(request, periodo_id):
    """API-06 POST /api/periodos/<id>/movimientos/: 400 sin comprobante (RF-13); 409 si el mes está cerrado."""
    periodo = get_object_or_404(PeriodoMensual.objects.select_related("propiedad"), pk=periodo_id)
    propiedad_permitida(request.user, periodo.propiedad_id)
    exigir_abierto(periodo)
    s = MovimientoEntradaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    a = s.validated_data
    if (a["fecha"].year, a["fecha"].month) != (periodo.anio, periodo.mes):
        raise ValidationError({"fecha": f"Debe estar dentro de {MESES[periodo.mes - 1]} {periodo.anio}."})
    if a["naturaleza"] == "ingreso" and periodo.propiedad.modalidad == Modalidad.TEMPORAL:
        raise DatosIncompletos({"naturaleza": "En renta temporal el ingreso bruto del mes entra por el informe mensual "
                                              "(RF-14, CR-03), no aquí."})
    if not a.get("comprobante"):
        raise ValidationError({"comprobante": [MENSAJE_RF13]})
    ext = documentos.validar(a["comprobante"], COMPROBANTES, "comprobante")
    ext_pago = documentos.validar(a["comprobante_pago"], COMPROBANTES, "comprobante_pago") if a.get("comprobante_pago") else None
    rutas = [documentos.guardar(a["comprobante"], "comprobantes", ext)]
    ruta_pago = documentos.guardar(a["comprobante_pago"], "comprobantes", ext_pago) if ext_pago else None
    if ruta_pago:
        rutas.append(ruta_pago)
    try:
        with transaction.atomic():
            m = Movimiento.objects.create(periodo=periodo, naturaleza=a["naturaleza"], fecha=a["fecha"], monto=a["monto"],
                                          comprobante=rutas[0])
            if m.naturaleza == "ingreso":
                Ingreso.objects.create(movimiento=m, tipo=a["tipo"])
            else:
                Egreso.objects.create(movimiento=m, tipo=a["tipo"], fecha_vencimiento=a["fecha_vencimiento"],
                                      estado_pago=Egreso.EstadoPago.PAGADO if ruta_pago else Egreso.EstadoPago.PENDIENTE,
                                      comprobante_pago=ruta_pago)
    except Exception:
        for r in rutas:
            documentos.borrar(r)
        raise
    return Response(libro_de(periodo), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([RegistraMovimientos])
@parser_classes([MultiPartParser, FormParser])
def pago(request, movimiento_id):
    """API-06 POST /api/egresos/<id>/pago/: marcar pagado exige el comprobante de pago (CR-02)."""
    e = get_object_or_404(Egreso.objects.select_related("movimiento__periodo__propiedad"), pk=movimiento_id)
    periodo = e.movimiento.periodo
    propiedad_permitida(request.user, periodo.propiedad_id)
    exigir_abierto(periodo)
    if e.estado_pago == Egreso.EstadoPago.PAGADO:
        raise Conflicto("Este egreso ya está pagado.")
    archivo = request.FILES.get("comprobante_pago")
    if not archivo:
        raise ValidationError({"comprobante_pago": ["Para marcarlo como pagado adjunte el comprobante de pago (CR-02)."]})
    ext = documentos.validar(archivo, COMPROBANTES, "comprobante_pago")
    e.comprobante_pago = documentos.guardar(archivo, "comprobantes", ext)
    e.estado_pago = Egreso.EstadoPago.PAGADO
    e.save(update_fields=["comprobante_pago", "estado_pago"])
    return Response(libro_de(periodo))
