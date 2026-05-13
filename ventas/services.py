from collections import defaultdict
from decimal import Decimal

from django.db import transaction

from inventario.factories import crear_movimiento_inventario
from inventario.models import Insumo


def _obtener_lineas_consumo_pedido(pedido):
    if pedido.stock_descontado:
        raise ValueError("Este pedido ya descontó stock anteriormente.")

    if pedido.estado_pedido == "CANCELADO":
        raise ValueError("No se puede descontar stock de un pedido cancelado.")

    detalles_pedido = (
        pedido.detalles
        .select_related("producto")
        .prefetch_related("producto__receta__detalles__insumo")
        .all()
    )

    if not detalles_pedido.exists():
        raise ValueError("El pedido no tiene productos para descontar.")

    lineas_consumo = []

    for detalle_pedido in detalles_pedido:
        producto = detalle_pedido.producto
        receta = getattr(producto, "receta", None)

        if not receta:
            raise ValueError(
                f"El producto '{producto.nombre}' no tiene receta configurada."
            )

        detalles_receta = receta.detalles.select_related("insumo").all()

        if not detalles_receta.exists():
            raise ValueError(
                f"La receta del producto '{producto.nombre}' no tiene insumos configurados."
            )

        for detalle_receta in detalles_receta:
            cantidad_producto = Decimal(detalle_pedido.cantidad or 0)
            cantidad_requerida = (
                detalle_receta.cantidad_requerida or Decimal("0")
            ) * cantidad_producto

            if cantidad_requerida <= 0:
                raise ValueError(
                    f"La receta del producto '{producto.nombre}' tiene una cantidad inválida "
                    f"para el insumo '{detalle_receta.insumo.nombre}'."
                )

            lineas_consumo.append({
                "insumo_id": detalle_receta.insumo_id,
                "producto_nombre": producto.nombre,
                "cantidad_producto": detalle_pedido.cantidad,
                "cantidad_requerida": cantidad_requerida,
            })

    return lineas_consumo


@transaction.atomic
def confirmar_y_descontar_stock_pedido(pedido):
    from .models import Pedido

    pedido = (
        Pedido.objects
        .select_for_update()
        .get(pk=pedido.pk)
    )

    lineas_consumo = _obtener_lineas_consumo_pedido(pedido)

    totales_por_insumo = defaultdict(lambda: Decimal("0"))

    for linea in lineas_consumo:
        totales_por_insumo[linea["insumo_id"]] += linea["cantidad_requerida"]

    insumos_bloqueados = {
        insumo.id: insumo
        for insumo in Insumo.objects.select_for_update().filter(
            id__in=totales_por_insumo.keys()
        )
    }

    for insumo_id, cantidad_total_requerida in totales_por_insumo.items():
        insumo = insumos_bloqueados.get(insumo_id)

        if not insumo:
            raise ValueError("Uno de los insumos de la receta ya no existe.")

        stock_actual = insumo.stock_actual or Decimal("0")

        if stock_actual < cantidad_total_requerida:
            raise ValueError(
                f"Stock insuficiente para '{insumo.nombre}'. "
                f"Disponible: {stock_actual}. "
                f"Requerido: {cantidad_total_requerida}."
            )

    for linea in lineas_consumo:
        insumo = insumos_bloqueados[linea["insumo_id"]]
        cantidad_requerida = linea["cantidad_requerida"]

        insumo.stock_actual = (insumo.stock_actual or Decimal("0")) - cantidad_requerida
        insumo.save(update_fields=["stock_actual", "actualizado"])

        crear_movimiento_inventario(
            insumo=insumo,
            tipo_movimiento="SALIDA",
            origen="PEDIDO",
            cantidad=cantidad_requerida,
            costo_unitario=insumo.costo_promedio,
            referencia=f"Pedido #{pedido.id} - {linea['producto_nombre']}",
            observacion=(
                f"Descuento automático por venta de "
                f"{linea['cantidad_producto']} unidad(es)."
            ),
        )

    pedido.estado_pedido = "CONFIRMADO"
    pedido.stock_descontado = True
    pedido.save(
        update_fields=[
            "estado_pedido",
            "stock_descontado",
            "actualizado",
        ]
    )

    return pedido