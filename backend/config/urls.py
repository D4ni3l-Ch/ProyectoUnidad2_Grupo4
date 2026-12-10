"""Rutas de la API REST (DADS v0.4 §7). Todo cuelga de /api/."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.cuentas import views as cuentas
from apps.propiedades.views import PropiedadViewSet

router = DefaultRouter(trailing_slash=True)
router.include_root_view = False
router.register("usuarios", cuentas.UsuarioViewSet, basename="usuarios")        # API-11
router.register("propiedades", PropiedadViewSet, basename="propiedades")       # API-02

urlpatterns = [
    path("api/salud/", cuentas.salud, name="salud"),
    path("api/auth/login/", cuentas.iniciar_sesion, name="login"),                # API-01
    path("api/auth/logout/", cuentas.cerrar_sesion, name="logout"),
    path("api/auth/yo/", cuentas.yo, name="yo"),
    path("api/", include(router.urls)),
]
