
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Category(models.Model):
    """Модель категории товаров"""

    title = models.CharField(max_length=100, verbose_name="Название категории")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Slug")
    image = models.ImageField(upload_to="categories/", blank=True, null=True, verbose_name="Изображение")
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True, blank=True, related_name="subcategories")
    is_deleted = models.BooleanField(default=False, verbose_name="Удалена")

    def __str__(self):
        return self.title


class Specification(models.Model):
    """Модель характеристики товара"""

    FILTER_TYPES = (
        ("select", "Выпадающий список"),
        ("checkbox", "Галочка"),
        ("text", "Текст"),
    )

    title = models.CharField(max_length=100, verbose_name="Название характеристики")
    filter_type = models.CharField(max_length=20, choices=FILTER_TYPES, default="text", verbose_name="Тип фильтра")

    def __str__(self):
        return self.title


class Product(models.Model):
    """Модель товара"""

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products", verbose_name="Категория")
    title = models.CharField(max_length=255, verbose_name="Название товара")
    manufacturer = models.CharField(max_length=100, verbose_name="Производитель", blank=True)
    description = models.TextField(verbose_name="Краткое описание товара", blank=True)
    full_description = models.TextField(verbose_name="Полное описание товара", blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена", validators=[MinValueValidator(0.01)])
    stock = models.PositiveIntegerField(default=0, verbose_name="Остаток на складе")
    image = models.ImageField(upload_to="products/", blank=True, null=True, verbose_name="Изображение")
    sales_count = models.PositiveIntegerField(default=0, verbose_name="Популярность (продажи)")
    is_limited = models.BooleanField(default=False, verbose_name="Лимитированное издание")
    is_banner = models.BooleanField(default=False, verbose_name="Показывать в баннерах")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    is_deleted = models.BooleanField(default=False, verbose_name="Удалён")
    sort_index = models.IntegerField(default=0, verbose_name="Индекс сортировки")

    def __str__(self):
        return self.title


class ProductImage(models.Model):
    """Дополнительные изображения товара"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images", verbose_name="Товар")
    image = models.ImageField(upload_to="products/images/", verbose_name="Изображение")


class ProductSpecification(models.Model):
    """Характеристики конкретного товара"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="specifications")
    spec = models.ForeignKey(Specification, on_delete=models.CASCADE, verbose_name="Характеристика")
    value = models.CharField(max_length=255, verbose_name="Значение")

    def __str__(self):
        return f"{self.spec.title}: {self.value}"


class Review(models.Model):
    """Модель отзыва к товару"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews", verbose_name="Товар")
    author_name = models.CharField(max_length=100, verbose_name="Имя автора")
    email = models.EmailField(blank=True, verbose_name="Email автора")
    text = models.TextField(verbose_name="Текст отзыва")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Оценка")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Отзыв от {self.author_name} на {self.product.title}"
