from django.contrib import admin

from .models import Address, Category, Order, OrderItem, Wishlist, product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "price", "stock")
    list_filter = ("category",)
    search_fields = ("name", "description")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "user", "city", "state", "pincode", "is_default")
    list_filter = ("state", "is_default")
    search_fields = ("full_name", "phone", "city", "pincode")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "quantity", "price", "subtotal")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "total_amount", "order_status", "payment_status", "created_at")
    list_filter = ("order_status", "payment_status")
    inlines = [OrderItemInline]


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "added_at")