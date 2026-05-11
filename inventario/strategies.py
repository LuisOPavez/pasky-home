from decimal import Decimal


def calcular_costo_promedio_entrada(
    *,
    stock_anterior,
    costo_anterior,
    cantidad_entrada,
    costo_unitario_entrada,
):
    stock_anterior = stock_anterior or Decimal("0")
    costo_anterior = costo_anterior or Decimal("0")
    cantidad_entrada = cantidad_entrada or Decimal("0")
    costo_unitario_entrada = costo_unitario_entrada or Decimal("0")

    nuevo_stock = stock_anterior + cantidad_entrada

    if nuevo_stock <= 0:
        return Decimal("0")

    costo_total_anterior = stock_anterior * costo_anterior
    costo_total_entrada = cantidad_entrada * costo_unitario_entrada

    return (costo_total_anterior + costo_total_entrada) / nuevo_stock


def calcular_costo_promedio_reversa(
    *,
    stock_actual,
    costo_promedio_actual,
    cantidad_reversa,
    costo_unitario_reversa,
):
    stock_actual = stock_actual or Decimal("0")
    costo_promedio_actual = costo_promedio_actual or Decimal("0")
    cantidad_reversa = cantidad_reversa or Decimal("0")
    costo_unitario_reversa = costo_unitario_reversa or Decimal("0")

    nuevo_stock = stock_actual - cantidad_reversa

    if nuevo_stock < 0:
        raise ValueError("La reversa no puede dejar stock negativo.")

    valor_actual = stock_actual * costo_promedio_actual
    valor_reversa = cantidad_reversa * costo_unitario_reversa
    nuevo_valor = valor_actual - valor_reversa

    if nuevo_valor < 0:
        raise ValueError("La reversa deja valorización negativa de inventario.")

    if nuevo_stock == 0:
        return Decimal("0")

    return nuevo_valor / nuevo_stock