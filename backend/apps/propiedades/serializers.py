"""COMP-02 · API-02 Propiedades (RF-02, RF-03; RN-02, RN-03, RN-06)."""
from rest_framework import serializers

from .models import HistorialModalidad, Propiedad, Propietario


class PropietarioBreveSerializer(serializers.ModelSerializer):
    tiene_cuenta = serializers.SerializerMethodField()

    class Meta:
        model = Propietario
        fields = ["id", "nombre", "identificacion", "tiene_cuenta"]

    def get_tiene_cuenta(self, p):
        return p.usuario_id is not None


class HistorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistorialModalidad
        fields = ["modalidad", "desde", "hasta"]


class PropiedadSerializer(serializers.ModelSerializer):
    propietarios = serializers.PrimaryKeyRelatedField(many=True, queryset=Propietario.objects.all())
    propietarios_detalle = PropietarioBreveSerializer(source="propietarios", many=True, read_only=True)
    historial_modalidad = HistorialSerializer(many=True, read_only=True)
    fecha_cambio = serializers.DateField(write_only=True, required=False)

    class Meta:
        model = Propiedad
        fields = ["id", "codigo", "nombre", "direccion", "tipo", "metros_cuadrados", "espacios", "habitaciones",
                  "tipo_cerraduras", "infraestructura", "amoblada", "modalidad", "estado", "activa",
                  "propietarios", "propietarios_detalle", "historial_modalidad", "fecha_cambio"]
        read_only_fields = ["activa"]
        extra_kwargs = {"tipo_cerraduras": {"required": True, "allow_blank": False},
                        "infraestructura": {"required": True, "allow_blank": False}}

    def validate_codigo(self, valor):
        valor = valor.strip().upper()
        qs = Propiedad.objects.filter(codigo__iexact=valor)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"Ya existe una propiedad con el código {valor}.")
        return valor

    def validate_metros_cuadrados(self, valor):
        if valor <= 0:
            raise serializers.ValidationError("Debe ser mayor que 0.")
        return valor

    def validate_propietarios(self, valor):
        if not valor:
            raise serializers.ValidationError("Asigne al menos un propietario.")
        return valor

    def validate(self, attrs):
        cambia = self.instance is not None and "modalidad" in attrs and attrs["modalidad"] != self.instance.modalidad
        if cambia and not attrs.get("fecha_cambio"):
            raise serializers.ValidationError({"fecha_cambio": "Indique la fecha efectiva del cambio de modalidad."})
        return attrs
