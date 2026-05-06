from django.urls import path
from .views import lista_insumos, crear_insumo, editar_insumo,  lista_movimientos

app_name = "inventario"

urlpatterns = [
    path("", lista_insumos, name="lista_insumos"),
    path("crear/", crear_insumo, name="crear_insumo"),
    path("<int:pk>/editar/", editar_insumo, name="editar_insumo"),
    path("movimientos/", lista_movimientos, name="lista_movimientos"),
]