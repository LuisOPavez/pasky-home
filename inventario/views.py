from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import InsumoForm, CompraInsumoForm, DetalleCompraInsumoFormSet
from .models import Insumo, CompraInsumo
from .services import registrar_entrada_compra, reversar_entrada_compra
from .selectors import (
    obtener_insumos_filtrados,
    obtener_categorias_insumos,
    obtener_resumen_inventario,
    obtener_compras_filtradas,
    obtener_resumen_compras,
    obtener_ultimas_compras,
    obtener_movimientos_filtrados,
    obtener_resumen_movimientos,
    obtener_choices_movimientos,
)


@staff_member_required
def lista_insumos(request):
    busqueda = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    estado = request.GET.get("estado", "").strip()

    insumos = obtener_insumos_filtrados(
        busqueda=busqueda,
        categoria=categoria,
        estado=estado,
    )

    resumen = obtener_resumen_inventario()

    contexto = {
        "insumos": insumos,
        "busqueda": busqueda,
        "categoria_seleccionada": categoria,
        "estado_seleccionado": estado,
        "categorias": obtener_categorias_insumos(),
        **resumen,
    }

    return render(request, "inventario/lista_insumos.html", contexto)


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
    }

    return render(request, "inventario/form_insumo.html", contexto)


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
    }

    return render(request, "inventario/form_insumo.html", contexto)


@staff_member_required
def lista_compras(request):
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "").strip()

    compras = obtener_compras_filtradas(
        busqueda=busqueda,
        estado=estado,
    )

    resumen = obtener_resumen_compras(compras=compras)

    contexto = {
        "compras": compras,
        "busqueda": busqueda,
        "estado_seleccionado": estado,
        "ultimas_compras": obtener_ultimas_compras(),
        **resumen,
    }

    return render(request, "inventario/lista_compras.html", contexto)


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
                        registrar_entrada_compra(compra)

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
        "mensaje_error": mensaje_error,
    }

    return render(request, "inventario/form_compra.html", contexto)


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
                            registrar_entrada_compra(compra)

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
        "mensaje_error": mensaje_error,
    }

    return render(request, "inventario/form_compra.html", contexto)


@staff_member_required
def registrar_stock_compra(request, pk):
    compra = get_object_or_404(CompraInsumo, pk=pk)

    if request.method != "POST":
        return redirect("/compras/")

    try:
        registrar_entrada_compra(compra)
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
        reversar_entrada_compra(
            compra,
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


@staff_member_required
def lista_movimientos(request):
    busqueda = request.GET.get("q", "").strip()
    tipo = request.GET.get("tipo", "").strip()
    origen = request.GET.get("origen", "").strip()

    movimientos = obtener_movimientos_filtrados(
        busqueda=busqueda,
        tipo=tipo,
        origen=origen,
    )

    resumen = obtener_resumen_movimientos(movimientos=movimientos)
    choices = obtener_choices_movimientos()

    contexto = {
        "movimientos": movimientos,
        "busqueda": busqueda,
        "tipo_seleccionado": tipo,
        "origen_seleccionado": origen,
        **resumen,
        **choices,
    }

    return render(request, "inventario/lista_movimientos.html", contexto)