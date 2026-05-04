from django.urls import path
from .views import lista_gastos, crear_gasto

app_name = "finanzas"

urlpatterns = [
    path("", lista_gastos, name="lista_gastos"),
    path("crear/", crear_gasto, name="crear_gasto"),
]