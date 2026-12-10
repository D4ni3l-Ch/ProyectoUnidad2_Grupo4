"""Pruebas de COMP-02 Propiedades · API-02 · RF-02, RF-03; RN-02, RN-03."""
from datetime import date
from unittest import mock

from rest_framework.test import APITestCase

from apps.cuentas.models import Usuario

from .models import HistorialModalidad, Propiedad, Propietario


def ficha(**cambios):
    datos = {"codigo": "P-11", "nombre": "Casa Nayón", "direccion": "Calle 1, Nayón", "tipo": "casa",
             "metros_cuadrados": "120.50", "espacios": 6, "habitaciones": 3, "tipo_cerraduras": "Mecánica",
             "infraestructura": "Jardín", "amoblada": False, "modalidad": "tradicional", "estado": "disponible"}
    datos.update(cambios)
    return datos


class PropiedadesTests(APITestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_user("admin", password="x", rol="administrador")
        self.uf = Usuario.objects.create_user("fchicaiza", password="x", rol="propietario")
        self.ur = Usuario.objects.create_user("rsambachi", password="x", rol="propietario")
        self.contador = Usuario.objects.create_user("mhidalgo", password="x", rol="contador")
        self.f = Propietario.objects.create(usuario=self.uf, nombre="Fernando", identificacion="1", correo="f@e.com")
        self.r = Propietario.objects.create(usuario=self.ur, nombre="Rosa", identificacion="2", correo="r@e.com")
        self.p1 = self._prop("P-01", [self.f, self.r])
        self.p5 = self._prop("P-05", [self.r])

    def _prop(self, codigo, duenos):
        p = Propiedad.objects.create(codigo=codigo, nombre=codigo, direccion="X", tipo="casa", modalidad="tradicional",
                                     metros_cuadrados=50, espacios=2, habitaciones=1)
        p.propietarios.set(duenos)
        HistorialModalidad.objects.create(propiedad=p, modalidad="tradicional", desde=date(2026, 1, 1))
        return p

    def codigos(self, usuario):
        self.client.force_authenticate(usuario)
        return [p["codigo"] for p in self.client.get("/api/propiedades/").json()]

    # --- RN-02: visibilidad por rol
    def test_rn02_propietario_solo_ve_sus_propiedades(self):
        self.assertEqual(self.codigos(self.uf), ["P-01"])
        self.assertEqual(self.codigos(self.ur), ["P-01", "P-05"])

    def test_rn02_administrador_ve_todas(self):
        self.assertEqual(self.codigos(self.admin), ["P-01", "P-05"])

    def test_rn02_contador_no_accede_a_propiedades(self):
        self.client.force_authenticate(self.contador)
        self.assertEqual(self.client.get("/api/propiedades/").status_code, 403)

    def test_rn02_propiedad_ajena_da_403(self):
        self.client.force_authenticate(self.uf)
        self.assertEqual(self.client.get(f"/api/propiedades/{self.p5.id}/").status_code, 403)
        self.assertEqual(self.client.put(f"/api/propiedades/{self.p5.id}/", ficha(codigo="P-05", propietarios=[self.f.id]),
                                         format="json").status_code, 403)

    def test_rf01_sin_sesion_no_hay_acceso(self):
        self.assertEqual(self.client.get("/api/propiedades/").status_code, 403)

    # --- RF-02: registrar, consultar, modificar y eliminar
    def test_rf02_registrar_propiedad_con_todos_los_datos(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/propiedades/", ficha(propietarios=[self.f.id, self.r.id]), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        p = Propiedad.objects.get(codigo="P-11")
        self.assertEqual(str(p.metros_cuadrados), "120.50")
        self.assertEqual(p.propietarios.count(), 2)
        self.assertEqual(p.historial_modalidad.get().modalidad, "tradicional")

    def test_rf02_propietario_que_registra_queda_como_dueno(self):
        self.client.force_authenticate(self.uf)
        r = self.client.post("/api/propiedades/", ficha(propietarios=[self.r.id]), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIn("P-11", self.codigos(self.uf))

    def test_rf02_validaciones_por_campo(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/propiedades/", ficha(codigo="p-01", metros_cuadrados="0", propietarios=[]), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()), {"codigo", "metros_cuadrados", "propietarios"})

    def test_rf02_modificar_ficha(self):
        self.client.force_authenticate(self.ur)
        r = self.client.patch(f"/api/propiedades/{self.p5.id}/", {"estado": "mantenimiento", "habitaciones": 2}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.p5.refresh_from_db()
        self.assertEqual((self.p5.estado, self.p5.habitaciones), ("mantenimiento", 2))

    def test_rf02_eliminar_marca_inactiva_sin_borrar(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f"/api/propiedades/{self.p5.id}/").status_code, 204)
        self.assertTrue(Propiedad.objects.filter(pk=self.p5.pk, activa=False).exists())
        self.assertEqual(self.codigos(self.admin), ["P-01"])

    def test_rn03_siguiente_codigo_libre(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/propiedades/siguiente-codigo/").json()["codigo"], "P-06")

    # --- RF-03: cambio de modalidad
    def test_rf03_cambio_de_modalidad_sin_contrato_queda_en_historial(self):
        self.client.force_authenticate(self.uf)
        r = self.client.patch(f"/api/propiedades/{self.p1.id}/", {"modalidad": "temporal", "fecha_cambio": "2026-12-01"},
                              format="json")
        self.assertEqual(r.status_code, 200, r.content)
        h = list(self.p1.historial_modalidad.order_by("desde").values_list("modalidad", "desde", "hasta"))
        self.assertEqual(h, [("tradicional", date(2026, 1, 1), date(2026, 12, 1)), ("temporal", date(2026, 12, 1), None)])

    def test_rf03_cambio_de_modalidad_exige_fecha(self):
        self.client.force_authenticate(self.uf)
        r = self.client.patch(f"/api/propiedades/{self.p1.id}/", {"modalidad": "temporal"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("fecha_cambio", r.json())

    def test_rf03_contrato_vigente_bloquea_el_cambio_con_409(self):
        self.client.force_authenticate(self.uf)
        with mock.patch("apps.propiedades.views.contrato_vigente", return_value=object()):
            r = self.client.patch(f"/api/propiedades/{self.p1.id}/", {"modalidad": "temporal", "fecha_cambio": "2026-12-01"},
                                  format="json")
        self.assertEqual(r.status_code, 409)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.modalidad, "tradicional")
