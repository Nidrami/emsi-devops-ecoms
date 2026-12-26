from django.conf import settings


def cart_and_env(request):
    cart = request.session.get("cart", {})
    cart_count = sum(int(qty) for qty in cart.values()) if isinstance(cart, dict) else 0
    return {
        "cart_count": cart_count,
        "app_env": settings.APP_ENV,
        "app_version": settings.APP_VERSION,
    }
