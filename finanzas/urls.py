from django.urls import path
from .views import lista_gastos, crear_gasto, editar_gasto

app_name = "finanzas"

urlpatterns = [
    path("", lista_gastos, name="lista_gastos"),
    path("crear/", crear_gasto, name="crear_gasto"),
    path("<int:pk>/editar/", editar_gasto, name="editar_gasto"),
]