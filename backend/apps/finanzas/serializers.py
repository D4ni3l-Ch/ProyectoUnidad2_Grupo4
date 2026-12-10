"""COMP-05 · API-06 Movimientos (RF-11 a RF-13; RN-09, RN-10)."""
from decimal import Decimal

from rest_framework import serializers

from apps.documentos.servicios import uuid_de

from .models import Egreso, Ingreso, Movimiento


class MovimientoSerializer(serializers.ModelSerializer):
    tipo = serializers.SerializerMethodField()
    comprobante = serializers.SerializerMethodField()
    fecha_vencimiento = serializers.SerializerMethodField()
    estado_pago = serializers.SerializerMethodField()
    comprobante_pago = serializers.SerializerMethodField()

    class Meta:
        model = Movimiento
        fields = ["id", "naturaleza", "tipo", "fecha", "monto", "comprobante", "fecha_vencimiento", "estado_pago",
                  "comprobante_pago"]

    def _egreso(self, m):
        return getattr(m, "egreso", None) if m.naturaleza == "egreso" else None

    def get_tipo(self, m):
        return m.egreso.tipo if m.naturaleza == "egreso" else m.ingreso.tipo

    def get_comprobante(self, m):
        return uuid_de(m.comprobante)

    def get_fecha_vencimiento(self, m):
        e = self._egreso(m)
        return e.fecha_vencimiento if e else None

    def get_estado_pago(self, m):
        e = self._egreso(m)
        return e.estado_pago if e else None

    def get_comprobante_pago(self, m):
        e = self._egreso(m)
        return uuid_de(e.comprobante_pago) if e else None


class MovimientoEntradaSerializer(serializers.Serializer):
    naturaleza = serializers.ChoiceField(choices=Movimiento.Naturaleza.choices)
    tipo = serializers.CharField()
    fecha = serializers.DateField()
    monto = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    comprobante = serializers.FileField(required=False)     # su ausencia se informa con el mensaje de RF-13
    fecha_vencimiento = serializers.DateField(required=False)
    estado_pago = serializers.ChoiceField(choices=Egreso.EstadoPago.choices, required=False)
    comprobante_pago = serializers.FileField(required=False)

    def validate(self, a):
        errores = {}
        tipos = Ingreso.Tipo.values if a["naturaleza"] == "ingreso" else Egreso.Tipo.values
        if a["tipo"] not in tipos:
            errores["tipo"] = f"Tipo no válido para un {a['naturaleza']}: use {', '.join(tipos)}."
        if a["naturaleza"] == "egreso":
            if not a.get("fecha_vencimiento"):
                errores["fecha_vencimiento"] = "Indique la fecha de vencimiento."
            elif a["fecha_vencimiento"] < a["fecha"]:
                errores["fecha_vencimiento"] = "No puede ser anterior a la fecha de la factura."
            if a.get("estado_pago") == Egreso.EstadoPago.PAGADO and not a.get("comprobante_pago"):
                errores["comprobante_pago"] = "Para marcarlo como pagado adjunte el comprobante de pago (CR-02)."
        if errores:
            raise serializers.ValidationError(errores)
        return a


class DevolucionSerializer(serializers.Serializer):
    """RF-23: devolución de la garantía."""

    fecha_devolucion = serializers.DateField()
    monto_devuelto = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    motivo_diferencia = serializers.CharField(required=False, allow_blank=True)
    comprobante = serializers.FileField(required=False)
