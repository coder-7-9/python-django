from django.urls import path
from .views import (
    BannersAPIView,
    CatalogAPIView,
    CategoriesAPIView,
    LimitedProductsAPIView,
    PopularProductsAPIView,
    ProductDetailAPIView,
    ProductReviewAPIView,
    TagsAPIView,
)

urlpatterns = [
    path("categories", CategoriesAPIView.as_view(), name="categories"),
    path("catalog", CatalogAPIView.as_view(), name="catalog"),
    path("products/popular", PopularProductsAPIView.as_view(), name="popular"),
    path("products/limited", LimitedProductsAPIView.as_view(), name="limited"),
    path("banners", BannersAPIView.as_view(), name="banners"),
    path("product/<int:pk>", ProductDetailAPIView.as_view(), name="product-detail"),
    path(
        "product/<int:pk>/reviews",
        ProductReviewAPIView.as_view(),
        name="product-reviews",
    ),
    path("tags", TagsAPIView.as_view(), name="tags"),
]
