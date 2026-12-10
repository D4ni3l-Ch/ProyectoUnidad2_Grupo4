"""COMP-01 Autenticación y roles · API-01 (sesión) y API-11 (usuarios) · RF-01."""
from django.contrib.auth import authenticate, login, logout
from django.db import connection
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Usuario
from .permisos import EsAdministrador
from .serializers import UsuarioSerializer, contrasena_temporal

MENSAJE_GENERICO = "Usuario o contraseña incorrectos, o la cuenta está bloqueada temporalmente."


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def salud(request):
    """Comprobación de despliegue (RNF-04): responde si la API y la base están arriba."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        base = "ok"
    except Exception:  # noqa: BLE001 - se informa el estado, no el detalle
        base = "sin conexión"
    estado = 200 if base == "ok" else 503
    return Response({"api": "ok", "base_de_datos": base}, status=estado)


def datos_sesion(u):
    propietario = getattr(u, "propietario", None)
    return {"autenticado": True, "id": u.id, "usuario": u.username, "nombre": u.get_full_name() or u.username,
            "rol": u.rol, "propietario_id": propietario.id if propietario else None}


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def yo(request):
    """API-01 GET /api/auth/yo/: sesión actual. También entrega la cookie CSRF a la interfaz."""
    if request.user and request.user.is_authenticated:
        return Response(datos_sesion(request.user))
    return Response({"autenticado": False})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def iniciar_sesion(request):
    """API-01 POST /api/auth/login/: 400 con mensaje genérico; 5 fallos bloquean 15 minutos."""
    SessionAuthentication().enforce_csrf(request)  # el inicio de sesión también exige CSRF
    nombre = (request.data.get("usuario") or "").strip()
    clave = request.data.get("contrasena") or ""
    if not nombre or not clave:
        return Response({"detalle": "Ingrese usuario y contraseña."}, status=status.HTTP_400_BAD_REQUEST)

    cuenta = Usuario.objects.filter(username__iexact=nombre).first()
    if cuenta and cuenta.bloqueado:
        return Response({"detalle": MENSAJE_GENERICO}, status=status.HTTP_400_BAD_REQUEST)

    u = authenticate(request, username=cuenta.username if cuenta else nombre, password=clave)
    if u is None:
        if cuenta:
            cuenta.registrar_fallo()
        return Response({"detalle": MENSAJE_GENERICO}, status=status.HTTP_400_BAD_REQUEST)

    if u.intentos_fallidos:
        u.desbloquear()
    login(request, u)
    return Response(datos_sesion(u))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cerrar_sesion(request):
    """API-01 POST /api/auth/logout/."""
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


class UsuarioViewSet(viewsets.ModelViewSet):
    """API-11: solo el Administrador del sistema (403 para los demás)."""

    queryset = Usuario.objects.select_related("propietario").order_by("first_name", "username")
    serializer_class = UsuarioSerializer
    permission_classes = [EsAdministrador]
    http_method_names = ["get", "post", "put", "patch"]

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        u = s.save()
        datos = self.get_serializer(u).data
        datos["contrasena_temporal"] = u.contrasena_temporal
        return Response(datos, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def desbloqueo(self, request, pk=None):
        u = self.get_object()
        u.desbloquear()
        return Response(self.get_serializer(u).data)

    @action(detail=True, methods=["post"])
    def contrasena(self, request, pk=None):
        u = self.get_object()
        clave = contrasena_temporal()
        u.set_password(clave)
        u.save(update_fields=["password"])
        u.desbloquear()
        return Response({"contrasena_temporal": clave})
