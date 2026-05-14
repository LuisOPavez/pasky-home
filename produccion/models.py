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

    tiempo_fabricacion_min = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Tiempo estimado de fabricación en minutos para una unidad del producto."
    )

    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    @property
    def costo_materiales(self):
        if not self.pk:
            return Decimal("0")

        total = Decimal("0")

        for parte in self.partes.all():
            total += parte.costo_materiales

        return total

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
    
    @property
    def costo_materiales(self):
        if not self.pk:
            return Decimal("0")

        total = Decimal("0")

        for componente in self.componentes.select_related("insumo").all():
            total += componente.costo_total_estimado

        return total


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
    
    @property
    def costo_total_estimado(self):
        cantidad = self.cantidad or Decimal("0")
        cantidad_piezas = self.parte.cantidad_piezas or Decimal("1")

        if self.multiplicar_por_piezas:
            cantidad_total = cantidad * cantidad_piezas
        else:
            cantidad_total = cantidad

        if self.insumo:
            costo_unitario = self.insumo.costo_promedio or Decimal("0")
        else:
            costo_unitario = Decimal("0")

        return cantidad_total * costo_unitario