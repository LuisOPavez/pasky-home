from urllib.parse import quote

from django.conf import settings
from django.http import Http404
from django.shortcuts import render

from .selectors import (
    obtener_productos_publicos,
    obtener_productos_destacados,
    obtener_producto_publico,
    obtener_categorias_publicas,
    filtrar_productos_catalogo,
)


def _obtener_whatsapp_url(mensaje):
    numero = getattr(settings, "PASKY_WHATSAPP_NUMBER", "")

    if not numero:
        return ""

    numero_limpio = "".join(
        caracter for caracter in str(numero) if caracter.isdigit()
    )

    if not numero_limpio:
        return ""

    return f"https://wa.me/{numero_limpio}?text={quote(mensaje)}"


def _obtener_precio_producto(producto):
    """
    Obtiene el precio del producto usando el campo real del modelo.
    En Pasky Home actualmente el campo es precio.
    """
    precio = getattr(producto, "precio", None)

    if precio:
        return precio

    return getattr(producto, "precio_venta", None)


def _formatear_precio(precio):
    if not precio:
        return ""

    try:
        precio_entero = int(precio)
        return f"${precio_entero:,}".replace(",", ".")
    except (TypeError, ValueError):
        return f"${precio}"


def inicio(request):
    productos_destacados = obtener_productos_destacados()

    contexto = {
        "productos_destacados": productos_destacados,
        "whatsapp_url": _obtener_whatsapp_url(
            "Hola Pasky Home, quisiera consultar por sus velas, difusores y regalos personalizados."
        ),
        "instagram_url": getattr(settings, "PASKY_INSTAGRAM_URL", ""),
    }

    return render(request, "tienda/inicio.html", contexto)


def catalogo(request):
    busqueda = request.GET.get("q", "").strip()[:80]
    categoria = request.GET.get("categoria", "").strip()[:50]

    productos = obtener_productos_publicos()
    productos = filtrar_productos_catalogo(
        productos=productos,
        busqueda=busqueda,
        categoria=categoria,
    )

    contexto = {
        "productos": productos,
        "categorias": obtener_categorias_publicas(),
        "busqueda": busqueda,
        "categoria_seleccionada": categoria,
        "whatsapp_url": _obtener_whatsapp_url(
            "Hola Pasky Home, quisiera consultar por el catálogo disponible."
        ),
        "instagram_url": getattr(settings, "PASKY_INSTAGRAM_URL", ""),
    }

    return render(request, "tienda/catalogo.html", contexto)


def detalle_producto(request, pk):
    producto = obtener_producto_publico(pk)

    if not producto:
        raise Http404("Producto no disponible.")

    precio = _obtener_precio_producto(producto)
    precio_texto = _formatear_precio(precio)

    mensaje = (
        f"Hola Pasky Home, quisiera consultar por el producto: {producto.nombre}."
    )

    if precio_texto:
        mensaje += f" Valor publicado: {precio_texto}."

    mensaje += (
        " Quisiera saber disponibilidad, aromas, colores y opciones de personalización."
    )

    contexto = {
        "producto": producto,
        "precio_texto": precio_texto,
        "whatsapp_url": _obtener_whatsapp_url(mensaje),
        "instagram_url": getattr(settings, "PASKY_INSTAGRAM_URL", ""),
    }

    return render(request, "tienda/detalle_producto.html", contexto)