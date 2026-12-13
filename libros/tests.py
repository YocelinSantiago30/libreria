import io
import os
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.cache import cache
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.http import urlencode
from PIL import Image

from .models import Libro, Resena


class PruebasLibros(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lectora = get_user_model().objects.create_user(
            username="lectora", email="lectora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(
            titulo="Pedro Páramo", autor="Juan Rulfo", precio="189.00"
        )
        cls.resena = Resena.objects.create(
            libro=cls.libro,
            autor=cls.lectora,
            calificacion=5,
            comentario="Una obra maestra.",
        )

    def test_libro(self):
        self.assertEqual(str(self.libro), "Pedro Páramo")
        self.assertEqual(self.libro.autor, "Juan Rulfo")
        self.assertEqual(str(self.libro.precio), "189.00")
        self.assertEqual(self.libro.calificacion_promedio(), 5)

    def test_lista_libros(self):
        respuesta = self.client.get(reverse("lista_libros"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Pedro Páramo")
        self.assertTemplateUsed(respuesta, "libros/lista_libros.html")

    def test_detalle_libro(self):
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Juan Rulfo")
        self.assertContains(respuesta, "Una obra maestra.")
        self.assertContains(respuesta, "Inicia sesión")
        self.assertTemplateUsed(respuesta, "libros/detalle_libro.html")

    def test_libro_inexistente(self):
        respuesta = self.client.get("/libros/12345678-1234-1234-1234-123456789012/")
        self.assertEqual(respuesta.status_code, 404)

    def test_una_resena_por_lector_en_la_base(self):
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Resena.objects.create(
                libro=self.libro,
                autor=self.lectora,
                calificacion=3,
                comentario="Segunda reseña del mismo libro.",
            )


class PruebasResenas(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lector = get_user_model().objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        cls.url = reverse("nueva_resena", args=[cls.libro.pk])
        cls.datos = {"calificacion": "4", "comentario": "Breve y extraña."}

    def test_sin_sesion_redirige_al_login(self):
        respuesta = self.client.post(self.url, self.datos)
        url_login = f"{reverse('account_login')}?{urlencode({'next': self.url})}"
        self.assertRedirects(respuesta, url_login)
        self.assertEqual(Resena.objects.count(), 0)

    def test_publicar_resena(self):
        self.client.force_login(self.lector)
        respuesta = self.client.post(self.url, self.datos)
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        resena = Resena.objects.get()
        self.assertEqual(resena.autor, self.lector)
        self.assertEqual(resena.libro, self.libro)
        self.assertEqual(resena.calificacion, 4)

    def test_solo_una_resena_por_lector(self):
        self.client.force_login(self.lector)
        self.client.post(self.url, self.datos)
        respuesta = self.client.post(self.url, self.datos)
        self.assertContains(respuesta, "Ya escribiste una reseña de este libro.")
        self.assertContains(respuesta, "(1 reseña)")
        self.assertContains(respuesta, "(1 reseña)")
        self.assertEqual(Resena.objects.count(), 1)

    def test_get_no_permitido(self):
        self.client.force_login(self.lector)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 405)


class PruebasEditarResena(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.otro = Usuario.objects.create_user(
            username="otro", email="otro@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        cls.resena = Resena.objects.create(
            libro=cls.libro, autor=cls.autora, calificacion=3, comentario="Regular."
        )
        cls.url = reverse("editar_resena", args=[cls.resena.pk])

    def test_la_autora_edita_su_resena(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertContains(respuesta, self.url)
        respuesta = self.client.post(
            self.url, {"calificacion": "5", "comentario": "Mejor de lo que pensaba."}
        )
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        self.resena.refresh_from_db()
        self.assertEqual(self.resena.calificacion, 5)
        self.assertEqual(self.resena.comentario, "Mejor de lo que pensaba.")

    def test_otro_lector_no_puede_editar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertNotContains(respuesta, self.url)
        respuesta = self.client.post(
            self.url, {"calificacion": "1", "comentario": "Cambiado por otro."}
        )
        self.assertEqual(respuesta.status_code, 403)
        self.resena.refresh_from_db()
        self.assertEqual(self.resena.comentario, "Regular.")



MEDIA_DE_PRUEBA = tempfile.mkdtemp()


def imagen_de_prueba(nombre="portada.jpg"):
    archivo = io.BytesIO()
    Image.new("RGB", (40, 60), "brown").save(archivo, "JPEG")
    return SimpleUploadedFile(nombre, archivo.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA_DE_PRUEBA)
class PruebasPortadas(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.empleada = Usuario.objects.create_user(
            username="empleada", email="empleada@ejemplo.mx", password="Clave-segura-2026",
        )
        cls.lector = Usuario.objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        catalogo = Group.objects.create(name="Catálogo")
        catalogo.permissions.add(Permission.objects.get(codename="add_libro"))
        cls.empleada.groups.add(catalogo)
        cls.url = reverse("nuevo_libro")
        cls.datos = {"titulo": "Balún Canán", "autor": "Rosario Castellanos", "precio": "199.00"}

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_DE_PRUEBA, ignore_errors=True)

    def test_sin_permiso_no_agrega_libros(self):
        self.client.force_login(self.lector)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 403)

    def test_agregar_libro_con_portada(self):
        self.client.force_login(self.empleada)
        respuesta = self.client.post(self.url, {**self.datos, "portada": imagen_de_prueba()})
        libro = Libro.objects.get(titulo="Balún Canán")
        self.assertRedirects(respuesta, libro.get_absolute_url())
        self.assertTrue(libro.portada.name.startswith("portadas/"))
        respuesta = self.client.get(libro.get_absolute_url())
        self.assertContains(respuesta, libro.portada.url)

    def test_rechaza_archivo_que_no_es_imagen(self):
        self.client.force_login(self.empleada)
        falsa = SimpleUploadedFile("falsa.jpg", b"esto no es una imagen", content_type="image/jpeg")
        respuesta = self.client.post(self.url, {**self.datos, "portada": falsa})
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Libro.objects.exists())

    def test_rechaza_portada_muy_grande(self):
        self.client.force_login(self.empleada)
        archivo = io.BytesIO()
        ruido = Image.frombytes("RGB", (1000, 1000), os.urandom(1000 * 1000 * 3))
        ruido.save(archivo, "PNG")
        grande = SimpleUploadedFile("grande.png", archivo.getvalue(), content_type="image/png")
        respuesta = self.client.post(self.url, {**self.datos, "portada": grande})
        self.assertContains(respuesta, "La portada no puede pesar más de 2 MB.")

    def test_libro_sin_portada_muestra_imagen_generica(self):
        libro = Libro.objects.create(titulo="Los de abajo", autor="Mariano Azuela", precio="179.00")
        respuesta = self.client.get(reverse("lista_libros"))
        self.assertContains(respuesta, "img/sin-portada.svg")
        respuesta = self.client.get(libro.get_absolute_url())
        self.assertContains(respuesta, "img/sin-portada.svg")



class PruebasPermisos(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.otro = Usuario.objects.create_user(
            username="otro", email="otro@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.moderadora = Usuario.objects.create_user(
            username="moderadora", email="moderadora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.moderadora.user_permissions.add(
            Permission.objects.get(codename="moderar_resenas")
        )
        cls.libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        cls.resena = Resena.objects.create(
            libro=cls.libro, autor=cls.autora, calificacion=4, comentario="Breve y extraña."
        )
        cls.url = reverse("eliminar_resena", args=[cls.resena.pk])
        cls.url_editar = reverse("editar_resena", args=[cls.resena.pk])

    def test_anonimo_va_al_login(self):
        respuesta = self.client.get(reverse("nuevo_libro"))
        url_login = f"{reverse('account_login')}?{urlencode({'next': reverse('nuevo_libro')})}"
        self.assertRedirects(respuesta, url_login)

    def test_permiso_propio(self):
        self.assertTrue(self.moderadora.has_perm("libros.moderar_resenas"))
        self.assertFalse(self.otro.has_perm("libros.moderar_resenas"))

    def test_otro_lector_no_ve_ni_puede_eliminar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertNotContains(respuesta, self.url)
        self.assertNotContains(respuesta, self.url_editar)
        respuesta = self.client.post(self.url)
        self.assertEqual(respuesta.status_code, 403)
        self.assertTemplateUsed(respuesta, "403.html")
        self.assertTrue(Resena.objects.exists())

    def test_la_autora_elimina_su_resena(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertContains(respuesta, self.url)
        self.assertContains(respuesta, self.url_editar)
        respuesta = self.client.post(self.url, follow=True)
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        self.assertContains(respuesta, "Se eliminó la reseña.")
        self.assertFalse(Resena.objects.exists())

    def test_la_moderadora_elimina_cualquier_resena(self):
        self.client.force_login(self.moderadora)
        respuesta = self.client.get(self.url)
        self.assertContains(respuesta, "Breve y extraña.")
        self.client.post(self.url)
        self.assertFalse(Resena.objects.exists())

    def test_la_moderadora_no_puede_editar(self):
        self.client.force_login(self.moderadora)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertContains(respuesta, self.url)
        self.assertNotContains(respuesta, self.url_editar)
        respuesta = self.client.post(
            self.url_editar, {"calificacion": "1", "comentario": "Editado por la moderadora."}
        )
        self.assertEqual(respuesta.status_code, 403)
        self.resena.refresh_from_db()
        self.assertEqual(self.resena.comentario, "Breve y extraña.")


class PruebasEditarEliminarLibros(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.editora = Usuario.objects.create_user(
            username="editora", email="editora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.editora.user_permissions.add(Permission.objects.get(codename="change_libro"))
        cls.gerente = Usuario.objects.create_user(
            username="gerente", email="gerente@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.gerente.user_permissions.add(Permission.objects.get(codename="delete_libro"))
        cls.lector = Usuario.objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        Resena.objects.create(
            libro=cls.libro, autor=cls.lector, calificacion=5, comentario="Excelente."
        )
        cls.url_editar = reverse("editar_libro", args=[cls.libro.pk])
        cls.url_eliminar = reverse("eliminar_libro", args=[cls.libro.pk])

    def test_editar_libro_con_permiso(self):
        self.client.force_login(self.editora)
        respuesta = self.client.post(
            self.url_editar, {"titulo": "Aura", "autor": "Carlos Fuentes", "precio": "169.00"}
        )
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        self.libro.refresh_from_db()
        self.assertEqual(str(self.libro.precio), "169.00")

    def test_editar_libro_sin_permiso(self):
        self.client.force_login(self.lector)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertNotContains(respuesta, self.url_editar)
        respuesta = self.client.get(self.url_editar)
        self.assertEqual(respuesta.status_code, 403)

    def test_eliminar_libro_con_permiso_borra_sus_resenas(self):
        self.client.force_login(self.gerente)
        respuesta = self.client.post(self.url_eliminar)
        self.assertRedirects(respuesta, reverse("lista_libros"))
        self.assertFalse(Libro.objects.exists())
        self.assertFalse(Resena.objects.exists())

    def test_eliminar_libro_sin_permiso(self):
        self.client.force_login(self.editora)
        respuesta = self.client.post(self.url_eliminar)
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Libro.objects.exists())


class PruebasComandoCrearGrupos(TestCase):
    def test_crear_grupos_dos_veces(self):
        call_command("crear_grupos", stdout=io.StringIO())
        salida = io.StringIO()
        call_command("crear_grupos", stdout=salida)
        self.assertIn("ya existía", salida.getvalue())
        catalogo = Group.objects.get(name="Catálogo")
        codenames = set(catalogo.permissions.values_list("codename", flat=True))
        self.assertEqual(codenames, {"add_libro", "change_libro", "view_libro"})
        self.assertTrue(
            Group.objects.get(name="Moderación").permissions.filter(
                codename="moderar_resenas"
            ).exists()
        )



class PruebasBusqueda(TestCase):
    @classmethod
    def setUpTestData(cls):
        Libro.objects.create(titulo="Pedro Páramo", autor="Juan Rulfo", precio="189.00")
        Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        cls.url = reverse("busqueda")

    def buscar(self, consulta, **extra):
        return self.client.get(self.url, {"q": consulta, **extra})

    def test_por_titulo_sin_acentos_ni_mayusculas(self):
        respuesta = self.buscar("PARAMO")
        self.assertContains(respuesta, "Pedro Páramo")
        self.assertNotContains(respuesta, "Aura")

    def test_por_autor(self):
        respuesta = self.buscar("fuentes")
        self.assertContains(respuesta, "Aura")
        self.assertNotContains(respuesta, "Pedro Páramo")

    def test_sin_resultados(self):
        respuesta = self.buscar("Cervantes")
        self.assertContains(respuesta, "No encontramos libros con «Cervantes»")

    def test_consulta_vacia(self):
        respuesta = self.buscar("   ")
        self.assertContains(respuesta, "Escribe parte del título o del autor")
        self.assertEqual(len(respuesta.context["libros"]), 0)

    def test_la_consulta_se_escapa(self):
        respuesta = self.buscar("<b>hola</b>")
        self.assertContains(respuesta, "&lt;b&gt;hola&lt;/b&gt;")
        self.assertNotContains(respuesta, "<b>hola</b>")

    def test_precio_maximo(self):
        respuesta = self.buscar("", max="170")
        self.assertContains(respuesta, "Aura")
        self.assertNotContains(respuesta, "Pedro Páramo")

    def test_precio_maximo_invalido_se_ignora(self):
        respuesta = self.buscar("paramo", max="abc")
        self.assertContains(respuesta, "Pedro Páramo")
        self.assertIsNone(respuesta.context["precio_maximo"])


class PruebasPaginacionBusqueda(TestCase):
    @classmethod
    def setUpTestData(cls):
        for numero in range(1, 13):
            Libro.objects.create(
                titulo=f"Novela {numero:02d}", autor="Autora de Prueba", precio="100.00"
            )
        cls.url = reverse("busqueda")

    def test_primera_pagina_conserva_la_consulta(self):
        respuesta = self.client.get(self.url, {"q": "novela"})
        self.assertEqual(len(respuesta.context["libros"]), 10)
        self.assertContains(respuesta, "?q=novela&page=2")

    def test_segunda_pagina(self):
        respuesta = self.client.get(self.url, {"q": "novela", "max": "150", "page": 2})
        self.assertEqual(len(respuesta.context["libros"]), 2)
        self.assertContains(respuesta, "Novela 12")
        self.assertNotContains(respuesta, "Novela 01")
        self.assertContains(respuesta, "?q=novela&amp;max=150&page=1")



class PruebasRendimiento(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.libro = Libro.objects.create(
            titulo="Pedro Páramo", autor="Juan Rulfo", precio="189.00"
        )
        for n in range(5):
            lector = get_user_model().objects.create_user(
                username=f"lector{n}",
                email=f"lector{n}@ejemplo.mx",
                password="Clave-segura-2026",
            )
            Resena.objects.create(
                libro=cls.libro, autor=lector, calificacion=4, comentario="Muy bueno."
            )

    def setUp(self):
        cache.clear()

    def test_detalle_con_consultas_fijas(self):
        with self.assertNumQueries(3):
            respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertContains(respuesta, "lector4")

    def test_lista_con_promedio_en_una_consulta(self):
        with self.assertNumQueries(1):
            respuesta = self.client.get(reverse("lista_libros"))
        self.assertContains(respuesta, "★ 4.0")

    def test_la_lista_sale_de_la_cache(self):
        self.client.get(reverse("lista_libros"))
        Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        with self.assertNumQueries(0):
            respuesta = self.client.get(reverse("lista_libros"))
        self.assertNotContains(respuesta, "Aura")
        cache.clear()
        self.assertContains(self.client.get(reverse("lista_libros")), "Aura")

    def test_busqueda_con_estrellas_en_consultas_fijas(self):
        # Una consulta cuenta los resultados (paginación) y otra los trae con su promedio
        with self.assertNumQueries(2):
            respuesta = self.client.get(reverse("busqueda"), {"q": "paramo"})
        self.assertContains(respuesta, "★ 4.0")

    def test_libro_nuevo_limpia_la_cache_de_la_lista(self):
        self.client.get(reverse("lista_libros"))
        empleada = get_user_model().objects.create_user(
            username="empleada", email="empleada@ejemplo.mx", password="Clave-segura-2026"
        )
        empleada.user_permissions.add(Permission.objects.get(codename="add_libro"))
        self.client.force_login(empleada)
        self.client.post(
            reverse("nuevo_libro"),
            {"titulo": "Aura", "autor": "Carlos Fuentes", "precio": "159.00"},
        )
        self.assertContains(self.client.get(reverse("lista_libros")), "Aura")

    def test_resena_nueva_limpia_la_cache_de_la_lista(self):
        self.assertContains(self.client.get(reverse("lista_libros")), "★ 4.0")
        nuevo = get_user_model().objects.create_user(
            username="nuevo", email="nuevo@ejemplo.mx", password="Clave-segura-2026"
        )
        self.client.force_login(nuevo)
        self.client.post(
            reverse("nueva_resena", args=[self.libro.pk]),
            {"calificacion": "1", "comentario": "No me gustó."},
        )
        self.assertContains(self.client.get(reverse("lista_libros")), "★ 3.5")
