"""COMP-03 Contratos · API-03 · RF-04 a RF-07; RN-05, RN-06, RN-07, RN-11."""
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.cuentas.permisos import GestionaPropiedades, RegistraMovimientos
from apps.documentos import servicios as documentos
from apps.propiedades.models import Modalidad, Propiedad
from apps.propiedades.views import Conflicto, visibles_para

from .models import (AdministradorExterno, Contrato, ContratoRentaFija, ContratoRentaTemporal, DepositoGarantia,
                     Inquilino)
from .serializers import ContratoEntradaSerializer, ContratoSerializer, TerminacionSerializer

MODALIDAD_DEL_TIPO = {Contrato.Tipo.RENTA_FIJA: Modalidad.TRADICIONAL, Contrato.Tipo.RENTA_TEMPORAL: Modalidad.TEMPORAL}


class DatosIncompletos(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Faltan datos del tipo de contrato."


def propiedad_permitida(usuario, propiedad_id):
    prop = get_object_or_404(Propiedad, pk=propiedad_id)
    if not visibles_para(usuario).filter(pk=prop.pk).exists():
        raise PermissionDenied("No es propietario de esta propiedad.")
    return prop


def consulta():
    return Contrato.objects.select_related(
        "renta_fija__inquilino", "renta_fija__garantia", "renta_temporal__administrador", "renovacion")


def guardar_contrato(prop, entrada, anterior=None):
    """Crea el contrato y su subtipo en una sola transacción (especialización total, MER-01)."""
    a = entrada.validated_data
    if MODALIDAD_DEL_TIPO[a["tipo"]] != prop.modalidad:
        raise DatosIncompletos({"tipo": f"La propiedad está en modalidad {prop.get_modalidad_display().lower()}: "
                                        "el contrato debe ser del mismo tipo."})
    faltan = entrada.faltantes(renovacion=anterior is not None)
    if faltan:
        raise DatosIncompletos(faltan)
    ext = documentos.validar(a["archivo"], ("pdf",))      # RNF-02: solo PDF, ≤ 10 MB, tipo real

    solapado = (Contrato.objects.filter(propiedad=prop, fecha_inicio__lte=a["fecha_fin"], fecha_fin__gte=a["fecha_inicio"])
                .exclude(estado=Contrato.Estado.TERMINADO).first())
    if solapado:
        raise Conflicto(f"Las fechas se solapan con el contrato {solapado.codigo} "
                        f"({solapado.fecha_inicio:%d/%m/%Y} a {solapado.fecha_fin:%d/%m/%Y}).")
    ruta = documentos.guardar(a["archivo"], "contratos", ext)
    try:
        with transaction.atomic():
            c = Contrato.objects.create(
                propiedad=prop, tipo=a["tipo"], fecha_firma=a["fecha_firma"], fecha_inicio=a["fecha_inicio"],
                fecha_fin=a["fecha_fin"], clausulas_terminacion=a["clausulas_terminacion"], archivo_pdf=ruta,
                contrato_anterior=anterior)
            if c.tipo == Contrato.Tipo.RENTA_FIJA:
                if a.get("inquilino_nombre"):
                    inquilino = Inquilino.objects.create(nombre=a["inquilino_nombre"], correo=a.get("inquilino_correo") or None)
                else:
                    inquilino = anterior.renta_fija.inquilino
                fija = ContratoRentaFija.objects.create(contrato=c, inquilino=inquilino, canon_mensual=a["canon_mensual"])
                if a.get("garantia_monto") is not None:
                    DepositoGarantia.objects.create(contrato=fija, monto=a["garantia_monto"],
                                                    fecha_recepcion=a["garantia_fecha_recepcion"])
            else:
                if a.get("administrador_nombre"):
                    adm, _ = AdministradorExterno.objects.get_or_create(
                        nombre__iexact=a["administrador_nombre"].strip(),
                        defaults={"nombre": a["administrador_nombre"].strip(),
                                  "contacto": a.get("administrador_contacto") or None})
                else:
                    adm = anterior.renta_temporal.administrador
                ContratoRentaTemporal.objects.create(
                    contrato=c, administrador=adm, porcentaje_comision=a.get("porcentaje_comision") or None,
                    monto_fijo=a.get("monto_fijo"))
    except IntegrityError as e:   # la base es la última defensa (EXCLUDE de solapes)
        documentos.borrar(ruta)
        raise Conflicto("Las fechas se solapan con otro contrato de la propiedad.") from e
    except Exception:
        documentos.borrar(ruta)
        raise
    return consulta().get(pk=c.pk)


@api_view(["GET", "POST"])
@permission_classes([GestionaPropiedades])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def contratos_de_propiedad(request, propiedad_id):
    """API-03 GET/POST /api/propiedades/<id>/contratos/ (RF-04; el GET da el historial de RF-07)."""
    prop = propiedad_permitida(request.user, propiedad_id)
    if request.method == "GET":
        return Response(ContratoSerializer(consulta().filter(propiedad=prop), many=True).data)
    entrada = ContratoEntradaSerializer(data=request.data)
    entrada.is_valid(raise_exception=True)
    c = guardar_contrato(prop, entrada)
    return Response(ContratoSerializer(c).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([GestionaPropiedades])
@parser_classes([MultiPartParser, FormParser])
def renovacion(request, contrato_id):
    """API-03 POST /api/contratos/<id>/renovacion/ (RF-07): contrato nuevo vinculado, sin sobrescribir."""
    anterior = get_object_or_404(consulta(), pk=contrato_id)
    prop = propiedad_permitida(request.user, anterior.propiedad_id)
    if hasattr(anterior, "renovacion"):
        raise Conflicto(f"El contrato {anterior.codigo} ya fue renovado por el {anterior.renovacion.codigo}.")
    datos = {k: request.data.get(k) for k in request.data}
    datos["tipo"] = anterior.tipo
    entrada = ContratoEntradaSerializer(data=datos)
    entrada.is_valid(raise_exception=True)
    limite = anterior.fecha_terminacion if anterior.estado == Contrato.Estado.TERMINADO else anterior.fecha_fin
    if entrada.validated_data["fecha_inicio"] <= limite:
        raise Conflicto(f"La renovación debe empezar después del {limite:%d/%m/%Y}, fin del contrato {anterior.codigo}.")
    c = guardar_contrato(prop, entrada, anterior=anterior)
    return Response(ContratoSerializer(c).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([GestionaPropiedades])
def terminacion(request, contrato_id):
    """POST /api/contratos/<id>/terminacion/: registra la conclusión que exige RF-03 antes de cambiar la modalidad."""
    c = get_object_or_404(consulta(), pk=contrato_id)
    propiedad_permitida(request.user, c.propiedad_id)
    if c.estado == Contrato.Estado.TERMINADO:
        raise Conflicto(f"El contrato {c.codigo} ya está terminado.")
    s = TerminacionSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    if s.validated_data["fecha_terminacion"] < c.fecha_inicio:
        return Response({"fecha_terminacion": ["No puede ser anterior al inicio del contrato."]}, status=400)
    c.estado = Contrato.Estado.TERMINADO
    c.fecha_terminacion = s.validated_data["fecha_terminacion"]
    c.motivo_terminacion = s.validated_data["motivo_terminacion"]
    c.save(update_fields=["estado", "fecha_terminacion", "motivo_terminacion"])
    return Response(ContratoSerializer(consulta().get(pk=c.pk)).data)


@api_view(["GET"])
@permission_classes([GestionaPropiedades])
def vigencias(request):
    """Contrato actual de cada propiedad visible, para la lista de PANT-02 (vigencia del contrato).

    Va en COMP-03 y no en API-02 para que Propiedades (COMP-02) no dependa de Contratos (DCOMP-01).
    """
    props = visibles_para(request.user).values_list("id", flat=True)
    datos = {}
    for c in consulta().filter(propiedad_id__in=list(props)).order_by("propiedad_id", "-fecha_inicio"):
        actual = datos.get(c.propiedad_id)
        # Se muestra el último contrato no terminado; si todos terminaron, el más reciente.
        if actual is None or (actual["estado"] == "terminado" and c.estado_actual() != "terminado"):
            d = ContratoSerializer(c).data
            datos[c.propiedad_id] = {k: d[k] for k in ("id", "codigo", "tipo", "estado", "fecha_fin", "dias_para_vencer")}
    return Response(datos)


@api_view(["POST"])
@permission_classes([RegistraMovimientos])
@parser_classes([MultiPartParser, FormParser])
def devolucion(request, garantia_id):
    """API-03 POST /api/garantias/<id>/devolucion/ (RF-23, CR-01): fecha, monto, motivo y comprobante.

    No es un movimiento: la devolución no suma ni resta a la utilidad neta (RN-09, RN-10).
    """
    from apps.finanzas.serializers import DevolucionSerializer
    from apps.finanzas.views import COMPROBANTES, propiedad_permitida as permitida_finanzas

    g = get_object_or_404(DepositoGarantia.objects.select_related("contrato__contrato"), pk=garantia_id)
    permitida_finanzas(request.user, g.contrato.contrato.propiedad_id)
    if g.fecha_devolucion:
        raise Conflicto(f"La garantía ya se devolvió el {g.fecha_devolucion:%d/%m/%Y}.")
    s = DevolucionSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    a = s.validated_data
    errores = {}
    if a["monto_devuelto"] > g.monto:
        errores["monto_devuelto"] = [f"No puede superar el depósito de {g.monto}."]
    elif a["monto_devuelto"] < g.monto and not (a.get("motivo_diferencia") or "").strip():
        errores["motivo_diferencia"] = ["Explique por qué se devuelve menos que el depósito."]
    if a["fecha_devolucion"] < g.fecha_recepcion:
        errores["fecha_devolucion"] = ["No puede ser anterior a la recepción de la garantía."]
    if not a.get("comprobante"):
        errores["comprobante"] = ["Adjunte el comprobante de la devolución (PDF, JPG o PNG)."]
    if errores:
        return Response(errores, status=400)
    ext = documentos.validar(a["comprobante"], COMPROBANTES, "comprobante")
    g.fecha_devolucion = a["fecha_devolucion"]
    g.monto_devuelto = a["monto_devuelto"]
    g.motivo_diferencia = (a.get("motivo_diferencia") or "").strip() or None
    g.comprobante_devolucion = documentos.guardar(a["comprobante"], "comprobantes", ext)
    g.save()
    return Response({"id": g.id, "monto": str(g.monto), "monto_devuelto": str(g.monto_devuelto),
                     "retenido": str(g.monto - g.monto_devuelto), "fecha_devolucion": g.fecha_devolucion,
                     "motivo_diferencia": g.motivo_diferencia})
