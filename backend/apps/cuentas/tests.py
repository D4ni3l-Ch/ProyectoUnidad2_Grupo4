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
