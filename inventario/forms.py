from django import forms
from django.forms import inlineformset_factory

from .constants import CATEGORIAS_INSUMO
from .models import Insumo, CompraInsumo, DetalleCompraInsumo


class InsumoForm(forms.ModelForm):
    categoria = forms.ChoiceField(
        choices=[("", "Seleccione categoría")] + CATEGORIAS_INSUMO,
        required=True,
        label="Categoría",
    )

    class Meta:
        model = Insumo
        fields = [
            "nombre",
            "categoria_ref",
            "unidad_medida",
            "stock_actual",
            "stock_minimo",
            "costo_promedio",
            "activo",
        ]


class CompraInsumoForm(forms.ModelForm):
    class Meta:
        model = CompraInsumo
        fields = ["fecha", "proveedor", "observacion"]

        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "observacion": forms.Textarea(attrs={"rows": 3}),
        }


class DetalleCompraInsumoForm(forms.ModelForm):
    class Meta:
        model = DetalleCompraInsumo
        fields = ["insumo", "cantidad", "costo_unitario"]


DetalleCompraInsumoFormSet = inlineformset_factory(
    CompraInsumo,
    DetalleCompraInsumo,
    form=DetalleCompraInsumoForm,
    extra=10,
    can_delete=True,
)