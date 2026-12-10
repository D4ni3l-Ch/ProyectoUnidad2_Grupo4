"""COMP-03 Contratos · RF-04 a RF-07; RN-05, RN-07, RN-11 · tablas contrato, contrato_renta_fija,
contrato_renta_temporal, inquilino, administrador_externo y deposito_garantia de MLD-01.

La especialización disjunta y total de CONTRATO (MER-01) se completa en la migración 0002 con la
clave foránea compuesta (contrato_id, tipo) y el trigger diferido, igual que db/schema.sql.
"""
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeOperators
from django.db import models
from django.db.models import F, Func, Q, Value
from django.utils import timezone

from apps.propiedades.models import Propiedad

DIAS_AVISO = 7  # RF-06, RN-07


class RangoFechas(Func):
    function = "daterange"
    output_field = DateRangeField()


class Inquilino(models.Model):
    nombre = models.CharField(max_length=150)
    correo = models.EmailField(max_length=254, null=True, blank=True)  # contacto opcional (RN-11)

    class Meta:
        db_table = "inquilino"

    def __str__(self):
        return self.nombre


class AdministradorExterno(models.Model):
    nombre = models.CharField(max_length=150)
    contacto = models.CharField(max_length=150, null=True, blank=True)

    class Meta:
        db_table = "administrador_externo"

    def __str__(self):
        return self.nombre


class Contrato(models.Model):
    class Tipo(models.TextChoices):
        RENTA_FIJA = "renta_fija", "Arrendamiento (renta fija)"
        RENTA_TEMPORAL = "renta_temporal", "Administración (renta temporal)"

    class Estado(models.TextChoices):
        VIGENTE = "vigente", "Vigente"
        VENCIDO = "vencido", "Vencido"
        TERMINADO = "terminado", "Terminado"

    propiedad = models.ForeignKey(Propiedad, on_delete=models.PROTECT, related_name="contratos")
    tipo = models.CharField(max_length=14, choices=Tipo.choices)
    fecha_firma = models.DateField()
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.VIGENTE)
    fecha_terminacion = models.DateField(null=True, blank=True)
    motivo_terminacion = models.TextField(null=True, blank=True)
    clausulas_terminacion = models.TextField()
    archivo_pdf = models.CharField(max_length=255)  # ruta relativa en /media (RNF-02)
    contrato_anterior = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT,
                                             related_name="renovacion")  # RF-07

    class Meta:
        db_table = "contrato"
        ordering = ["-fecha_inicio", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["id", "tipo"], name="contrato_id_tipo_uk"),
            models.CheckConstraint(condition=Q(fecha_fin__gt=F("fecha_inicio")), name="contrato_fechas_validas"),
            models.CheckConstraint(condition=Q(tipo__in=["renta_fija", "renta_temporal"]), name="contrato_tipo_valido"),
            models.CheckConstraint(condition=Q(estado__in=["vigente", "vencido", "terminado"]), name="contrato_estado_valido"),
            models.CheckConstraint(
                condition=~Q(estado="terminado") | (Q(fecha_terminacion__isnull=False) & Q(motivo_terminacion__isnull=False)),
                name="contrato_terminacion_completa"),
            # Una propiedad no tiene dos contratos no terminados que se solapen (RF-07).
            ExclusionConstraint(
                name="contrato_sin_solape",
                expressions=[(F("propiedad"), RangeOperators.EQUAL),
                             (RangoFechas("fecha_inicio", "fecha_fin", Value("[]")), RangeOperators.OVERLAPS)],
                condition=~Q(estado="terminado"),
            ),
        ]

    def __str__(self):
        return self.codigo

    @property
    def codigo(self):
        prefijo = "ARR" if self.tipo == self.Tipo.RENTA_FIJA else "ADM"
        return f"{prefijo}-{self.fecha_inicio.year}-{self.id:03d}"

    def estado_actual(self, hoy=None):
        """RF-06: Vigente, Vencido o Terminado según la fecha de hoy."""
        hoy = hoy or timezone.localdate()
        if self.estado == self.Estado.TERMINADO:
            return self.Estado.TERMINADO
        return self.Estado.VENCIDO if self.fecha_fin < hoy else self.Estado.VIGENTE


