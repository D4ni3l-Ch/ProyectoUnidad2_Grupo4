"""Rutas de la API REST (DADS v0.4 §7). Todo cuelga de /api/."""
from django.urls import path

from apps.cuentas.views import salud

urlpatterns = [
    path("api/salud/", salud, name="salud"),
    # API-01 a API-12 se agregan en las ramas de cada RF.
]
