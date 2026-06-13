from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.validators import FileExtensionValidator
from .validators import validar_tamano_imagen


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, null=True)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Aroma(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Aroma"
        verbose_name_plural = "Aromas"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Color(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    codigo_hex = models.CharField(
        max_length=7,
        blank=True,
        null=True,
        help_text="Ejemplo: #FFFFFF"
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Color"
        verbose_name_plural = "Colores"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    TIPO_PRODUCTO = [
        ("VELA", "Vela"),
        ("ARREGLO", "Arreglo floral"),
        ("PERSONALIZADO", "Producto personalizado"),
        ("TARJETA", "Tarjeta"),
        ("OTRO", "Otro"),
    ]

    nombre = models.CharField(max_length=150)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="productos"
    )
    tipo = models.CharField(max_length=20, choices=TIPO_PRODUCTO, default="VELA")
    descripcion = models.TextField(blank=True, null=True)

    precio = models.PositiveIntegerField(help_text="Precio de venta en CLP")
    costo_estimado = models.PositiveIntegerField(
        default=0,
        help_text="Costo estimado de fabricación en CLP"
    )

    stock_actual = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(default=0)

    aromas_disponibles = models.ManyToManyField(
        Aroma,
        blank=True,
        related_name="productos"
    )
    colores_disponibles = models.ManyToManyField(
        Color,
        blank=True,
        related_name="productos"
    )

    imagen = models.ImageField(
        upload_to="productos/",
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "webp"]
            ),
            validar_tamano_imagen,
        ],
        help_text="Imagen principal del producto. Formatos permitidos: JPG, PNG o WEBP. Máximo 3 MB."
    )

    permite_personalizacion = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @property
    def margen_estimado(self):
        precio = self.precio or 0
        costo_estimado = self.costo_estimado or 0
        return precio - costo_estimado

    @property
    def requiere_reposicion(self):
        stock_actual = self.stock_actual or 0
        stock_minimo = self.stock_minimo or 0
        return stock_actual <= stock_minimo
    
