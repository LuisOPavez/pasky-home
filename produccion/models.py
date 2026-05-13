from decimal import Decimal
from django.db import models

from productos.models import Producto
from inventario.models import Insumo


class RecetaProducto(models.Model):
    producto = models.OneToOneField(
        Producto,
        on_delete=models.CASCADE,
        related_name="receta"
    )
    nombre = models.CharField(max_length=150)
    activa = models.BooleanField(default=True)
    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Receta de producto"
        verbose_name_plural = "Recetas de productos"

    def __str__(self):
        return f"Receta - {self.producto.nombre}"


class ParteReceta(models.Model):
    receta = models.ForeignKey(
        RecetaProducto,
        on_delete=models.CASCADE,
        related_name="partes"
    )
    nombre = models.CharField(
        max_length=150,
        help_text="Ej: Vela principal, Flor margarita, Flor rosa, Armado del ramo."
    )
    cantidad_piezas = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1,
        help_text="Cantidad de piezas de esta parte por producto vendido."
    )
    orden = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Parte de receta"
        verbose_name_plural = "Partes de receta"
        ordering = ["orden", "id"]

    def __str__(self):
        return f"{self.receta.producto.nombre} - {self.nombre}"


class ComponenteReceta(models.Model):
    TIPO_COMPONENTE = [
        ("FIJO", "Insumo fijo"),
        ("CERA", "Cera base"),
        ("AROMA_VARIABLE", "Aroma variable"),
        ("COLOR_VARIABLE", "Color variable"),
    ]

    parte = models.ForeignKey(
        ParteReceta,
        on_delete=models.CASCADE,
        related_name="componentes"
    )

    tipo_componente = models.CharField(
        max_length=30,
        choices=TIPO_COMPONENTE,
        default="FIJO"
    )

    insumo = models.ForeignKey(
        Insumo,
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        related_name="componentes_receta",
        help_text="Se usa para insumos fijos o cera base. Para color/aroma variable puede quedar vacío."
    )

    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Cantidad requerida."
    )

    multiplicar_por_piezas = models.BooleanField(
        default=True,
        help_text="Si está activo, multiplica la cantidad por las piezas de la parte."
    )

    obligatorio = models.BooleanField(default=True)
    observacion = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Componente de receta"
        verbose_name_plural = "Componentes de receta"

    def __str__(self):
        return f"{self.parte.nombre} - {self.get_tipo_componente_display()}"