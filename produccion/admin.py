from django.contrib import admin
from .models import RecetaProducto, DetalleRecetaProducto


class DetalleRecetaProductoInline(admin.TabularInline):
    model = DetalleRecetaProducto
    extra = 1
    readonly_fields = ("costo_total",)


@admin.register(RecetaProducto)
class RecetaProductoAdmin(admin.ModelAdmin):
    list_display = (
        "producto",
        "nombre",
        "tiempo_fabricacion_min",
        "costo_materiales",
        "cantidad_fabricable",
        "activo",
    )
    search_fields = ("producto__nombre", "nombre")
    list_filter = ("activo",)
    inlines = [DetalleRecetaProductoInline]
    readonly_fields = ("costo_materiales", "cantidad_fabricable")