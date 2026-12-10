"""COMP-08 · API-10 GET /api/avisos/ · RF-06 · PANT-07."""
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.contratos.models import Contrato

from .models import Aviso


def describir(a, contratos, hoy):
    datos = {"id": a.id, "tipo": a.tipo, "fecha_programada": a.fecha_programada, "leido": a.leido}
    c = contratos.get(a.referencia_id) if a.tipo == Aviso.Tipo.VENCIMIENTO_CONTRATO else None
    if c:
        datos.update({"titulo": f"El contrato {c.codigo} vence el {c.fecha_fin:%d/%m/%Y}",
                      "propiedad": {"id": c.propiedad_id, "codigo": c.propiedad.codigo, "nombre": c.propiedad.nombre},
                      "fecha_limite": c.fecha_fin, "dias_restantes": (c.fecha_fin - hoy).days,
                      "contrato": c.id, "requisito": "RF-06"})
    return datos


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def avisos(request):
    """Avisos del usuario en sesión, ordenados por fecha límite (los vencidos primero)."""
    qs = Aviso.objects.filter(usuario=request.user)
    if request.query_params.get("todos") != "1":
        qs = qs.filter(leido=False)
    lista = list(qs)
    ids = [a.referencia_id for a in lista if a.tipo == Aviso.Tipo.VENCIMIENTO_CONTRATO]
    # Un contrato ya renovado o concluido deja de avisar aunque el aviso no se haya leído.
    contratos = {c.id: c for c in Contrato.objects.filter(id__in=ids, renovacion__isnull=True)
                 .exclude(estado=Contrato.Estado.TERMINADO).select_related("propiedad")}
    hoy = timezone.localdate()
    lista = [a for a in lista if a.tipo != Aviso.Tipo.VENCIMIENTO_CONTRATO or a.referencia_id in contratos]
    datos = [describir(a, contratos, hoy) for a in lista]
    datos.sort(key=lambda d: (d.get("fecha_limite") or d["fecha_programada"]))
    return Response(datos)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def marcar_leido(request, aviso_id):
    a = get_object_or_404(Aviso, pk=aviso_id, usuario=request.user)
    a.leido = True
    a.save(update_fields=["leido"])
    return Response(status=204)