class ContratoRentaFija(models.Model):
    """Contrato de arrendamiento: inquilino con canon mensual (RN-11)."""

    contrato = models.OneToOneField(Contrato, primary_key=True, on_delete=models.CASCADE, related_name="renta_fija")
    tipo = models.CharField(max_length=14, default="renta_fija", editable=False)
    inquilino = models.ForeignKey(Inquilino, on_delete=models.PROTECT, related_name="contratos")
    canon_mensual = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "contrato_renta_fija"
        constraints = [
            models.CheckConstraint(condition=Q(tipo="renta_fija"), name="crf_tipo"),
            models.CheckConstraint(condition=Q(canon_mensual__gt=0), name="crf_canon_positivo"),
        ]


class ContratoRentaTemporal(models.Model):
    """Contrato de administración: administrador externo con porcentaje o monto fijo (RN-04, RN-11)."""

    contrato = models.OneToOneField(Contrato, primary_key=True, on_delete=models.CASCADE, related_name="renta_temporal")
    tipo = models.CharField(max_length=14, default="renta_temporal", editable=False)
    administrador = models.ForeignKey(AdministradorExterno, on_delete=models.PROTECT, related_name="contratos")
    porcentaje_comision = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    monto_fijo = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "contrato_renta_temporal"
        constraints = [
            models.CheckConstraint(condition=Q(tipo="renta_temporal"), name="crt_tipo"),
            models.CheckConstraint(
                condition=(Q(porcentaje_comision__in=[20, 25, 30]) & Q(monto_fijo__isnull=True))
                | (Q(porcentaje_comision__isnull=True) & Q(monto_fijo__gt=0)),
                name="crt_porcentaje_o_monto"),
        ]


class DepositoGarantia(models.Model):
    """CR-01: la garantía es un depósito, no un ingreso; solo existe en renta fija.
    RF-23: la devolución registra fecha, monto, motivo de la diferencia y comprobante; no toca la utilidad.
    motivo_diferencia y comprobante_devolucion no están en db/schema.sql (pendiente para DADS v0.5)."""

    contrato = models.OneToOneField(ContratoRentaFija, on_delete=models.PROTECT, related_name="garantia")
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_recepcion = models.DateField()
    fecha_devolucion = models.DateField(null=True, blank=True)
    monto_devuelto = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    motivo_diferencia = models.TextField(null=True, blank=True)
    comprobante_devolucion = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "deposito_garantia"
        constraints = [
            models.CheckConstraint(condition=Q(monto__gt=0), name="garantia_monto_positivo"),
            models.CheckConstraint(condition=Q(fecha_devolucion__isnull=True, monto_devuelto__isnull=True)
                                   | Q(fecha_devolucion__isnull=False, monto_devuelto__isnull=False),
                                   name="garantia_devolucion_completa"),
            models.CheckConstraint(condition=Q(monto_devuelto__isnull=True)
                                   | (Q(monto_devuelto__gte=0) & Q(monto_devuelto__lte=F("monto"))),
                                   name="garantia_devuelto_valido"),
            # RF-23: la devolución lleva comprobante, y si es parcial, el motivo de la diferencia.
            models.CheckConstraint(condition=Q(fecha_devolucion__isnull=True) | Q(comprobante_devolucion__isnull=False),
                                   name="garantia_devolucion_con_comprobante"),
            models.CheckConstraint(condition=Q(monto_devuelto__isnull=True) | Q(monto_devuelto=F("monto"))
                                   | Q(motivo_diferencia__isnull=False), name="garantia_diferencia_con_motivo"),
        ]
