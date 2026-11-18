from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Avg, Count, Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Product, ProductImage, ProductSpecification, Review
from .serializers import (
    CategorySerializer,
    ProductFullSerializer,
    ProductShortSerializer,
    ReviewSerializer,
)


def list_products():
    """Общий оптимизированный QuerySet для карточек товаров."""
    return (
        Product.objects.filter(is_deleted=False, category__is_deleted=False)
        .only(
            "id", "category_id", "title", "description", "price",
            "stock", "created_at", "sort_index", "sales_count",
            "is_limited", "is_banner", "is_deleted",
        )
        .annotate(
            reviews_count=Count("reviews", distinct=True),
            average_rating=Avg("reviews__rating"),
        )
        .prefetch_related(
            Prefetch("images", queryset=ProductImage.objects.select_related("product"))
        )
    )


class CatalogAPIView(APIView):
    def get(self, request):
        queryset = (
            Product.objects.filter(is_deleted=False, category__is_deleted=False)
            .defer("full_description")
            .annotate(
                reviews_count=Count("reviews", distinct=True),
                average_rating=Avg("reviews__rating"),
            )
            .prefetch_related(
                Prefetch("images", queryset=ProductImage.objects.select_related("product"))
            )
        )
        params = request.query_params
        name = params.get("filter[name]")
        manufacturer = params.get("filter[manufacturer]")
        category = params.get("category") or params.get("filter[category]")
        min_price = params.get("filter[minPrice]")
        max_price = params.get("filter[maxPrice]")

        if name:
            queryset = queryset.filter(title__icontains=name)
        if manufacturer:
            queryset = queryset.filter(manufacturer__icontains=manufacturer)
        if category:
            try:
                category_id = int(category)
            except (ValueError, TypeError):
                return Response({"error": "Некорректная категория"}, status=400)
            queryset = queryset.filter(category_id=category_id)

        for key, lookup in ((min_price, "price__gte"), (max_price, "price__lte")):
            if key not in (None, ""):
                try:
                    price = Decimal(str(key))
                except (InvalidOperation, ValueError):
                    return Response({"error": "Некорректная цена"}, status=400)
                queryset = queryset.filter(**{lookup: price})

        for param in params.keys():
            if not (param.startswith("filter[spec_") and param.endswith("]")):
                continue
            spec_id_text = param[len("filter[spec_"):-1]
            try:
                spec_id = int(spec_id_text)
            except ValueError:
                return Response({"error": "Некорректная характеристика"}, status=400)
            values = []
            for raw in params.getlist(param):
                values.extend(v.strip() for v in raw.split(",") if v.strip())
            if values:
                # Каждый фильтр по характеристике выполняется самостоятельно.
                queryset = queryset.filter(
                    specifications__spec_id=spec_id,
                    specifications__value__in=values,
                )

        sort_fields = {
            "id": "id", "price": "price", "date": "created_at",
            "popular": "sales_count", "sales": "sales_count",
            "reviews": "reviews_count", "rating": "average_rating",
        }
        sort_by = params.get("sort", "id")
        sort_type = params.get("sortType", "inc")
        field = sort_fields.get(sort_by, "id")
        direction = "-" if sort_type == "dec" else ""
        queryset = queryset.order_by(f"{direction}{field}", "id").distinct()

        try:
            page_size = int(params.get("limit", 20))
        except (ValueError, TypeError):
            return Response({"error": "Некорректный размер страницы"}, status=400)
        if not 1 <= page_size <= 100:
            return Response({"error": "Размер страницы должен быть от 1 до 100"}, status=400)
        paginator = Paginator(queryset, page_size)
        page = paginator.get_page(params.get("currentPage") or params.get("page") or 1)
        serializer = ProductShortSerializer(page.object_list, many=True)
        return Response({
            "items": serializer.data,
            "currentPage": page.number,
            "lastPage": paginator.num_pages,
        })


class CategoriesAPIView(APIView):
    def get(self, request):
        subcategories = Category.objects.filter(is_deleted=False).only(
            "id", "title", "image", "parent_id"
        )
        categories = (
            Category.objects.filter(parent__isnull=True, is_deleted=False)
            .only("id", "title", "image", "parent_id")
            .prefetch_related(Prefetch("subcategories", queryset=subcategories))
        )
        return Response(CategorySerializer(categories, many=True).data)


class PopularProductsAPIView(APIView):
    def get(self, request):
        products = list_products().order_by("sort_index", "-sales_count", "id")[:8]
        return Response(ProductShortSerializer(products, many=True).data)


class LimitedProductsAPIView(APIView):
    def get(self, request):
        products = list_products().filter(is_limited=True).order_by("id")[:16]
        return Response(ProductShortSerializer(products, many=True).data)


class BannersAPIView(APIView):
    def get(self, request):
        products = list_products().filter(is_banner=True).order_by("id")[:3]
        return Response(ProductShortSerializer(products, many=True).data)


class ProductDetailAPIView(APIView):
    def get(self, request, pk):
        product = get_object_or_404(
            Product.objects.filter(is_deleted=False, category__is_deleted=False)
            .select_related("category")
            .prefetch_related(
                Prefetch("images", queryset=ProductImage.objects.select_related("product")),
                Prefetch(
                    "specifications",
                    queryset=ProductSpecification.objects.select_related("spec"),
                ),
                "reviews",
            ),
            pk=pk,
        )
        return Response(ProductFullSerializer(product).data)


class ProductReviewAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_deleted=False)
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(
            product=product,
            author_name=request.user.get_full_name() or request.user.username,
            email=request.user.email,
        )
        reviews = product.reviews.all()
        return Response(ReviewSerializer(reviews, many=True).data, status=status.HTTP_200_OK)


class TagsAPIView(APIView):
    def get(self, request):
        return Response([], status=status.HTTP_200_OK)
