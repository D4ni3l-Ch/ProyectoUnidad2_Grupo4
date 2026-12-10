"""Pruebas de COMP-03 Contratos, COMP-08 Notificaciones y COMP-09 Documentos ·
API-03, API-04, API-10 · RF-03 a RF-07; RN-02, RN-07, RN-11; RNF-02."""
import shutil
import tempfile
from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.cuentas.models import Usuario
from apps.notificaciones.models import Aviso
from apps.notificaciones.servicios import procesar_avisos
from apps.propiedades.models import HistorialModalidad, Propiedad, Propietario

from .models import Contrato

PDF = b"%PDF-1.4\n%prueba\n"
HOY = timezone.localdate()


def pdf(nombre="contrato.pdf", contenido=PDF):
    return SimpleUploadedFile(nombre, contenido, content_type="application/pdf")


def arrendamiento(**cambios):
    d = {"tipo": "renta_fija", "fecha_firma": "2026-01-05", "fecha_inicio": "2026-01-10", "fecha_fin": "2027-01-09",
         "clausulas_terminacion": "Aviso con 30 días", "inquilino_nombre": "Andrés Molina",
         "inquilino_correo": "", "canon_mensual": "1400.00", "garantia_monto": "1400.00",
         "garantia_fecha_recepcion": "2026-01-10"}
    d.update(cambios)
    d.setdefault("archivo", pdf())
    return d


def administracion(**cambios):
    d = {"tipo": "renta_temporal", "fecha_firma": "2026-01-20", "fecha_inicio": "2026-02-01", "fecha_fin": "2027-01-31",
         "clausulas_terminacion": "Terminación anticipada con 60 días", "administrador_nombre": "Andes Rentals",
         "porcentaje_comision": "25"}
    d.update(cambios)
    d.setdefault("archivo", pdf())
    return d


