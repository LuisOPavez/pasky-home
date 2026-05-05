from django import forms
from django.forms import inlineformset_factory

from .models import Cliente, Pedido, DetallePedido

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = "__all__"

        widgets = {
            "direccion": forms.TextInput(
                attrs={"placeholder": "Dirección del cliente"}
            ),
            "observacion": forms.Textarea(attrs={"rows": 3}),
        }

class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = [
            "cliente",
            "estado_pedido",
            "estado_pago",
            "metodo_pago",
            "region_envio",
            "comuna_envio",
            "direccion_envio",
            "costo_envio_cobrado",
            "costo_envio_real",
            "observacion",
        ]

        widgets = {
            "direccion_envio": forms.TextInput(
                attrs={"placeholder": "Dirección de entrega"}
            ),
            "observacion": forms.Textarea(attrs={"rows": 3}),
        }


class DetallePedidoForm(forms.ModelForm):
    class Meta:
        model = DetallePedido
        fields = [
            "producto",
            "cantidad",
            "precio_unitario",
            "personalizado",
            "color_seleccionado",
            "aroma_seleccionado",
            "mensaje_personalizado",
            "observacion",
        ]

        widgets = {
            "mensaje_personalizado": forms.Textarea(attrs={"rows": 2}),
            "observacion": forms.Textarea(attrs={"rows": 2}),
        }


DetallePedidoFormSet = inlineformset_factory(
    Pedido,
    DetallePedido,
    form=DetallePedidoForm,
    extra=3,
    can_delete=True,
)