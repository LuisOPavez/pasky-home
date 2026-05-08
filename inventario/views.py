from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages

from .forms import InsumoForm, CompraInsumoForm, DetalleCompraInsumoFormSet
from .models import Insumo, CompraInsumo, MovimientoInventario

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

@staff_member_required
def crear_compra(request):
    mensaje_error = None

    if request.method == "POST":
        form = CompraInsumoForm(request.POST)
        formset = DetalleCompraInsumoFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    compra = form.save()
                    formset.instance = compra
                    formset.save()

                    if "registrar_stock" in request.POST:
                        compra.registrar_entrada_inventario()

                return redirect("/compras/")

            except ValueError as error:
                mensaje_error = str(error)
        else:
            mensaje_error = "Revisa los datos ingresados en la compra y sus detalles."
    else:
        form = CompraInsumoForm()
        formset = DetalleCompraInsumoFormSet()

    contexto = {
        "form": form,
        "formset": formset,
        "titulo": "Registrar compra de insumos",
        "subtitulo": "Registra compras de cera, aromas, colorantes, mechas, bolsas, cajas y otros materiales",
        "boton": "Guardar compra",
        "cancelar_url": "/compras/",
        "admin_url": "/admin/inventario/comprainsumo/",
        "mensaje_error": mensaje_error,
    }

    return render(request, "inventario/form_compra.html", contexto)

@staff_member_required
def editar_insumo(request, pk):
    insumo = get_object_or_404(Insumo, pk=pk)

    if request.method == "POST":
        form = InsumoForm(request.POST, instance=insumo)

        if form.is_valid():
            form.save()
            return redirect("inventario:lista_insumos")
    else:
        form = InsumoForm(instance=insumo)

    contexto = {
        "form": form,
        "insumo": insumo,
        "titulo": "Editar insumo",
        "subtitulo": f"Actualiza los datos de {insumo.nombre}",
        "boton": "Guardar cambios",
        "cancelar_url": "/inventario/",
        "admin_url": "/admin/inventario/insumo/",
    }

    return render(request, "inventario/form_insumo.html", contexto)

@staff_member_required
def lista_movimientos(request):
    busqueda = request.GET.get("q", "").strip()
    tipo = request.GET.get("tipo", "").strip()
    origen = request.GET.get("origen", "").strip()

    movimientos = (
        MovimientoInventario.objects
        .select_related("insumo")
        .all()
        .order_by("-fecha", "-id")
    )

    if busqueda:
        movimientos = movimientos.filter(insumo__nombre__icontains=busqueda)

    if tipo:
        movimientos = movimientos.filter(tipo_movimiento=tipo)

    if origen:
        movimientos = movimientos.filter(origen=origen)

    total_movimientos = MovimientoInventario.objects.count()
    total_entradas = MovimientoInventario.objects.filter(tipo_movimiento="ENTRADA").count()
    total_salidas = MovimientoInventario.objects.filter(tipo_movimiento="SALIDA").count()

    valor_movimientos_filtrados = Decimal("0")

    for movimiento in movimientos:
        cantidad = movimiento.cantidad or Decimal("0")
        costo = movimiento.costo_unitario or Decimal("0")
        valor_movimientos_filtrados += cantidad * costo

    tipos_movimiento = MovimientoInventario._meta.get_field("tipo_movimiento").choices
    origenes_movimiento = MovimientoInventario._meta.get_field("origen").choices

    contexto = {
        "movimientos": movimientos,
        "busqueda": busqueda,
        "tipo_seleccionado": tipo,
        "origen_seleccionado": origen,
        "total_movimientos": total_movimientos,
        "total_entradas": total_entradas,
        "total_salidas": total_salidas,
        "valor_movimientos_filtrados": valor_movimientos_filtrados,
        "tipos_movimiento": tipos_movimiento,
        "origenes_movimiento": origenes_movimiento,
    }

    return render(request, "inventario/lista_movimientos.html", contexto)

@staff_member_required
def editar_compra(request, pk):
    compra = get_object_or_404(CompraInsumo, pk=pk)
    mensaje_error = None

    if request.method == "POST":
        if compra.stock_actualizado:
            mensaje_error = (
                "Esta compra ya fue ingresada al inventario. "
                "Por seguridad, no se deben modificar cantidades ni costos desde esta vista, "
                "porque podría descuadrar el stock y el costo promedio."
            )
            form = CompraInsumoForm(instance=compra)
            formset = DetalleCompraInsumoFormSet(instance=compra)
        else:
            form = CompraInsumoForm(request.POST, instance=compra)
            formset = DetalleCompraInsumoFormSet(request.POST, instance=compra)

            if form.is_valid() and formset.is_valid():
                try:
                    with transaction.atomic():
                        compra = form.save()
                        formset.save()

                        if "registrar_stock" in request.POST:
                            compra.registrar_entrada_inventario()

                    return redirect("/compras/")

                except ValueError as error:
                    mensaje_error = str(error)
            else:
                mensaje_error = "Revisa los datos ingresados en la compra y sus detalles."
    else:
        form = CompraInsumoForm(instance=compra)
        formset = DetalleCompraInsumoFormSet(instance=compra)

    contexto = {
        "form": form,
        "formset": formset,
        "compra": compra,
        "titulo": f"Editar compra #{compra.id}",
        "subtitulo": "Actualiza una compra pendiente o revisa sus datos registrados",
        "boton": "Guardar cambios",
        "cancelar_url": "/compras/",
        "admin_url": "/admin/inventario/comprainsumo/",
        "mensaje_error": mensaje_error,
    }

    return render(request, "inventario/form_compra.html", contexto)


@staff_member_required
def registrar_stock_compra(request, pk):
    compra = get_object_or_404(CompraInsumo, pk=pk)

    if request.method != "POST":
        return redirect("/compras/")

    try:
        compra.registrar_entrada_inventario()
        messages.success(
            request,
            f"Compra #{compra.id} ingresada correctamente al inventario."
        )
    except ValueError as error:
        messages.error(
            request,
            f"Compra #{compra.id}: {error}"
        )

    return redirect("/compras/")

@staff_member_required
def reversar_stock_compra(request, pk):
    compra = get_object_or_404(CompraInsumo, pk=pk)

    if request.method != "POST":
        return redirect("/compras/")

    try:
        compra.reversar_entrada_inventario(
            motivo=f"Reversa visual de compra #{compra.id}"
        )
        messages.success(
            request,
            f"Compra #{compra.id} reversada correctamente. El stock fue descontado y el costo promedio recalculado."
        )
    except ValueError as error:
        messages.error(
            request,
            f"Compra #{compra.id}: {error}"
        )

    return redirect("/compras/")