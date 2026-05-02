from django.contrib import admin
from .models import (
    Insumo,
    CompraInsumo,
    DetalleCompraInsumo,
    MovimientoInventario,
)


class DetalleCompraInsumoInline(admin.TabularInline):
    model = DetalleCompraInsumo
    extra = 1
    readonly_fields = ("costo_total",)


@admin.register(CompraInsumo)
class CompraInsumoAdmin(admin.ModelAdmin):
    list_display = ("fecha", "proveedor", "total_compra", "stock_actualizado")
    search_fields = ("proveedor",)
    list_filter = ("stock_actualizado", "fecha")
    inlines = [DetalleCompraInsumoInline]
    readonly_fields = ("total_compra", "stock_actualizado")
    actions = ["registrar_entrada_inventario"]

    @admin.action(description="Registrar entrada de insumos al inventario")
    def registrar_entrada_inventario(self, request, queryset):
        for compra in queryset:
            try:
                compra.registrar_entrada_inventario()
                self.message_user(
                    request,
                    f"La compra #{compra.id} fue registrada en inventario correctamente."
                )
            except ValueError as error:
                self.message_user(request, str(error), level="error")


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
    
@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = (
        "fecha",
        "insumo",
        "tipo_movimiento",
        "origen",
        "cantidad",
        "costo_unitario",
        "costo_total",
        "referencia",
    )
    list_filter = ("tipo_movimiento", "origen", "fecha", "insumo")
    search_fields = ("insumo__nombre", "referencia", "observacion")
    readonly_fields = (
        "fecha",
        "insumo",
        "tipo_movimiento",
        "origen",
        "cantidad",
        "costo_unitario",
        "costo_total",
        "referencia",
        "observacion",
    )