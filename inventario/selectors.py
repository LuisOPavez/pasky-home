from decimal import Decimal

from django.db.models import F, Q

from .models import Insumo, CompraInsumo, MovimientoInventario


def obtener_insumos_filtrados(*, busqueda="", categoria="", estado=""):
    insumos = Insumo.objects.all().order_by("nombre")

    if busqueda:
        insumos = insumos.filter(nombre__icontains=busqueda)

    if categoria:
        insumos = insumos.filter(categoria=categoria)

    if estado == "critico":
        insumos = insumos.filter(stock_actual__lte=F("stock_minimo"))
    elif estado == "activo":
        insumos = insumos.filter(activo=True)
    elif estado == "inactivo":
        insumos = insumos.filter(activo=False)

    return insumos


def obtener_categorias_insumos():
    return (
        Insumo.objects
        .exclude(categoria__isnull=True)
        .exclude(categoria="")
        .values_list("categoria", flat=True)
        .distinct()
        .order_by("categoria")
    )


def obtener_resumen_inventario():
    total_insumos = Insumo.objects.count()

    insumos_criticos = (
        Insumo.objects
        .filter(activo=True, stock_actual__lte=F("stock_minimo"))
        .count()
    )

    valor_inventario = Decimal("0")

    for insumo in Insumo.objects.filter(activo=True):
        stock = insumo.stock_actual or Decimal("0")
        costo = insumo.costo_promedio or Decimal("0")
        valor_inventario += stock * costo

    return {
        "total_insumos": total_insumos,
        "insumos_criticos": insumos_criticos,
        "valor_inventario": valor_inventario,
    }


def obtener_compras_filtradas(*, busqueda="", estado=""):
    compras = CompraInsumo.objects.all().order_by("-fecha", "-id")

    if busqueda:
        compras = compras.filter(proveedor__icontains=busqueda)

    if estado == "actualizadas":
        compras = compras.filter(stock_actualizado=True, stock_reversado=False)
    elif estado == "pendientes":
        compras = compras.filter(stock_actualizado=False)
    elif estado == "reversadas":
        compras = compras.filter(stock_reversado=True)

    return compras


def obtener_resumen_compras(*, compras):
    total_compras = CompraInsumo.objects.count()

    compras_pendientes = (
        CompraInsumo.objects
        .filter(stock_actualizado=False)
        .count()
    )

    compras_actualizadas = (
        CompraInsumo.objects
        .filter(stock_actualizado=True, stock_reversado=False)
        .count()
    )

    compras_reversadas = (
        CompraInsumo.objects
        .filter(stock_reversado=True)
        .count()
    )

    total_comprado = Decimal("0")

    for compra in compras:
        total_comprado += compra.total_compra

    return {
        "total_compras": total_compras,
        "compras_pendientes": compras_pendientes,
        "compras_actualizadas": compras_actualizadas,
        "compras_reversadas": compras_reversadas,
        "total_comprado": total_comprado,
    }


def obtener_ultimas_compras(limite=8):
    return CompraInsumo.objects.order_by("-fecha", "-id")[:limite]


def obtener_movimientos_filtrados(*, busqueda="", tipo="", origen=""):
    movimientos = (
        MovimientoInventario.objects
        .select_related("insumo")
        .all()
        .order_by("-fecha", "-id")
    )

    if busqueda:
        movimientos = movimientos.filter(insumo__nombre__icontains=busqueda)

    if tipo:
        movimientos = movimientos.filter(tipo_movimiento=tipo)

    if origen:
        movimientos = movimientos.filter(origen=origen)

    return movimientos


def obtener_resumen_movimientos(*, movimientos):
    total_movimientos = MovimientoInventario.objects.count()

    total_entradas = (
        MovimientoInventario.objects
        .filter(tipo_movimiento="ENTRADA")
        .count()
    )

    total_salidas = (
        MovimientoInventario.objects
        .filter(tipo_movimiento="SALIDA")
        .count()
    )

    valor_movimientos_filtrados = Decimal("0")

    for movimiento in movimientos:
        cantidad = movimiento.cantidad or Decimal("0")
        costo = movimiento.costo_unitario or Decimal("0")
        valor_movimientos_filtrados += cantidad * costo

    return {
        "total_movimientos": total_movimientos,
        "total_entradas": total_entradas,
        "total_salidas": total_salidas,
        "valor_movimientos_filtrados": valor_movimientos_filtrados,
    }


def obtener_choices_movimientos():
    return {
        "tipos_movimiento": MovimientoInventario._meta.get_field("tipo_movimiento").choices,
        "origenes_movimiento": MovimientoInventario._meta.get_field("origen").choices,
    }
    
def obtener_insumos_activos_para_receta():
    return list(
        Insumo.objects
        .filter(activo=True)
        .select_related("categoria_ref")
        .values(
            "id",
            "nombre",
            "categoria",
            "categoria_ref__nombre",
            "categoria_ref__tipo_uso_receta",
        )
        .order_by("categoria_ref__nombre", "nombre")
    )


def obtener_insumos_por_tipo_uso(tipos_uso, categorias_texto_legacy=None):
    """
    Obtiene insumos activos usando la nueva categoría controlada.
    También mantiene compatibilidad con el campo antiguo categoria.
    """
    filtro = Q(categoria_ref__tipo_uso_receta__in=tipos_uso)

    if categorias_texto_legacy:
        for categoria in categorias_texto_legacy:
            filtro |= Q(categoria__iexact=categoria)

    return (
        Insumo.objects
        .filter(activo=True)
        .filter(filtro)
        .select_related("categoria_ref")
        .order_by("categoria_ref__nombre", "nombre")
    )


def obtener_aromas_activos():
    return obtener_insumos_por_tipo_uso(
        ["AROMA"],
        categorias_texto_legacy=[
            "Aroma",
            "Arona",
            "Esencia",
            "Escencia",
        ],
    )


def obtener_colores_activos():
    return obtener_insumos_por_tipo_uso(
        ["COLOR"],
        categorias_texto_legacy=[
            "Color",
            "Colorante",
        ],
    )


def obtener_ceras_activas():
    return obtener_insumos_por_tipo_uso(
        ["CERA"],
        categorias_texto_legacy=[
            "Cera",
            "Cera base",
            "Materia prima",
            "Materia Prima",
            "MMPP",
        ],
    )


def obtener_bases_difusor_activas():
    return obtener_insumos_por_tipo_uso(
        ["BASE_DIFUSOR"],
        categorias_texto_legacy=[
            "Base difusor",
            "Alcohol",
            "Alcohol perfumería",
            "Base aromática",
        ],
    )


def obtener_insumos_fijos_activos():
    return obtener_insumos_por_tipo_uso(
        [
            "FIJO",
            "ENVASE",
            "EMPAQUE",
            "ADORNO",
            "ETIQUETA",
            "ACCESORIO_AUTO",
            "OTRO",
        ],
        categorias_texto_legacy=[
            "Insumo",
            "Envase",
            "Empaque",
            "Mecha",
            "Pabilo",
            "Etiqueta",
            "Decoración",
            "Decoracion",
            "Maceta",
            "Adorno",
            "Varilla",
            "Clip auto",
        ],
    )    