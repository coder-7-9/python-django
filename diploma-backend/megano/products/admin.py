from django.contrib import admin
from django.db.models import Avg
from django.utils.safestring import mark_safe
from .models import (
    Category,
    Product,
    ProductImage,
    ProductSpecification,
    Review,
    Specification,
)


class SoftDeleteAdminMixin:
    """Мягкое удаление без блокировки из-за PROTECT в заказах"""

    def get_deleted_objects(self, objs, request):
        deleted_objects = [str(obj) for obj in objs]
        model_count = {self.model._meta.verbose_name_plural: len(objs)}
        perms_needed = set()
        protected = []
        return deleted_objects, model_count, perms_needed, protected

    def delete_model(self, request, obj):
        obj.is_deleted = True
        obj.save()

    def delete_queryset(self, request, queryset):
        queryset.update(is_deleted=True)


class ProductImageInline(admin.TabularInline):
    """Загружать несколько картинок"""

    model = ProductImage
    extra = 3
    readonly_fields = ["preview"]

    def preview(self, obj):
        if obj.image:
            return mark_safe(f'<img src="{obj.image.url}" width="70" height="auto">')
        return "Нет картинки"

    preview.short_description = "Превью"


class ProductSpecificationInline(admin.TabularInline):
    model = ProductSpecification
    extra = 1


@admin.register(Category)
class CategoryAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = ["id", "title", "slug", "parent", "is_deleted"]
    prepopulated_fields = {"slug": ("title",)}
    list_filter = ["parent", "is_deleted"]
    search_fields = ["title"]


@admin.register(Specification)
class SpecificationAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "filter_type"]
    search_fields = ["title"]


@admin.register(Product)
class ProductAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = [
        "id",
        "title",
        "price",
        "stock",
        "get_rating",
        "is_deleted",
        "created_at",
    ]
    list_filter = ["category", "is_limited", "is_banner", "is_deleted"]
    search_fields = ["title", "manufacturer", "description"]

    inlines = [ProductImageInline, ProductSpecificationInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_admin_rating=Avg("reviews__rating"))

    def get_rating(self, obj):
        return round(obj._admin_rating, 2) if obj._admin_rating else "0.0"

    get_rating.short_description = "Средний рейтинг"
    get_rating.admin_order_field = "_admin_rating"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["id", "product", "author_name", "rating", "created_at"]
    list_filter = ["rating", "created_at"]
    search_fields = ["author_name", "text", "product__title"]
