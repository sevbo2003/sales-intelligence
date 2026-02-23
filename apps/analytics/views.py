from datetime import date

from django.core.cache import cache
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.services import (
    get_forecast, get_metrics, get_monthly_trend, get_region_performance, get_top_products
)

CACHE_TTL = 300  # 5 min


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _get_query_params(request: Request) -> dict:
    return {
        "start_date": _parse_date(request.query_params.get("start_date")),
        "end_date": _parse_date(request.query_params.get("end_date")),
        "region": request.query_params.get("region") or None,
    }


class MetricsView(APIView):
    def get(self, request: Request) -> Response:
        params = _get_query_params(request)
        has_filters = any([params["start_date"], params["end_date"], params["region"]])

        if not has_filters:
            data = cache.get("api:metrics")
            if data is not None:
                return Response(data)

        data = get_metrics(
            start_date=params["start_date"],
            end_date=params["end_date"],
            region=params["region"],
            use_materialized=not has_filters,
        )

        if not has_filters:
            cache.set("api:metrics", data, CACHE_TTL)
        return Response(data)


class TopProductsView(APIView):
    def get(self, request: Request) -> Response:
        params = _get_query_params(request)
        has_filters = any([params["start_date"], params["end_date"], params["region"]])
        limit = min(int(request.query_params.get("limit", 10)), 100)

        if not has_filters and limit == 10:
            data = cache.get("api:top_products")
            if data is not None:
                return Response(data)

        data = get_top_products(
            limit=limit,
            start_date=params["start_date"],
            end_date=params["end_date"],
            region=params["region"],
            use_materialized=not has_filters,
        )

        if not has_filters and limit == 10:
            cache.set("api:top_products", data, CACHE_TTL)
        return Response(data)


class SalesTrendView(APIView):
    def get(self, request: Request) -> Response:
        params = _get_query_params(request)
        months = min(int(request.query_params.get("months", 12)), 24)
        data = get_monthly_trend(
            start_date=params["start_date"],
            end_date=params["end_date"],
            region=params["region"],
            months=months,
        )
        return Response(data)


class RegionPerformanceView(APIView):
    def get(self, request: Request) -> Response:
        params = _get_query_params(request)
        has_filters = params["start_date"] or params["end_date"]

        if not has_filters:
            data = cache.get("api:region_performance")
            if data is not None:
                return Response(data)

        data = get_region_performance(
            start_date=params["start_date"],
            end_date=params["end_date"],
            use_materialized=not has_filters,
        )

        if not has_filters:
            cache.set("api:region_performance", data, CACHE_TTL)
        return Response(data)


class ForecastView(APIView):
    def get(self, request: Request) -> Response:
        months = min(int(request.query_params.get("months", 3)), 12)
        region = request.query_params.get("region") or None
        data = get_forecast(months_ahead=months, region=region)
        return Response(data)
