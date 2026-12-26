from prometheus_client import Counter, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "minishop_http_requests_total",
    "Total HTTP requests handled by MiniShop",
    ["method", "endpoint", "status"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "minishop_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0),
)

ORDERS_CREATED_TOTAL = Counter(
    "minishop_orders_created_total",
    "Total number of orders created",
)

USERS_REGISTERED_TOTAL = Counter(
    "minishop_users_registered_total",
    "Total number of users registered",
)
