from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ClienteForm, PedidoForm, DetallePedidoFormSet
from .models import Cliente, Pedido


@staff_member_required
def lista_pedidos(request):
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    busqueda = request.GET.get("q", "").strip()
    estado_pedido = request.GET.get("estado_pedido", "").strip()
    estado_pago = request.GET.get("estado_pago", "").strip()
    stock = request.GET.get("stock", "").strip()

    pedidos = (
        Pedido.objects
        .select_related("cliente")
        .all()
        .order_by("-fecha", "-id")
    )

    if busqueda:
        pedidos = pedidos.filter(cliente__nombre__icontains=busqueda)

    if estado_pedido:
        pedidos = pedidos.filter(estado_pedido=estado_pedido)

    if estado_pago:
        pedidos = pedidos.filter(estado_pago=estado_pago)

    if stock == "descontado":
        pedidos = pedidos.filter(stock_descontado=True)
    elif stock == "pendiente":
        pedidos = pedidos.filter(stock_descontado=False)

    pedidos_mes = Pedido.objects.filter(fecha__date__gte=inicio_mes)

    ventas_mes = Decimal("0")
    ganancia_mes = Decimal("0")

    for pedido in pedidos_mes:
        ventas_mes += pedido.total_pedido
        ganancia_mes += pedido.ganancia_estimada

    total_pedidos = Pedido.objects.count()

    pedidos_pendientes = Pedido.objects.exclude(
        estado_pedido__in=["ENTREGADO", "CANCELADO"]
    ).count()

    pedidos_sin_descontar_stock = Pedido.objects.filter(
        stock_descontado=False
    ).exclude(
        estado_pedido="CANCELADO"
    ).count()

    total_filtrado = Decimal("0")
    ganancia_filtrada = Decimal("0")

    for pedido in pedidos:
        total_filtrado += pedido.total_pedido
        ganancia_filtrada += pedido.ganancia_estimada

    contexto = {
        "hoy": hoy,
        "inicio_mes": inicio_mes,
        "pedidos": pedidos,
        "busqueda": busqueda,
        "estado_pedido_seleccionado": estado_pedido,
        "estado_pago_seleccionado": estado_pago,
        "stock_seleccionado": stock,
        "estados_pedido": Pedido.ESTADOS_PEDIDO,
        "estados_pago": Pedido.ESTADOS_PAGO,
        "ventas_mes": ventas_mes,
        "ganancia_mes": ganancia_mes,
        "total_pedidos": total_pedidos,
        "pedidos_pendientes": pedidos_pendientes,
        "pedidos_sin_descontar_stock": pedidos_sin_descontar_stock,
        "total_filtrado": total_filtrado,
        "ganancia_filtrada": ganancia_filtrada,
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

    clientes = Cliente.objects.all().order_by("nombre")

    if busqueda:
        clientes = clientes.filter(nombre__icontains=busqueda)

    total_clientes = Cliente.objects.count()
    clientes_con_pedidos = Cliente.objects.filter(pedidos__isnull=False).distinct().count()
    clientes_sin_pedidos = total_clientes - clientes_con_pedidos

    contexto = {
        "clientes": clientes,
        "busqueda": busqueda,
        "total_clientes": total_clientes,
        "clientes_con_pedidos": clientes_con_pedidos,
        "clientes_sin_pedidos": clientes_sin_pedidos,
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
        pedido.confirmar_y_descontar_stock()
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