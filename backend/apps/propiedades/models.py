"""COMP-02 Propiedades · RF-02, RF-03 · tablas propietario, propiedad, propietario_propiedad e
historial_modalidad de MLD-01.

nombre y direccion vienen de PANT-09 y no están en db/schema.sql ni en MLD-01: pendiente de
reflejar en DADS v0.5 (ver Docs/trazabilidad.md).
"""
from django.conf import settings
from django.db import models
from django.db.models import Q


class Modalidad(models.TextChoices):
    TRADICIONAL = "tradicional", "Tradicional (renta fija)"
    TEMPORAL = "temporal", "Temporal (Airbnb / Booking)"


class Propietario(models.Model):
    """Persona dueña de propiedades. Puede no tener cuenta (copropietario sin acceso)."""

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.PROTECT, related_name="propietario")
    nombre = models.CharField(max_length=150)
    identificacion = models.CharField(max_length=20, unique=True)
    correo = models.EmailField(max_length=254)

    class Meta:
        db_table = "propietario"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Propiedad(models.Model):
    class Tipo(models.TextChoices):
        CASA = "casa", "Casa"
        DEPARTAMENTO = "departamento", "Departamento"
        LOCAL = "local", "Local comercial"

    class Estado(models.TextChoices):
        DISPONIBLE = "disponible", "Disponible"
        OCUPADA = "ocupada", "Ocupada"
        MANTENIMIENTO = "mantenimiento", "En mantenimiento / No disponible"

    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    direccion = models.CharField(max_length=200)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    metros_cuadrados = models.DecimalField(max_digits=8, decimal_places=2)
    espacios = models.PositiveSmallIntegerField()
    habitaciones = models.PositiveSmallIntegerField()
    tipo_cerraduras = models.CharField(max_length=60, blank=True)
    infraestructura = models.TextField(blank=True)
    amoblada = models.BooleanField(default=False)
    modalidad = models.CharField(max_length=12, choices=Modalidad.choices)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.DISPONIBLE)
    activa = models.BooleanField(default=True)
    propietarios = models.ManyToManyField(Propietario, through="PropietarioPropiedad", related_name="propiedades")

    class Meta:
        db_table = "propiedad"
        ordering = ["codigo"]
        constraints = [
            models.CheckConstraint(condition=Q(metros_cuadrados__gt=0), name="propiedad_m2_positivo"),
            models.CheckConstraint(condition=Q(tipo__in=["casa", "departamento", "local"]), name="propiedad_tipo_valido"),
            models.CheckConstraint(condition=Q(modalidad__in=["tradicional", "temporal"]), name="propiedad_modalidad_valida"),
            models.CheckConstraint(condition=Q(estado__in=["disponible", "ocupada", "mantenimiento"]), name="propiedad_estado_valido"),
        ]

    def __str__(self):
        return f"{self.codigo} {self.nombre}"


class PropietarioPropiedad(models.Model):
    """N:M entre propietario y propiedad (CR-06). Clave primaria compuesta en MLD-01."""

    propietario = models.ForeignKey(Propietario, on_delete=models.PROTECT)
    propiedad = models.ForeignKey(Propiedad, on_delete=models.CASCADE)

    class Meta:
        db_table = "propietario_propiedad"
        constraints = [models.UniqueConstraint(fields=["propietario", "propiedad"], name="propietario_propiedad_pk")]


class HistorialModalidad(models.Model):
    """Tabla de soporte (MLD-01): una fila abierta (hasta nula) por propiedad."""

    propiedad = models.ForeignKey(Propiedad, on_delete=models.CASCADE, related_name="historial_modalidad")
    modalidad = models.CharField(max_length=12, choices=Modalidad.choices)
    desde = models.DateField()
    hasta = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "historial_modalidad"
        ordering = ["-desde", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(hasta__isnull=True) | Q(hasta__gte=models.F("desde")), name="historial_fechas_validas"),
            models.UniqueConstraint(fields=["propiedad"], condition=Q(hasta__isnull=True), name="historial_una_abierta"),
        ]
