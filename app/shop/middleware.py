import logging
import time

from shop.metrics import HTTP_REQUEST_DURATION_SECONDS, HTTP_REQUESTS_TOTAL

logger = logging.getLogger("minishop.http")

SKIP_LOG_PATHS = {"/health/live", "/health/ready", "/metrics"}


class MetricsAndLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)
        duration = time.perf_counter() - start

        # Use resolved route pattern to avoid high-cardinality metric labels.
        resolver_match = getattr(request, "resolver_match", None)
        endpoint = resolver_match.route if resolver_match and resolver_match.route else request.path
        if endpoint == "":
            endpoint = "/"
        status_str = str(response.status_code)

        if request.path != "/metrics":
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method, endpoint=endpoint, status=status_str
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=request.method, endpoint=endpoint
            ).observe(duration)

        if request.path not in SKIP_LOG_PATHS:
            logger.info(
                "http_request",
                extra={
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": round(duration * 1000, 2),
                    "remote_addr": request.META.get("REMOTE_ADDR", ""),
                },
            )

        return response
