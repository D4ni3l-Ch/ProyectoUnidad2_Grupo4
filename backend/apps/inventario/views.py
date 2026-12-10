"""COMP-04 Inventario · API-05 · RF-08 a RF-10; RN-02, RN-08 · PANT-03."""
from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.cuentas.permisos import GestionaPropiedades
from apps.propiedades.models import Modalidad, Propiedad
from apps.propiedades.views import Conflicto, visibles_para

from .models import ItemInventario, NovedadInventario, valor_activo
from .serializers import ItemSerializer, NovedadSerializer


def propiedad_permitida(usuario, propiedad_id):
    prop = get_object_or_404(Propiedad, pk=propiedad_id)
    if not visibles_para(usuario).filter(pk=prop.pk).exists():
        raise PermissionDenied("No es propietario de esta propiedad.")
    return prop


def resumen(prop):
    """Datos de PANT-03: indicadores, ítems y novedades de la propiedad."""
    items = ItemInventario.objects.filter(propiedad=prop)
    novedades = NovedadInventario.objects.filter(item__propiedad=prop).select_related("item")
    perdidas = sum((n.monto_perdida for n in novedades), Decimal("0.00"))
    return {
        "propiedad": {"id": prop.id, "codigo": prop.codigo, "nombre": prop.nombre, "modalidad": prop.modalidad,
                      "amoblada": prop.amoblada},
        "valor_activo": str(valor_activo(items)),
        "items_activos": items.exclude(estado=ItemInventario.Estado.BAJA).count(),
        "dados_de_baja": items.filter(estado=ItemInventario.Estado.BAJA).count(),
        "perdidas": str(perdidas),
        "responsable_propuesto": responsable_de(prop),
        "items": ItemSerializer(items, many=True).data,
        "novedades": NovedadSerializer(novedades, many=True).data,
    }


def responsable_de(prop):
    """RN-08: administrador externo en renta temporal; propietario en renta fija."""
    return (NovedadInventario.Responsable.ADMINISTRADOR_EXTERNO if prop.modalidad == Modalidad.TEMPORAL
            else NovedadInventario.Responsable.PROPIETARIO)


@api_view(["GET", "POST"])
@permission_classes([GestionaPropiedades])
def inventario_de_propiedad(request, propiedad_id):
    """API-05 GET/POST /api/propiedades/<id>/inventario/ (RF-08, RF-09)."""
    prop = propiedad_permitida(request.user, propiedad_id)
    if request.method == "GET":
        return Response(resumen(prop))
    if not prop.amoblada:
        raise Conflicto(f"{prop.codigo} no está amoblada: el inventario valorado aplica solo a propiedades amobladas (RN-08).")
    s = ItemSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    s.save(propiedad=prop)
    return Response(resumen(prop), status=status.HTTP_201_CREATED)


@api_view(["PUT", "PATCH"])
@permission_classes([GestionaPropiedades])
def item(request, item_id):
    """PUT/PATCH /api/inventario/<id>/: mantener el ítem (RF-08). Los ítems no se borran: se dan de baja."""
    i = get_object_or_404(ItemInventario, pk=item_id)
    prop = propiedad_permitida(request.user, i.propiedad_id)
    s = ItemSerializer(i, data=request.data, partial=request.method == "PATCH")
    s.is_valid(raise_exception=True)
    s.save()
    return Response(resumen(prop))


@api_view(["POST"])
@permission_classes([GestionaPropiedades])
def novedades(request, item_id):
    """API-05 POST /api/inventario/<id>/novedades/ (RF-10): una pérdida da de baja el ítem."""
    i = get_object_or_404(ItemInventario, pk=item_id)
    prop = propiedad_permitida(request.user, i.propiedad_id)
    if i.estado == ItemInventario.Estado.BAJA:
        raise Conflicto(f"«{i.descripcion}» ya está dado de baja.")
    s = NovedadSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    with transaction.atomic():
        s.save(item=i, responsable=s.validated_data.get("responsable") or responsable_de(prop))
        i.estado = ItemInventario.Estado.BAJA if s.validated_data["tipo"] == NovedadInventario.Tipo.BAJA \
            else ItemInventario.Estado.DANADO
        i.save(update_fields=["estado"])
    return Response(resumen(prop), status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([GestionaPropiedades])
def valores(request):
    """Valor del equipamiento activo de cada propiedad visible, para el indicador de PANT-02 (RF-09)."""
    datos = {}
    for prop in visibles_para(request.user).filter(amoblada=True):
        datos[prop.id] = str(valor_activo(ItemInventario.objects.filter(propiedad=prop)))
    return Response(datos)
