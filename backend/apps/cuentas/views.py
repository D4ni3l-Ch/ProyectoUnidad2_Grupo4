"""COMP-01 Autenticación y roles. API-01 se implementa en la rama de RF-01."""
from django.db import connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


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
