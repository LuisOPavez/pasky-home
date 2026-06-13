from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone


class CategoriaInsumo(models.Model):
    TIPOS_USO_RECETA = [
        ("CERA", "Cera para velas"),
        ("AROMA", "Aroma / esencia"),
        ("COLOR", "Colorante"),
        ("BASE_DIFUSOR", "Base para difusor"),
        ("FIJO", "Insumo fijo"),
        ("ENVASE", "Envase"),
        ("EMPAQUE", "Empaque"),
        ("ADORNO", "Adorno / decoración"),
        ("ETIQUETA", "Etiqueta / tarjeta"),
        ("ACCESORIO_AUTO", "Accesorio difusor auto"),
        ("OTRO", "Otro"),
    ]

    nombre = models.CharField(max_length=100, unique=True)

    tipo_uso_receta = models.CharField(
        max_length=30,
        choices=TIPOS_USO_RECETA,
        default="OTRO",
        help_text="Define cómo se usará esta categoría dentro de una receta."
    )

    activa = models.BooleanField(default=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Categoría de insumo"
        verbose_name_plural = "Categorías de insumos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

class Insumo(models.Model):
    UNIDADES = [
        ("GR", "Gramos"),
        ("ML", "Mililitros"),
        ("UN", "Unidades"),
        ("MT", "Metros"),
    ]

    nombre = models.CharField(max_length=100)

    categoria_ref = models.ForeignKey(
        "CategoriaInsumo",
        on_delete=models.PROTECT,
        related_name="insumos",
        blank=True,
        null=True,
        help_text="Categoría controlada del insumo."
    )

    categoria = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Campo antiguo temporal. Usar categoria_ref para nuevas categorías."
    )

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
    def categoria_nombre(self):
        if self.categoria_ref:
            return self.categoria_ref.nombre

        return self.categoria or "Sin categoría"

    @property
    def tipo_uso_receta(self):
        if self.categoria_ref:
            return self.categoria_ref.get_tipo_uso_receta_display()

        return "Sin tipo de uso"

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
    stock_reversado = models.BooleanField(
        default=False,
        help_text="Indica si el ingreso de stock de esta compra fue reversado."
    )

    fecha_reversa = models.DateTimeField(
        blank=True,
        null=True
    )

    motivo_reversa = models.TextField(
        blank=True,
        null=True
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
            
    def reversar_entrada_inventario(self, motivo="Reversa manual de compra"):
        if not self.stock_actualizado:
            raise ValueError("Esta compra aún no fue ingresada al inventario.")

        if self.stock_reversado:
            raise ValueError("Esta compra ya fue reversada anteriormente.")

        if not self.detalles.exists():
            raise ValueError("La compra no tiene detalles para reversar.")

        with transaction.atomic():
            for detalle in self.detalles.select_related("insumo").all():
                insumo = detalle.insumo

                stock_actual = insumo.stock_actual or Decimal("0")
                costo_promedio_actual = insumo.costo_promedio or Decimal("0")

                cantidad_reversa = detalle.cantidad or Decimal("0")
                costo_unitario_compra = detalle.costo_unitario or Decimal("0")

                if stock_actual < cantidad_reversa:
                    raise ValueError(
                        f"No se puede reversar '{insumo.nombre}'. "
                        f"Stock actual: {stock_actual}. "
                        f"Cantidad a reversar: {cantidad_reversa}."
                    )

                valor_actual = stock_actual * costo_promedio_actual
                valor_reversa = cantidad_reversa * costo_unitario_compra

                nuevo_stock = stock_actual - cantidad_reversa
                nuevo_valor = valor_actual - valor_reversa

                if nuevo_valor < 0:
                    raise ValueError(
                        f"No se puede recalcular el costo de '{insumo.nombre}' "
                        f"porque el valor reversado supera el valor actual del inventario."
                    )

                if nuevo_stock > 0:
                    nuevo_costo_promedio = nuevo_valor / nuevo_stock
                else:
                    nuevo_costo_promedio = Decimal("0")

                insumo.stock_actual = nuevo_stock
                insumo.costo_promedio = nuevo_costo_promedio
                insumo.save(update_fields=["stock_actual", "costo_promedio", "actualizado"])

                MovimientoInventario.objects.create(
                    insumo=insumo,
                    tipo_movimiento="SALIDA",
                    origen="AJUSTE",
                    cantidad=cantidad_reversa,
                    costo_unitario=costo_unitario_compra,
                    referencia=f"Reversa compra de insumo #{self.id}",
                    observacion=motivo,
                )

            self.stock_reversado = True
            self.fecha_reversa = timezone.now()
            self.motivo_reversa = motivo
            self.save(update_fields=["stock_reversado", "fecha_reversa", "motivo_reversa"])            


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