import re
from rest_framework import serializers
from .models import Order


class PaymentValidationSerializer(serializers.Serializer):
    account_number = serializers.CharField(max_length=8, min_length=1)

    def validate_account_number(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Номер должен состоять только из цифр.")
        if len(value) > 8:
            raise serializers.ValidationError("Номер не должен быть длиннее 8 цифр.")
        if int(value) % 2 != 0:
            raise serializers.ValidationError("Номер должен быть чётным числом.")
        return value


class OrderItemSerializer(serializers.Serializer):
    """Проверка товара при создании заказа"""

    id = serializers.IntegerField(min_value=1)
    count = serializers.IntegerField(min_value=1)


class OrderConfirmationSerializer(serializers.Serializer):
    fullName = serializers.CharField(
        max_length=255,
        error_messages={
            "required": "Введите Ф. И. О.",
            "blank": "Ф. И. О. не может быть пустым",
        },
    )

    email = serializers.EmailField(
        error_messages={
            "required": "Введите email",
            "blank": "Email не может быть пустым",
            "invalid": "Введите корректный email",
        },
    )

    phone = serializers.CharField(
        max_length=20,
        error_messages={
            "required": "Введите номер телефона",
            "blank": "Телефон не может быть пустым",
        },
    )

    city = serializers.CharField(
        max_length=100,
        error_messages={
            "required": "Введите город",
            "blank": "Город не может быть пустым",
        },
    )

    address = serializers.CharField(
        error_messages={
            "required": "Введите адрес доставки",
            "blank": "Адрес не может быть пустым",
        },
    )

    deliveryType = serializers.ChoiceField(
        choices=[
            ("ordinary", "Обычная доставка"),
            ("delivery", "Доставка"),
            ("express", "Экспресс-доставка"),
        ],
        default="ordinary",
    )

    paymentType = serializers.ChoiceField(
        choices=Order.PAYMENT_CHOICES,
        default="online",
    )

    comment = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_phone(self, value):
        digits = re.sub(r"\D", "", value)
        if len(digits) < 10 or len(digits) > 15:
            raise serializers.ValidationError("Введите корректный номер телефона (от 10 до 15 цифр)")
        return value
