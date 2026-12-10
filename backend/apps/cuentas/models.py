"""COMP-01 Autenticación y roles · RF-01 · tabla usuario de MLD-01."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """Usuario interno del sistema. Inquilinos y administradores externos no tienen cuenta."""

    class Rol(models.TextChoices):
        ADMINISTRADOR = "administrador", "Administrador del sistema"
        PROPIETARIO = "propietario", "Propietario"
        CONTADOR = "contador", "Contador/Asistente"

    rol = models.CharField(max_length=20, choices=Rol.choices)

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
