from django.contrib import admin
from .models import Insumo, CompraInsumo, DetalleCompraInsumo


class DetalleCompraInsumoInline(admin.TabularInline):
    model = DetalleCompraInsumo
    extra = 1
    readonly_fields = ("costo_total",)


@admin.register(CompraInsumo)
class CompraInsumoAdmin(admin.ModelAdmin):
    list_display = ("fecha", "proveedor", "total_compra")
    search_fields = ("proveedor",)
    inlines = [DetalleCompraInsumoInline]


@admin.register(Insumo)
class InsumoAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "categoria",
        "unidad_medida",
        "stock_actual",
        "stock_minimo",
        "costo_promedio",
        "requiere_reposicion",
        "activo",
    )
    list_filter = ("categoria", "unidad_medida", "activo")
    search_fields = ("nombre",)
    readonly_fields = ("requiere_reposicion",)