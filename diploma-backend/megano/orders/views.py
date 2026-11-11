from rest_framework.viewsets import ModelViewSet
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Order
from rest_framework import serializers


class SimpleOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = '__all__'

# 1. Представление для заказов
class OrderViewSet(ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = SimpleOrderSerializer

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Order.objects.filter(user=self.request.user)
        return Order.objects.none()

# 2. Представление для оплаты
class PaymentAPIView(APIView):
    def post(self, request):
        return Response(
            {"message": "Ждём подтверждения оплаты от платёжной системы"}, 
            status=status.HTTP_200_OK
        )
