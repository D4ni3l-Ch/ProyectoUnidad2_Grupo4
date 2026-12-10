"""COMP-09 Documentos protegidos · RNF-02, RF-05 · ADR-02.

Valida tipo real (cabecera) y tamaño, guarda en el volumen media con nombre aleatorio y
resuelve un documento por su UUID para entregarlo solo a quien tenga permiso (API-04).
Las tablas solo guardan la ruta relativa (RNF-02): no hay tabla de documentos.
"""
import uuid
from pathlib import Path

from django.conf import settings
from rest_framework.exceptions import ValidationError

TAMANO_MAXIMO = 10 * 1024 * 1024  # 10 MB (RNF-02)
FIRMAS = {
    "pdf": (b"%PDF-", "application/pdf"),
    "jpg": (b"\xff\xd8\xff", "image/jpeg"),
    "png": (b"\x89PNG\r\n\x1a\n", "image/png"),
}
_resolutores = []


def validar(archivo, permitidos=("pdf",), campo="archivo"):
    """Devuelve la extensión real del archivo o lanza ValidationError (400)."""
    if archivo is None:
        raise ValidationError({campo: ["Adjunte el archivo."]})
    if archivo.size > TAMANO_MAXIMO:
        raise ValidationError({campo: ["El archivo supera los 10 MB."]})
    cabecera = archivo.read(8)
    archivo.seek(0)
    for ext in permitidos:
        if cabecera.startswith(FIRMAS[ext][0]):
            return ext
    nombres = ", ".join(e.upper() for e in permitidos)
    raise ValidationError({campo: [f"Formato no permitido: solo se aceptan archivos {nombres}."]})


def guardar(archivo, carpeta, ext):
    """Guarda el archivo como <carpeta>/<uuid>.<ext> en MEDIA_ROOT y devuelve esa ruta relativa."""
    ruta = f"{carpeta}/{uuid.uuid4()}.{ext}"
    destino = Path(settings.MEDIA_ROOT) / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "wb") as f:
        for trozo in archivo.chunks():
            f.write(trozo)
    return ruta


def borrar(ruta):
    """Quita un archivo que no llegó a registrarse en la base (la transacción falló)."""
    (Path(settings.MEDIA_ROOT) / ruta).unlink(missing_ok=True)


def uuid_de(ruta):
    return Path(ruta).stem if ruta else None


def registrar_resolutor(funcion):
    """Cada componente que guarda archivos registra cómo encontrar uno por UUID.

    La función recibe el UUID (str) y devuelve None o (ruta, propiedad, roles_permitidos, nombre).
    """
    _resolutores.append(funcion)
    return funcion


def resolver(id_documento):
    for funcion in _resolutores:
        encontrado = funcion(str(id_documento))
        if encontrado:
            return encontrado
    return None
