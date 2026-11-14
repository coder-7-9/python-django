import random
from decimal import Decimal
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from products.models import Product
from products.serializers import ProductShortSerializer
from .models import DeliverySettings, Order, OrderItem


def get_basket_data(request):
    """Формирует список товаров в корзине"""
    basket = request.session.get("basket", {})
    product_ids = [int(pid) for pid in basket.keys()]
    products = Product.objects.filter(id__in=product_ids)

    items = []
    for product in products:
        data = ProductShortSerializer(product).data
        data["count"] = basket[str(product.id)]
        items.append(data)
    return items


class BasketAPIView(APIView):
    def get(self, request):
        return Response(get_basket_data(request), status=status.HTTP_200_OK)

    def post(self, request):
        product_id = str(request.data.get("id"))
        count = int(request.data.get("count", 1))
        product = get_object_or_404(Product, id=product_id)

        basket = request.session.get("basket", {})
        current_count = basket.get(product_id, 0)
        new_count = min(current_count + count, product.stock)
        if new_count > 0:
            basket[product_id] = new_count

        request.session["basket"] = basket
        request.session.modified = True
        return Response(get_basket_data(request), status=status.HTTP_200_OK)

    def delete(self, request):
        product_id = str(request.data.get("id"))
        count = int(request.data.get("count", 1))

        basket = request.session.get("basket", {})
        if product_id in basket:
            if basket[product_id] > count:
                basket[product_id] -= count
            else:
                del basket[product_id]

        request.session["basket"] = basket
        request.session.modified = True
        return Response(get_basket_data(request), status=status.HTTP_200_OK)


class OrdersAPIView(APIView):
    def get(self, request):
        if not request.user.is_authenticated:
            return Response([], status=status.HTTP_200_OK)
        orders = Order.objects.filter(user=request.user).order_by("-created_at")
        result = [self._serialize_order(order) for order in orders]
        return Response(result, status=status.HTTP_200_OK)

    def post(self, request):
        items_data = request.data if isinstance(request.data, list) else []
        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            full_name="",
            email="",
            phone="",
            city="",
            address="",
        )
        total = Decimal("0.00")

        for item in items_data:
            product = get_object_or_404(Product, id=item.get("id"))
            qty = int(item.get("count", 1))
            OrderItem.objects.create(
                order=order, product=product, price=product.price, quantity=qty
            )
            total += product.price * qty

        order.total_cost = total
        order.save()
        return Response({"orderId": order.id}, status=status.HTTP_200_OK)

    def _serialize_order(self, order):
        products = []
        for item in order.items.all():
            p_data = ProductShortSerializer(item.product).data
            p_data["count"] = item.quantity
            p_data["price"] = float(item.price)
            products.append(p_data)

        return {
            "id": order.id,
            "createdAt": order.created_at.strftime("%Y-%m-%d %H:%M"),
            "fullName": order.full_name,
            "email": order.email,
            "phone": order.phone,
            "deliveryType": order.delivery_type,
            "paymentType": order.payment_type,
            "totalCost": float(order.total_cost),
            "status": order.status,
            "paymentError": order.payment_error,
            "city": order.city,
            "address": order.address,
            "products": products,
        }


class OrderDetailAPIView(APIView):
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        return Response(
            OrdersAPIView()._serialize_order(order), status=status.HTTP_200_OK
        )

    def post(self, request, pk):
        """Подтверждение заказа на последнем шаге оформления"""
        order = get_object_or_404(Order, pk=pk)
        data = request.data

        order.full_name = data.get("fullName", "")
        order.email = data.get("email", "")
        order.phone = data.get("phone", "")
        order.delivery_type = data.get("deliveryType", "delivery")
        order.payment_type = data.get("paymentType", "card")
        order.city = data.get("city", "")
        order.address = data.get("address", "")
        order.comment = data.get("comment", "")

        settings_obj, _ = DeliverySettings.objects.get_or_create(pk=1)
        items_total = sum(
            (item.price * item.quantity for item in order.items.all()),
            Decimal("0.00"),
        )

        if order.delivery_type == "express":
            delivery_cost = Decimal(str(settings_obj.express_price))
        else:
            threshold = Decimal(str(settings_obj.free_delivery_threshold))
            standard_price = Decimal(str(settings_obj.standard_delivery_price))
            delivery_cost = (
                Decimal("0.00") if items_total >= threshold else standard_price
            )

        order.delivery_cost = delivery_cost
        order.total_cost = items_total + delivery_cost
        order.save()

        # Очистка корзины после оформления
        request.session["basket"] = {}
        request.session.modified = True

        return Response({"orderId": order.id}, status=status.HTTP_200_OK)


class PaymentAPIView(APIView):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)

        # Берём строго поле "number" из JSON (убираем пробелы, если они есть)
        raw_number = str(request.data.get("number", ""))
        digits = "".join(ch for ch in raw_number if ch.isdigit())

        # Проверка по ТЗ: число не длиннее 8 цифр
        if not digits or len(digits) > 8:
            return Response({"error": "Введите число до 8 цифр"}, status=400)

        number = int(digits)
        # Чётный и не заканчивается на ноль -> оплата подтверждена
        if number % 2 == 0 and number % 10 != 0:
            order.status = "paid"
            order.payment_error = ""
            order.save()

            # Обновляем счётчик продаж и остаток товаров
            for item in order.items.all():
                item.product.sales_count += item.quantity
                item.product.stock = max(0, item.product.stock - item.quantity)
                item.product.save()

            return Response({"status": "paid"}, status=200)

        # Иначе -> случайная ошибка оплаты
        order.status = "failed"
        order.payment_error = random.choice(
            ["Недостаточно средств", "Ошибка банка", "Счёт заблокирован"]
        )
        order.save()
        return Response({"error": order.payment_error}, status=400)
