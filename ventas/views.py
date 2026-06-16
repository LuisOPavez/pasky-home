from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ClienteForm, PedidoForm, DetallePedidoFormSet
from .models import Cliente, Pedido, SeleccionPersonalizacionPedido
from .selectors import (
    obtener_pedidos_filtrados,
    obtener_resumen_pedidos,
    obtener_totales_pedidos_filtrados,
    obtener_clientes_filtrados,
    obtener_resumen_clientes,
)
from .services import confirmar_y_descontar_stock_pedido


def guardar_selecciones_personalizacion(formset):
    """
    Guarda las selecciones reales de aroma y color por cada detalle de pedido.

    Por ahora funciona como selección global por línea de pedido:
    - Si el producto tiene varias partes de receta, aplica el mismo aroma/color a todas.
    - Más adelante se puede evolucionar a selección específica por parte.
    """
    for detalle_form in formset.forms:
        if not hasattr(detalle_form, "cleaned_data"):
            continue

        if not detalle_form.cleaned_data:
            continue

        if detalle_form.cleaned_data.get("DELETE"):
            continue

        detalle = detalle_form.instance

        if not detalle.pk or not detalle.producto_id:
            continue

        aroma = detalle_form.cleaned_data.get("aroma_insumo")
        color = detalle_form.cleaned_data.get("color_insumo")

        receta = getattr(detalle.producto, "receta", None)

        if not receta:
            continue

        partes = receta.partes.all()

        if aroma:
            for parte in partes:
                SeleccionPersonalizacionPedido.objects.update_or_create(
                    detalle_pedido=detalle,
                    parte_receta=parte,
                    tipo_seleccion="AROMA",
                    defaults={"insumo": aroma},
                )
        else:
            SeleccionPersonalizacionPedido.objects.filter(
                detalle_pedido=detalle,
                tipo_seleccion="AROMA",
            ).delete()

        if color:
            for parte in partes:
                SeleccionPersonalizacionPedido.objects.update_or_create(
                    detalle_pedido=detalle,
                    parte_receta=parte,
                    tipo_seleccion="COLOR",
                    defaults={"insumo": color},
                )
        else:
            SeleccionPersonalizacionPedido.objects.filter(
                detalle_pedido=detalle,
                tipo_seleccion="COLOR",
            ).delete()


def deshabilitar_detalles_pedido(formset):
    for detalle_form in formset.forms:
        for field in detalle_form.fields.values():
            field.disabled = True


@staff_member_required
def lista_pedidos(request):
    busqueda = request.GET.get("q", "").strip()
    estado_pedido = request.GET.get("estado_pedido", "").strip()
    estado_pago = request.GET.get("estado_pago", "").strip()
    stock = request.GET.get("stock", "").strip()

    pedidos = obtener_pedidos_filtrados(
        busqueda=busqueda,
        estado_pedido=estado_pedido,
        estado_pago=estado_pago,
        stock=stock,
    )

    resumen = obtener_resumen_pedidos()
    totales_filtrados = obtener_totales_pedidos_filtrados(pedidos=pedidos)

    contexto = {
        "pedidos": pedidos,
        "busqueda": busqueda,
        "estado_pedido_seleccionado": estado_pedido,
        "estado_pago_seleccionado": estado_pago,
        "stock_seleccionado": stock,
        "estados_pedido": Pedido.ESTADOS_PEDIDO,
        "estados_pago": Pedido.ESTADOS_PAGO,
        **resumen,
        **totales_filtrados,
    }

    return render(request, "ventas/lista_pedidos.html", contexto)


@staff_member_required
def crear_pedido(request):
    mensaje_error = None

    if request.method == "POST":
        form = PedidoForm(request.POST)
        formset = DetallePedidoFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    pedido = form.save()
                    formset.instance = pedido
                    formset.save()

                    guardar_selecciones_personalizacion(formset)

                    if "confirmar_stock" in request.POST:
                        confirmar_y_descontar_stock_pedido(pedido)

                messages.success(
                    request,
                    f"Pedido #{pedido.id} creado correctamente."
                )
                return redirect("ventas:lista_pedidos")

            except ValueError as error:
                mensaje_error = str(error)
        else:
            mensaje_error = "Revisa los datos ingresados en el pedido y sus detalles."
    else:
        form = PedidoForm()
        formset = DetallePedidoFormSet()

    contexto = {
        "form": form,
        "formset": formset,
        "titulo": "Crear pedido",
        "subtitulo": "Registra pedidos, productos, personalización, pago y despacho",
        "boton": "Guardar pedido",
        "cancelar_url": "/pedidos/",
        "mensaje_error": mensaje_error,
    }

    return render(request, "ventas/form_pedido.html", contexto)


