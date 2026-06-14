from django.core.exceptions import FieldDoesNotExist
from django.db.models import Q

from productos.models import Producto


def modelo_tiene_campo(modelo, campo):
    return any(field.name == campo for field in modelo._meta.fields)


def obtener_campo_producto(campo):
    try:
        return Producto._meta.get_field(campo)
    except FieldDoesNotExist:
        return None


def obtener_productos_publicos():
    productos = Producto.objects.all()

    if modelo_tiene_campo(Producto, "categoria"):
        campo_categoria = obtener_campo_producto("categoria")

        if campo_categoria and campo_categoria.is_relation:
            productos = productos.select_related("categoria")

    prefetch_campos = []

    if modelo_tiene_campo(Producto, "aromas_disponibles"):
        prefetch_campos.append("aromas_disponibles")

    if modelo_tiene_campo(Producto, "colores_disponibles"):
        prefetch_campos.append("colores_disponibles")

    if prefetch_campos:
        productos = productos.prefetch_related(*prefetch_campos)

    if modelo_tiene_campo(Producto, "activo"):
        productos = productos.filter(activo=True)

    if modelo_tiene_campo(Producto, "disponible"):
        productos = productos.filter(disponible=True)

    if modelo_tiene_campo(Producto, "creado"):
        productos = productos.order_by("-creado")
    else:
        productos = productos.order_by("nombre")

    return productos


def obtener_productos_destacados(limite=8):
    productos = obtener_productos_publicos()

    if modelo_tiene_campo(Producto, "destacado"):
        productos = productos.filter(destacado=True)

    return productos[:limite]


def obtener_producto_publico(pk):
    return obtener_productos_publicos().filter(pk=pk).first()


def obtener_categorias_publicas():
    campo_categoria = obtener_campo_producto("categoria")

    if not campo_categoria:
        return []

    if campo_categoria.is_relation:
        modelo_categoria = campo_categoria.remote_field.model
        categorias = modelo_categoria.objects.all()

        if modelo_tiene_campo(modelo_categoria, "activa"):
            categorias = categorias.filter(activa=True)

        if modelo_tiene_campo(modelo_categoria, "activo"):
            categorias = categorias.filter(activo=True)

        return categorias.order_by("nombre")

    return (
        Producto.objects
        .exclude(categoria__isnull=True)
        .exclude(categoria="")
        .values_list("categoria", flat=True)
        .distinct()
        .order_by("categoria")
    )


def filtrar_productos_catalogo(*, productos, busqueda="", categoria=""):
    if busqueda:
        filtro_busqueda = Q(nombre__icontains=busqueda)

        if modelo_tiene_campo(Producto, "descripcion"):
            filtro_busqueda |= Q(descripcion__icontains=busqueda)

        productos = productos.filter(filtro_busqueda)

    if categoria and modelo_tiene_campo(Producto, "categoria"):
        campo_categoria = obtener_campo_producto("categoria")

        if campo_categoria and campo_categoria.is_relation:
            productos = productos.filter(categoria_id=categoria)
        else:
            productos = productos.filter(categoria=categoria)

    return productos