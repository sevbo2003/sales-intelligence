from django.db import models


class Product(models.Model):
    product_id = models.CharField(max_length=100, primary_key=True, db_index=True)
    product_name = models.CharField(max_length=500)
    category = models.CharField(max_length=200, db_index=True)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        db_table = "core_product"
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def __str__(self):
        return f"{self.product_name} ({self.product_id})"


class Sale(models.Model):
    order_id = models.CharField(max_length=100, db_index=True)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="sales",
        db_index=True,
    )
    category = models.CharField(max_length=200, db_index=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()
    revenue = models.DecimalField(max_digits=14, decimal_places=2)
    profit = models.DecimalField(max_digits=14, decimal_places=2)
    order_date = models.DateField(db_index=True)
    region = models.CharField(max_length=100, db_index=True)
    payment_type = models.CharField(max_length=50)

    class Meta:
        db_table = "core_sale"
        verbose_name = "Sale"
        verbose_name_plural = "Sales"
        indexes = [
            models.Index(
                fields=["region", "order_date"],
                name="sale_region_date_idx",
            ),
            models.Index(
                fields=["order_date", "category"],
                name="sale_date_category_idx",
            ),
        ]

    def __str__(self):
        return f"{self.order_id} - {self.product.product_name}"
