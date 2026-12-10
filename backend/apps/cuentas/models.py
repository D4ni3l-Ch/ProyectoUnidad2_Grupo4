"""COMP-01 Autenticación y roles · RF-01 · tabla usuario de MLD-01."""
from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

MAX_INTENTOS = 5                       # API-01: 5 intentos fallidos...
DURACION_BLOQUEO = timedelta(minutes=15)  # ...bloquean 15 minutos


class Usuario(AbstractUser):
    """Usuario interno del sistema. Inquilinos y administradores externos no tienen cuenta (RN-01)."""

    class Rol(models.TextChoices):
        ADMINISTRADOR = "administrador", "Administrador del sistema"
        PROPIETARIO = "propietario", "Propietario"
        CONTADOR = "contador", "Contador/Asistente"

    rol = models.CharField(max_length=20, choices=Rol.choices)
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "usuario"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rol__in=["administrador", "propietario", "contador"]),
                name="usuario_rol_valido",
            )
        ]

    def __str__(self):
        return f"{self.username} ({self.rol})"

    @property
    def bloqueado(self):
        return self.bloqueado_hasta is not None and self.bloqueado_hasta > timezone.now()

    def registrar_fallo(self):
        self.intentos_fallidos += 1
        if self.intentos_fallidos >= MAX_INTENTOS:
            self.bloqueado_hasta = timezone.now() + DURACION_BLOQUEO
            self.intentos_fallidos = 0
        self.save(update_fields=["intentos_fallidos", "bloqueado_hasta"])

    def desbloquear(self):
        self.intentos_fallidos = 0
        self.bloqueado_hasta = None
        self.save(update_fields=["intentos_fallidos", "bloqueado_hasta"])
