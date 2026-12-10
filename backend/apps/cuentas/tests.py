"""Pruebas de la estructura base. El nombre de cada prueba lleva el requisito que verifica."""
from django.db import IntegrityError
from django.test import TestCase

from .models import Usuario


class EstructuraBaseTests(TestCase):
    def test_rnf04_salud_responde_con_api_y_base(self):
        r = self.client.get("/api/salud/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"api": "ok", "base_de_datos": "ok"})

    def test_rf01_usuario_guarda_contrasena_con_hash(self):
        u = Usuario.objects.create_user("fchicaiza", password="Clave-de-prueba-1", rol="propietario")
        self.assertNotEqual(u.password, "Clave-de-prueba-1")
        self.assertTrue(u.check_password("Clave-de-prueba-1"))

    def test_rf01_rol_fuera_de_los_tres_se_rechaza_en_la_base(self):
        with self.assertRaises(IntegrityError):
            Usuario.objects.create_user("intruso", password="Clave-de-prueba-1", rol="inquilino")

    def test_rf01_api_exige_sesion_por_defecto(self):
        from rest_framework.settings import api_settings
        from rest_framework.permissions import IsAuthenticated

        self.assertIn(IsAuthenticated, api_settings.DEFAULT_PERMISSION_CLASSES)


# ---------------------------------------------------------------- API-01 y API-11
from datetime import timedelta  # noqa: E402

from django.utils import timezone  # noqa: E402
from rest_framework.test import APIClient, APITestCase  # noqa: E402

from apps.propiedades.models import Propiedad, Propietario  # noqa: E402

CLAVE = "Clave-de-prueba-1"


def crear(username, rol, **extra):
    return Usuario.objects.create_user(username, password=CLAVE, rol=rol, first_name=username.title(), **extra)


class InicioSesionTests(APITestCase):
    """API-01 · RF-01 · PANT-01"""

    def setUp(self):
        self.u = crear("fchicaiza", "propietario")

    def login(self, clave=CLAVE, usuario="fchicaiza"):
        return self.client.post("/api/auth/login/", {"usuario": usuario, "contrasena": clave}, format="json")

    def test_rf01_login_correcto_devuelve_usuario_y_rol(self):
        r = self.login()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["rol"], "propietario")
        self.assertTrue(self.client.get("/api/auth/yo/").json()["autenticado"])

    def test_rf01_login_fallido_da_mensaje_generico(self):
        mal_clave = self.login(clave="otra").json()["detalle"]
        mal_usuario = self.login(usuario="noexiste").json()["detalle"]
        self.assertEqual(mal_clave, mal_usuario)

    def test_rf01_cinco_fallos_bloquean_15_minutos(self):
        for _ in range(5):
            self.assertEqual(self.login(clave="otra").status_code, 400)
        self.assertEqual(self.login().status_code, 400)          # ni con la clave correcta
        self.u.refresh_from_db()
        self.assertTrue(self.u.bloqueado)
        self.assertAlmostEqual((self.u.bloqueado_hasta - timezone.now()).total_seconds(), 15 * 60, delta=5)

    def test_rf01_bloqueo_vence_a_los_15_minutos(self):
        Usuario.objects.filter(pk=self.u.pk).update(bloqueado_hasta=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.login().status_code, 200)

    def test_rf01_usuario_inactivo_no_entra(self):
        Usuario.objects.filter(pk=self.u.pk).update(is_active=False)
        self.assertEqual(self.login().status_code, 400)

    def test_rf01_login_exige_token_csrf(self):
        c = APIClient(enforce_csrf_checks=True)
        r = c.post("/api/auth/login/", {"usuario": "fchicaiza", "contrasena": CLAVE}, format="json")
        self.assertEqual(r.status_code, 403)
        c.get("/api/auth/yo/")
        token = c.cookies["csrftoken"].value
        r = c.post("/api/auth/login/", {"usuario": "fchicaiza", "contrasena": CLAVE}, format="json",
                   HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 200)

    def test_rf01_logout_cierra_la_sesion(self):
        self.login()
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertFalse(self.client.get("/api/auth/yo/").json()["autenticado"])

    def test_rf01_sesion_dura_30_minutos(self):
        from django.conf import settings
        self.assertEqual(settings.SESSION_COOKIE_AGE, 30 * 60)


class UsuariosTests(APITestCase):
    """API-11 · RF-01; RN-01, RN-02 · PANT-10"""

    def setUp(self):
        self.admin = crear("cbenavides", "administrador")
        self.client.force_authenticate(self.admin)
        self.p1 = Propiedad.objects.create(codigo="P-01", nombre="A", direccion="X", tipo="casa", modalidad="temporal",
                                           metros_cuadrados=50, espacios=2, habitaciones=1)

    def test_rf01_solo_el_administrador_gestiona_usuarios(self):
        for rol in ("propietario", "contador"):
            self.client.force_authenticate(crear(f"u_{rol}", rol))
            self.assertEqual(self.client.get("/api/usuarios/").status_code, 403)

    def test_rf01_crear_propietario_con_propiedades_y_clave_temporal(self):
        r = self.client.post("/api/usuarios/", {"nombre": "Rosa Sambachi", "usuario": "rsambachi", "rol": "propietario",
                                                "identificacion": "1700000002", "correo": "rosa@ejemplo.com",
                                                "propiedades": [self.p1.id]}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(r.json()["contrasena_temporal"])
        self.assertEqual(r.json()["propiedades"], [self.p1.id])
        u = Usuario.objects.get(username="rsambachi")
        self.assertTrue(u.check_password(r.json()["contrasena_temporal"]))
        self.assertEqual(u.propietario.nombre, "Rosa Sambachi")

    def test_rn02_propiedades_solo_para_el_rol_propietario(self):
        r = self.client.post("/api/usuarios/", {"nombre": "M", "usuario": "mh", "rol": "contador",
                                                "propiedades": [self.p1.id]}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("propiedades", r.json())

    def test_rf01_usuario_repetido_da_400(self):
        r = self.client.post("/api/usuarios/", {"nombre": "Otro", "usuario": "CBENAVIDES", "rol": "contador"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_rn01_no_existe_rol_inquilino(self):
        r = self.client.post("/api/usuarios/", {"nombre": "I", "usuario": "inq", "rol": "inquilino"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_rf01_desbloqueo_y_restablecer_contrasena(self):
        u = crear("bloqueado", "contador", bloqueado_hasta=timezone.now() + timedelta(minutes=10))
        self.assertEqual(self.client.get(f"/api/usuarios/{u.id}/").json()["estado"], "bloqueado")
        r = self.client.post(f"/api/usuarios/{u.id}/desbloqueo/")
        self.assertEqual(r.json()["estado"], "activo")
        clave = self.client.post(f"/api/usuarios/{u.id}/contrasena/").json()["contrasena_temporal"]
        u.refresh_from_db()
        self.assertTrue(u.check_password(clave))

    def test_rf01_copropietario_sin_cuenta_recibe_usuario(self):
        Propietario.objects.create(nombre="Rosa", identificacion="1700000002", correo="r@e.com")
        r = self.client.post("/api/usuarios/", {"nombre": "Rosa Sambachi", "usuario": "rsambachi", "rol": "propietario",
                                                "identificacion": "1700000002", "correo": "rosa@ejemplo.com"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Propietario.objects.count(), 1)
