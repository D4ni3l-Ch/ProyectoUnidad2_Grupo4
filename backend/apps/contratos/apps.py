from django.apps import AppConfig


class ContratosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.contratos"
    verbose_name = "COMP-03 Contratos"

    def ready(self):
        from apps.documentos.servicios import registrar_resolutor

        from .models import Contrato

        @registrar_resolutor
        def pdf_de_contrato(id_documento):
            c = Contrato.objects.select_related("propiedad").filter(archivo_pdf__contains=id_documento).first()
            if c:
                # RN-02: el Contador no accede a contratos.
                return c.archivo_pdf, c.propiedad, ("administrador", "propietario"), f"Contrato {c.codigo}"
            return None
