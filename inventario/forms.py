from django import forms
from django.forms import inlineformset_factory

from .models import Insumo, CompraInsumo, DetalleCompraInsumo


class InsumoForm(forms.ModelForm):
    class Meta:
        model = Insumo
        fields = "__all__"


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