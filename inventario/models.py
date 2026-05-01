from django.db import models
from django.utils import timezone


class Insumo(models.Model):
    UNIDADES = [
        ("GR", "Gramos"),
        ("ML", "Mililitros"),
        ("UN", "Unidades"),
        ("MT", "Metros"),
    ]

    nombre = models.CharField(max_length=100)
    categoria = models.CharField(max_length=100, blank=True, null=True)
    unidad_medida = models.CharField(max_length=2, choices=UNIDADES)
    stock_actual = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stock_minimo = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    costo_promedio = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    activo = models.BooleanField(default=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Insumo"
        verbose_name_plural = "Insumos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @property
    def requiere_reposicion(self):
        return self.stock_actual <= self.stock_minimo


class CompraInsumo(models.Model):
    fecha = models.DateField(default=timezone.now)
    proveedor = models.CharField(max_length=150, blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Compra de insumo"
        verbose_name_plural = "Compras de insumos"
        ordering = ["-fecha"]

    def __str__(self):
        return f"Compra {self.id} - {self.fecha}"

    @property
    def total_compra(self):
        return sum(detalle.costo_total for detalle in self.detalles.all())


class DetalleCompraInsumo(models.Model):
    compra = models.ForeignKey(
        CompraInsumo,
        on_delete=models.CASCADE,
        related_name="detalles"
    )
    insumo = models.ForeignKey(
        Insumo,
        on_delete=models.PROTECT,
        related_name="detalles_compra"
    )
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    costo_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Detalle compra de insumo"
        verbose_name_plural = "Detalle compras de insumos"

    def __str__(self):
        return f"{self.insumo.nombre} - {self.cantidad}"

    @property
    def costo_total(self):
        return self.cantidad * self.costo_unitario