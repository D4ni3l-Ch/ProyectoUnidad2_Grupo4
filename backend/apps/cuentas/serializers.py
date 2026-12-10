"""COMP-01 · API-11 Usuarios y propietarios (RF-01; RN-01, RN-02)."""
import secrets

from django.db import transaction
from rest_framework import serializers

from apps.propiedades.models import Propiedad, Propietario

from .models import Usuario


def contrasena_temporal():
    return secrets.token_urlsafe(9)


class UsuarioSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(source="first_name", max_length=150)
    usuario = serializers.CharField(source="username", max_length=150)
    estado = serializers.SerializerMethodField()
    activo = serializers.BooleanField(source="is_active", required=False)
    identificacion = serializers.CharField(max_length=20, required=False, allow_blank=True, write_only=True)
    correo = serializers.EmailField(required=False, allow_blank=True, write_only=True)
    propiedades = serializers.PrimaryKeyRelatedField(
        many=True, required=False, queryset=Propiedad.objects.all(), write_only=True
    )

    class Meta:
        model = Usuario
        fields = ["id", "nombre", "usuario", "rol", "estado", "activo", "identificacion", "correo",
                  "propiedades", "last_login"]
        read_only_fields = ["last_login"]

    def get_estado(self, u):
        if not u.is_active:
            return "inactivo"
        return "bloqueado" if u.bloqueado else "activo"

    def to_representation(self, u):
        data = super().to_representation(u)
        p = getattr(u, "propietario", None)
        data["identificacion"] = p.identificacion if p else None
        data["correo"] = p.correo if p else (u.email or None)
        data["propiedades"] = list(p.propiedades.values_list("id", flat=True)) if p else []
        return data

    def validate_usuario(self, valor):
        qs = Usuario.objects.filter(username__iexact=valor)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Ya existe un usuario con ese nombre de usuario.")
        return valor

    def validate(self, attrs):
        rol = attrs.get("rol", getattr(self.instance, "rol", None))
        propiedades = attrs.get("propiedades")
        if rol != Usuario.Rol.PROPIETARIO and propiedades:
            raise serializers.ValidationError({"propiedades": "Las propiedades solo se asignan al rol Propietario."})
        ya_es_propietario = self.instance is not None and hasattr(self.instance, "propietario")
        if rol == Usuario.Rol.PROPIETARIO and not ya_es_propietario:
            errores = {}
            if not attrs.get("identificacion"):
                errores["identificacion"] = "La identificación es obligatoria para un Propietario."
            if not attrs.get("correo"):
                errores["correo"] = "El correo es obligatorio para un Propietario."
            if errores:
                raise serializers.ValidationError(errores)
            if Propietario.objects.filter(identificacion=attrs["identificacion"]).exclude(usuario__isnull=True).exists():
                raise serializers.ValidationError({"identificacion": "Esa identificación ya pertenece a otro usuario."})
        return attrs

    @transaction.atomic
    def create(self, attrs):
        propiedades = attrs.pop("propiedades", [])
        identificacion = attrs.pop("identificacion", "")
        correo = attrs.pop("correo", "")
        clave = contrasena_temporal()
        u = Usuario(**attrs, email=correo)
        u.set_password(clave)
        u.save()
        if u.rol == Usuario.Rol.PROPIETARIO:
            self._vincular_propietario(u, identificacion, correo, propiedades)
        u.contrasena_temporal = clave
        return u

    @transaction.atomic
    def update(self, u, attrs):
        propiedades = attrs.pop("propiedades", None)
        identificacion = attrs.pop("identificacion", "")
        correo = attrs.pop("correo", "")
        for campo, valor in attrs.items():
            setattr(u, campo, valor)
        u.save()
        if u.rol == Usuario.Rol.PROPIETARIO:
            if hasattr(u, "propietario"):
                p = u.propietario
                p.nombre = u.first_name
                if correo:
                    p.correo = correo
                p.save()
                if propiedades is not None:
                    p.propiedades.set(propiedades)
            else:
                self._vincular_propietario(u, identificacion, correo, propiedades or [])
        return u

    def _vincular_propietario(self, u, identificacion, correo, propiedades):
        # Si el propietario ya existía sin cuenta (copropietario), se le asigna el usuario.
        p, _ = Propietario.objects.get_or_create(
            identificacion=identificacion, defaults={"nombre": u.first_name, "correo": correo}
        )
        p.usuario = u
        p.nombre = u.first_name
        p.save()
        if propiedades:
            p.propiedades.set(propiedades)
