from django.contrib import admin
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


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cliente",
        "fecha",
        "estado_pedido",
        "estado_pago",
        "metodo_pago",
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
    )
    inlines = [DetallePedidoInline]