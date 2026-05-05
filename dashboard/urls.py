from django.urls import path
from .views import inicio
from ventas.views import lista_clientes, crear_cliente, editar_cliente

app_name = "dashboard"

urlpatterns = [
    path("", inicio, name="inicio"),
    path("clientes/", lista_clientes, name="clientes"),
    path("clientes/crear/", crear_cliente, name="crear_cliente"),
    path("clientes/<int:pk>/editar/", editar_cliente, name="editar_cliente"),
]