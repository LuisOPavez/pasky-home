from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .factories import crear_movimiento_inventario
from .strategies import (
    calcular_costo_promedio_entrada,
    calcular_costo_promedio_reversa,
)


@transaction.atomic
def registrar_entrada_compra(compra):
    if compra.stock_actualizado:
        raise ValueError("Esta compra ya fue registrada en inventario.")

    if compra.stock_reversado:
        raise ValueError("No se puede ingresar una compra reversada.")

    if not compra.detalles.exists():
        raise ValueError("La compra no tiene detalles para ingresar al inventario.")

    for detalle in compra.detalles.select_related("insumo").all():
        insumo = detalle.insumo

        nuevo_costo_promedio = calcular_costo_promedio_entrada(
            stock_anterior=insumo.stock_actual or Decimal("0"),
            costo_anterior=insumo.costo_promedio or Decimal("0"),
            cantidad_entrada=detalle.cantidad,
            costo_unitario_entrada=detalle.costo_unitario,
        )

        insumo.stock_actual = (insumo.stock_actual or Decimal("0")) + detalle.cantidad
        insumo.costo_promedio = nuevo_costo_promedio
        insumo.save(update_fields=["stock_actual", "costo_promedio", "actualizado"])

        crear_movimiento_inventario(
            insumo=insumo,
            tipo_movimiento="ENTRADA",
            origen="COMPRA",
            cantidad=detalle.cantidad,
            costo_unitario=detalle.costo_unitario,
            referencia=f"Compra de insumo #{compra.id}",
            observacion=compra.observacion,
        )

    compra.stock_actualizado = True
    compra.save(update_fields=["stock_actualizado"])


@transaction.atomic
def reversar_entrada_compra(compra, motivo="Reversa manual de compra"):
    if not compra.stock_actualizado:
        raise ValueError("Esta compra aún no fue ingresada al inventario.")

    if compra.stock_reversado:
        raise ValueError("Esta compra ya fue reversada anteriormente.")

    if not compra.detalles.exists():
        raise ValueError("La compra no tiene detalles para reversar.")

    for detalle in compra.detalles.select_related("insumo").all():
        insumo = detalle.insumo

        if insumo.stock_actual < detalle.cantidad:
            raise ValueError(
                f"No se puede reversar '{insumo.nombre}'. "
                f"Stock actual: {insumo.stock_actual}. "
                f"Cantidad a reversar: {detalle.cantidad}."
            )

        nuevo_costo_promedio = calcular_costo_promedio_reversa(
            stock_actual=insumo.stock_actual,
            costo_promedio_actual=insumo.costo_promedio,
            cantidad_reversa=detalle.cantidad,
            costo_unitario_reversa=detalle.costo_unitario,
        )

        insumo.stock_actual -= detalle.cantidad
        insumo.costo_promedio = nuevo_costo_promedio
        insumo.save(update_fields=["stock_actual", "costo_promedio", "actualizado"])

        crear_movimiento_inventario(
            insumo=insumo,
            tipo_movimiento="SALIDA",
            origen="AJUSTE",
            cantidad=detalle.cantidad,
            costo_unitario=detalle.costo_unitario,
            referencia=f"Reversa compra de insumo #{compra.id}",
            observacion=motivo,
        )

    compra.stock_reversado = True
    compra.fecha_reversa = timezone.now()
    compra.motivo_reversa = motivo
    compra.save(update_fields=["stock_reversado", "fecha_reversa", "motivo_reversa"])