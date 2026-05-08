from django.urls import path
from .views import inicio_reportes

app_name = "reportes"

urlpatterns = [
    path("", inicio_reportes, name="inicio_reportes"),
]