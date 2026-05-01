from django.contrib import admin
from .models import Categoria, Aroma, Color, Producto


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activa")
    search_fields = ("nombre",)
    list_filter = ("activa",)


@admin.register(Aroma)
class AromaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo")
    search_fields = ("nombre",)
    list_filter = ("activo",)


@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "codigo_hex", "activo")
    search_fields = ("nombre",)
    list_filter = ("activo",)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "categoria",
        "tipo",
        "precio",
        "costo_estimado",
        "stock_actual",
        "stock_minimo",
        "permite_personalizacion",
        "activo",
        "requiere_reposicion",
    )
    search_fields = ("nombre", "descripcion")
    list_filter = (
        "categoria",
        "tipo",
        "activo",
        "permite_personalizacion",
    )
    filter_horizontal = ("aromas_disponibles", "colores_disponibles")
    readonly_fields = ("creado", "actualizado", "margen_estimado", "requiere_reposicion")