"""COMP-04 Inventario · RF-08 a RF-10; RN-08 · tablas item_inventario y novedad_inventario de MLD-01."""
from decimal import Decimal

from django.db import models
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum
from django.utils import timezone

from apps.propiedades.models import Propiedad


class ItemInventario(models.Model):
    class Estado(models.TextChoices):
        NUEVO = "nuevo", "Nuevo"
        BUENO = "bueno", "Bueno"
        REGULAR = "regular", "Regular"
        DANADO = "danado", "Dañado"
        BAJA = "baja", "Dado de baja"

    propiedad = models.ForeignKey(Propiedad, on_delete=models.PROTECT, related_name="inventario")
    descripcion = models.CharField(max_length=150)
    categoria = models.CharField(max_length=60)
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.NUEVO)
    fecha_registro = models.DateField(default=timezone.localdate)
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "item_inventario"
        ordering = ["fecha_registro", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gt=0), name="item_cantidad_positiva"),
            models.CheckConstraint(condition=Q(precio_unitario__gt=0), name="item_precio_positivo"),
            models.CheckConstraint(condition=Q(estado__in=["nuevo", "bueno", "regular", "danado", "baja"]),
                                   name="item_estado_valido"),
        ]

    def __str__(self):
        return self.descripcion

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario


def valor_activo(qs):
    """RF-09: suma de cantidad × precio unitario de los ítems que no están dados de baja."""
    total = qs.exclude(estado=ItemInventario.Estado.BAJA).aggregate(
        v=Sum(ExpressionWrapper(F("cantidad") * F("precio_unitario"), output_field=DecimalField(max_digits=14, decimal_places=2))))["v"]
    return total if total is not None else Decimal("0.00")


class NovedadInventario(models.Model):
    """RF-10: daño o pérdida de un ítem, con su monto y responsable (RN-08)."""

    class Tipo(models.TextChoices):
        DANO = "dano", "Daño"
        BAJA = "baja", "Pérdida (da de baja el ítem)"

    class Responsable(models.TextChoices):
        ADMINISTRADOR_EXTERNO = "administrador_externo", "Administrador externo"
        PROPIETARIO = "propietario", "Propietario"

    item = models.ForeignKey(ItemInventario, on_delete=models.PROTECT, related_name="novedades")
    fecha = models.DateField()
    tipo = models.CharField(max_length=5, choices=Tipo.choices)
    monto_perdida = models.DecimalField(max_digits=12, decimal_places=2)
    responsable = models.CharField(max_length=25, choices=Responsable.choices)
    descripcion = models.TextField()

    class Meta:
        db_table = "novedad_inventario"
        ordering = ["-fecha", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(tipo__in=["dano", "baja"]), name="novedad_tipo_valido"),
            models.CheckConstraint(condition=Q(monto_perdida__gte=0), name="novedad_monto_no_negativo"),
            models.CheckConstraint(condition=Q(responsable__in=["administrador_externo", "propietario"]),
                                   name="novedad_responsable_valido"),
        ]
