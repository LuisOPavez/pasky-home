from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from inventario.selectors import obtener_insumos_activos_para_receta

from productos.models import Producto

from .forms import (
    RecetaProductoForm,
    ParteRecetaFormSet,
    ComponenteRecetaFormSet,
)
from .models import RecetaProducto, ParteReceta


@staff_member_required
def configurar_receta_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)

    receta, _ = RecetaProducto.objects.get_or_create(
        producto=producto,
        defaults={
            "nombre": f"Receta {producto.nombre}",
            "activa": True,
        }
    )

    if request.method == "POST":
        form = RecetaProductoForm(request.POST, instance=receta)
        formset = ParteRecetaFormSet(request.POST, instance=receta)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()

            return redirect("produccion:configurar_receta_producto", producto_id=producto.id)
    else:
        form = RecetaProductoForm(instance=receta)
        formset = ParteRecetaFormSet(instance=receta)

    contexto = {
        "producto": producto,
        "receta": receta,
        "form": form,
        "formset": formset,
        "titulo": f"Configurar receta: {producto.nombre}",
        "subtitulo": "Define las partes de fabricación del producto antes de configurar sus componentes",
    }

    return render(request, "produccion/form_receta_producto.html", contexto)


@staff_member_required
def configurar_componentes_parte(request, parte_id):
    parte = get_object_or_404(
        ParteReceta.objects.select_related("receta", "receta__producto"),
        pk=parte_id,
    )

    if request.method == "POST":
        formset = ComponenteRecetaFormSet(request.POST, instance=parte)

        if formset.is_valid():
            with transaction.atomic():
                formset.save()

            return redirect(
                "produccion:configurar_receta_producto",
                producto_id=parte.receta.producto.id,
            )
    else:
        formset = ComponenteRecetaFormSet(instance=parte)

    contexto = {
        "parte": parte,
        "receta": parte.receta,
        "producto": parte.receta.producto,
        "formset": formset,
        "titulo": f"Componentes: {parte.nombre}",
        "subtitulo": "Define insumos fijos, cera, aroma variable y color variable de esta parte",
        "insumos_receta_json": obtener_insumos_activos_para_receta(),
    }

    return render(request, "produccion/form_componentes_parte.html", contexto)