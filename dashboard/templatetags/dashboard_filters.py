from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter
def clp(value):
    try:
        numero = Decimal(value or 0)
    except (InvalidOperation, TypeError, ValueError):
        numero = Decimal("0")

    monto = f"{numero:,.0f}".replace(",", ".")
    return f"${monto}"


@register.filter
def numero_chileno(value):
    try:
        numero = Decimal(value or 0)
    except (InvalidOperation, TypeError, ValueError):
        numero = Decimal("0")

    return f"{numero:,.0f}".replace(",", ".")

@register.filter
def multiplicar(valor, otro_valor):
    try:
        valor = Decimal(valor or 0)
        otro_valor = Decimal(otro_valor or 0)
        return valor * otro_valor
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")