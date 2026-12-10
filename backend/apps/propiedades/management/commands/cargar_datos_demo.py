"""Carga los usuarios y las 10 propiedades del prototipo (DADS §8) para probar en local.

Solo para desarrollo y pruebas: las identificaciones son ficticias y todos los usuarios
comparten la misma contraseña de demostración. No usar en el VPS.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.cuentas.models import Usuario
from apps.propiedades.models import HistorialModalidad, Propiedad, Propietario

USUARIOS = [
    ("cbenavides", "Christopher Benavides", "administrador", None),
    ("fchicaiza", "Fernando Chicaiza", "propietario", "1700000001"),
    ("rsambachi", "Rosa Sambachi", "propietario", "1700000002"),
    ("mhidalgo", "Mikael Hidalgo", "contador", None),
]
F, R = "fchicaiza", "rsambachi"
PROPIEDADES = [
    ("P-01", "Departamento La Carolina", "Av. República de El Salvador N34-120, Quito", "departamento", "temporal", "ocupada", 72, 4, 2, "Electrónica con código", "Ascensor, parqueadero, gas centralizado", True, [F, R]),
    ("P-02", "Suite González Suárez", "Av. González Suárez N27-85, Quito", "departamento", "temporal", "ocupada", 48, 3, 1, "Electrónica con código", "Ascensor, gimnasio", True, [F]),
    ("P-03", "Casa Cumbayá", "Calle Francisco de Orellana E5-14, Cumbayá", "casa", "tradicional", "ocupada", 180, 9, 4, "Mecánica de seguridad", "Jardín, 2 parqueaderos, cisterna", False, [F, R]),
    ("P-04", "Departamento Quicentro", "Av. Naciones Unidas E8-45, Quito", "departamento", "tradicional", "ocupada", 95, 5, 3, "Mecánica", "Ascensor, parqueadero", True, [F]),
    ("P-05", "Suite La Floresta", "Calle Lérida E12-30, Quito", "departamento", "temporal", "ocupada", 42, 3, 1, "Electrónica con código", "Terraza comunal", True, [R]),
    ("P-06", "Casa Conocoto", "Av. Ilaló S3-210, Conocoto", "casa", "tradicional", "disponible", 150, 8, 3, "Mecánica", "Patio, parqueadero", False, [F]),
    ("P-07", "Departamento Bellavista", "Calle José Bosmediano E15-60, Quito", "departamento", "temporal", "mantenimiento", 65, 4, 2, "Electrónica con código", "Ascensor, vista panorámica", True, [F]),
    ("P-08", "Departamento El Batán", "Av. Eloy Alfaro N39-50, Quito", "departamento", "tradicional", "ocupada", 88, 5, 2, "Mecánica", "Parqueadero, bodega", False, [R]),
    ("P-09", "Suite Iñaquito", "Av. Amazonas N36-10, Quito", "departamento", "temporal", "ocupada", 40, 3, 1, "Electrónica con código", "Ascensor, coworking", True, [F]),
    ("P-10", "Casa Tumbaco", "Calle Juan Montalvo y Ruta Viva, Tumbaco", "casa", "tradicional", "ocupada", 210, 10, 4, "Mecánica de seguridad", "Jardín, piscina comunal", True, [F, R]),
]


class Command(BaseCommand):
    help = "Carga datos de demostración (usuarios y 10 propiedades). Solo para desarrollo."

    def add_arguments(self, parser):
        parser.add_argument("--clave", default="Demo-2026!", help="Contraseña de los usuarios de demostración")

    @transaction.atomic
    def handle(self, *args, clave, **opciones):
        propietarios = {}
        for username, nombre, rol, ident in USUARIOS:
            u, nuevo = Usuario.objects.get_or_create(username=username, defaults={"first_name": nombre, "rol": rol})
            if nuevo:
                u.set_password(clave)
                u.save()
            if ident:
                p, _ = Propietario.objects.get_or_create(
                    identificacion=ident,
                    defaults={"nombre": nombre, "correo": f"{username}@ejemplo.com", "usuario": u})
                propietarios[username] = p
        hoy = timezone.localdate()
        for (cod, nom, dir_, tipo, mod, est, m2, esp, hab, cer, inf, amob, duenos) in PROPIEDADES:
            prop, nueva = Propiedad.objects.get_or_create(codigo=cod, defaults=dict(
                nombre=nom, direccion=dir_, tipo=tipo, modalidad=mod, estado=est, metros_cuadrados=Decimal(m2),
                espacios=esp, habitaciones=hab, tipo_cerraduras=cer, infraestructura=inf, amoblada=amob))
            if nueva:
                prop.propietarios.set([propietarios[d] for d in duenos])
                HistorialModalidad.objects.create(propiedad=prop, modalidad=mod, desde=hoy)
        self.stdout.write(self.style.SUCCESS(
            f"Datos de demostración listos: {len(USUARIOS)} usuarios y {len(PROPIEDADES)} propiedades. "
            f"Contraseña de todos: {clave}"))
