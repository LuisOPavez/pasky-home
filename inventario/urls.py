from django.urls import path
from .views import lista_insumos

app_name = "inventario"

urlpatterns = [
    path("", lista_insumos, name="lista_insumos"),
]
