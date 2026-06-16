"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.contrib.staticfiles.urls import staticfiles_urlpatterns

from inventario.views import (
    lista_compras,
    crear_compra,
    editar_compra,
    registrar_stock_compra,
    reversar_stock_compra,
)
from ventas.views import lista_clientes, crear_cliente, editar_cliente

urlpatterns = [
    #path("", lambda request: redirect("/dashboard/")),
    path("admin/", admin.site.urls),
    path("dashboard/", include("dashboard.urls")),
    path("inventario/", include("inventario.urls")),
    path("gastos/", include("finanzas.urls")),
    path("compras/", lista_compras, name="compras"),
    path("pedidos/", include("ventas.urls")),
    path("productos/", include("productos.urls")),
    path("compras/crear/", crear_compra, name="crear_compra"),
    path("clientes/", lista_clientes, name="clientes"),
    path("clientes/crear/", crear_cliente, name="crear_cliente"),
    path("clientes/<int:pk>/editar/", editar_cliente, name="editar_cliente"),
    path("compras/<int:pk>/editar/", editar_compra, name="editar_compra"),
    path("compras/<int:pk>/registrar-stock/", registrar_stock_compra, name="registrar_stock_compra"),
    path("reportes/", include("reportes.urls")),
    path("compras/<int:pk>/reversar-stock/", reversar_stock_compra, name="reversar_stock_compra"),
    path("", include("produccion.urls")),
    path("", include("tienda.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += staticfiles_urlpatterns()