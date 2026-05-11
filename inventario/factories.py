from .models import MovimientoInventario


def crear_movimiento_inventario(
    *,
    insumo,
    tipo_movimiento,
    origen,
    cantidad,
    costo_unitario,
    referencia=None,
    observacion=None,
):
    return MovimientoInventario.objects.create(
        insumo=insumo,
        tipo_movimiento=tipo_movimiento,
        origen=origen,
        cantidad=cantidad,
        costo_unitario=costo_unitario,
        referencia=referencia,
        observacion=observacion,
    )