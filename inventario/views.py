from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import F
from django.shortcuts import redirect, render

from .forms import InsumoForm
from .models import Insumo, CompraInsumo


@staff_member_required
def lista_insumos(request):
    busqueda = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    estado = request.GET.get("estado", "").strip()

    insumos = Insumo.objects.all().order_by("nombre")

    if busqueda:
        insumos = insumos.filter(nombre__icontains=busqueda)

    if categoria:
        insumos = insumos.filter(categoria=categoria)

    if estado == "critico":
        insumos = insumos.filter(stock_actual__lte=F("stock_minimo"))
    elif estado == "activo":
        insumos = insumos.filter(activo=True)
    elif estado == "inactivo":
        insumos = insumos.filter(activo=False)

    categorias = (
        Insumo.objects
        .exclude(categoria__isnull=True)
        .exclude(categoria="")
        .values_list("categoria", flat=True)
        .distinct()
        .order_by("categoria")
    )

    total_insumos = Insumo.objects.count()

    insumos_criticos = (
        Insumo.objects
        .filter(activo=True, stock_actual__lte=F("stock_minimo"))
        .count()
    )

    valor_inventario = Decimal("0")

    for insumo in Insumo.objects.filter(activo=True):
        stock = insumo.stock_actual or Decimal("0")
        costo = insumo.costo_promedio or Decimal("0")
        valor_inventario += stock * costo

    contexto = {
        "insumos": insumos,
        "busqueda": busqueda,
        "categoria_seleccionada": categoria,
        "estado_seleccionado": estado,
        "categorias": categorias,
        "total_insumos": total_insumos,
        "insumos_criticos": insumos_criticos,
        "valor_inventario": valor_inventario,
    }

    return render(request, "inventario/lista_insumos.html", contexto)

@staff_member_required
def lista_compras(request):
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "").strip()

    compras = CompraInsumo.objects.all().order_by("-fecha", "-id")

    if busqueda:
        compras = compras.filter(proveedor__icontains=busqueda)

    if estado == "actualizadas":
        compras = compras.filter(stock_actualizado=True)
    elif estado == "pendientes":
        compras = compras.filter(stock_actualizado=False)

    total_compras = CompraInsumo.objects.count()
    compras_pendientes = CompraInsumo.objects.filter(stock_actualizado=False).count()
    compras_actualizadas = CompraInsumo.objects.filter(stock_actualizado=True).count()

    total_comprado = Decimal("0")

    for compra in compras:
        total_comprado += compra.total_compra

    ultimas_compras = CompraInsumo.objects.order_by("-fecha", "-id")[:8]

    contexto = {
        "compras": compras,
        "busqueda": busqueda,
        "estado_seleccionado": estado,
        "total_compras": total_compras,
        "compras_pendientes": compras_pendientes,
        "compras_actualizadas": compras_actualizadas,
        "total_comprado": total_comprado,
        "ultimas_compras": ultimas_compras,
    }

    return render(request, "inventario/lista_compras.html", contexto)

@staff_member_required
def crear_insumo(request):
    if request.method == "POST":
        form = InsumoForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("inventario:lista_insumos")
    else:
        form = InsumoForm()

    contexto = {
        "form": form,
        "titulo": "Crear insumo",
        "subtitulo": "Registra materiales como cera, aromas, colorantes, mechas, bolsas, cajas o tarjetas",
        "boton": "Guardar insumo",
        "cancelar_url": "/inventario/",
        "admin_url": "/admin/inventario/insumo/",
    }

    return render(request, "inventario/form_insumo.html", contexto)