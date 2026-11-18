from django.db.models import Avg
from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductSpecification, Review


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
        fields = ["id", "category", "price", "count", "date", "title", "description", "freeDelivery", "images", "tags", "reviews", "rating"]

    def get_reviews(self, obj):
        if hasattr(obj, "reviews_count"):
            return obj.reviews_count
        return obj.reviews.count()

    def get_rating(self, obj):
        if hasattr(obj, "average_rating"):
            average = obj.average_rating
        else:
            average = obj.reviews.aggregate(Avg("rating"))["rating__avg"]
        return round(average or 0, 1)

    def get_freeDelivery(self, obj):
        # заглушка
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
    author = serializers.CharField(source="author_name", read_only=True)
    email = serializers.EmailField(read_only=True)
    date = serializers.DateTimeField(source="created_at", format="%Y-%m-%d %H:%M", read_only=True)
    rate = serializers.IntegerField(source="rating", min_value=1, max_value=5)

    class Meta:
        model = Review
        fields = ["author", "email", "text", "rate", "date"]


class ProductFullSerializer(ProductShortSerializer):
    fullDescription = serializers.CharField(source="full_description")
    specifications = ProductSpecificationSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)

    class Meta(ProductShortSerializer.Meta):
        fields = ProductShortSerializer.Meta.fields + ["fullDescription", "specifications"]
