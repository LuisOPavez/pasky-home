from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import F, Sum
from django.shortcuts import render
from django.utils import timezone

from finanzas.models import GastoNegocio
from inventario.models import Insumo, MovimientoInventario
from ventas.models import Pedido, DetallePedido


@staff_member_required
def inicio_reportes(request):
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    fecha_inicio = request.GET.get("fecha_inicio") or inicio_mes.isoformat()
    fecha_fin = request.GET.get("fecha_fin") or hoy.isoformat()

    pedidos_periodo = Pedido.objects.filter(
        fecha__date__gte=fecha_inicio,
        fecha__date__lte=fecha_fin,
    )

    gastos_periodo = GastoNegocio.objects.filter(
        fecha__gte=fecha_inicio,
        fecha__lte=fecha_fin,
    )

    movimientos_periodo = MovimientoInventario.objects.filter(
        fecha__date__gte=fecha_inicio,
        fecha__date__lte=fecha_fin,
    )

    ventas_periodo = Decimal("0")
    ganancia_periodo = Decimal("0")

    for pedido in pedidos_periodo:
        ventas_periodo += pedido.total_pedido
        ganancia_periodo += pedido.ganancia_estimada

    gastos_total = (
        gastos_periodo
        .aggregate(total=Sum("monto"))
        .get("total")
        or Decimal("0")
    )

    utilidad_estimada = ganancia_periodo - gastos_total

    total_pedidos = pedidos_periodo.count()

    productos_mas_vendidos = (
        DetallePedido.objects
        .filter(pedido__fecha__date__gte=fecha_inicio, pedido__fecha__date__lte=fecha_fin)
        .values("producto__nombre")
        .annotate(total_vendido=Sum("cantidad"))
        .order_by("-total_vendido")[:10]
    )

    gastos_por_categoria = (
        gastos_periodo
        .values("categoria")
        .annotate(total=Sum("monto"))
        .order_by("-total")
    )

    insumos_mas_consumidos = (
        movimientos_periodo
        .filter(tipo_movimiento="SALIDA")
        .values("insumo__nombre")
        .annotate(total_consumido=Sum("cantidad"))
        .order_by("-total_consumido")[:10]
    )

    entradas_inventario = (
        movimientos_periodo
        .filter(tipo_movimiento="ENTRADA")
        .count()
    )

    salidas_inventario = (
        movimientos_periodo
        .filter(tipo_movimiento="SALIDA")
        .count()
    )

    stock_critico = (
        Insumo.objects
        .filter(activo=True, stock_actual__lte=F("stock_minimo"))
        .order_by("stock_actual")[:10]
    )

    pedidos_pendientes = (
        Pedido.objects
        .exclude(estado_pedido__in=["ENTREGADO", "CANCELADO"])
        .count()
    )

    pedidos_sin_stock = (
        Pedido.objects
        .filter(stock_descontado=False)
        .exclude(estado_pedido="CANCELADO")
        .count()
    )

    contexto = {
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "ventas_periodo": ventas_periodo,
        "ganancia_periodo": ganancia_periodo,
        "gastos_total": gastos_total,
        "utilidad_estimada": utilidad_estimada,
        "total_pedidos": total_pedidos,
        "productos_mas_vendidos": productos_mas_vendidos,
        "gastos_por_categoria": gastos_por_categoria,
        "insumos_mas_consumidos": insumos_mas_consumidos,
        "entradas_inventario": entradas_inventario,
        "salidas_inventario": salidas_inventario,
        "stock_critico": stock_critico,
        "pedidos_pendientes": pedidos_pendientes,
        "pedidos_sin_stock": pedidos_sin_stock,
    }

    return render(request, "reportes/inicio_reportes.html", contexto)