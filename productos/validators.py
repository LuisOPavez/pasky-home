from django.core.exceptions import ValidationError


def validar_tamano_imagen(imagen):
    limite_mb = 3
    limite_bytes = limite_mb * 1024 * 1024

    if imagen.size > limite_bytes:
        raise ValidationError(
            f"La imagen no puede superar los {limite_mb} MB."
        )