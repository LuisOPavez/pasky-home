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