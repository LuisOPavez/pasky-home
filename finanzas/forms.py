from django import forms
from .models import GastoNegocio


class GastoNegocioForm(forms.ModelForm):
    class Meta:
        model = GastoNegocio
        fields = "__all__"

        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "observacion": forms.Textarea(attrs={"rows": 4}),
        }