from django.urls import path
from .views import lista_pedidos

app_name = "ventas"

urlpatterns = [
    path("", lista_pedidos, name="lista_pedidos"),
]