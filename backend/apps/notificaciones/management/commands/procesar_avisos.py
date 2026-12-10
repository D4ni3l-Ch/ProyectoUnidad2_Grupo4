"""API-10: comando diario (cron 07:00 en el VPS, DADS §4). No tiene ruta HTTP."""
from datetime import date

from django.core.management.base import BaseCommand

from apps.notificaciones.servicios import procesar_avisos


class Command(BaseCommand):
    help = "Marca contratos vencidos y genera los avisos de vencimiento (RF-06)."

    def add_arguments(self, parser):
        parser.add_argument("--fecha", help="Fecha a simular (AAAA-MM-DD); por defecto, hoy")

    def handle(self, *args, fecha=None, **opciones):
        hoy = date.fromisoformat(fecha) if fecha else None
        vencidos, creados = procesar_avisos(hoy)
        self.stdout.write(self.style.SUCCESS(f"{vencidos} contratos pasaron a vencido; {creados} avisos nuevos."))
