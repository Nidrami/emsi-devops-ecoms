import logging
import time
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import connection, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from shop.forms import RegisterForm
from shop.metrics import ORDERS_CREATED_TOTAL, USERS_REGISTERED_TOTAL
from shop.models import Order, OrderItem, Product

logger = logging.getLogger("minishop.views")


def health_live(request):
    return JsonResponse({"status": "ok", "env": settings.APP_ENV, "version": settings.APP_VERSION})


def health_ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception as exc:
        logger.error("Readiness check failed: %s", exc)
        return JsonResponse({"status": "unready", "error": "database_unavailable"}, status=503)
    return JsonResponse({"status": "ready", "database": "ok"})


def metrics_view(request):
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)


def ops_slow(request):
    if not settings.ENABLE_CHAOS_ENDPOINTS:
        return JsonResponse({"error": "disabled"}, status=404)
    time.sleep(0.5)
    return JsonResponse({"status": "slow_response", "delay_ms": 500})


def ops_error(request):
    if not settings.ENABLE_CHAOS_ENDPOINTS:
        return JsonResponse({"error": "disabled"}, status=404)
    logger.error("Simulated 500 error triggered via /ops/error")
    return JsonResponse({"error": "simulated_internal_error"}, status=500)


def product_list(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    products = Product.objects.all()
    if query:
        products = products.filter(name__icontains=query)
    if category:
        products = products.filter(category=category)
    return render(
        request,
        "shop/product_list.html",
        {
            "products": products,
            "categories": Product.CATEGORY_CHOICES,
            "selected_category": category,
            "query": query,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    return render(request, "shop/product_detail.html", {"product": product})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("product_list")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            USERS_REGISTERED_TOTAL.inc()
            login(request, user)
            logger.info("User registered: %s", user.username)
            messages.success(request, "Account created! Welcome to MiniShop.")
            return redirect("product_list")
    else:
        form = RegisterForm()
    return render(request, "registration/register.html", {"form": form})


def _get_cart_items(session):
    cart = session.get("cart", {})
    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.objects.filter(id__in=product_ids)
    items = []
    total = Decimal("0.00")
    for product in products:
        qty = int(cart.get(str(product.id), 0))
        if qty > 0:
            subtotal = product.price * qty
            total += subtotal
            items.append({"product": product, "quantity": qty, "subtotal": subtotal})
    return items, total


def cart_detail(request):
    items, total = _get_cart_items(request.session)
    return render(request, "shop/cart.html", {"items": items, "total": total})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    try:
        qty = max(1, int(request.POST.get("quantity", 1)))
    except ValueError:
        qty = 1
    cart = request.session.get("cart", {})
    key = str(product.id)
    new_qty = min(product.stock, cart.get(key, 0) + qty)
    if product.stock == 0:
        messages.error(request, f"{product.name} is out of stock.")
    else:
        cart[key] = new_qty
        request.session["cart"] = cart
        request.session.modified = True
        messages.success(request, f"Added {product.name} to your cart.")
    return redirect("cart_detail")


@require_POST
def cart_remove(request, product_id):
    cart = request.session.get("cart", {})
    key = str(product_id)
    if key in cart:
        del cart[key]
        request.session["cart"] = cart
        request.session.modified = True
        messages.info(request, "Item removed from cart.")
    return redirect("cart_detail")


@login_required
@require_POST
def checkout(request):
    cart = request.session.get("cart", {})
    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect("cart_detail")

    with transaction.atomic():
        product_ids = [int(pid) for pid in cart.keys()]
        products = {
            p.id: p for p in Product.objects.select_for_update().filter(id__in=product_ids)
        }
        order = Order.objects.create(user=request.user, status="paid", total_amount=Decimal("0.00"))
        total = Decimal("0.00")

        for pid_str, qty in cart.items():
            pid = int(pid_str)
            qty = int(qty)
            product = products.get(pid)
            if not product or qty <= 0:
                continue
            if product.stock < qty:
                transaction.set_rollback(True)
                messages.error(request, f"Insufficient stock for {product.name}.")
                return redirect("cart_detail")
            product.stock -= qty
            product.save(update_fields=["stock"])
            OrderItem.objects.create(
                order=order, product=product, quantity=qty, unit_price=product.price
            )
            total += product.price * qty

        if total == 0:
            transaction.set_rollback(True)
            messages.warning(request, "No valid items in your cart.")
            return redirect("cart_detail")

        order.total_amount = total
        order.save(update_fields=["total_amount"])

    request.session["cart"] = {}
    request.session.modified = True
    ORDERS_CREATED_TOTAL.inc()
    logger.info("Order #%s created by %s total=%s", order.pk, request.user.username, total)
    messages.success(request, f"Order #{order.pk} confirmed! Thank you for your purchase.")
    return redirect("order_list")


@login_required
def order_list(request):
    orders = request.user.orders.prefetch_related("items__product").all()
    return render(request, "shop/orders.html", {"orders": orders})
