"""COMP-09 · API-04 GET /api/documentos/<uuid>/ · RF-05; RNF-02."""
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated

from apps.propiedades.views import visibles_para

from .servicios import FIRMAS, resolver


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def documento(request, id_documento):
    """Entrega el archivo solo con permiso sobre la propiedad; si no, 404 para no revelar que existe."""
    encontrado = resolver(id_documento)
    if not encontrado:
        raise Http404
    ruta, propiedad, roles, nombre = encontrado
    u = request.user
    if u.rol not in roles:
        raise Http404
    if u.rol == "propietario" and not visibles_para(u).filter(pk=propiedad.pk).exists():
        raise Http404
    archivo = Path(settings.MEDIA_ROOT) / ruta
    if not archivo.is_file():
        raise Http404
    ext = archivo.suffix.lstrip(".")
    return FileResponse(open(archivo, "rb"), content_type=FIRMAS[ext][1],
                        as_attachment=request.query_params.get("descargar") == "1", filename=f"{nombre}.{ext}")
