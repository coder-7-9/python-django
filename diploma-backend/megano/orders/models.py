from django.db import models
from django.contrib.auth.models import User
from products.models import Product  # Импортируем вашу модель продукта из соседнего приложения

class DeliverySettings(models.Model):
    """Настройки стоимости доставки для административного интерфейса"""
    express_price = models.DecimalField(max_digits=10, decimal_places=2, default=500.00, verbose_name="Стоимость экспресс-доставки")
    free_delivery_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=2000.00, verbose_name="Порог бесплатной доставки")
    standard_delivery_price = models.DecimalField(max_digits=10, decimal_places=2, default=200.00, verbose_name="Стоимость стандартной доставки")

    class Meta:
        verbose_name = "Настройки доставки"
        verbose_name_plural = "Настройки доставки"

    def __str__(self):
        return "Конфигурация стоимости доставки"


class Order(models.Model):
    DELIVERY_CHOICES = [
        ('delivery', 'Доставка'),
        ('express', 'Экспресс-доставка'),
    ]
    PAYMENT_CHOICES = [
        ('card', 'Онлайн картой'),
        ('random', 'Онлайн со случайного чужого счёта'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Ожидает оплаты'),
        ('processing', 'Ждём подтверждения оплаты'),
        ('paid', 'Оплачен'),
        ('failed', 'Ошибка оплаты'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    
    # Шаг 1: Параметры пользователя
    full_name = models.CharField(max_length=255, verbose_name="ФИО пользователя")
    email = models.EmailField(verbose_name="Email")
    phone = models.CharField(max_length=20, verbose_name="Телефон")
    
    # Шаг 2: Способ доставки
    delivery_type = models.CharField(max_length=20, choices=DELIVERY_CHOICES, default='delivery')
    city = models.CharField(max_length=100, verbose_name="Город")
    address = models.TextField(verbose_name="Адрес доставки")
    delivery_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    # Шаг 3: Способ оплаты
    payment_type = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='card')
    
    # Шаг 4: Подтверждение заказа
    comment = models.TextField(blank=True, default='', verbose_name="Комментарий к заказу")
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Итоговая стоимость")
    
    # Статусы и фиктивная оплата
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус заказа")
    payment_error = models.TextField(blank=True, default='', verbose_name="Текст ошибки оплаты")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"


class OrderItem(models.Model):
    """Товары, добавленные в конкретный заказ"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='order_items')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Товар в заказе"
        verbose_name_plural = "Товары в заказе"
