from django.contrib import admin
from .models import ParametroNegocio, GastoNegocio, CosteoProducto


@admin.register(ParametroNegocio)
class ParametroNegocioAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "valor_hora_trabajo",
        "porcentaje_comision_pago",
        "porcentaje_gastos_indirectos",
        "activo",
    )
    list_filter = ("activo",)


@admin.register(GastoNegocio)
class GastoNegocioAdmin(admin.ModelAdmin):
    list_display = (
        "fecha",
        "categoria",
        "descripcion",
        "monto",
        "medio_pago",
    )
    list_filter = ("categoria", "fecha")
    search_fields = ("descripcion", "observacion", "medio_pago")


@admin.register(CosteoProducto)
class CosteoProductoAdmin(admin.ModelAdmin):
    list_display = (
        "producto",
        "costo_materiales",
        "costo_mano_obra",
        "costo_total_estimado",
        "ganancia_estimada",
        "margen_estimado",
        "precio_sugerido",
        "activo",
    )
    readonly_fields = (
        "costo_materiales",
        "costo_mano_obra",
        "costo_base",
        "costo_comision_pago",
        "costo_gastos_indirectos",
        "costo_total_estimado",
        "ganancia_estimada",
        "margen_estimado",
        "precio_sugerido",
    )
    list_filter = ("activo",)
    search_fields = ("producto__nombre",)