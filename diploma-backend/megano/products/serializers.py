from django.db.models import Avg
from rest_framework import serializers
from .models import (
    Category,
    Product,
    ProductImage,
    ProductSpecification,
    Review,
)


class ProductImageSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()
    alt = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["src", "alt"]

    def get_src(self, obj):
        return obj.image.url if obj.image else ""

    def get_alt(self, obj):
        return obj.product.title


class ProductShortSerializer(serializers.ModelSerializer):
    count = serializers.IntegerField(source="stock", read_only=True)
    date = serializers.DateTimeField(source="created_at", read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    reviews = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    freeDelivery = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "price",
            "count",
            "date",
            "title",
            "description",
            "freeDelivery",
            "images",
            "tags",
            "reviews",
            "rating",
        ]

    def get_reviews(self, obj):
        return obj.reviews.count()

    def get_rating(self, obj):
        avg_rating = obj.reviews.aggregate(Avg("rating"))["rating__avg"]
        return round(avg_rating, 1) if avg_rating else 0

    def get_freeDelivery(self, obj):
        # Заглушка
        return obj.price >= 2000

    def get_tags(self, obj):
        return []

class SubcategorySerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "title", "image"]

    def get_image(self, obj):
        return {"src": obj.image.url, "alt": obj.title} if obj.image else None


class CategorySerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    subcategories = SubcategorySerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "title", "image", "subcategories"]

    def get_image(self, obj):
        return {"src": obj.image.url, "alt": obj.title} if obj.image else None


class ProductSpecificationSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="spec.title")

    class Meta:
        model = ProductSpecification
        fields = ["name", "value"]


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author_name")
    date = serializers.DateTimeField(
        source="created_at", format="%Y-%m-%d %H:%M", read_only=True
    )
    rate = serializers.IntegerField(source="rating")

    class Meta:
        model = Review
        fields = ["author", "text", "rate", "date"]


class ProductFullSerializer(ProductShortSerializer):
    fullDescription = serializers.CharField(source="full_description")
    specifications = ProductSpecificationSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)

    class Meta(ProductShortSerializer.Meta):
        fields = ProductShortSerializer.Meta.fields + [
            "fullDescription",
            "specifications",
        ]
