from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProductoForm
from .models import Categoria, Producto


def obtener_decimal_seguro(valor):
    if valor is None:
        return Decimal("0")

    try:
        return Decimal(valor)
    except Exception:
        return Decimal("0")


def obtener_stock_producto(producto):
    for campo in ["stock_actual", "stock", "cantidad", "existencia"]:
        if hasattr(producto, campo):
            valor = getattr(producto, campo)
            return obtener_decimal_seguro(valor)

    return Decimal("0")


def obtener_precio_producto(producto):
    for campo in ["precio", "precio_venta", "valor"]:
        if hasattr(producto, campo):
            valor = getattr(producto, campo)
            return obtener_decimal_seguro(valor)

    return Decimal("0")


@staff_member_required
def lista_productos(request):
    busqueda = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    estado = request.GET.get("estado", "").strip()

    productos = Producto.objects.all().order_by("nombre")

    campos_producto = {field.name for field in Producto._meta.fields}

    if busqueda and "nombre" in campos_producto:
        productos = productos.filter(nombre__icontains=busqueda)

    if categoria and "categoria" in campos_producto:
        productos = productos.filter(categoria_id=categoria)

    if estado == "activo" and "activo" in campos_producto:
        productos = productos.filter(activo=True)
    elif estado == "inactivo" and "activo" in campos_producto:
        productos = productos.filter(activo=False)

    categorias = Categoria.objects.all().order_by("nombre")

    total_productos = Producto.objects.count()

    productos_activos = 0
    productos_inactivos = 0
    valor_catalogo = Decimal("0")

    for producto in Producto.objects.all():
        activo = getattr(producto, "activo", True)

        if activo:
            productos_activos += 1
        else:
            productos_inactivos += 1

        precio = obtener_precio_producto(producto)
        stock = obtener_stock_producto(producto)

        if stock > 0:
            valor_catalogo += precio * stock

    contexto = {
        "productos": productos,
        "categorias": categorias,
        "busqueda": busqueda,
        "categoria_seleccionada": categoria,
        "estado_seleccionado": estado,
        "total_productos": total_productos,
        "productos_activos": productos_activos,
        "productos_inactivos": productos_inactivos,
        "valor_catalogo": valor_catalogo,
    }

    return render(request, "productos/lista_productos.html", contexto)


@staff_member_required
def crear_producto(request):
    if request.method == "POST":
        form = ProductoForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect("productos:lista_productos")
    else:
        form = ProductoForm()

    contexto = {
        "form": form,
        "titulo": "Crear producto",
        "subtitulo": "Registra un nuevo producto para el catálogo de Pasky Home",
        "boton": "Guardar producto",
    }

    return render(request, "productos/form_producto.html", contexto)


@staff_member_required
def editar_producto(request, pk):
    producto = get_object_or_404(Producto, pk=pk)

    if request.method == "POST":
        form = ProductoForm(request.POST, request.FILES, instance=producto)

        if form.is_valid():
            form.save()
            return redirect("productos:lista_productos")
    else:
        form = ProductoForm(instance=producto)

    contexto = {
        "form": form,
        "producto": producto,
        "titulo": "Editar producto",
        "subtitulo": f"Actualiza la información de {producto}",
        "boton": "Guardar cambios",
        "cancelar_url": "/productos/",
        "admin_url": "/admin/productos/producto/",
    }

    return render(request, "productos/form_producto.html", contexto)