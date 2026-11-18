import random
import threading
import time
from decimal import Decimal

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from products.models import Product
from products.serializers import ProductShortSerializer
from .models import BasketItem, DeliverySettings, Order, OrderItem
from .serializers import OrderConfirmationSerializer, OrderItemSerializer


def get_accessible_order(request, pk):
    """Возвращает заказ, доступный текущему пользователю."""
    order = get_object_or_404(
        Order,
        pk=pk,
        is_deleted=False,
    )

    if order.user_id is not None:
        if not request.user.is_authenticated or order.user_id != request.user.pk:
            raise Http404("Заказ не найден")
    else:
        guest_order_ids = request.session.get("guest_order_ids", [])
        if order.pk not in guest_order_ids:
            raise Http404("Заказ не найден")

    return order


def payment_redirect_view(request, pk):
    """Отдаёт нужный шаблон оплаты в зависимости от выбранного способа."""
    order = get_accessible_order(request, pk)

    if order.payment_type == "someone":
        return render(request, "frontend/paymentsomeone.html")
    return render(request, "frontend/payment.html")


def process_payment_in_background(order_id, number):
    """Фоновая имитация очереди и запроса на фиктивный сервис оплаты."""
    time.sleep(3)
    order = Order.objects.get(pk=order_id)

    # Чётный и не заканчивается на ноль -> оплата подтверждается
    if number % 2 == 0 and number % 10 != 0:
        order.status = "paid"
        order.payment_error = ""
        order.save()

        # Обновляем счётчик продаж и остаток товаров
        for item in order.items.all():
            item.product.sales_count += item.quantity
            item.product.stock = max(0, item.product.stock - item.quantity)
            item.product.save()
    else:
        # Заканчивается на ноль -> случайная ошибка оплаты
        order.status = "failed"
        order.payment_error = random.choice(
            ["Недостаточно средств", "Ошибка банка", "Счёт заблокирован"]
        )
        order.save()


def merge_session_basket_to_db(request, user):
    """Переносит товары из корзины сессии в БД при авторизации и очищает сессию."""
    session_basket = request.session.get("basket", {})
    if not session_basket:
        return

    product_ids = [int(pid) for pid in session_basket.keys() if str(pid).isdigit()]
    products = {
        product.id: product
        for product in Product.objects.filter(id__in=product_ids, is_deleted=False)
    }

    for pid_str, count in session_basket.items():
        if not str(pid_str).isdigit():
            continue
        product = products.get(int(pid_str))
        if not product or product.stock <= 0:
            continue

        basket_item, _ = BasketItem.objects.get_or_create(
            user=user,
            product=product,
            defaults={"quantity": 0},
        )
        new_quantity = min(basket_item.quantity + int(count), product.stock)
        if new_quantity > 0:
            basket_item.quantity = new_quantity
            basket_item.save()
        else:
            basket_item.delete()

    request.session.pop("basket", None)
    request.session.modified = True


