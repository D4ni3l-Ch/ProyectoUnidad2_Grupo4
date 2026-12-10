"""COMP-01 · RF-01, RN-02: permisos de DRF por rol (matriz rol × endpoint)."""
from rest_framework.permissions import BasePermission


def rol_en(*roles):
    """Permiso que deja pasar solo a usuarios autenticados con uno de los roles indicados."""

    class _RolPermitido(BasePermission):
        message = "Su rol no tiene acceso a esta función."

        def has_permission(self, request, view):
            u = request.user
            return bool(u and u.is_authenticated and u.rol in roles)

    _RolPermitido.__name__ = "Rol_" + "_".join(roles)
    return _RolPermitido


EsAdministrador = rol_en("administrador")
GestionaPropiedades = rol_en("administrador", "propietario")   # RN-02: el Contador no accede
RegistraMovimientos = rol_en("administrador", "propietario", "contador")  # RN-02: el Contador sí registra facturas
