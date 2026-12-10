"""COMP-03 · API-03 Contratos (RF-04 a RF-07; RN-04, RN-05, RN-11)."""
from decimal import Decimal

from rest_framework import serializers

from apps.documentos.servicios import uuid_de

from .models import Contrato


class ContratoSerializer(serializers.ModelSerializer):
    """Lectura: un contrato con los datos de su subtipo, su garantía y su vigencia (RF-06)."""

    codigo = serializers.CharField(read_only=True)
    estado = serializers.SerializerMethodField()
    dias_para_vencer = serializers.SerializerMethodField()
    documento = serializers.SerializerMethodField()
    renovado_por = serializers.SerializerMethodField()
    inquilino = serializers.SerializerMethodField()
    canon_mensual = serializers.SerializerMethodField()
    garantia = serializers.SerializerMethodField()
    administrador = serializers.SerializerMethodField()
    porcentaje_comision = serializers.SerializerMethodField()
    monto_fijo = serializers.SerializerMethodField()

    class Meta:
        model = Contrato
        fields = ["id", "codigo", "propiedad", "tipo", "fecha_firma", "fecha_inicio", "fecha_fin", "estado",
                  "dias_para_vencer", "fecha_terminacion", "motivo_terminacion", "clausulas_terminacion", "documento",
                  "contrato_anterior", "renovado_por", "inquilino", "canon_mensual", "garantia", "administrador",
                  "porcentaje_comision", "monto_fijo"]

    def _fija(self, c):
        return getattr(c, "renta_fija", None) if c.tipo == Contrato.Tipo.RENTA_FIJA else None

    def _temporal(self, c):
        return getattr(c, "renta_temporal", None) if c.tipo == Contrato.Tipo.RENTA_TEMPORAL else None

    def get_estado(self, c):
        return c.estado_actual()

    def get_dias_para_vencer(self, c):
        from django.utils import timezone
        return (c.fecha_fin - timezone.localdate()).days if c.estado_actual() != "terminado" else None

    def get_documento(self, c):
        return uuid_de(c.archivo_pdf)

    def get_renovado_por(self, c):
        r = getattr(c, "renovacion", None)
        return r.id if r else None

    def get_inquilino(self, c):
        f = self._fija(c)
        return {"nombre": f.inquilino.nombre, "correo": f.inquilino.correo} if f else None

    def get_canon_mensual(self, c):
        f = self._fija(c)
        return str(f.canon_mensual) if f else None

    def get_garantia(self, c):
        f = self._fija(c)
        g = getattr(f, "garantia", None) if f else None
        if not g:
            return None
        return {"monto": str(g.monto), "fecha_recepcion": g.fecha_recepcion, "fecha_devolucion": g.fecha_devolucion,
                "monto_devuelto": str(g.monto_devuelto) if g.monto_devuelto is not None else None}

    def get_administrador(self, c):
        t = self._temporal(c)
        return {"nombre": t.administrador.nombre, "contacto": t.administrador.contacto} if t else None

    def get_porcentaje_comision(self, c):
        t = self._temporal(c)
        return str(t.porcentaje_comision) if t and t.porcentaje_comision is not None else None

    def get_monto_fijo(self, c):
        t = self._temporal(c)
        return str(t.monto_fijo) if t and t.monto_fijo is not None else None


class ContratoEntradaSerializer(serializers.Serializer):
    """Escritura: datos comunes y del subtipo. Los del subtipo faltantes se informan con 422 (API-03)."""

    tipo = serializers.ChoiceField(choices=Contrato.Tipo.choices)
    fecha_firma = serializers.DateField()
    fecha_inicio = serializers.DateField()
    fecha_fin = serializers.DateField()
    clausulas_terminacion = serializers.CharField()
    archivo = serializers.FileField()
    # Arrendamiento
    inquilino_nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    inquilino_correo = serializers.EmailField(required=False, allow_blank=True)
    canon_mensual = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, min_value=Decimal("0.01"))
    garantia_monto = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, min_value=Decimal("0.01"))
    garantia_fecha_recepcion = serializers.DateField(required=False)
    # Administración
    administrador_nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    administrador_contacto = serializers.CharField(max_length=150, required=False, allow_blank=True)
    porcentaje_comision = serializers.ChoiceField(choices=["20", "25", "30"], required=False, allow_blank=True)
    monto_fijo = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, min_value=Decimal("0.01"))

    def validate(self, a):
        if a["fecha_fin"] <= a["fecha_inicio"]:
            raise serializers.ValidationError({"fecha_fin": "Debe ser posterior a la fecha de inicio."})
        if a["fecha_firma"] > a["fecha_inicio"]:
            raise serializers.ValidationError({"fecha_firma": "La firma no puede ser posterior al inicio."})
        return a

    def faltantes(self, renovacion=False):
        """Campos del subtipo que faltan (RN-11). En una renovación el inquilino, el administrador y la
        garantía pueden quedar como en el contrato anterior."""
        a = self.validated_data
        f = {}
        if a["tipo"] == Contrato.Tipo.RENTA_FIJA:
            if not a.get("inquilino_nombre") and not renovacion:
                f["inquilino_nombre"] = "Indique el nombre del inquilino."
            if a.get("canon_mensual") is None:
                f["canon_mensual"] = "Indique el canon mensual."
            if not renovacion and a.get("garantia_monto") is None:
                f["garantia_monto"] = "Indique el depósito de garantía."
            if a.get("garantia_monto") is not None and not a.get("garantia_fecha_recepcion"):
                f["garantia_fecha_recepcion"] = "Indique cuándo se recibió la garantía."
        else:
            if not a.get("administrador_nombre") and not renovacion:
                f["administrador_nombre"] = "Indique el administrador externo."
            pct, fijo = a.get("porcentaje_comision"), a.get("monto_fijo")
            if not pct and fijo is None:
                f["porcentaje_comision"] = "Indique el porcentaje pactado (20, 25 o 30 %) o un monto fijo."
            elif pct and fijo is not None:
                f["monto_fijo"] = "Use porcentaje o monto fijo, no ambos."
        return f


class TerminacionSerializer(serializers.Serializer):
    fecha_terminacion = serializers.DateField()
    motivo_terminacion = serializers.CharField()
