from decimal import Decimal
from django.db import models
from django.utils import timezone

from productos.models import Producto


class ParametroNegocio(models.Model):
    nombre = models.CharField(max_length=100, default="Pasky Home")
    valor_hora_trabajo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Valor de una hora de trabajo artesanal."
    )
    porcentaje_comision_pago = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Porcentaje estimado de comisión de pago. Ejemplo: 3.19"
    )
    porcentaje_gastos_indirectos = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Porcentaje adicional para cubrir gastos indirectos. Ejemplo: 5"
    )
    activo = models.BooleanField(default=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Parámetro del negocio"
        verbose_name_plural = "Parámetros del negocio"

    def __str__(self):
        return f"Parámetros - {self.nombre}"

    @classmethod
    def obtener_activo(cls):
        return cls.objects.filter(activo=True).first()


class GastoNegocio(models.Model):
    CATEGORIAS = [
        ("TRANSPORTE", "Transporte"),
        ("PUBLICIDAD", "Publicidad"),
        ("MATERIALES", "Materiales generales"),
        ("HERRAMIENTAS", "Herramientas"),
        ("FERIA", "Feria o evento"),
        ("ENVIO", "Envío"),
        ("SERVICIOS", "Servicios"),
        ("OTROS", "Otros"),
    ]

    fecha = models.DateField(default=timezone.now)
    categoria = models.CharField(max_length=20, choices=CATEGORIAS)
    descripcion = models.CharField(max_length=200)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    medio_pago = models.CharField(max_length=100, blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)

    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Gasto del negocio"
        verbose_name_plural = "Gastos del negocio"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.fecha} - {self.descripcion} - ${self.monto}"


class CosteoProducto(models.Model):
    producto = models.OneToOneField(
        Producto,
        on_delete=models.CASCADE,
        related_name="costeo"
    )
    costo_empaque_extra = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    costo_transporte_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    otros_costos_unitarios = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    margen_deseado = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=50,
        help_text="Margen deseado en porcentaje. Ejemplo: 50"
    )
    activo = models.BooleanField(default=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Costeo de producto"
        verbose_name_plural = "Costeos de productos"

    def __str__(self):
        return f"Costeo - {self.producto.nombre}"

    @property
    def receta(self):
        return getattr(self.producto, "receta", None)

    @property
    def costo_materiales(self):
        if self.receta:
            return self.receta.costo_materiales
        return Decimal("0")

    @property
    def costo_mano_obra(self):
        parametros = ParametroNegocio.obtener_activo()

        if not parametros or not self.receta:
            return Decimal("0")

        minutos = Decimal(self.receta.tiempo_fabricacion_min)
        valor_hora = parametros.valor_hora_trabajo

        return (minutos / Decimal("60")) * valor_hora

    @property
    def costo_base(self):
        return (
            self.costo_materiales
            + self.costo_mano_obra
            + self.costo_empaque_extra
            + self.costo_transporte_unitario
            + self.otros_costos_unitarios
        )

    @property
    def costo_comision_pago(self):
        parametros = ParametroNegocio.obtener_activo()

        if not parametros:
            return Decimal("0")

        porcentaje = parametros.porcentaje_comision_pago / Decimal("100")
        return self.producto.precio * porcentaje

    @property
    def costo_gastos_indirectos(self):
        parametros = ParametroNegocio.obtener_activo()

        if not parametros:
            return Decimal("0")

        porcentaje = parametros.porcentaje_gastos_indirectos / Decimal("100")
        return self.costo_base * porcentaje

    @property
    def costo_total_estimado(self):
        return (
            self.costo_base
            + self.costo_comision_pago
            + self.costo_gastos_indirectos
        )

    @property
    def ganancia_estimada(self):
        return self.producto.precio - self.costo_total_estimado

    @property
    def margen_estimado(self):
        if self.producto.precio <= 0:
            return Decimal("0")

        return (self.ganancia_estimada / self.producto.precio) * Decimal("100")

    @property
    def precio_sugerido(self):
        if self.margen_deseado >= 100:
            return Decimal("0")

        margen = self.margen_deseado / Decimal("100")
        return self.costo_total_estimado / (Decimal("1") - margen)