from django.contrib import admin
from .models import Product, Sale


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("product_id", "product_name", "category", "cost_price")
    search_fields = ("product_id", "product_name", "category")


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("order_id", "product", "category", "revenue", "order_date", "region")
    list_filter = ("region", "order_date", "category")
    date_hierarchy = "order_date"
    raw_id_fields = ("product",)
