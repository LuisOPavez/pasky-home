from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ClienteForm, PedidoForm, DetallePedidoFormSet
from .models import Cliente, Pedido
from .selectors import (
    obtener_pedidos_filtrados,
    obtener_resumen_pedidos,
    obtener_totales_pedidos_filtrados,
    obtener_clientes_filtrados,
    obtener_resumen_clientes,
)
from .services import confirmar_y_descontar_stock_pedido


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

                    if "confirmar_stock" in request.POST:
                        pedido.confirmar_y_descontar_stock()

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
        "admin_url": "/admin/ventas/pedido/",
        "mensaje_error": mensaje_error,
    }

    return render(request, "ventas/form_pedido.html", contexto)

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
            return redirect("ventas:lista_clientes")
    else:
        form = ClienteForm()

    contexto = {
        "form": form,
        "titulo": "Crear cliente",
        "subtitulo": "Registra clientes para asociarlos a pedidos, entregas y compras personalizadas",
        "boton": "Guardar cliente",
        "cancelar_url": "/clientes/",
        "admin_url": "/admin/ventas/cliente/",
    }

    return render(request, "ventas/form_cliente.html", contexto)


@staff_member_required
def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)

    if request.method == "POST":
        form = ClienteForm(request.POST, instance=cliente)

        if form.is_valid():
            form.save()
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
        "admin_url": "/admin/ventas/cliente/",
    }

    return render(request, "ventas/form_cliente.html", contexto)

@staff_member_required
def editar_pedido(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    mensaje_error = None

    if request.method == "POST":
        form = PedidoForm(request.POST, instance=pedido)
        formset = DetallePedidoFormSet(request.POST, instance=pedido)

        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    pedido = form.save()
                    formset.save()

                    if "confirmar_stock" in request.POST and not pedido.stock_descontado:
                        pedido.confirmar_y_descontar_stock()

                return redirect("ventas:lista_pedidos")

            except ValueError as error:
                mensaje_error = str(error)
        else:
            mensaje_error = "Revisa los datos ingresados en el pedido y sus detalles."
    else:
        form = PedidoForm(instance=pedido)
        formset = DetallePedidoFormSet(instance=pedido)

    contexto = {
        "form": form,
        "formset": formset,
        "pedido": pedido,
        "titulo": f"Editar pedido #{pedido.id}",
        "subtitulo": f"Actualiza el pedido asociado a {pedido.cliente.nombre}",
        "boton": "Guardar cambios",
        "cancelar_url": "/pedidos/",
        "admin_url": "/admin/ventas/pedido/",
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