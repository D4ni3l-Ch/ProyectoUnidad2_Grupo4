"""COMP-05 Finanzas y periodos · RF-11 a RF-13; RN-09, RN-10; RNF-01, RNF-03 · tablas periodo_mensual,
movimiento, ingreso y egreso de MLD-01.

MOVIMIENTO es el supertipo; INGRESO y EGRESO sus subtipos (disjunta y total). La migración 0002 agrega la
clave foránea compuesta (movimiento_id, naturaleza) y el trigger diferido, igual que db/schema.sql.
informe_mensual y liquidacion (COMP-06) llegan en I2; con ellas se agregan ingreso.informe_id y
egreso.liquidacion_id, y los tipos ingreso_bruto y servicio_administracion.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.propiedades.models import Propiedad

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


class PeriodoMensual(models.Model):
    class Estado(models.TextChoices):
        ABIERTO = "abierto", "Abierto"
        CERRADO = "cerrado", "Cerrado"

    propiedad = models.ForeignKey(Propiedad, on_delete=models.PROTECT, related_name="periodos")
    anio = models.SmallIntegerField()
    mes = models.SmallIntegerField()
    estado = models.CharField(max_length=7, choices=Estado.choices, default=Estado.ABIERTO)
    cerrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    db_column="cerrado_por", related_name="periodos_cerrados")
    fecha_cierre = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "periodo_mensual"
        ordering = ["-anio", "-mes"]
        constraints = [
            models.UniqueConstraint(fields=["propiedad", "anio", "mes"], name="periodo_unico"),
            models.CheckConstraint(condition=Q(anio__gte=2026, anio__lte=2100), name="periodo_anio_valido"),
            models.CheckConstraint(condition=Q(mes__gte=1, mes__lte=12), name="periodo_mes_valido"),
            models.CheckConstraint(condition=Q(estado__in=["abierto", "cerrado"]), name="periodo_estado_valido"),
            models.CheckConstraint(condition=Q(estado="abierto") | (Q(cerrado_por__isnull=False) & Q(fecha_cierre__isnull=False)),
                                   name="periodo_cierre_registrado"),   # RNF-03
        ]

    def __str__(self):
        return f"{self.propiedad.codigo} {MESES[self.mes - 1]} {self.anio}"

    @property
    def cerrado(self):
        return self.estado == self.Estado.CERRADO


class Movimiento(models.Model):
    class Naturaleza(models.TextChoices):
        INGRESO = "ingreso", "Ingreso"
        EGRESO = "egreso", "Egreso"

    periodo = models.ForeignKey(PeriodoMensual, on_delete=models.PROTECT, related_name="movimientos")
    naturaleza = models.CharField(max_length=7, choices=Naturaleza.choices)
    fecha = models.DateField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)   # RNF-01: NUMERIC(12,2)
    comprobante = models.CharField(max_length=255)                 # RF-13: sin comprobante no se guarda

    class Meta:
        db_table = "movimiento"
        ordering = ["fecha", "id"]
        constraints = [
            models.UniqueConstraint(fields=["id", "naturaleza"], name="movimiento_id_naturaleza_uk"),
            models.CheckConstraint(condition=Q(naturaleza__in=["ingreso", "egreso"]), name="movimiento_naturaleza_valida"),
            models.CheckConstraint(condition=Q(monto__gt=0), name="movimiento_monto_positivo"),
            models.CheckConstraint(condition=~Q(comprobante=""), name="movimiento_con_comprobante"),
        ]


class Ingreso(models.Model):
    class Tipo(models.TextChoices):
        CANON = "canon", "Canon de arrendamiento"

    movimiento = models.OneToOneField(Movimiento, primary_key=True, on_delete=models.CASCADE, related_name="ingreso")
    naturaleza = models.CharField(max_length=7, default="ingreso", editable=False)
    tipo = models.CharField(max_length=13, choices=Tipo.choices)

    class Meta:
        db_table = "ingreso"
        constraints = [
            models.CheckConstraint(condition=Q(naturaleza="ingreso"), name="ingreso_naturaleza"),
            # 'ingreso_bruto' se habilita en I2, cuando exista informe_mensual (CR-03).
            models.CheckConstraint(condition=Q(tipo__in=["canon"]), name="ingreso_tipo_valido"),
        ]


class Egreso(models.Model):
    class Tipo(models.TextChoices):
        SERVICIO_BASICO = "servicio_basico", "Servicios básicos"
        ALICUOTA = "alicuota", "Alícuotas"
        MANTENIMIENTO = "mantenimiento", "Mantenimiento"
        REPARACION = "reparacion", "Reparaciones"
        REPOSICION = "reposicion", "Reposiciones"

    class EstadoPago(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PAGADO = "pagado", "Pagado"

    movimiento = models.OneToOneField(Movimiento, primary_key=True, on_delete=models.CASCADE, related_name="egreso")
    naturaleza = models.CharField(max_length=7, default="egreso", editable=False)
    tipo = models.CharField(max_length=25, choices=Tipo.choices)
    fecha_vencimiento = models.DateField()
    estado_pago = models.CharField(max_length=9, choices=EstadoPago.choices, default=EstadoPago.PENDIENTE)
    comprobante_pago = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "egreso"
        constraints = [
            models.CheckConstraint(condition=Q(naturaleza="egreso"), name="egreso_naturaleza"),
            # 'servicio_administracion' (la comisión) nace de la liquidación en I2.
            models.CheckConstraint(condition=Q(tipo__in=["servicio_basico", "alicuota", "mantenimiento", "reparacion",
                                                         "reposicion"]), name="egreso_tipo_valido"),
            models.CheckConstraint(condition=Q(estado_pago__in=["pendiente", "pagado"]), name="egreso_estado_valido"),
            models.CheckConstraint(condition=Q(estado_pago="pendiente") | Q(comprobante_pago__isnull=False),
                                   name="egreso_pagado_con_comprobante"),   # CR-02
        ]
