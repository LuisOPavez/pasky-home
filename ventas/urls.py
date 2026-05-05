from django.urls import path
from .views import lista_pedidos, crear_pedido

app_name = "ventas"

urlpatterns = [
    path("", lista_pedidos, name="lista_pedidos"),
    path("crear/", crear_pedido, name="crear_pedido"),
]