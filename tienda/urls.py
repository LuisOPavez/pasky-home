from django.urls import path

from .views import inicio, catalogo, detalle_producto

app_name = "tienda"

urlpatterns = [
    path("", inicio, name="inicio"),
    path("catalogo/", catalogo, name="catalogo"),
    path("catalogo/<int:pk>/", detalle_producto, name="detalle_producto"),
]