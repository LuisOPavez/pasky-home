from django import forms
from .models import Producto


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = "__all__"

        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 4}),
        }