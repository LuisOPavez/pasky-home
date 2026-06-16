from django.contrib import admin, messages
from .models import Cliente, Pedido, DetallePedido


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "telefono",
        "correo",
        "region",
        "comuna",
    )
    search_fields = ("nombre", "telefono", "correo", "comuna")
    list_filter = ("region", "comuna")


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 1
    readonly_fields = (
        "subtotal",
        "costo_unitario_estimado",
        "costo_total_estimado",
        "ganancia_estimada",
    )

    def get_extra(self, request, obj=None, **kwargs):
        if obj and obj.stock_descontado:
            return 0

        return super().get_extra(request, obj, **kwargs)

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.stock_descontado:
            return [field.name for field in self.model._meta.fields] + [
                "subtotal",
                "costo_unitario_estimado",
                "costo_total_estimado",
                "ganancia_estimada",
            ]

        return super().get_readonly_fields(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and obj.stock_descontado:
            return False

        return super().has_delete_permission(request, obj)


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cliente",
        "fecha",
        "estado_pedido",
        "estado_pago",
        "metodo_pago",
        "stock_descontado",
        "total_productos",
        "total_pedido",
        "ganancia_estimada",
        "margen_estimado",
    )
    list_filter = (
        "estado_pedido",
        "estado_pago",
        "metodo_pago",
        "fecha",
        "region_envio",
        "comuna_envio",
    )
    search_fields = (
        "cliente__nombre",
        "cliente__telefono",
        "cliente__correo",
        "comuna_envio",
    )
    readonly_fields = (
        "total_productos",
        "total_pedido",
        "costo_estimado_productos",
        "ganancia_estimada",
        "margen_estimado",
        "stock_descontado",
    )
    inlines = [DetallePedidoInline]
    
    actions = ["confirmar_y_descontar_stock"]

    @admin.action(description="Confirmar pedido y descontar stock")
    def confirmar_y_descontar_stock(self, request, queryset):
        for pedido in queryset:
            try:
                pedido.confirmar_y_descontar_stock()
                self.message_user(
                    request,
                    f"Pedido #{pedido.id} confirmado y stock descontado correctamente.",
                    level=messages.SUCCESS
                )
            except ValueError as error:
                self.message_user(
                    request,
                    f"Pedido #{pedido.id}: {error}",
                    level=messages.ERROR
                )
            except Exception as error:
                self.message_user(
                    request,
                    f"Pedido #{pedido.id}: ocurrió un error inesperado: {error}",
                    level=messages.ERROR
                )
