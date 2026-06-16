from django.contrib import admin

from .models import (
    CategoriaInsumo,
    Insumo,
    CompraInsumo,
    DetalleCompraInsumo,
    MovimientoInventario,
)
from .services import registrar_entrada_compra


@admin.register(CategoriaInsumo)
class CategoriaInsumoAdmin(admin.ModelAdmin):
    list_display = [
        "nombre",
        "tipo_uso_receta",
        "activa",
    ]
    list_filter = [
        "tipo_uso_receta",
        "activa",
    ]
    search_fields = [
        "nombre",
    ]


@admin.register(Insumo)
class InsumoAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "categoria_nombre",
        "tipo_uso_receta",
        "unidad_medida",
        "stock_actual",
        "stock_minimo",
        "costo_promedio",
        "requiere_reposicion",
        "activo",
    )
    list_filter = (
        "categoria_ref",
        "categoria_ref__tipo_uso_receta",
        "unidad_medida",
        "activo",
    )
    search_fields = (
        "nombre",
        "categoria_ref__nombre",
        "categoria",
    )
    readonly_fields = (
        "requiere_reposicion",
    )


class DetalleCompraInsumoInline(admin.TabularInline):
    model = DetalleCompraInsumo
    extra = 1
    readonly_fields = ("costo_total",)


@admin.register(CompraInsumo)
class CompraInsumoAdmin(admin.ModelAdmin):
    list_display = (
        "fecha",
        "proveedor",
        "total_compra",
        "stock_actualizado",
        "stock_reversado",
    )
    search_fields = (
        "proveedor",
    )
    list_filter = (
        "stock_actualizado",
        "stock_reversado",
        "fecha",
    )
    inlines = [
        DetalleCompraInsumoInline
    ]
    readonly_fields = (
        "total_compra",
        "stock_actualizado",
        "stock_reversado",
        "fecha_reversa",
        "motivo_reversa",
    )
    actions = [
        "registrar_entrada_inventario",
    ]

    @admin.action(description="Registrar entrada de insumos al inventario")
    def registrar_entrada_inventario(self, request, queryset):
        for compra in queryset:
            try:
                registrar_entrada_compra(compra)
                self.message_user(
                    request,
                    f"La compra #{compra.id} fue registrada en inventario correctamente."
                )
            except ValueError as error:
                self.message_user(request, str(error), level="error")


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
    list_filter = (
        "tipo_movimiento",
        "origen",
        "fecha",
        "insumo",
    )
    search_fields = (
        "insumo__nombre",
        "referencia",
        "observacion",
    )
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
