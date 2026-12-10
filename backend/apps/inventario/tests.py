"""Pruebas de COMP-04 Inventario · API-05 · RF-08 a RF-10; RN-02, RN-08."""
from datetime import date, timedelta

from django.db import connection
from rest_framework.test import APITestCase

from apps.cuentas.models import Usuario
from apps.propiedades.models import Propiedad, Propietario

from .models import ItemInventario


def item(**cambios):
    d = {"descripcion": "Sofá de 3 puestos", "categoria": "Muebles", "cantidad": 1, "precio_unitario": "420.00",
         "estado": "bueno", "fecha_registro": "2026-02-03", "observaciones": "Tela gris"}
    d.update(cambios)
    return d


class InventarioTests(APITestCase):
    def setUp(self):
        self.uf = Usuario.objects.create_user("fchicaiza", password="x", rol="propietario")
        self.ur = Usuario.objects.create_user("rsambachi", password="x", rol="propietario")
        self.contador = Usuario.objects.create_user("mhidalgo", password="x", rol="contador")
        f = Propietario.objects.create(usuario=self.uf, nombre="Fernando", identificacion="1", correo="f@e.com")
        r = Propietario.objects.create(usuario=self.ur, nombre="Rosa", identificacion="2", correo="r@e.com")
        self.temporal = self._prop("P-01", "temporal", True, [f])
        self.fija = self._prop("P-04", "tradicional", True, [f])
        self.sin_amoblar = self._prop("P-03", "tradicional", False, [f])
        self.ajena = self._prop("P-05", "temporal", True, [r])
        self.client.force_authenticate(self.uf)

    def _prop(self, codigo, modalidad, amoblada, duenos):
        p = Propiedad.objects.create(codigo=codigo, nombre=codigo, direccion="X", tipo="departamento", modalidad=modalidad,
                                     amoblada=amoblada, metros_cuadrados=70, espacios=3, habitaciones=2)
        p.propietarios.set(duenos)
        return p

    def agregar(self, prop, **cambios):
        return self.client.post(f"/api/propiedades/{prop.id}/inventario/", item(**cambios), format="json")

    # --- RF-08
    def test_rf08_registrar_item_con_todos_sus_atributos(self):
        r = self.agregar(self.temporal)
        self.assertEqual(r.status_code, 201, r.content)
        i = r.json()["items"][0]
        self.assertEqual((i["descripcion"], i["categoria"], i["cantidad"], i["precio_unitario"], i["estado"],
                          i["fecha_registro"], i["observaciones"], i["subtotal"]),
                         ("Sofá de 3 puestos", "Muebles", 1, "420.00", "bueno", "2026-02-03", "Tela gris", "420.00"))

    def test_rf08_cinco_estados_de_conservacion(self):
        for e in ("nuevo", "bueno", "regular", "danado", "baja"):
            self.assertEqual(self.agregar(self.temporal, estado=e).status_code, 201)
        self.assertEqual(self.agregar(self.temporal, estado="roto").status_code, 400)

    def test_rf08_cantidad_y_precio_mayores_que_cero(self):
        r = self.agregar(self.temporal, cantidad=0, precio_unitario="0")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()), {"cantidad", "precio_unitario"})

    def test_rf08_fecha_de_registro_no_futura(self):
        r = self.agregar(self.temporal, fecha_registro=str(date.today() + timedelta(days=2)))
        self.assertEqual(r.status_code, 400)

    def test_rn08_solo_propiedades_amobladas(self):
        r = self.agregar(self.sin_amoblar)
        self.assertEqual(r.status_code, 409)
        self.assertIn("RN-08", r.json()["detail"])

    def test_rn08_aplica_en_renta_fija_y_temporal(self):
        self.assertEqual(self.agregar(self.fija).status_code, 201)
        self.assertEqual(self.agregar(self.temporal).status_code, 201)

    def test_rf08_mantener_item(self):
        i = self.agregar(self.temporal).json()["items"][0]
        r = self.client.patch(f"/api/inventario/{i['id']}/", {"estado": "regular", "observaciones": "Mancha"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["items"][0]["estado"], "regular")

    # --- RF-09
    def test_rf09_valor_activo_excluye_los_dados_de_baja(self):
        self.agregar(self.temporal, cantidad=2, precio_unitario="380.00")          # 760
        self.agregar(self.temporal, precio_unitario="480.00", estado="danado")     # 480 (sigue sumando)
        r = self.agregar(self.temporal, precio_unitario="120.00", estado="baja")   # no suma
        d = r.json()
        self.assertEqual((d["valor_activo"], d["items_activos"], d["dados_de_baja"]), ("1240.00", 2, 1))

    def test_rf09_valor_se_recalcula_al_cambiar_el_estado(self):
        i = self.agregar(self.temporal, precio_unitario="650.00").json()["items"][0]
        r = self.client.patch(f"/api/inventario/{i['id']}/", {"estado": "baja"}, format="json")
        self.assertEqual(r.json()["valor_activo"], "0.00")

    def test_rf09_coincide_con_la_vista_de_la_base(self):
        self.agregar(self.temporal, cantidad=4, precio_unitario="45.00")
        self.agregar(self.temporal, precio_unitario="120.00", estado="baja")
        with connection.cursor() as c:
            c.execute("SELECT valor_activo FROM v_valor_equipamiento WHERE propiedad_id = %s", [self.temporal.id])
            self.assertEqual(str(c.fetchone()[0]), "180.00")

    def test_rf09_valores_para_la_cartera(self):
        self.agregar(self.temporal, precio_unitario="100.00")
        v = self.client.get("/api/inventario/valores/").json()
        self.assertEqual(v[str(self.temporal.id)], "100.00")
        self.assertNotIn(str(self.ajena.id), v)
        self.assertNotIn(str(self.sin_amoblar.id), v)

    # --- RF-10
    def test_rf10_dano_con_monto_y_responsable_propuesto(self):
        i = self.agregar(self.temporal, precio_unitario="480.00").json()["items"][0]
        r = self.client.post(f"/api/inventario/{i['id']}/novedades/", {"fecha": "2026-11-18", "tipo": "dano",
                             "monto_perdida": "160.00", "descripcion": "Pantalla rayada"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        d = r.json()
        self.assertEqual(d["novedades"][0]["responsable"], "administrador_externo")   # renta temporal
        self.assertEqual((d["items"][0]["estado"], d["valor_activo"], d["perdidas"]), ("danado", "480.00", "160.00"))

    def test_rf10_en_renta_fija_responde_el_propietario(self):
        i = self.agregar(self.fija).json()["items"][0]
        r = self.client.post(f"/api/inventario/{i['id']}/novedades/", {"fecha": "2026-11-18", "tipo": "dano",
                             "monto_perdida": "50", "descripcion": "Tapiz rasgado"}, format="json")
        self.assertEqual(r.json()["novedades"][0]["responsable"], "propietario")

    def test_rf10_perdida_da_de_baja_el_item(self):
        i = self.agregar(self.temporal, precio_unitario="120.00").json()["items"][0]
        r = self.client.post(f"/api/inventario/{i['id']}/novedades/", {"fecha": "2026-10-20", "tipo": "baja",
                             "monto_perdida": "120", "descripcion": "No enciende"}, format="json")
        self.assertEqual((r.json()["items"][0]["estado"], r.json()["valor_activo"]), ("baja", "0.00"))
        r = self.client.post(f"/api/inventario/{i['id']}/novedades/", {"fecha": "2026-10-21", "tipo": "dano",
                             "monto_perdida": "10", "descripcion": "x"}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_rf10_monto_y_observacion_obligatorios(self):
        i = self.agregar(self.temporal).json()["items"][0]
        r = self.client.post(f"/api/inventario/{i['id']}/novedades/", {"fecha": "2026-11-18", "tipo": "dano",
                             "monto_perdida": "0", "descripcion": ""}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()), {"monto_perdida", "descripcion"})

    # --- RN-02
    def test_rn02_inventario_ajeno_da_403(self):
        self.assertEqual(self.client.get(f"/api/propiedades/{self.ajena.id}/inventario/").status_code, 403)
        i = ItemInventario.objects.create(propiedad=self.ajena, descripcion="x", categoria="y", cantidad=1, precio_unitario=1)
        self.assertEqual(self.client.patch(f"/api/inventario/{i.id}/", {"estado": "baja"}, format="json").status_code, 403)

    def test_rn02_contador_no_accede_al_inventario(self):
        self.client.force_authenticate(self.contador)
        self.assertEqual(self.client.get(f"/api/propiedades/{self.temporal.id}/inventario/").status_code, 403)
