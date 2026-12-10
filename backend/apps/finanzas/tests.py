"""Pruebas de COMP-05 Finanzas · API-06 y devolución de API-03 · RF-11 a RF-13, RF-23; RN-02, RN-09, RN-10;
RNF-01, RNF-03."""
import shutil
import tempfile
from datetime import date
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.contratos.models import Contrato, ContratoRentaFija, DepositoGarantia, Inquilino
from apps.cuentas.models import Usuario
from apps.propiedades.models import Propiedad, Propietario

from .models import Egreso, Movimiento, PeriodoMensual

HOY = timezone.localdate()
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def archivo(nombre="recibo.pdf", contenido=b"%PDF-1.4 recibo"):
    return SimpleUploadedFile(nombre, contenido)


def dia(d):
    return str(HOY.replace(day=d))


class Base(APITestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.ajuste = override_settings(MEDIA_ROOT=self.media)
        self.ajuste.enable()
        self.admin = Usuario.objects.create_user("admin", password="x", rol="administrador")
        self.uf = Usuario.objects.create_user("fchicaiza", password="x", rol="propietario")
        self.ur = Usuario.objects.create_user("rsambachi", password="x", rol="propietario")
        self.contador = Usuario.objects.create_user("mhidalgo", password="x", rol="contador")
        f = Propietario.objects.create(usuario=self.uf, nombre="Fernando", identificacion="1", correo="f@e.com")
        r = Propietario.objects.create(usuario=self.ur, nombre="Rosa", identificacion="2", correo="r@e.com")
        self.fija = self._prop("P-04", "tradicional", [f])
        self.temporal = self._prop("P-01", "temporal", [f])
        self.ajena = self._prop("P-05", "tradicional", [r])
        self.client.force_authenticate(self.uf)

    def tearDown(self):
        self.ajuste.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _prop(self, codigo, modalidad, duenos):
        p = Propiedad.objects.create(codigo=codigo, nombre=codigo, direccion="X", tipo="departamento", modalidad=modalidad,
                                     metros_cuadrados=70, espacios=3, habitaciones=2)
        p.propietarios.set(duenos)
        return p

    def libro(self, prop, **q):
        return self.client.get(f"/api/propiedades/{prop.id}/libro/", q)

    def periodo(self, prop):
        return self.libro(prop).json()["periodo"]["id"]

    def registrar(self, prop, **datos):
        d = {"naturaleza": "egreso", "tipo": "servicio_basico", "fecha": dia(2), "monto": "17.00",
             "fecha_vencimiento": dia(10) if HOY.day <= 10 else dia(HOY.day), "comprobante": archivo()}
        d.update(datos)
        d = {k: v for k, v in d.items() if v is not None}
        return self.client.post(f"/api/periodos/{self.periodo(prop)}/movimientos/", d, format="multipart")


class MovimientosTests(Base):
    # --- RF-11
    def test_rf11_canon_de_arrendamiento_por_periodo(self):
        r = self.registrar(self.fija, naturaleza="ingreso", tipo="canon", monto="700.00", fecha_vencimiento=None)
        self.assertEqual(r.status_code, 201, r.content)
        d = r.json()
        self.assertEqual((d["ingresos"][0]["tipo"], d["totales"]["ingresos"]), ("canon", "700.00"))

    def test_rf11_en_renta_temporal_el_ingreso_entra_por_el_informe(self):
        r = self.registrar(self.temporal, naturaleza="ingreso", tipo="canon", monto="1000", fecha_vencimiento=None)
        self.assertEqual(r.status_code, 422)
        self.assertIn("RF-14", r.json()["naturaleza"])

    def test_rf11_la_garantia_no_suma_a_los_ingresos(self):
        c = Contrato.objects.create(propiedad=self.fija, tipo="renta_fija", fecha_firma=date(2026, 1, 1),
                                    fecha_inicio=date(2026, 1, 15), fecha_fin=date(2027, 1, 14), clausulas_terminacion="x",
                                    archivo_pdf="contratos/a.pdf")
        f = ContratoRentaFija.objects.create(contrato=c, inquilino=Inquilino.objects.create(nombre="Jorge"), canon_mensual=700)
        DepositoGarantia.objects.create(contrato=f, monto=700, fecha_recepcion=date(2026, 1, 15))
        d = self.libro(self.fija).json()
        self.assertEqual((d["totales"]["ingresos"], len(d["garantias"]), d["garantias"][0]["monto"]), ("0.00", 1, "700.00"))

    # --- RF-12
    def test_rf12_egreso_por_tipo_con_vencimiento_y_estado(self):
        for t in ("servicio_basico", "alicuota", "mantenimiento", "reparacion", "reposicion"):
            self.assertEqual(self.registrar(self.fija, tipo=t).status_code, 201, t)
        d = self.libro(self.fija).json()
        self.assertEqual((len(d["egresos"]), d["egresos"][0]["estado_pago"], d["totales"]["pendientes"]), (5, "pendiente", 5))

    def test_rf12_tipo_invalido_y_vencimiento_obligatorio(self):
        r = self.registrar(self.fija, tipo="servicio_administracion", fecha_vencimiento=None)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()), {"tipo", "fecha_vencimiento"})

    def test_rf12_marcar_pagado_exige_comprobante_de_pago(self):
        m = self.registrar(self.fija).json()["egresos"][0]
        r = self.client.post(f"/api/egresos/{m['id']}/pago/", {}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertIn("CR-02", r.json()["comprobante_pago"][0])
        r = self.client.post(f"/api/egresos/{m['id']}/pago/", {"comprobante_pago": archivo("pago.png", PNG)}, format="multipart")
        self.assertEqual(r.status_code, 200, r.content)
        e = r.json()["egresos"][0]
        self.assertEqual((e["estado_pago"], bool(e["comprobante_pago"]), r.json()["totales"]["pendientes"]), ("pagado", True, 0))

    def test_rf12_registrar_ya_pagado_exige_su_comprobante(self):
        r = self.registrar(self.fija, estado_pago="pagado")
        self.assertEqual(r.status_code, 400)
        self.assertIn("comprobante_pago", r.json())
        r = self.registrar(self.fija, estado_pago="pagado", comprobante_pago=archivo("pago.pdf"))
        self.assertEqual(r.json()["egresos"][0]["estado_pago"], "pagado")

    def test_rf12_la_base_rechaza_pagado_sin_comprobante(self):
        self.registrar(self.fija)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Egreso.objects.update(estado_pago="pagado")

    # --- RF-13
    def test_rf13_sin_comprobante_no_se_guarda(self):
        r = self.registrar(self.fija, comprobante=None)
        self.assertEqual(r.status_code, 400)
        self.assertIn("RF-13", r.json()["comprobante"][0])
        self.assertFalse(Movimiento.objects.exists())

    def test_rf13_comprobante_pdf_jpg_o_png(self):
        self.assertEqual(self.registrar(self.fija, comprobante=archivo("r.png", PNG)).status_code, 201)
        self.assertEqual(self.registrar(self.fija, comprobante=archivo("r.jpg", b"\xff\xd8\xff\xe0 jpg")).status_code, 201)
        self.assertEqual(self.registrar(self.fija, comprobante=archivo("r.pdf", b"MZ exe")).status_code, 400)

    # --- validaciones del periodo
    def test_rf11_fecha_fuera_del_mes_se_rechaza(self):
        otro = date(HOY.year - 1 if HOY.month == 1 else HOY.year, 12 if HOY.month == 1 else HOY.month - 1, 5)
        r = self.registrar(self.fija, fecha=str(otro), fecha_vencimiento=str(otro))
        self.assertEqual(r.status_code, 400)
        self.assertIn("fecha", r.json())

    def test_rf11_no_se_abren_meses_futuros(self):
        sig = (HOY.year + 1, 1) if HOY.month == 12 else (HOY.year, HOY.month + 1)
        self.assertEqual(self.libro(self.fija, anio=sig[0], mes=sig[1]).status_code, 400)

    def test_rnf03_mes_cerrado_no_admite_movimientos(self):
        pid = self.periodo(self.fija)
        PeriodoMensual.objects.filter(pk=pid).update(estado="cerrado", cerrado_por=self.uf, fecha_cierre=timezone.now())
        r = self.registrar(self.fija)
        self.assertEqual(r.status_code, 409)

    # --- RN-10 y RNF-01
    def test_rn10_utilidad_del_mes_con_decimales_exactos(self):
        self.registrar(self.fija, naturaleza="ingreso", tipo="canon", monto="700.10", fecha_vencimiento=None)
        self.registrar(self.fija, monto="17.05")
        self.registrar(self.fija, tipo="alicuota", monto="83.05")
        t = self.libro(self.fija).json()["totales"]
        self.assertEqual((t["ingresos"], t["egresos"], t["comision"], t["utilidad"]), ("700.10", "100.10", "0.00", "600.00"))
        self.assertEqual(sum(Movimiento.objects.values_list("monto", flat=True)), Decimal("800.20"))

    # --- RN-02
    def test_rn02_contador_registra_en_cualquier_propiedad(self):
        self.client.force_authenticate(self.contador)
        self.assertEqual(self.registrar(self.ajena).status_code, 201)
        codigos = [p["codigo"] for p in self.client.get("/api/finanzas/propiedades/").json()]
        self.assertEqual(codigos, ["P-01", "P-04", "P-05"])

    def test_rn02_propietario_no_registra_en_propiedad_ajena(self):
        self.assertEqual(self.libro(self.ajena).status_code, 403)
        self.assertEqual([p["codigo"] for p in self.client.get("/api/finanzas/propiedades/").json()], ["P-01", "P-04"])

    def test_rf05_comprobante_lo_abre_el_contador_y_no_un_propietario_ajeno(self):
        doc = self.registrar(self.fija).json()["egresos"][0]["comprobante"]
        self.client.force_authenticate(self.contador)
        self.assertEqual(self.client.get(f"/api/documentos/{doc}/").status_code, 200)
        self.client.force_authenticate(self.ur)
        self.assertEqual(self.client.get(f"/api/documentos/{doc}/").status_code, 404)


class DevolucionGarantiaTests(Base):
    """RF-23 · CR-01"""

    def setUp(self):
        super().setUp()
        c = Contrato.objects.create(propiedad=self.fija, tipo="renta_fija", fecha_firma=date(2025, 10, 20),
                                    fecha_inicio=date(2025, 11, 1), fecha_fin=date(2026, 10, 31), clausulas_terminacion="x",
                                    archivo_pdf="contratos/b.pdf")
        f = ContratoRentaFija.objects.create(contrato=c, inquilino=Inquilino.objects.create(nombre="Luis"), canon_mensual=600)
        self.g = DepositoGarantia.objects.create(contrato=f, monto=600, fecha_recepcion=date(2025, 11, 1))

    def devolver(self, **datos):
        d = {"fecha_devolucion": "2026-11-05", "monto_devuelto": "600.00", "comprobante": archivo()}
        d.update(datos)
        d = {k: v for k, v in d.items() if v is not None}
        return self.client.post(f"/api/garantias/{self.g.id}/devolucion/", d, format="multipart")

    def test_rf23_devolucion_parcial_con_motivo(self):
        r = self.devolver(monto_devuelto="500.00", motivo_diferencia="Pintura de la sala, cláusula 8")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()["retenido"], r.json()["motivo_diferencia"]), ("100.00", "Pintura de la sala, cláusula 8"))

    def test_rf23_diferencia_sin_motivo_se_rechaza(self):
        r = self.devolver(monto_devuelto="500.00")
        self.assertEqual(r.status_code, 400)
        self.assertIn("motivo_diferencia", r.json())

    def test_rf23_no_puede_superar_el_deposito(self):
        self.assertIn("monto_devuelto", self.devolver(monto_devuelto="650.00").json())

    def test_rf23_exige_comprobante(self):
        r = self.devolver(comprobante=None)
        self.assertEqual(r.status_code, 400)
        self.assertIn("comprobante", r.json())

    def test_rf23_solo_una_vez(self):
        self.assertEqual(self.devolver().status_code, 200)
        self.assertEqual(self.devolver().status_code, 409)

    def test_rf23_no_afecta_la_utilidad(self):
        self.devolver(monto_devuelto="500.00", motivo_diferencia="Daños")
        self.assertFalse(Movimiento.objects.exists())
        t = self.libro(self.fija).json()["totales"]
        self.assertEqual(t["utilidad"], "0.00")

    def test_rf23_el_contador_tambien_la_registra(self):
        self.client.force_authenticate(self.contador)
        self.assertEqual(self.devolver().status_code, 200)

    def test_rf23_la_base_exige_motivo_si_hay_diferencia(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            DepositoGarantia.objects.filter(pk=self.g.pk).update(fecha_devolucion=date(2026, 11, 5), monto_devuelto=500,
                                                                 comprobante_devolucion="comprobantes/x.pdf")
