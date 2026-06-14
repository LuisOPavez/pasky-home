from django import forms

from productos.models import Aroma, Color


class ConsultaProductoForm(forms.Form):
    cantidad = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=1,
        label="Cantidad",
        widget=forms.NumberInput(
            attrs={
                "class": "public-input",
                "min": "1",
                "max": "50",
            }
        ),
    )

    aroma = forms.ModelChoiceField(
        queryset=Aroma.objects.none(),
        required=False,
        label="Aroma",
        empty_label="Selecciona un aroma",
        widget=forms.Select(
            attrs={
                "class": "public-input",
            }
        ),
    )

    color = forms.ModelChoiceField(
        queryset=Color.objects.none(),
        required=False,
        label="Color",
        empty_label="Selecciona un color",
        widget=forms.Select(
            attrs={
                "class": "public-input",
            }
        ),
    )

    mensaje = forms.CharField(
        required=False,
        max_length=180,
        label="Comentario opcional",
        widget=forms.Textarea(
            attrs={
                "class": "public-input public-textarea",
                "rows": 3,
                "placeholder": "Ej: lo necesito para regalo, colores suaves, mensaje especial...",
            }
        ),
    )

    def __init__(self, *args, producto=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.producto = producto

        if not producto:
            return

        permite_personalizacion = getattr(
            producto,
            "permite_personalizacion",
            False,
        )

        if permite_personalizacion and hasattr(producto, "aromas_disponibles"):
            self.fields["aroma"].queryset = producto.aromas_disponibles.filter(
                activo=True
            ).order_by("nombre")

        if permite_personalizacion and hasattr(producto, "colores_disponibles"):
            self.fields["color"].queryset = producto.colores_disponibles.filter(
                activo=True
            ).order_by("nombre")