def get_basket_data(request):
    """Формирует список товаров в корзине (из БД для авторизованных, из сессии для гостей)."""
    items = []

    if request.user.is_authenticated:
        basket_items = (
            BasketItem.objects
            .select_related("product")
            .filter(user=request.user, product__is_deleted=False)
        )
        for item in basket_items:
            data = ProductShortSerializer(item.product).data
            data["count"] = item.quantity
            items.append(data)
        return items

    basket = request.session.get("basket", {})
    product_ids = [int(pid) for pid in basket.keys() if str(pid).isdigit()]
    products = Product.objects.filter(id__in=product_ids, is_deleted=False)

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
        product = get_object_or_404(Product, id=product_id, is_deleted=False)

        if request.user.is_authenticated:
            basket_item, _ = BasketItem.objects.get_or_create(
                user=request.user,
                product=product,
                defaults={"quantity": 0},
            )
            new_count = min(basket_item.quantity + count, product.stock)
            if new_count > 0:
                basket_item.quantity = new_count
                basket_item.save()
            else:
                basket_item.delete()
            return Response(get_basket_data(request), status=status.HTTP_200_OK)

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

        if request.user.is_authenticated:
            basket_item = BasketItem.objects.filter(
                user=request.user,
                product_id=product_id,
            ).first()
            if basket_item:
                if basket_item.quantity > count:
                    basket_item.quantity -= count
                    basket_item.save()
                else:
                    basket_item.delete()
            return Response(get_basket_data(request), status=status.HTTP_200_OK)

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
        orders = (
            Order.objects
            .filter(user=request.user, is_deleted=False)
            .prefetch_related("items__product__images")
            .order_by("-created_at")
)
        result = [self._serialize_order(order) for order in orders]
        return Response(result, status=status.HTTP_200_OK)

    def post(self, request):
        if not isinstance(request.data, list) or not request.data:
            return Response(
                {"error": "Корзина не должна быть пустой"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = OrderItemSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        items_data = serializer.validated_data

        quantities = {}
        for item in items_data:
            product_id = item["id"]
            count = item["count"]
            quantities[product_id] = quantities.get(product_id, 0) + count

        with transaction.atomic():
            products = {
                product.id: product
                for product in Product.objects.select_for_update().filter(
                    id__in=quantities.keys(),
                    is_deleted=False,
                )
            }

            total = Decimal("0.00")

            for product_id, count in quantities.items():
                product = products.get(product_id)

                if product is None:
                    return Response(
                        {"error": f"Товар {product_id} не найден"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if count > product.stock:
                    return Response(
                        {"error": f"Недостаточно товара «{product.title}» на складе"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                total += product.price * count

            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                full_name="",
                email="",
                phone="",
                city="",
                address="",
                total_cost=total,
            )

            order_items = [
                OrderItem(
                    order=order,
                    product=products[product_id],
                    price=products[product_id].price,
                    quantity=count,
                )
                for product_id, count in quantities.items()
            ]
            OrderItem.objects.bulk_create(order_items)

            if not request.user.is_authenticated:
                guest_order_ids = request.session.get("guest_order_ids", [])
                guest_order_ids.append(order.id)
                request.session["guest_order_ids"] = guest_order_ids
                request.session.modified = True

        return Response({"orderId": order.id}, status=status.HTTP_200_OK)

    def _serialize_order(self, order):
        products = []
        for item in order.items.select_related("product").all():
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
            "city": order.city,
            "address": order.address,
            "products": products,
        }


class OrderDetailAPIView(APIView):
    def get(self, request, pk):
        order = get_accessible_order(request, pk)
        return Response(OrdersAPIView()._serialize_order(order), status=status.HTTP_200_OK)

    def post(self, request, pk):
        order = get_accessible_order(request, pk)

        serializer = OrderConfirmationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        delivery_type = data.get("deliveryType", "ordinary")
        if delivery_type == "ordinary":
            delivery_type = "delivery"

        settings_obj = DeliverySettings.objects.first()
        express_price = settings_obj.express_price if settings_obj else Decimal("500.00")
        free_threshold = settings_obj.free_delivery_threshold if settings_obj else Decimal("2000.00")
        standard_price = settings_obj.standard_delivery_price if settings_obj else Decimal("200.00")

        items_total = sum(item.price * item.quantity for item in order.items.all())

        if delivery_type == "express":
            delivery_cost = express_price
        elif items_total < free_threshold:
            delivery_cost = standard_price
        else:
            delivery_cost = Decimal("0.00")

        order.full_name = data["fullName"]
        order.email = data["email"]
        order.phone = data["phone"]
        order.delivery_type = delivery_type
        order.city = data["city"]
        order.address = data["address"]
        order.payment_type = data.get("paymentType", "online")
        order.comment = data.get("comment", "")
        order.delivery_cost = delivery_cost
        order.total_cost = items_total + delivery_cost
        order.save()

        if request.user.is_authenticated:
            BasketItem.objects.filter(user=request.user).delete()
        else:
            request.session.pop("basket", None)
            request.session.modified = True

        return Response({"orderId": order.id}, status=status.HTTP_200_OK)


class PaymentAPIView(APIView):
    def post(self, request, pk):
        order = get_accessible_order(request, pk)

        raw_number = str(request.data.get("number", ""))
        digits = "".join(ch for ch in raw_number if ch.isdigit())

        if not digits or len(digits) > 8:
            return Response({"error": "Введите число до 8 цифр"}, status=status.HTTP_400_BAD_REQUEST)

        number = int(digits)
        if number % 2 != 0:
            return Response({"error": "Номер должен быть чётным"}, status=status.HTTP_400_BAD_REQUEST)

        order.status = "processing"
        order.payment_error = ""
        order.save()

        thread = threading.Thread(
            target=process_payment_in_background,
            args=(order.id, number),
        )
        thread.start()

        return Response(
            {
                "status": "processing",
                "message": "Ждём подтверждения оплаты от платёжной системы",
            },
            status=status.HTTP_200_OK,
        )
