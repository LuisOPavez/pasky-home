from django.urls import path
from .views import (
    lista_pedidos,
    crear_pedido,
    editar_pedido,
    confirmar_stock_pedido,
    lista_clientes,
    crear_cliente,
    editar_cliente,
)

app_name = "ventas"

urlpatterns = [
    path("", lista_pedidos, name="lista_pedidos"),
    path("crear/", crear_pedido, name="crear_pedido"),
    path("<int:pk>/editar/", editar_pedido, name="editar_pedido"),
    path("clientes/", lista_clientes, name="lista_clientes"),
    path("clientes/crear/", crear_cliente, name="crear_cliente"),
    path("clientes/<int:pk>/editar/", editar_cliente, name="editar_cliente"),
    path("<int:pk>/confirmar-stock/", confirmar_stock_pedido, name="confirmar_stock_pedido"),
]