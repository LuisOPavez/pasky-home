from django.urls import path
from .views import inicio

app_name = "dashboard"

urlpatterns = [
    path("", inicio, name="inicio"),
]