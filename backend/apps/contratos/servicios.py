"""COMP-03 Contratos: consultas que usan otros componentes."""
from django.utils import timezone


def contrato_vigente(propiedad):
    """Contrato no terminado cuyo plazo no ha pasado (RF-03, RN-06): bloquea el cambio de modalidad."""
    from .models import Contrato

    return (Contrato.objects.filter(propiedad=propiedad, fecha_fin__gte=timezone.localdate())
            .exclude(estado=Contrato.Estado.TERMINADO).order_by("fecha_inicio").first())
