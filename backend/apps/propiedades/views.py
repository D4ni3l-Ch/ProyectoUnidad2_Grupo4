"""COMP-02 Propiedades · API-02 · RF-02, RF-03; RN-02, RN-06."""
import re

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from apps.contratos.servicios import contrato_vigente
from apps.cuentas.permisos import GestionaPropiedades

from .models import HistorialModalidad, Propiedad, Propietario
from .serializers import PropiedadSerializer, PropietarioBreveSerializer


class Conflicto(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "La operación entra en conflicto con el estado actual."


def visibles_para(usuario):
    """RN-02: el Administrador ve todas; el Propietario, solo las suyas."""
    qs = Propiedad.objects.prefetch_related("propietarios", "historial_modalidad")
    if usuario.rol == "administrador":
        return qs
    return qs.filter(propietarios__usuario=usuario).distinct()


class PropiedadViewSet(viewsets.ModelViewSet):
    serializer_class = PropiedadSerializer
    permission_classes = [GestionaPropiedades]
    http_method_names = ["get", "post", "put", "patch", "delete"]

    def get_queryset(self):
        qs = visibles_para(self.request.user)
        if self.request.query_params.get("incluir_inactivas") != "1":
            qs = qs.filter(activa=True)
        return qs

    def get_object(self):
        # API-02: 403 (no 404) si la propiedad existe pero el usuario no es su propietario.
        prop = get_object_or_404(Propiedad, pk=self.kwargs["pk"])
        if not visibles_para(self.request.user).filter(pk=prop.pk).exists():
            raise PermissionDenied("No es propietario de esta propiedad.")
        return prop

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.validated_data.pop("fecha_cambio", None)
        propietarios = list(serializer.validated_data.get("propietarios", []))
        # Un Propietario que registra una propiedad queda siempre entre sus propietarios.
        propio = getattr(self.request.user, "propietario", None)
        if propio and propio not in propietarios:
            propietarios.append(propio)
        serializer.validated_data["propietarios"] = propietarios
        prop = serializer.save()
        HistorialModalidad.objects.create(propiedad=prop, modalidad=prop.modalidad, desde=timezone.localdate())

    @transaction.atomic
    def perform_update(self, serializer):
        prop = serializer.instance
        fecha = serializer.validated_data.pop("fecha_cambio", None)
        nueva = serializer.validated_data.get("modalidad", prop.modalidad)
        if nueva != prop.modalidad:
            vigente = contrato_vigente(prop)
            if vigente is not None:   # RF-03, RN-06
                raise Conflicto("No se puede cambiar la modalidad: hay un contrato vigente sin finalizar. "
                                "Registre primero su conclusión.")
            abierta = prop.historial_modalidad.filter(hasta__isnull=True).first()
            if abierta:
                if fecha < abierta.desde:
                    raise Conflicto("La fecha del cambio no puede ser anterior al inicio de la modalidad actual.")
                abierta.hasta = fecha
                abierta.save(update_fields=["hasta"])
            serializer.save()
            HistorialModalidad.objects.create(propiedad=prop, modalidad=nueva, desde=fecha)
        else:
            serializer.save()

    def destroy(self, request, *args, **kwargs):
        """RF-02 eliminar: una propiedad con historial no se borra, se marca inactiva (PANT-09)."""
        prop = self.get_object()
        prop.activa = False
        prop.save(update_fields=["activa"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def reactivar(self, request, pk=None):
        prop = self.get_object()
        prop.activa = True
        prop.save(update_fields=["activa"])
        return Response(self.get_serializer(prop).data)

    @action(detail=False, methods=["get"])
    def propietarios(self, request):
        """Lista para elegir propietarios en PANT-09."""
        return Response(PropietarioBreveSerializer(Propietario.objects.all(), many=True).data)

    @action(detail=False, methods=["get"], url_path="siguiente-codigo")
    def siguiente_codigo(self, request):
        numeros = [int(m.group(1)) for c in Propiedad.objects.values_list("codigo", flat=True)
                   if (m := re.fullmatch(r"P-(\d+)", c))]
        return Response({"codigo": f"P-{(max(numeros) if numeros else 0) + 1:02d}"})
