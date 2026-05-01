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
    nombre = models.CharField(max_length=100)
    tiempo_fabricacion_min = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Receta de producto"
        verbose_name_plural = "Recetas de productos"

    def __str__(self):
        return f"Receta - {self.producto.nombre}"

    @property
    def costo_materiales(self):
        total = Decimal("0")
        for detalle in self.detalles.all():
            total += detalle.costo_total
        return total

    @property
    def cantidad_fabricable(self):
        cantidades_posibles = []

        for detalle in self.detalles.all():
            if detalle.cantidad_requerida > 0:
                posible = detalle.insumo.stock_actual / detalle.cantidad_requerida
                cantidades_posibles.append(int(posible))

        if not cantidades_posibles:
            return 0

        return min(cantidades_posibles)


class DetalleRecetaProducto(models.Model):
    receta = models.ForeignKey(
        RecetaProducto,
        on_delete=models.CASCADE,
        related_name="detalles"
    )
    insumo = models.ForeignKey(
        Insumo,
        on_delete=models.PROTECT,
        related_name="detalles_receta"
    )
    cantidad_requerida = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Detalle receta"
        verbose_name_plural = "Detalle recetas"

    def __str__(self):
        return f"{self.receta.producto.nombre} - {self.insumo.nombre}"

    @property
    def costo_total(self):
        return self.cantidad_requerida * self.insumo.costo_promedio