from django import forms
from django.forms import inlineformset_factory

from inventario.models import Insumo
from inventario.selectors import obtener_aromas_activos, obtener_colores_activos

from .models import Cliente, Pedido, DetallePedido


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = [
            "nombre",
            "correo",
            "telefono",
            "region",
            "comuna",
            "direccion",
            "observacion",
        ]

        widgets = {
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
            "observacion": forms.Textarea(attrs={"rows": 3}),
        }


class DetallePedidoForm(forms.ModelForm):
    aroma_insumo = forms.ModelChoiceField(
        queryset=Insumo.objects.none(),
        required=False,
        label="Aroma",
        empty_label="Seleccione aroma",
    )

    color_insumo = forms.ModelChoiceField(
        queryset=Insumo.objects.none(),
        required=False,
        label="Color",
        empty_label="Seleccione color",
    )

    class Meta:
        model = DetallePedido
        fields = [
            "producto",
            "cantidad",
            "precio_unitario",
            "personalizado",
            "mensaje_personalizado",
            "observacion",
        ]

        widgets = {
            "mensaje_personalizado": forms.Textarea(attrs={"rows": 2}),
            "observacion": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["aroma_insumo"].queryset = obtener_aromas_activos()
        self.fields["color_insumo"].queryset = obtener_colores_activos()

        if self.instance and self.instance.pk:
            if self.instance.aroma_seleccionado:
                aroma = obtener_aromas_activos().filter(
                    nombre__iexact=self.instance.aroma_seleccionado
                ).first()

                if aroma:
                    self.fields["aroma_insumo"].initial = aroma

            if self.instance.color_seleccionado:
                color = obtener_colores_activos().filter(
                    nombre__iexact=self.instance.color_seleccionado
                ).first()

                if color:
                    self.fields["color_insumo"].initial = color

    def save(self, commit=True):
        instance = super().save(commit=False)

        aroma = self.cleaned_data.get("aroma_insumo")
        color = self.cleaned_data.get("color_insumo")

        if aroma:
            instance.aroma_seleccionado = aroma.nombre
        else:
            instance.aroma_seleccionado = None

        if color:
            instance.color_seleccionado = color.nombre
        else:
            instance.color_seleccionado = None

        if commit:
            instance.save()

        return instance


DetallePedidoFormSet = inlineformset_factory(
    Pedido,
    DetallePedido,
    form=DetallePedidoForm,
    extra=5,
    can_delete=True,
)