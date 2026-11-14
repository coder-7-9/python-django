from django.urls import path
from .views import (
    BasketAPIView,
    OrderDetailAPIView,
    OrdersAPIView,
    PaymentAPIView,
)


urlpatterns = [
    path("basket", BasketAPIView.as_view(), name="basket"),
    path("orders", OrdersAPIView.as_view(), name="orders"),
    path("order/<int:pk>", OrderDetailAPIView.as_view(), name="order-detail"),
    path("payment/<int:pk>", PaymentAPIView.as_view(), name="payment"),
]