class Base(APITestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.ajuste = override_settings(MEDIA_ROOT=self.media)
        self.ajuste.enable()
        self.admin = Usuario.objects.create_user("admin", password="x", rol="administrador")
        self.uf = Usuario.objects.create_user("fchicaiza", password="x", rol="propietario")
        self.ur = Usuario.objects.create_user("rsambachi", password="x", rol="propietario")
        self.contador = Usuario.objects.create_user("mhidalgo", password="x", rol="contador")
        self.f = Propietario.objects.create(usuario=self.uf, nombre="Fernando", identificacion="1", correo="f@e.com")
        self.r = Propietario.objects.create(usuario=self.ur, nombre="Rosa", identificacion="2", correo="r@e.com")
        self.fija = self._prop("P-10", "tradicional", [self.f, self.r])
        self.temporal = self._prop("P-01", "temporal", [self.f])
        self.ajena = self._prop("P-05", "tradicional", [self.r])
        self.client.force_authenticate(self.uf)

    def tearDown(self):
        self.ajuste.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _prop(self, codigo, modalidad, duenos):
        p = Propiedad.objects.create(codigo=codigo, nombre=codigo, direccion="X", tipo="casa", modalidad=modalidad,
                                     metros_cuadrados=80, espacios=3, habitaciones=2)
        p.propietarios.set(duenos)
        HistorialModalidad.objects.create(propiedad=p, modalidad=modalidad, desde=date(2025, 1, 1))
        return p

    def crear(self, prop, datos):
        return self.client.post(f"/api/propiedades/{prop.id}/contratos/", datos, format="multipart")


class ContratosTests(Base):
    # --- RF-04: carga con PDF y datos del tipo (RN-11)
    def test_rf04_arrendamiento_con_inquilino_canon_y_garantia(self):
        r = self.crear(self.fija, arrendamiento())
        self.assertEqual(r.status_code, 201, r.content)
        d = r.json()
        self.assertEqual((d["inquilino"]["nombre"], d["canon_mensual"]), ("Andrés Molina", "1400.00"))
        self.assertEqual(d["garantia"]["monto"], "1400.00")
        self.assertIsNone(d["inquilino"]["correo"])                 # el correo es opcional
        self.assertTrue(d["documento"])

    def test_rf04_administracion_con_porcentaje_o_monto_fijo(self):
        r = self.crear(self.temporal, administracion())
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.json()["administrador"]["nombre"], r.json()["porcentaje_comision"]), ("Andes Rentals", "25.00"))
        r = self.crear(self.temporal, administracion(fecha_inicio="2027-02-01", fecha_fin="2028-01-31",
                                                     fecha_firma="2027-01-20", porcentaje_comision="", monto_fijo="180"))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["monto_fijo"], "180.00")

    def test_rf04_faltan_datos_del_tipo_da_422(self):
        r = self.crear(self.fija, arrendamiento(inquilino_nombre="", canon_mensual="", garantia_monto=""))
        self.assertEqual(r.status_code, 422)
        self.assertEqual(set(r.json()), {"inquilino_nombre", "canon_mensual", "garantia_monto"})

    def test_rf04_porcentaje_fuera_de_20_25_30_se_rechaza(self):
        r = self.crear(self.temporal, administracion(porcentaje_comision="15"))
        self.assertEqual(r.status_code, 400)

    def test_rf04_tipo_debe_coincidir_con_la_modalidad(self):
        r = self.crear(self.temporal, arrendamiento())
        self.assertEqual(r.status_code, 422)
        self.assertIn("tipo", r.json())

    def test_rf04_garantia_solo_en_renta_fija(self):
        from .models import DepositoGarantia
        self.assertEqual(self.crear(self.temporal, administracion(garantia_monto="500")).status_code, 201)
        self.assertFalse(DepositoGarantia.objects.exists())

    def test_rf04_fechas_invalidas(self):
        r = self.crear(self.fija, arrendamiento(fecha_fin="2026-01-10"))
        self.assertEqual(r.status_code, 400)
        self.assertIn("fecha_fin", r.json())

    def test_rf04_contrato_solapado_se_rechaza_con_409(self):
        self.assertEqual(self.crear(self.fija, arrendamiento()).status_code, 201)
        r = self.crear(self.fija, arrendamiento(fecha_inicio="2026-12-01", fecha_fin="2027-11-30", fecha_firma="2026-11-01"))
        self.assertEqual(r.status_code, 409)
        self.assertIn("solapan", r.json()["detail"])

    def test_rf04_la_base_impide_el_solape_aunque_falle_la_api(self):
        self.crear(self.fija, arrendamiento())
        c = Contrato.objects.get()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Contrato.objects.create(propiedad=self.fija, tipo="renta_fija", fecha_firma=c.fecha_firma, fecha_inicio=c.fecha_inicio,
                                    fecha_fin=c.fecha_fin, clausulas_terminacion="x", archivo_pdf="contratos/x.pdf")

    # --- RNF-02: tipo real y tamaño
    def test_rnf02_exe_renombrado_a_pdf_se_rechaza(self):
        r = self.crear(self.fija, arrendamiento(archivo=pdf("virus.pdf", b"MZ\x90\x00 ejecutable")))
        self.assertEqual(r.status_code, 400)
        self.assertIn("archivo", r.json())

    def test_rnf02_pdf_de_11_mb_se_rechaza(self):
        r = self.crear(self.fija, arrendamiento(archivo=pdf("grande.pdf", PDF + b"0" * (11 * 1024 * 1024))))
        self.assertEqual(r.status_code, 400)
        self.assertIn("10 MB", r.json()["archivo"][0])

    def test_rnf02_el_pdf_queda_fuera_de_la_base_con_nombre_aleatorio(self):
        self.crear(self.fija, arrendamiento(archivo=pdf("Contrato Molina.pdf")))
        ruta = Contrato.objects.get().archivo_pdf
        self.assertRegex(ruta, r"^contratos/[0-9a-f-]{36}\.pdf$")

    # --- RN-02: permisos
    def test_rn02_propiedad_ajena_da_403(self):
        self.assertEqual(self.crear(self.ajena, arrendamiento()).status_code, 403)
        self.assertEqual(self.client.get(f"/api/propiedades/{self.ajena.id}/contratos/").status_code, 403)

    def test_rn02_contador_no_accede_a_contratos(self):
        self.client.force_authenticate(self.contador)
        self.assertEqual(self.client.get(f"/api/propiedades/{self.fija.id}/contratos/").status_code, 403)

    # --- RF-05 / API-04: documentos protegidos
    def test_rf05_dueno_abre_y_descarga_el_pdf(self):
        doc = self.crear(self.fija, arrendamiento()).json()["documento"]
        r = self.client.get(f"/api/documentos/{doc}/")
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "application/pdf"))
        self.assertEqual(b"".join(r.streaming_content), PDF)
        r = self.client.get(f"/api/documentos/{doc}/?descargar=1")
        self.assertIn("attachment", r["Content-Disposition"])

    def test_rf05_otro_usuario_recibe_404_y_no_403(self):
        self.client.force_authenticate(self.ur)
        doc = self.crear(self.ajena, arrendamiento()).json()["documento"]
        self.client.force_authenticate(self.uf)                    # Fernando no es dueño de P-05
        self.assertEqual(self.client.get(f"/api/documentos/{doc}/").status_code, 404)
        self.client.force_authenticate(self.contador)              # el Contador no ve contratos
        self.assertEqual(self.client.get(f"/api/documentos/{doc}/").status_code, 404)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(f"/api/documentos/{doc}/").status_code, 200)

    # --- RF-06: vigencia
    def test_rf06_vigencia_en_la_lista_de_la_cartera(self):
        self.crear(self.fija, arrendamiento())
        self.client.force_authenticate(self.ur)
        self.crear(self.ajena, arrendamiento())
        self.client.force_authenticate(self.uf)
        v = self.client.get("/api/contratos/vigencias/").json()
        self.assertEqual(list(v), [str(self.fija.id)])               # solo propiedades visibles (RN-02)
        self.assertIn(v[str(self.fija.id)]["estado"], ("vigente", "vencido"))

    def test_rf06_estados_vigente_vencido_y_terminado(self):
        c = Contrato(estado="vigente", fecha_inicio=date(2026, 1, 1), fecha_fin=date(2026, 12, 31))
        self.assertEqual(c.estado_actual(date(2026, 12, 31)), "vigente")
        self.assertEqual(c.estado_actual(date(2027, 1, 1)), "vencido")
        c.estado = "terminado"
        self.assertEqual(c.estado_actual(date(2026, 6, 1)), "terminado")

    # --- RF-07: renovación sin sobrescribir
    def test_rf07_renovacion_crea_un_contrato_nuevo_vinculado(self):
        anterior = self.crear(self.fija, arrendamiento()).json()
        r = self.client.post(f"/api/contratos/{anterior['id']}/renovacion/",
                             {"fecha_firma": "2026-12-20", "fecha_inicio": "2027-01-10", "fecha_fin": "2028-01-09",
                              "clausulas_terminacion": "Igual que el anterior", "canon_mensual": "1450.00", "archivo": pdf()},
                             format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        nuevo = r.json()
        self.assertEqual((nuevo["contrato_anterior"], nuevo["inquilino"]["nombre"]), (anterior["id"], "Andrés Molina"))
        historial = self.client.get(f"/api/propiedades/{self.fija.id}/contratos/").json()
        self.assertEqual([c["id"] for c in historial], [nuevo["id"], anterior["id"]])
        self.assertEqual(historial[1]["canon_mensual"], "1400.00")            # el anterior no cambió
        self.assertEqual(historial[1]["renovado_por"], nuevo["id"])

    def test_rf07_renovacion_no_puede_empezar_antes_del_fin(self):
        anterior = self.crear(self.fija, arrendamiento()).json()
        r = self.client.post(f"/api/contratos/{anterior['id']}/renovacion/",
                             {"fecha_firma": "2026-12-20", "fecha_inicio": "2027-01-09", "fecha_fin": "2028-01-09",
                              "clausulas_terminacion": "x", "canon_mensual": "1450.00", "archivo": pdf()}, format="multipart")
        self.assertEqual(r.status_code, 409)

    def test_rf07_un_contrato_se_renueva_una_sola_vez(self):
        anterior = self.crear(self.temporal, administracion()).json()
        datos = lambda: {"fecha_firma": "2027-01-20", "fecha_inicio": "2027-02-01", "fecha_fin": "2028-01-31",  # noqa: E731
                         "clausulas_terminacion": "x", "porcentaje_comision": "25", "archivo": pdf()}
        self.assertEqual(self.client.post(f"/api/contratos/{anterior['id']}/renovacion/", datos(), format="multipart").status_code, 201)
        self.assertEqual(self.client.post(f"/api/contratos/{anterior['id']}/renovacion/", datos(), format="multipart").status_code, 409)

    # --- RF-03 con contratos reales
    def test_rf03_contrato_vigente_bloquea_cambio_de_modalidad(self):
        hoy = HOY
        self.crear(self.fija, arrendamiento(fecha_firma=str(hoy - timedelta(days=40)), fecha_inicio=str(hoy - timedelta(days=30)),
                                            fecha_fin=str(hoy + timedelta(days=300)), garantia_fecha_recepcion=str(hoy)))
        r = self.client.patch(f"/api/propiedades/{self.fija.id}/", {"modalidad": "temporal", "fecha_cambio": str(hoy)}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_rf03_tras_registrar_la_conclusion_se_permite_el_cambio(self):
        hoy = HOY
        c = self.crear(self.fija, arrendamiento(fecha_firma=str(hoy - timedelta(days=40)), fecha_inicio=str(hoy - timedelta(days=30)),
                                                fecha_fin=str(hoy + timedelta(days=300)), garantia_fecha_recepcion=str(hoy))).json()
        r = self.client.post(f"/api/contratos/{c['id']}/terminacion/",
                             {"fecha_terminacion": str(hoy), "motivo_terminacion": "Mutuo acuerdo, cláusula 8"}, format="json")
        self.assertEqual((r.status_code, r.json()["estado"]), (200, "terminado"))
        r = self.client.patch(f"/api/propiedades/{self.fija.id}/", {"modalidad": "temporal", "fecha_cambio": str(hoy)}, format="json")
        self.assertEqual(r.status_code, 200, r.content)


class AvisosTests(Base):
    """RF-06 · RN-07 · API-10 · PANT-07"""

    def contrato_que_vence(self, prop, dias):
        hoy = HOY
        datos = arrendamiento(fecha_firma=str(hoy - timedelta(days=400)), fecha_inicio=str(hoy - timedelta(days=360)),
                              fecha_fin=str(hoy + timedelta(days=dias)), garantia_fecha_recepcion=str(hoy - timedelta(days=360)))
        self.client.force_authenticate(self.admin)
        return self.crear(prop, datos).json()

    def test_rf06_aviso_7_dias_antes_a_cada_propietario(self):
        c = self.contrato_que_vence(self.fija, 7)
        procesar_avisos()
        self.assertEqual(set(Aviso.objects.values_list("usuario__username", flat=True)), {"fchicaiza", "rsambachi"})
        self.client.force_authenticate(self.uf)
        a = self.client.get("/api/avisos/").json()
        self.assertEqual((len(a), a[0]["contrato"], a[0]["dias_restantes"]), (1, c["id"], 7))

    def test_rf06_no_avisa_antes_de_tiempo(self):
        self.contrato_que_vence(self.fija, 8)
        procesar_avisos()
        self.assertFalse(Aviso.objects.exists())

    def test_rf06_no_duplica_y_recupera_ejecuciones_perdidas(self):
        self.contrato_que_vence(self.fija, 2)          # la fecha de aviso ya pasó: se genera igual
        procesar_avisos()
        procesar_avisos()
        self.assertEqual(Aviso.objects.count(), 2)

    def test_rf06_contrato_renovado_o_terminado_no_avisa(self):
        c = self.contrato_que_vence(self.fija, 3)
        self.client.post(f"/api/contratos/{c['id']}/terminacion/", {"fecha_terminacion": str(HOY), "motivo_terminacion": "x"}, format="json")
        procesar_avisos()
        self.assertFalse(Aviso.objects.exists())

    def test_rf06_marca_vencidos(self):
        self.contrato_que_vence(self.fija, 3)
        procesar_avisos(HOY + timedelta(days=4))
        self.assertEqual(Contrato.objects.get().estado, "vencido")

    def test_rf06_marcar_aviso_como_leido(self):
        self.contrato_que_vence(self.fija, 5)
        procesar_avisos()
        self.client.force_authenticate(self.uf)
        a = self.client.get("/api/avisos/").json()[0]
        self.assertEqual(self.client.post(f"/api/avisos/{a['id']}/leido/").status_code, 204)
        self.assertEqual(self.client.get("/api/avisos/").json(), [])
        self.client.force_authenticate(self.ur)          # el aviso de Rosa sigue sin leer
        self.assertEqual(len(self.client.get("/api/avisos/").json()), 1)

    def test_rf06_aviso_desaparece_al_renovar(self):
        c = self.contrato_que_vence(self.fija, 5)
        procesar_avisos()
        self.client.force_authenticate(self.uf)
        self.assertEqual(len(self.client.get("/api/avisos/").json()), 1)
        fin = date.fromisoformat(c["fecha_fin"])
        r = self.client.post(f"/api/contratos/{c['id']}/renovacion/",
                             {"fecha_firma": str(HOY), "fecha_inicio": str(fin + timedelta(days=1)),
                              "fecha_fin": str(fin + timedelta(days=366)), "clausulas_terminacion": "x",
                              "canon_mensual": "1450.00", "archivo": pdf()}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self.client.get("/api/avisos/").json(), [])
