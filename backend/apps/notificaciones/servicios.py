"""COMP-08 Notificaciones · RF-06 (RF-21 y RF-22 se agregan en I2)."""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.contratos.models import DIAS_AVISO, Contrato

from .models import Aviso

log = logging.getLogger(__name__)


def marcar_vencidos(hoy):
    """RF-06: pasa a Vencido todo contrato vigente cuyo plazo terminó."""
    return Contrato.objects.filter(estado=Contrato.Estado.VIGENTE, fecha_fin__lt=hoy).update(estado=Contrato.Estado.VENCIDO)


def avisos_de_vencimiento(hoy):
    """RF-06, RN-07: un aviso por propietario con cuenta, 7 días antes del fin de cada contrato.

    Si una ejecución diaria falló, la siguiente genera los atrasados (API-10): se toma todo contrato cuya
    fecha de aviso ya llegó. Un contrato terminado o ya renovado no avisa.
    """
    creados = 0
    pendientes = (Contrato.objects.filter(fecha_fin__lte=hoy + timedelta(days=DIAS_AVISO), renovacion__isnull=True)
                  .exclude(estado=Contrato.Estado.TERMINADO).select_related("propiedad"))
    for c in pendientes:
        fecha = c.fecha_fin - timedelta(days=DIAS_AVISO)
        for p in c.propiedad.propietarios.filter(usuario__isnull=False, usuario__is_active=True):
            _, nuevo = Aviso.objects.get_or_create(tipo=Aviso.Tipo.VENCIMIENTO_CONTRATO, referencia_id=c.id,
                                                   fecha_programada=fecha, usuario_id=p.usuario_id)
            creados += nuevo
    return creados


@transaction.atomic
def procesar_avisos(hoy=None):
    hoy = hoy or timezone.localdate()
    vencidos = marcar_vencidos(hoy)
    creados = avisos_de_vencimiento(hoy)
    log.info("procesar_avisos %s: %s contratos vencidos, %s avisos nuevos", hoy, vencidos, creados)
    return vencidos, creados
