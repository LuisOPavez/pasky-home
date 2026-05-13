from decimal import Decimal

from django.utils import timezone

from .models import Cliente, Pedido


def obtener_pedidos_filtrados(
    *,
    busqueda="",
    estado_pedido="",
    estado_pago="",
    stock="",
):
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

    return pedidos


def obtener_resumen_pedidos():
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    pedidos_mes = Pedido.objects.filter(fecha__date__gte=inicio_mes)

    ventas_mes = Decimal("0")
    ganancia_mes = Decimal("0")

    for pedido in pedidos_mes:
        ventas_mes += pedido.total_pedido
        ganancia_mes += pedido.ganancia_estimada

    total_pedidos = Pedido.objects.count()

    pedidos_pendientes = (
        Pedido.objects
        .exclude(estado_pedido__in=["ENTREGADO", "CANCELADO"])
        .count()
    )

    pedidos_sin_descontar_stock = (
        Pedido.objects
        .filter(stock_descontado=False)
        .exclude(estado_pedido="CANCELADO")
        .count()
    )

    return {
        "hoy": hoy,
        "inicio_mes": inicio_mes,
        "ventas_mes": ventas_mes,
        "ganancia_mes": ganancia_mes,
        "total_pedidos": total_pedidos,
        "pedidos_pendientes": pedidos_pendientes,
        "pedidos_sin_descontar_stock": pedidos_sin_descontar_stock,
    }


def obtener_totales_pedidos_filtrados(*, pedidos):
    total_filtrado = Decimal("0")
    ganancia_filtrada = Decimal("0")

    for pedido in pedidos:
        total_filtrado += pedido.total_pedido
        ganancia_filtrada += pedido.ganancia_estimada

    return {
        "total_filtrado": total_filtrado,
        "ganancia_filtrada": ganancia_filtrada,
    }


def obtener_clientes_filtrados(*, busqueda=""):
    clientes = Cliente.objects.all().order_by("nombre")

    if busqueda:
        clientes = clientes.filter(nombre__icontains=busqueda)

    return clientes


def obtener_resumen_clientes():
    total_clientes = Cliente.objects.count()

    clientes_con_pedidos = (
        Cliente.objects
        .filter(pedidos__isnull=False)
        .distinct()
        .count()
    )

    clientes_sin_pedidos = total_clientes - clientes_con_pedidos

    return {
        "total_clientes": total_clientes,
        "clientes_con_pedidos": clientes_con_pedidos,
        "clientes_sin_pedidos": clientes_sin_pedidos,
    }