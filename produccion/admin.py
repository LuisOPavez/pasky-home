from django.contrib import admin

from .models import RecetaProducto, ParteReceta, ComponenteReceta


class ComponenteRecetaInline(admin.TabularInline):
    model = ComponenteReceta
    extra = 1


class ParteRecetaInline(admin.TabularInline):
    model = ParteReceta
    extra = 1


@admin.register(RecetaProducto)
class RecetaProductoAdmin(admin.ModelAdmin):
    list_display = [
        "producto",
        "nombre",
        "activa",
        "tiempo_fabricacion_min",
        "actualizado",
    ]
    list_filter = [
        "activa",
    ]
    search_fields = [
        "producto__nombre",
        "nombre",
    ]
    inlines = [ParteRecetaInline]


@admin.register(ParteReceta)
class ParteRecetaAdmin(admin.ModelAdmin):
    list_display = [
        "receta",
        "nombre",
        "cantidad_piezas",
        "orden",
    ]
    list_filter = [
        "receta",
    ]
    search_fields = [
        "receta__producto__nombre",
        "nombre",
    ]
    inlines = [ComponenteRecetaInline]


@admin.register(ComponenteReceta)
class ComponenteRecetaAdmin(admin.ModelAdmin):
    list_display = [
        "parte",
        "tipo_componente",
        "insumo",
        "cantidad",
        "multiplicar_por_piezas",
        "obligatorio",
    ]
    list_filter = [
        "tipo_componente",
        "multiplicar_por_piezas",
        "obligatorio",
    ]
    search_fields = [
        "parte__nombre",
        "parte__receta__producto__nombre",
        "insumo__nombre",
    ]