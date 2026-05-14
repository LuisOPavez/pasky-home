from django.urls import path

from .views import configurar_receta_producto, configurar_componentes_parte

app_name = "produccion"

urlpatterns = [
    path(
        "productos/<int:producto_id>/receta/",
        configurar_receta_producto,
        name="configurar_receta_producto",
    ),
    path(
        "partes/<int:parte_id>/componentes/",
        configurar_componentes_parte,
        name="configurar_componentes_parte",
    ),
]