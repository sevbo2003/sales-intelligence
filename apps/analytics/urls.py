from django.urls import path

from apps.analytics.views import MetricsView, TopProductsView, SalesTrendView, RegionPerformanceView, ForecastView

urlpatterns = [
    path("metrics", MetricsView.as_view(), name="metrics"),
    path("top-products", TopProductsView.as_view(), name="top-products"),
    path("sales-trend", SalesTrendView.as_view(), name="sales-trend"),
    path("region-performance", RegionPerformanceView.as_view(), name="region-performance"),
    path("forecast", ForecastView.as_view(), name="forecast"),
]
