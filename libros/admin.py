from django.contrib import admin

from .models import Libro, Resena


class ResenaInline(admin.TabularInline):
    model = Resena
    extra = 0


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ["titulo", "autor", "precio"]
    inlines = [ResenaInline]
