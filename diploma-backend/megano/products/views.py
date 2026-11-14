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


from django.shortcuts import get_object_or_404
from .models import Category, Review
from .serializers import CategorySerializer, ProductFullSerializer, ReviewSerializer


class CategoriesAPIView(APIView):
    def get(self, request):
        categories = Category.objects.filter(parent__isnull=True).prefetch_related(
            "subcategories"
        )
        serializer = CategorySerializer(categories, many=True)
        return Response(serializer.data)


class PopularProductsAPIView(APIView):
    def get(self, request):
        products = Product.objects.order_by("-sales_count")[:8]
        serializer = ProductShortSerializer(products, many=True)
        return Response(serializer.data)


class LimitedProductsAPIView(APIView):
    def get(self, request):
        products = Product.objects.filter(is_limited=True)[:16]
        serializer = ProductShortSerializer(products, many=True)
        return Response(serializer.data)


class BannersAPIView(APIView):
    def get(self, request):
        products = Product.objects.filter(is_banner=True)[:3]
        serializer = ProductShortSerializer(products, many=True)
        return Response(serializer.data)


class ProductDetailAPIView(APIView):
    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        serializer = ProductFullSerializer(product)
        return Response(serializer.data)


class ProductReviewAPIView(APIView):
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        Review.objects.create(
            product=product,
            author_name=request.data.get("author", "Аноним"),
            text=request.data.get("text", ""),
            rating=request.data.get("rate", 5),
        )
        reviews = product.reviews.all()
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class TagsAPIView(APIView):
    def get(self, request):
        return Response([], status=status.HTTP_200_OK)
