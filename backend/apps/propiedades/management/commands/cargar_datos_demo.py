"""Carga los usuarios, las 10 propiedades, sus contratos, el inventario de P-01 y movimientos del mes del prototipo (DADS §8) para probar en local.

Solo para desarrollo y pruebas: las identificaciones son ficticias y todos los usuarios
comparten la misma contraseña de demostración. No usar en el VPS.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.contratos.models import (AdministradorExterno, Contrato, ContratoRentaFija, ContratoRentaTemporal,
                                   DepositoGarantia, Inquilino)
from apps.cuentas.models import Usuario
from apps.documentos import servicios as documentos
from apps.finanzas.models import Egreso, Ingreso, Movimiento, PeriodoMensual
from apps.inventario.models import ItemInventario, NovedadInventario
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

# Contratos del prototipo. P-02 vence 6 días después de hoy para que aparezca el aviso de RF-06.
D = date.fromisoformat
CONTRATOS = [
    ("P-01", "renta_temporal", D("2026-02-01"), D("2027-01-31"), "vigente", {"pct": 25}),
    ("P-02", "renta_temporal", D("2025-12-12"), None, "vigente", {"pct": 20}),
    ("P-03", "renta_fija", D("2025-03-01"), D("2027-02-28"), "vigente", {"inq": "Daniela Paredes", "canon": 1150}),
    ("P-04", "renta_fija", D("2026-01-15"), D("2027-01-14"), "vigente", {"inq": "Jorge Almeida", "canon": 700}),
    ("P-05", "renta_temporal", D("2026-04-01"), D("2027-03-31"), "vigente", {"pct": 30}),
    ("P-06", "renta_fija", D("2024-11-01"), D("2026-10-31"), "vencido", {"inq": "Luis Vaca", "canon": 850}),
    ("P-07", "renta_temporal", D("2025-09-01"), D("2026-09-30"), "terminado", {"pct": 25}),
    ("P-08", "renta_fija", D("2026-06-01"), D("2027-05-31"), "vigente", {"inq": "Paola Endara", "canon": 680}),
    ("P-09", "renta_temporal", D("2026-07-01"), D("2027-06-30"), "vigente", {"fijo": 180}),
    ("P-10", "renta_fija", D("2026-01-10"), D("2027-01-09"), "vigente", {"inq": "Andrés Molina", "canon": 1400}),
]
PDF_DEMO = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj "
            b"4 0 obj<</Length 60>>stream\nBT /F1 18 Tf 72 760 Td (Contrato de demostracion) Tj ET\nendstream endobj "
            b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")

# Inventario de P-01 (PANT-03 del prototipo): (descripción, categoría, cantidad, precio, estado, fecha, observaciones)
INVENTARIO_P01 = [
    ("Sofá de 3 puestos", "Muebles", 1, 420, "bueno", "2026-02-03", "Tela gris"),
    ("Cama matrimonial con colchón", "Muebles", 2, 380, "bueno", "2026-02-03", ""),
    ("Refrigeradora 14 pies", "Electrodomésticos", 1, 650, "nuevo", "2026-02-03", ""),
    ('Televisor 50"', "Electrónica", 1, 480, "danado", "2026-02-03", "Pantalla rayada (ver novedad)"),
    ("Microondas", "Electrodomésticos", 1, 120, "baja", "2026-02-03", "Reemplazado el 20/10/2026"),
    ("Juego de vajilla (24 piezas)", "Menaje", 1, 85, "regular", "2026-02-03", "Faltan 2 tazas"),
    ("Sábanas y edredón", "Lencería", 4, 45, "bueno", "2026-02-03", ""),
    ("Microondas", "Electrodomésticos", 1, 135, "nuevo", "2026-10-20", "Reposición"),
]
NOVEDADES_P01 = [  # (índice del ítem, fecha, tipo, monto, descripción)
    (3, "2026-11-18", "dano", 160, "Huésped reportó pantalla rayada al salir"),
    (4, "2026-10-20", "baja", 120, "No enciende; sin reparación posible"),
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
        self.cargar_contratos(hoy)
        self.cargar_inventario()
        self.cargar_movimientos(hoy)
        self.stdout.write(self.style.SUCCESS(
            f"Datos de demostración listos: {len(USUARIOS)} usuarios, {len(PROPIEDADES)} propiedades y "
            f"{len(CONTRATOS)} contratos, con inventario en P-01 y movimientos del mes. "
            f"Contraseña de todos: {clave}"))

    def cargar_contratos(self, hoy):
        andes, _ = AdministradorExterno.objects.get_or_create(nombre="Andes Rentals", defaults={"contacto": "reservas@ejemplo.com"})
        for cod, tipo, ini, fin, estado, extra in CONTRATOS:
            prop = Propiedad.objects.get(codigo=cod)
            if prop.contratos.exists():
                continue
            fin = fin or hoy + timedelta(days=6)
            ruta = documentos.guardar(ContentFile(PDF_DEMO), "contratos", "pdf")
            c = Contrato.objects.create(
                propiedad=prop, tipo=tipo, fecha_firma=ini - timedelta(days=10), fecha_inicio=ini, fecha_fin=fin,
                estado=estado, clausulas_terminacion="Aviso con 30 días de anticipación; entrega del inmueble en buen estado.",
                archivo_pdf=ruta,
                fecha_terminacion=fin if estado == "terminado" else None,
                motivo_terminacion="Fin del plazo; la propiedad pasa a mantenimiento." if estado == "terminado" else None)
            if tipo == "renta_fija":
                inq = Inquilino.objects.create(nombre=extra["inq"])
                f = ContratoRentaFija.objects.create(contrato=c, inquilino=inq, canon_mensual=extra["canon"])
                DepositoGarantia.objects.create(contrato=f, monto=extra["canon"], fecha_recepcion=ini)
            else:
                ContratoRentaTemporal.objects.create(contrato=c, administrador=andes,
                                                     porcentaje_comision=extra.get("pct"), monto_fijo=extra.get("fijo"))

    def cargar_inventario(self):
        p01 = Propiedad.objects.get(codigo="P-01")
        if p01.inventario.exists():
            return
        items = [ItemInventario.objects.create(propiedad=p01, descripcion=d, categoria=c, cantidad=q, precio_unitario=p,
                                               estado=e, fecha_registro=date.fromisoformat(f), observaciones=o or None)
                 for d, c, q, p, e, f, o in INVENTARIO_P01]
        for i, f, t, m, d in NOVEDADES_P01:
            NovedadInventario.objects.create(item=items[i], fecha=date.fromisoformat(f), tipo=t, monto_perdida=m,
                                             responsable="administrador_externo", descripcion=d)

    def cargar_movimientos(self, hoy):
        """Canon, servicios básicos pendientes y alícuota pagada del mes actual en P-03, P-04 y P-10 (renta fija)."""
        dia = lambda d: hoy.replace(day=min(d, 28))  # noqa: E731
        for cod, canon, luz, alicuota in [("P-03", 1150, 38.40, 0), ("P-04", 700, 17.00, 83.00), ("P-10", 1400, 52.75, 120.00)]:
            periodo, _ = PeriodoMensual.objects.get_or_create(propiedad=Propiedad.objects.get(codigo=cod), anio=hoy.year, mes=hoy.month)
            if periodo.movimientos.exists():
                continue
            comp = lambda: documentos.guardar(ContentFile(PDF_DEMO), "comprobantes", "pdf")  # noqa: E731
            m = Movimiento.objects.create(periodo=periodo, naturaleza="ingreso", fecha=dia(5), monto=canon, comprobante=comp())
            Ingreso.objects.create(movimiento=m, tipo="canon")
            m = Movimiento.objects.create(periodo=periodo, naturaleza="egreso", fecha=dia(2), monto=luz, comprobante=comp())
            Egreso.objects.create(movimiento=m, tipo="servicio_basico", fecha_vencimiento=dia(20))
            if alicuota:
                m = Movimiento.objects.create(periodo=periodo, naturaleza="egreso", fecha=dia(1), monto=alicuota, comprobante=comp())
                Egreso.objects.create(movimiento=m, tipo="alicuota", fecha_vencimiento=dia(10), estado_pago="pagado",
                                      comprobante_pago=comp())
