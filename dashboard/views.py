from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import F, Sum
from django.shortcuts import render
from django.utils import timezone

from finanzas.models import GastoNegocio
from inventario.models import Insumo, MovimientoInventario
from ventas.models import Pedido, DetallePedido


@staff_member_required
def inicio(request):
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    pedidos_mes = Pedido.objects.filter(fecha__date__gte=inicio_mes)

    ventas_mes = Decimal("0")
    ganancia_mes = Decimal("0")

    for pedido in pedidos_mes:
        ventas_mes += pedido.total_pedido
        ganancia_mes += pedido.ganancia_estimada

    gastos_mes = (
        GastoNegocio.objects
        .filter(fecha__gte=inicio_mes)
        .aggregate(total=Sum("monto"))
        .get("total")
        or Decimal("0")
    )

    utilidad_estimada = ganancia_mes - gastos_mes

    pedidos_pendientes = Pedido.objects.exclude(
        estado_pedido__in=["ENTREGADO", "CANCELADO"]
    ).count()

    pedidos_confirmados = Pedido.objects.filter(
        estado_pedido="CONFIRMADO"
    ).count()

    pedidos_sin_descontar_stock = Pedido.objects.filter(
        stock_descontado=False
    ).exclude(
        estado_pedido__in=["CANCELADO"]
    ).count()

    stock_critico = (
        Insumo.objects
        .filter(activo=True, stock_actual__lte=F("stock_minimo"))
        .order_by("stock_actual")[:10]
    )

    ultimos_movimientos = (
        MovimientoInventario.objects
        .select_related("insumo")
        .order_by("-fecha")[:10]
    )

    productos_mas_vendidos = (
        DetallePedido.objects
        .filter(pedido__fecha__date__gte=inicio_mes)
        .values("producto__nombre")
        .annotate(total_vendido=Sum("cantidad"))
        .order_by("-total_vendido")[:5]
    )

    contexto = {
        "hoy": hoy,
        "inicio_mes": inicio_mes,
        "ventas_mes": ventas_mes,
        "ganancia_mes": ganancia_mes,
        "gastos_mes": gastos_mes,
        "utilidad_estimada": utilidad_estimada,
        "pedidos_pendientes": pedidos_pendientes,
        "pedidos_confirmados": pedidos_confirmados,
        "pedidos_sin_descontar_stock": pedidos_sin_descontar_stock,
        "stock_critico": stock_critico,
        "ultimos_movimientos": ultimos_movimientos,
        "productos_mas_vendidos": productos_mas_vendidos,
    }

    return render(request, "dashboard/inicio.html", contexto)

# Create your views here.
