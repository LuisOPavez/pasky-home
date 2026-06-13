from django.contrib import admin
from django.utils.html import format_html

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
        "imagen_miniatura",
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

    search_fields = (
        "nombre",
        "descripcion",
    )

    list_filter = (
        "categoria",
        "tipo",
        "activo",
        "permite_personalizacion",
    )

    filter_horizontal = (
        "aromas_disponibles",
        "colores_disponibles",
    )

    readonly_fields = (
        "imagen_preview",
        "creado",
        "actualizado",
        "margen_estimado",
        "requiere_reposicion",
    )

    fieldsets = (
        (
            "Información principal",
            {
                "fields": (
                    "nombre",
                    "descripcion",
                    "categoria",
                    "tipo",
                    "imagen",
                    "imagen_preview",
                    "activo",
                )
            },
        ),
        (
            "Precio y costo",
            {
                "fields": (
                    "precio",
                    "costo_estimado",
                    "margen_estimado",
                )
            },
        ),
        (
            "Stock",
            {
                "fields": (
                    "stock_actual",
                    "stock_minimo",
                    "requiere_reposicion",
                )
            },
        ),
        (
            "Personalización",
            {
                "fields": (
                    "permite_personalizacion",
                    "aromas_disponibles",
                    "colores_disponibles",
                )
            },
        ),
        (
            "Fechas",
            {
                "fields": (
                    "creado",
                    "actualizado",
                )
            },
        ),
    )

    @admin.display(description="Imagen")
    def imagen_miniatura(self, obj):
        if obj.imagen:
            return format_html(
                '<img src="{}" style="width: 55px; height: 55px; object-fit: cover; border-radius: 8px;" />',
                obj.imagen.url,
            )

        return "Sin imagen"

    @admin.display(description="Vista previa")
    def imagen_preview(self, obj):
        if obj.imagen:
            return format_html(
                '<img src="{}" style="max-width: 260px; max-height: 260px; object-fit: cover; border-radius: 14px;" />',
                obj.imagen.url,
            )

        return "Sin imagen cargada"