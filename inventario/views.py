from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import F
from django.shortcuts import render

from .models import Insumo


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