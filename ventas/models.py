from decimal import Decimal
from django.db import models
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
        from .services import confirmar_y_descontar_stock_pedido
        return confirmar_y_descontar_stock_pedido(self)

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
    
class SeleccionPersonalizacionPedido(models.Model):
    TIPO_SELECCION = [
        ("AROMA", "Aroma"),
        ("COLOR", "Color"),
    ]

    detalle_pedido = models.ForeignKey(
        "ventas.DetallePedido",
        on_delete=models.CASCADE,
        related_name="selecciones"
    )

    parte_receta = models.ForeignKey(
        "produccion.ParteReceta",
        on_delete=models.PROTECT,
        related_name="selecciones_pedido"
    )

    tipo_seleccion = models.CharField(
        max_length=20,
        choices=TIPO_SELECCION
    )

    insumo = models.ForeignKey(
        "inventario.Insumo",
        on_delete=models.PROTECT,
        related_name="selecciones_pedido"
    )

    class Meta:
        verbose_name = "Selección de personalización"
        verbose_name_plural = "Selecciones de personalización"

    def __str__(self):
        return f"{self.get_tipo_seleccion_display()} - {self.insumo.nombre}"