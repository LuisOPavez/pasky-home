from django import forms
from django.db.models import Q
from django.forms import inlineformset_factory

from inventario.models import Insumo

from .models import RecetaProducto, ParteReceta, ComponenteReceta


class RecetaProductoForm(forms.ModelForm):
    class Meta:
        model = RecetaProducto
        fields = [
            "nombre",
            "activa",
            "observacion",
        ]

        widgets = {
            "observacion": forms.Textarea(attrs={"rows": 3}),
        }


class ParteRecetaForm(forms.ModelForm):
    class Meta:
        model = ParteReceta
        fields = [
            "nombre",
            "cantidad_piezas",
            "orden",
        ]


ParteRecetaFormSet = inlineformset_factory(
    RecetaProducto,
    ParteReceta,
    form=ParteRecetaForm,
    extra=5,
    can_delete=True,
)

TIPO_COMPONENTE_CATEGORIAS = {
    "CERA": [
        "Materia Prima",
        "Materia prima",
        "Cera",
        "Cera base",
    ],
    "FIJO": [
        "Insumo",
        "Envase",
        "Empaque",
        "Mecha",
        "Etiqueta",
        "Decoracion",
        "Decoración",
        "Maceta",
        "Adorno",
    ],
    "AROMA_VARIABLE": [
        "Aroma",
        "Arona",
        "Esencia",
        "Escencia",
    ],
    "COLOR_VARIABLE": [
        "Colorante",
        "Color",
    ],
}


def filtrar_insumos_por_tipo(tipo_componente):
    queryset = Insumo.objects.filter(activo=True).order_by("categoria", "nombre")

    categorias = TIPO_COMPONENTE_CATEGORIAS.get(tipo_componente)

    if not categorias:
        return queryset

    filtro = Q()

    for categoria in categorias:
        filtro |= Q(categoria__iexact=categoria)

    return queryset.filter(filtro)

class ComponenteRecetaForm(forms.ModelForm):
    class Meta:
        model = ComponenteReceta
        fields = [
            "tipo_componente",
            "insumo",
            "cantidad",
            "multiplicar_por_piezas",
            "obligatorio",
            "observacion",
        ]

        widgets = {
            "observacion": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        tipo_componente = None

        if self.instance and self.instance.pk:
            tipo_componente = self.instance.tipo_componente

        if self.data and self.prefix:
            tipo_componente = self.data.get(f"{self.prefix}-tipo_componente") or tipo_componente

        if tipo_componente:
            self.fields["insumo"].queryset = filtrar_insumos_por_tipo(tipo_componente)
        else:
            self.fields["insumo"].queryset = Insumo.objects.filter(activo=True).order_by("categoria", "nombre")

        if tipo_componente in ["AROMA_VARIABLE", "COLOR_VARIABLE"]:
            self.fields["insumo"].required = False
        else:
            self.fields["insumo"].required = True

    def clean(self):
        cleaned_data = super().clean()

        tipo_componente = cleaned_data.get("tipo_componente")
        insumo = cleaned_data.get("insumo")

        if tipo_componente in ["FIJO", "CERA"] and not insumo:
            raise forms.ValidationError(
                "Para componentes fijos o cera base debes seleccionar un insumo."
            )

        if insumo and tipo_componente:
            insumos_validos = filtrar_insumos_por_tipo(tipo_componente)

            if not insumos_validos.filter(pk=insumo.pk).exists():
                raise forms.ValidationError(
                    f"El insumo '{insumo.nombre}' no corresponde al tipo de componente seleccionado."
                )

        return cleaned_data


ComponenteRecetaFormSet = inlineformset_factory(
    ParteReceta,
    ComponenteReceta,
    form=ComponenteRecetaForm,
    extra=8,
    can_delete=True,
)


class RecetaProductoForm(forms.ModelForm):
    class Meta:
        model = RecetaProducto
        fields = [
            "nombre",
            "activa",
            "tiempo_fabricacion_min",
            "observacion",
        ]

        widgets = {
            "observacion": forms.Textarea(attrs={"rows": 3}),
        }