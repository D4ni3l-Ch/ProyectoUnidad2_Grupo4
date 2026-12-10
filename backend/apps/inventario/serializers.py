"""COMP-04 · API-05 Inventario (RF-08 a RF-10; RN-08)."""
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import ItemInventario, NovedadInventario


class ItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.SerializerMethodField()
    cantidad = serializers.IntegerField(min_value=1)
    precio_unitario = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))

    class Meta:
        model = ItemInventario
        fields = ["id", "propiedad", "descripcion", "categoria", "cantidad", "precio_unitario", "estado",
                  "fecha_registro", "observaciones", "subtotal"]
        read_only_fields = ["propiedad"]

    def get_subtotal(self, i):
        return str(i.subtotal)

    def validate_fecha_registro(self, valor):
        if valor > timezone.localdate():
            raise serializers.ValidationError("No puede ser una fecha futura.")
        return valor


class NovedadSerializer(serializers.ModelSerializer):
    item_descripcion = serializers.CharField(source="item.descripcion", read_only=True)
    monto_perdida = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    responsable = serializers.ChoiceField(choices=NovedadInventario.Responsable.choices, required=False)

    class Meta:
        model = NovedadInventario
        fields = ["id", "item", "item_descripcion", "fecha", "tipo", "monto_perdida", "responsable", "descripcion"]
        read_only_fields = ["item"]

    def validate_fecha(self, valor):
        if valor > timezone.localdate():
            raise serializers.ValidationError("No puede ser una fecha futura.")
        return valor
