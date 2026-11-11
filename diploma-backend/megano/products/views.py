from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Product
from .serializers import ProductShortSerializer


class CatalogAPIView(APIView):
    def get(self, request):
        # 1. Берем все товары из бд
        queryset = Product.objects.all()

        # 2. Простая фильтрация по названию и цене (из GET-параметров)
        name = request.query_params.get('filter[name]')
        min_price = request.query_params.get('filter[minPrice]')
        max_price = request.query_params.get('filter[maxPrice]')

        if name:
            queryset = queryset.filter(title__icontains=name)
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)

        # 3. Сортировка по цене или дате
        sort_by = request.query_params.get('sort', 'id')
        sort_type = request.query_params.get('sortType', 'inc')
        
        prefix = '-' if sort_type == 'dec' else ''
        if sort_by in ['price', 'date', 'id']:
            queryset = queryset.order_by(f"{prefix}{sort_by}")

        # 4. Пропускаем через сериализатор и отдаем фронтенду
        serializer = ProductShortSerializer(queryset, many=True)
        return Response({"items": serializer.data}, status=status.HTTP_200_OK)
