from django.contrib.auth import get_user_model
from django.test import TestCase


class PruebasUsuarioPersonalizado(TestCase):
    def test_crear_usuario(self):
        User = get_user_model()
        usuario = User.objects.create_user(
            username="yocelin",
            email="yocelin@correo.com",
            password="prueba12345",
        )
        self.assertEqual(usuario.username, "yocelin")
        self.assertEqual(usuario.email, "yocelin@correo.com")
        self.assertTrue(usuario.is_active)
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)
        self.assertIsNone(usuario.fecha_nacimiento)

    def test_crear_superusuario(self):
        User = get_user_model()
        admin = User.objects.create_superuser(
            username="superadmin",
            email="superadmin@correo.com",
            password="prueba12345",
        )
        self.assertEqual(admin.username, "superadmin")
        self.assertEqual(admin.email, "superadmin@correo.com")
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
