from django.urls import path
from .views import lista_productos, crear_producto, editar_producto

app_name = "productos"

urlpatterns = [
    path("", lista_productos, name="lista_productos"),
    path("crear/", crear_producto, name="crear_producto"),
    path("<int:pk>/editar/", editar_producto, name="editar_producto"),
]