@staff_member_required
def editar_pedido(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    mensaje_error = None

    if request.method == "POST":
        form = PedidoForm(request.POST, instance=pedido)

        if pedido.stock_descontado:
            formset = DetallePedidoFormSet(instance=pedido)
            deshabilitar_detalles_pedido(formset)

            if form.is_valid():
                form.save()
                messages.success(
                    request,
                    f"Pedido #{pedido.id} actualizado correctamente. "
                    "Los productos y cantidades no se modificaron porque el stock ya fue descontado."
                )
                return redirect("ventas:lista_pedidos")

            mensaje_error = "Revisa los datos generales del pedido."
        else:
            formset = DetallePedidoFormSet(request.POST, instance=pedido)

        if not pedido.stock_descontado and form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    pedido = form.save()
                    formset.save()

                    guardar_selecciones_personalizacion(formset)

                    if "confirmar_stock" in request.POST and not pedido.stock_descontado:
                        confirmar_y_descontar_stock_pedido(pedido)

                messages.success(
                    request,
                    f"Pedido #{pedido.id} actualizado correctamente."
                )
                return redirect("ventas:lista_pedidos")

            except ValueError as error:
                mensaje_error = str(error)
        elif not pedido.stock_descontado:
            mensaje_error = "Revisa los datos ingresados en el pedido y sus detalles."
    else:
        form = PedidoForm(instance=pedido)
        formset = DetallePedidoFormSet(instance=pedido)

        if pedido.stock_descontado:
            deshabilitar_detalles_pedido(formset)

    contexto = {
        "form": form,
        "formset": formset,
        "pedido": pedido,
        "titulo": f"Editar pedido #{pedido.id}",
        "subtitulo": f"Actualiza el pedido asociado a {pedido.cliente.nombre}",
        "boton": "Guardar cambios",
        "cancelar_url": "/pedidos/",
        "mensaje_error": mensaje_error,
    }

    return render(request, "ventas/form_pedido.html", contexto)


@staff_member_required
def confirmar_stock_pedido(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)

    if request.method != "POST":
        return redirect("ventas:lista_pedidos")

    try:
        confirmar_y_descontar_stock_pedido(pedido)
        messages.success(
            request,
            f"Pedido #{pedido.id} confirmado y stock descontado correctamente."
        )
    except ValueError as error:
        messages.error(
            request,
            f"Pedido #{pedido.id}: {error}"
        )

    return redirect("ventas:lista_pedidos")


@staff_member_required
def lista_clientes(request):
    busqueda = request.GET.get("q", "").strip()

    clientes = obtener_clientes_filtrados(busqueda=busqueda)
    resumen = obtener_resumen_clientes()

    contexto = {
        "clientes": clientes,
        "busqueda": busqueda,
        **resumen,
    }

    return render(request, "ventas/lista_clientes.html", contexto)


@staff_member_required
def crear_cliente(request):
    if request.method == "POST":
        form = ClienteForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Cliente creado correctamente.")
            return redirect("ventas:lista_clientes")
    else:
        form = ClienteForm()

    contexto = {
        "form": form,
        "titulo": "Crear cliente",
        "subtitulo": "Registra clientes para asociarlos a pedidos, entregas y compras personalizadas",
        "boton": "Guardar cliente",
        "cancelar_url": "/clientes/",
    }

    return render(request, "ventas/form_cliente.html", contexto)


@staff_member_required
def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)

    if request.method == "POST":
        form = ClienteForm(request.POST, instance=cliente)

        if form.is_valid():
            form.save()
            messages.success(request, "Cliente actualizado correctamente.")
            return redirect("ventas:lista_clientes")
    else:
        form = ClienteForm(instance=cliente)

    contexto = {
        "form": form,
        "cliente": cliente,
        "titulo": "Editar cliente",
        "subtitulo": f"Actualiza los datos de {cliente.nombre}",
        "boton": "Guardar cambios",
        "cancelar_url": "/clientes/",
    }

    return render(request, "ventas/form_cliente.html", contexto)
