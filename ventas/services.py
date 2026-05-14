from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from django.db.models import Q

from inventario.factories import crear_movimiento_inventario
from inventario.models import Insumo


CATEGORIAS_AROMA = [
    "Aroma",
    "Arona",
    "Esencia",
    "Escencia",
]

CATEGORIAS_COLOR = [
    "Colorante",
    "Color",
]


def _normalizar_texto(valor):
    return (valor or "").strip()


def _buscar_insumo_por_nombre_y_categoria(nombre, categorias):
    nombre = _normalizar_texto(nombre)

    if not nombre:
        return None

    filtro_categoria = Q()

    for categoria in categorias:
        filtro_categoria |= Q(categoria__iexact=categoria)

    return (
        Insumo.objects
        .filter(activo=True)
        .filter(filtro_categoria)
        .filter(nombre__iexact=nombre)
        .first()
    )


def _obtener_seleccion_variable(detalle_pedido, parte, tipo_seleccion):
    seleccion = (
        detalle_pedido.selecciones
        .select_related("insumo", "parte_receta")
        .filter(
            parte_receta=parte,
            tipo_seleccion=tipo_seleccion,
        )
        .first()
    )

    if seleccion:
        return seleccion.insumo

    return None


def _resolver_insumo_variable(detalle_pedido, parte, tipo_componente):
    if tipo_componente == "AROMA_VARIABLE":
        insumo = _obtener_seleccion_variable(
            detalle_pedido=detalle_pedido,
            parte=parte,
            tipo_seleccion="AROMA",
        )

        if insumo:
            return insumo

        return _buscar_insumo_por_nombre_y_categoria(
            detalle_pedido.aroma_seleccionado,
            CATEGORIAS_AROMA,
        )

    if tipo_componente == "COLOR_VARIABLE":
        insumo = _obtener_seleccion_variable(
            detalle_pedido=detalle_pedido,
            parte=parte,
            tipo_seleccion="COLOR",
        )

        if insumo:
            return insumo

        return _buscar_insumo_por_nombre_y_categoria(
            detalle_pedido.color_seleccionado,
            CATEGORIAS_COLOR,
        )

    return None


def _obtener_insumo_componente(detalle_pedido, parte, componente):
    if componente.tipo_componente in ["FIJO", "CERA"]:
        if not componente.insumo:
            raise ValueError(
                f"La parte '{parte.nombre}' tiene un componente "
                f"'{componente.get_tipo_componente_display()}' sin insumo configurado."
            )

        return componente.insumo

    if componente.tipo_componente in ["AROMA_VARIABLE", "COLOR_VARIABLE"]:
        insumo = _resolver_insumo_variable(
            detalle_pedido=detalle_pedido,
            parte=parte,
            tipo_componente=componente.tipo_componente,
        )

        if not insumo:
            if componente.tipo_componente == "AROMA_VARIABLE":
                raise ValueError(
                    f"El producto '{detalle_pedido.producto.nombre}' requiere seleccionar un aroma "
                    f"para la parte '{parte.nombre}'."
                )

            if componente.tipo_componente == "COLOR_VARIABLE":
                raise ValueError(
                    f"El producto '{detalle_pedido.producto.nombre}' requiere seleccionar un color "
                    f"para la parte '{parte.nombre}'."
                )

        return insumo

    raise ValueError(
        f"Tipo de componente no reconocido: {componente.tipo_componente}."
    )


def _calcular_cantidad_requerida(detalle_pedido, parte, componente):
    cantidad_producto = Decimal(detalle_pedido.cantidad or 0)
    cantidad_componente = componente.cantidad or Decimal("0")
    cantidad_piezas = parte.cantidad_piezas or Decimal("1")

    if componente.multiplicar_por_piezas:
        return cantidad_producto * cantidad_piezas * cantidad_componente

    return cantidad_producto * cantidad_componente


def _obtener_lineas_consumo_pedido(pedido):
    if pedido.stock_descontado:
        raise ValueError("Este pedido ya descontó stock anteriormente.")

    if pedido.estado_pedido == "CANCELADO":
        raise ValueError("No se puede descontar stock de un pedido cancelado.")

    detalles_pedido = (
        pedido.detalles
        .select_related("producto")
        .prefetch_related(
            "producto__receta__partes__componentes__insumo",
            "selecciones__insumo",
            "selecciones__parte_receta",
        )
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

        if not receta.activa:
            raise ValueError(
                f"La receta del producto '{producto.nombre}' está inactiva."
            )

        partes = receta.partes.all()

        if not partes.exists():
            raise ValueError(
                f"La receta del producto '{producto.nombre}' no tiene partes configuradas."
            )

        for parte in partes:
            componentes = parte.componentes.select_related("insumo").all()

            if not componentes.exists():
                raise ValueError(
                    f"La parte '{parte.nombre}' del producto '{producto.nombre}' "
                    f"no tiene componentes configurados."
                )

            for componente in componentes:
                if not componente.obligatorio and componente.cantidad <= 0:
                    continue

                insumo = _obtener_insumo_componente(
                    detalle_pedido=detalle_pedido,
                    parte=parte,
                    componente=componente,
                )

                cantidad_requerida = _calcular_cantidad_requerida(
                    detalle_pedido=detalle_pedido,
                    parte=parte,
                    componente=componente,
                )

                if cantidad_requerida <= 0:
                    raise ValueError(
                        f"La receta del producto '{producto.nombre}' tiene una cantidad inválida "
                        f"en la parte '{parte.nombre}'."
                    )

                lineas_consumo.append({
                    "insumo_id": insumo.id,
                    "producto_nombre": producto.nombre,
                    "parte_nombre": parte.nombre,
                    "tipo_componente": componente.tipo_componente,
                    "cantidad_producto": detalle_pedido.cantidad,
                    "cantidad_piezas": parte.cantidad_piezas,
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
                f"Descuento por pedido. "
                f"Producto: {linea['producto_nombre']}. "
                f"Parte: {linea['parte_nombre']}. "
                f"Tipo componente: {linea['tipo_componente']}. "
                f"Cantidad producto: {linea['cantidad_producto']}. "
                f"Piezas parte: {linea['cantidad_piezas']}."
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