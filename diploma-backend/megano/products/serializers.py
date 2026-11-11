from rest_framework import serializers
from .models import Product


class ProductShortSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source='category.title', read_only=True)
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field='name')
    
    class Meta:
        model = Product
        fields = [
            'id',
            'category',
            'price',
            'count',
            'title',
            'rating'
        ]
