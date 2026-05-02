from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone

from productos.models import Producto


class Cliente(models.Model):
    nombre = models.CharField(max_length=150)
    correo = models.EmailField(blank=True, null=True)
    telefono = models.CharField(max_length=30, blank=True, null=True)
    region = models.CharField(max_length=100, blank=True, null=True)
    comuna = models.CharField(max_length=100, blank=True, null=True)
    direccion = models.CharField(max_length=250, blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Pedido(models.Model):
    ESTADOS_PEDIDO = [
        ("BORRADOR", "Borrador"),
        ("PENDIENTE", "Pendiente"),
        ("CONFIRMADO", "Confirmado"),
        ("EN_PRODUCCION", "En producción"),
        ("LISTO", "Listo para entrega"),
        ("DESPACHADO", "Despachado"),
        ("ENTREGADO", "Entregado"),
        ("CANCELADO", "Cancelado"),
    ]

    ESTADOS_PAGO = [
        ("PENDIENTE", "Pendiente"),
        ("PAGO_SIMULADO", "Pago simulado"),
        ("PAGADO", "Pagado"),
        ("RECHAZADO", "Rechazado"),
        ("DEVUELTO", "Devuelto"),
    ]

    METODOS_PAGO = [
        ("TRANSFERENCIA", "Transferencia"),
        ("WEBPAY_SIMULADO", "Webpay simulado"),
        ("MERCADO_PAGO_SIMULADO", "Mercado Pago simulado"),
        ("EFECTIVO", "Efectivo"),
        ("OTRO", "Otro"),
    ]

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="pedidos"
    )
    fecha = models.DateTimeField(default=timezone.now)

    estado_pedido = models.CharField(
        max_length=20,
        choices=ESTADOS_PEDIDO,
        default="PENDIENTE"
    )
    estado_pago = models.CharField(
        max_length=25,
        choices=ESTADOS_PAGO,
        default="PENDIENTE"
    )
    metodo_pago = models.CharField(
        max_length=30,
        choices=METODOS_PAGO,
        default="TRANSFERENCIA"
    )

    stock_descontado = models.BooleanField(
        default=False,
        help_text="Indica si este pedido ya descontó insumos del inventario."
    )

    region_envio = models.CharField(max_length=100, blank=True, null=True)
    comuna_envio = models.CharField(max_length=100, blank=True, null=True)
    direccion_envio = models.CharField(max_length=250, blank=True, null=True)

    costo_envio_cobrado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Valor de envío cobrado al cliente."
    )
    costo_envio_real = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Costo real pagado por Pasky Home por el despacho."
    )

    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ["-fecha"]

    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.nombre}"

    @property
    def total_productos(self):
        if not self.pk:
            return Decimal("0")

        return sum(detalle.subtotal for detalle in self.detalles.all())

    @property
    def total_pedido(self):
        costo_envio_cobrado = self.costo_envio_cobrado or Decimal("0")
        return self.total_productos + costo_envio_cobrado

    @property
    def costo_estimado_productos(self):
        if not self.pk:
            return Decimal("0")

        return sum(detalle.costo_total_estimado for detalle in self.detalles.all())

    @property
    def ganancia_estimada(self):
        costo_envio_real = self.costo_envio_real or Decimal("0")

        return (
            self.total_pedido
            - self.costo_estimado_productos
            - costo_envio_real
        )

    @property
    def margen_estimado(self):
        if self.total_pedido <= 0:
            return Decimal("0")

        return (self.ganancia_estimada / self.total_pedido) * Decimal("100")

    def confirmar_y_descontar_stock(self):
        if self.stock_descontado:
            raise ValueError("Este pedido ya descontó stock anteriormente.")

        if not self.detalles.exists():
            raise ValueError("El pedido no tiene productos para descontar.")

        from inventario.models import MovimientoInventario

        with transaction.atomic():
            for detalle_pedido in self.detalles.select_related("producto").all():
                producto = detalle_pedido.producto
                receta = getattr(producto, "receta", None)

                if not receta:
                    raise ValueError(
                        f"El producto '{producto.nombre}' no tiene receta configurada."
                    )

                for detalle_receta in receta.detalles.select_related("insumo").all():
                    insumo = detalle_receta.insumo
                    cantidad_requerida = (
                        detalle_receta.cantidad_requerida
                        * Decimal(detalle_pedido.cantidad)
                    )

                    if insumo.stock_actual < cantidad_requerida:
                        raise ValueError(
                            f"Stock insuficiente para '{insumo.nombre}'. "
                            f"Disponible: {insumo.stock_actual}. "
                            f"Requerido: {cantidad_requerida}."
                        )

                    insumo.stock_actual -= cantidad_requerida
                    insumo.save(update_fields=["stock_actual", "actualizado"])

                    MovimientoInventario.objects.create(
                        insumo=insumo,
                        tipo_movimiento="SALIDA",
                        origen="PEDIDO",
                        cantidad=cantidad_requerida,
                        costo_unitario=insumo.costo_promedio,
                        referencia=f"Pedido #{self.id} - {producto.nombre}",
                        observacion=(
                            f"Descuento automático por venta de "
                            f"{detalle_pedido.cantidad} unidad(es)."
                        ),
                    )

            self.estado_pedido = "CONFIRMADO"
            self.stock_descontado = True
            self.save(
                update_fields=[
                    "estado_pedido",
                    "stock_descontado",
                    "actualizado",
                ]
            )


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="detalles"
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="detalles_pedido"
    )
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Precio de venta unitario al momento del pedido."
    )

    personalizado = models.BooleanField(default=False)
    color_seleccionado = models.CharField(max_length=100, blank=True, null=True)
    aroma_seleccionado = models.CharField(max_length=100, blank=True, null=True)
    mensaje_personalizado = models.TextField(blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Detalle de pedido"
        verbose_name_plural = "Detalles de pedidos"

    def __str__(self):
        return f"{self.producto.nombre} x {self.cantidad}"

    @property
    def subtotal(self):
        cantidad = self.cantidad or 0
        precio_unitario = self.precio_unitario or Decimal("0")

        return Decimal(cantidad) * precio_unitario

    @property
    def costo_unitario_estimado(self):
        if not self.producto_id:
            return Decimal("0")

        costeo = getattr(self.producto, "costeo", None)

        if not costeo:
            return Decimal("0")

        return costeo.costo_total_estimado

    @property
    def costo_total_estimado(self):
        cantidad = self.cantidad or 0
        return Decimal(cantidad) * self.costo_unitario_estimado

    @property
    def ganancia_estimada(self):
        return self.subtotal - self.costo_total_estimado