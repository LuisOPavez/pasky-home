from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import GastoNegocioForm
from .models import GastoNegocio


@staff_member_required
def lista_gastos(request):
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    busqueda = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()

    gastos = GastoNegocio.objects.all().order_by("-fecha", "-id")

    if busqueda:
        gastos = gastos.filter(descripcion__icontains=busqueda)

    if categoria:
        gastos = gastos.filter(categoria=categoria)

    gastos_mes = GastoNegocio.objects.filter(fecha__gte=inicio_mes)

    total_gastos_mes = (
        gastos_mes.aggregate(total=Sum("monto")).get("total")
        or Decimal("0")
    )

    total_gastos_filtrados = (
        gastos.aggregate(total=Sum("monto")).get("total")
        or Decimal("0")
    )

    cantidad_gastos_mes = gastos_mes.count()

    gastos_recientes = GastoNegocio.objects.order_by("-fecha", "-id")[:8]

    categorias = GastoNegocio.CATEGORIAS

    contexto = {
        "hoy": hoy,
        "inicio_mes": inicio_mes,
        "gastos": gastos,
        "busqueda": busqueda,
        "categoria_seleccionada": categoria,
        "categorias": categorias,
        "total_gastos_mes": total_gastos_mes,
        "total_gastos_filtrados": total_gastos_filtrados,
        "cantidad_gastos_mes": cantidad_gastos_mes,
        "gastos_recientes": gastos_recientes,
    }

    return render(request, "finanzas/lista_gastos.html", contexto)

@staff_member_required
def crear_gasto(request):
    if request.method == "POST":
        form = GastoNegocioForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("finanzas:lista_gastos")
    else:
        form = GastoNegocioForm()

    contexto = {
        "form": form,
        "titulo": "Agregar gasto",
        "subtitulo": "Registra gastos de transporte, publicidad, materiales, herramientas u otros costos del negocio",
        "boton": "Guardar gasto",
        "cancelar_url": "/gastos/",
        "admin_url": "/admin/finanzas/gastonegocio/",
    }

    return render(request, "finanzas/form_gasto.html", contexto)

@staff_member_required
def editar_gasto(request, pk):
    gasto = get_object_or_404(GastoNegocio, pk=pk)

    if request.method == "POST":
        form = GastoNegocioForm(request.POST, instance=gasto)

        if form.is_valid():
            form.save()
            return redirect("finanzas:lista_gastos")
    else:
        form = GastoNegocioForm(instance=gasto)

    contexto = {
        "form": form,
        "gasto": gasto,
        "titulo": "Editar gasto",
        "subtitulo": f"Actualiza el gasto: {gasto.descripcion}",
        "boton": "Guardar cambios",
        "cancelar_url": "/gastos/",
        "admin_url": "/admin/finanzas/gastonegocio/",
    }

    return render(request, "finanzas/form_gasto.html", contexto)