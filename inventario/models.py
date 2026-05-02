from decimal import Decimal
from django.db import models, transaction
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
        stock_actual = self.stock_actual or Decimal("0")
        stock_minimo = self.stock_minimo or Decimal("0")
        return stock_actual <= stock_minimo


class CompraInsumo(models.Model):
    fecha = models.DateField(default=timezone.now)
    proveedor = models.CharField(max_length=150, blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)

    stock_actualizado = models.BooleanField(
        default=False,
        help_text="Indica si esta compra ya fue ingresada al stock."
    )

    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Compra de insumo"
        verbose_name_plural = "Compras de insumos"
        ordering = ["-fecha"]

    def __str__(self):
        return f"Compra {self.id} - {self.fecha}"

    @property
    def total_compra(self):
        if not self.pk:
            return Decimal("0")

        total = Decimal("0")

        for detalle in self.detalles.all():
            total += detalle.costo_total

        return total

    def registrar_entrada_inventario(self):
        if self.stock_actualizado:
            raise ValueError("Esta compra ya fue registrada en inventario.")

        if not self.detalles.exists():
            raise ValueError("La compra no tiene detalles de insumos.")

        with transaction.atomic():
            for detalle in self.detalles.select_related("insumo").all():
                if not detalle.insumo_id:
                    raise ValueError("Existe un detalle sin insumo seleccionado.")

                cantidad_entrada = detalle.cantidad or Decimal("0")
                costo_unitario_entrada = detalle.costo_unitario or Decimal("0")

                if cantidad_entrada <= 0:
                    raise ValueError(
                        f"La cantidad del insumo '{detalle.insumo.nombre}' debe ser mayor a 0."
                    )

                if costo_unitario_entrada < 0:
                    raise ValueError(
                        f"El costo unitario del insumo '{detalle.insumo.nombre}' no puede ser negativo."
                    )

                insumo = detalle.insumo

                stock_anterior = insumo.stock_actual or Decimal("0")
                costo_anterior = insumo.costo_promedio or Decimal("0")

                costo_total_anterior = stock_anterior * costo_anterior
                costo_total_entrada = cantidad_entrada * costo_unitario_entrada
                nuevo_stock = stock_anterior + cantidad_entrada

                if nuevo_stock > 0:
                    nuevo_costo_promedio = (
                        costo_total_anterior + costo_total_entrada
                    ) / nuevo_stock
                else:
                    nuevo_costo_promedio = costo_unitario_entrada

                insumo.stock_actual = nuevo_stock
                insumo.costo_promedio = nuevo_costo_promedio
                insumo.save(
                    update_fields=[
                        "stock_actual",
                        "costo_promedio",
                        "actualizado",
                    ]
                )

                MovimientoInventario.objects.create(
                    insumo=insumo,
                    tipo_movimiento="ENTRADA",
                    origen="COMPRA",
                    cantidad=cantidad_entrada,
                    costo_unitario=costo_unitario_entrada,
                    referencia=f"Compra de insumo #{self.id}",
                    observacion=self.observacion,
                )

            self.stock_actualizado = True
            self.save(update_fields=["stock_actualizado"])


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
        if self.insumo_id:
            return f"{self.insumo.nombre} - {self.cantidad}"

        return "Detalle de compra sin insumo"

    @property
    def costo_total(self):
        cantidad = self.cantidad or Decimal("0")
        costo_unitario = self.costo_unitario or Decimal("0")

        return cantidad * costo_unitario


class MovimientoInventario(models.Model):
    TIPOS_MOVIMIENTO = [
        ("ENTRADA", "Entrada"),
        ("SALIDA", "Salida"),
        ("AJUSTE_POSITIVO", "Ajuste positivo"),
        ("AJUSTE_NEGATIVO", "Ajuste negativo"),
        ("MERMA", "Merma"),
        ("DEVOLUCION", "Devolución"),
    ]

    ORIGENES = [
        ("COMPRA", "Compra"),
        ("PEDIDO", "Pedido"),
        ("PRODUCCION", "Producción"),
        ("AJUSTE", "Ajuste manual"),
        ("OTRO", "Otro"),
    ]

    fecha = models.DateTimeField(default=timezone.now)
    insumo = models.ForeignKey(
        Insumo,
        on_delete=models.PROTECT,
        related_name="movimientos"
    )
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TIPOS_MOVIMIENTO
    )
    origen = models.CharField(
        max_length=20,
        choices=ORIGENES,
        default="OTRO"
    )
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    costo_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    referencia = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )
    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Movimiento de inventario"
        verbose_name_plural = "Movimientos de inventario"
        ordering = ["-fecha"]

    def __str__(self):
        insumo_nombre = self.insumo.nombre if self.insumo_id else "Sin insumo"
        fecha = self.fecha.date() if self.fecha else "Sin fecha"
        cantidad = self.cantidad or Decimal("0")

        return (
            f"{fecha} - "
            f"{insumo_nombre} - "
            f"{self.tipo_movimiento} - "
            f"{cantidad}"
        )

    @property
    def costo_total(self):
        cantidad = self.cantidad or Decimal("0")
        costo_unitario = self.costo_unitario or Decimal("0")

        return cantidad * costo_unitario