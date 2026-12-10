from django.apps import AppConfig


class FinanzasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.finanzas"
    verbose_name = "COMP-05 Finanzas y periodos"

    def ready(self):
        from django.db.models import Q

        from apps.documentos.servicios import registrar_resolutor

        from .models import Egreso, Movimiento

        @registrar_resolutor
        def comprobante(id_documento):
            m = Movimiento.objects.select_related("periodo__propiedad").filter(comprobante__contains=id_documento).first()
            if m:
                return m.comprobante, m.periodo.propiedad, ("administrador", "propietario", "contador"), f"Comprobante {m.id}"
            e = (Egreso.objects.select_related("movimiento__periodo__propiedad")
                 .filter(Q(comprobante_pago__contains=id_documento)).first())
            if e:
                return (e.comprobante_pago, e.movimiento.periodo.propiedad, ("administrador", "propietario", "contador"),
                        f"Pago {e.movimiento_id}")
            return None
