"""COMP-08 Notificaciones · RF-06, RF-21, RF-22 · tabla aviso de MLD-01 (tabla de soporte)."""
from django.conf import settings
from django.db import models


class Aviso(models.Model):
    class Tipo(models.TextChoices):
        VENCIMIENTO_CONTRATO = "vencimiento_contrato", "Contrato por vencer"
        PAGO_PENDIENTE = "pago_pendiente", "Factura pendiente"      # RF-21 (I2)
        CIERRE_PENDIENTE = "cierre_pendiente", "Cierre pendiente"   # RF-22 (I2)

    tipo = models.CharField(max_length=25, choices=Tipo.choices)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="avisos")
    referencia_id = models.BigIntegerField()          # contrato, egreso o periodo
    fecha_programada = models.DateField()
    generado_en = models.DateTimeField(auto_now_add=True)
    leido = models.BooleanField(default=False)

    class Meta:
        db_table = "aviso"
        ordering = ["fecha_programada", "id"]
        constraints = [
            # db/schema.sql no incluye usuario_id; con varios propietarios (CR-06) cada uno recibe su aviso.
            models.UniqueConstraint(fields=["tipo", "referencia_id", "fecha_programada", "usuario"], name="aviso_sin_duplicar"),
            models.CheckConstraint(condition=models.Q(tipo__in=["vencimiento_contrato", "pago_pendiente", "cierre_pendiente"]),
                                   name="aviso_tipo_valido"),
        ]
        indexes = [models.Index(fields=["usuario"], condition=models.Q(leido=False), name="ix_aviso_no_leido")]
