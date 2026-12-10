"""Rutas de la API REST (DADS v0.4 §7). Todo cuelga de /api/."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.contratos import views as contratos
from apps.cuentas import views as cuentas
from apps.documentos.views import documento
from apps.finanzas import views as finanzas
from apps.inventario import views as inventario
from apps.notificaciones import views as avisos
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
    path("api/propiedades/<int:propiedad_id>/contratos/", contratos.contratos_de_propiedad, name="contratos"),  # API-03
    path("api/contratos/vigencias/", contratos.vigencias, name="vigencias"),
    path("api/contratos/<int:contrato_id>/renovacion/", contratos.renovacion, name="renovacion"),
    path("api/contratos/<int:contrato_id>/terminacion/", contratos.terminacion, name="terminacion"),
    path("api/propiedades/<int:propiedad_id>/inventario/", inventario.inventario_de_propiedad, name="inventario"),  # API-05
    path("api/inventario/valores/", inventario.valores, name="inventario-valores"),
    path("api/inventario/<int:item_id>/", inventario.item, name="item"),
    path("api/inventario/<int:item_id>/novedades/", inventario.novedades, name="novedades"),
    path("api/finanzas/propiedades/", finanzas.propiedades, name="finanzas-propiedades"),
    path("api/propiedades/<int:propiedad_id>/libro/", finanzas.libro, name="libro"),
    path("api/periodos/<int:periodo_id>/movimientos/", finanzas.movimientos, name="movimientos"),           # API-06
    path("api/egresos/<int:movimiento_id>/pago/", finanzas.pago, name="pago"),
    path("api/garantias/<int:garantia_id>/devolucion/", contratos.devolucion, name="devolucion"),          # API-03 (RF-23)
    path("api/documentos/<uuid:id_documento>/", documento, name="documento"),                      # API-04
    path("api/avisos/", avisos.avisos, name="avisos"),                                              # API-10
    path("api/avisos/<int:aviso_id>/leido/", avisos.marcar_leido, name="aviso-leido"),
    path("api/", include(router.urls)),
]
