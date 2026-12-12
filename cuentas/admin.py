from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import FormularioCambioUsuario, FormularioCreacionUsuario
from .models import UsuarioPersonalizado


class UsuarioPersonalizadoAdmin(UserAdmin):
    add_form = FormularioCreacionUsuario
    form = FormularioCambioUsuario
    model = UsuarioPersonalizado
    list_display = ["email", "username", "fecha_nacimiento", "is_superuser"]
    fieldsets = UserAdmin.fieldsets + ((None, {"fields": ["fecha_nacimiento"]}),)
    add_fieldsets = (
        (
            None,
            {
                "classes": ["wide"],
                "fields": ["email", "username", "fecha_nacimiento", "password1", "password2"],
            },
        ),
    )


admin.site.register(UsuarioPersonalizado, UsuarioPersonalizadoAdmin)
