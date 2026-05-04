from django.urls import path
from .views import lista_gastos

app_name = "finanzas"

urlpatterns = [
    path("", lista_gastos, name="lista_gastos"),
]