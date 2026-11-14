from django.contrib import admin
from .models import DeliverySettings, Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'full_name', 'status', 'total_cost', 'created_at')
    list_filter = ('status', 'delivery_type', 'payment_type')
    inlines = [OrderItemInline]

@admin.register(DeliverySettings)
class DeliverySettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        if DeliverySettings.objects.exists():
            return False
        return True
