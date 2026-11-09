from django.contrib import admin

from django.contrib import admin
from .models import Category, Specification, Product, ProductSpecification, Review


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'slug']
    prepopulated_fields = {'slug': ('name',)}  # Слаг будет заполняться сам при вводе имени!

@admin.register(Specification)
class SpecificationAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']

class ProductSpecificationInline(admin.TabularInline):
    model = ProductSpecification
    extra = 1

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'price', 'stock', 'rating', 'created_at']
    list_filter = ['category', 'is_limited', 'is_banner']
    search_fields = ['name', 'manufacturer', 'description']
    inlines = [ProductSpecificationInline]  # Характеристики можно заполнять прямо внутри товара

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['id', 'product', 'author_name', 'rating', 'created_at']

