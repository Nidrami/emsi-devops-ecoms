from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from shop.models import Order, Product


@pytest.fixture
def sample_product(db):
    return Product.objects.create(
        name="Test Laptop Stand",
        slug="test-laptop-stand",
        description="Ergonomic aluminum stand.",
        price=Decimal("45.00"),
        stock=5,
        category="accessories",
        image_emoji="💻",
    )


@pytest.fixture
def test_user(db):
    return User.objects.create_user(
        username="alice", email="alice@example.com", password="StrongPassword123!"
    )


@pytest.mark.django_db
def test_health_live(client):
    res = client.get(reverse("health_live"))
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


@pytest.mark.django_db
def test_health_ready(client):
    res = client.get(reverse("health_ready"))
    assert res.status_code == 200
    assert res.json()["status"] == "ready"


@pytest.mark.django_db
def test_metrics_endpoint(client):
    client.get(reverse("product_list"))
    res = client.get(reverse("metrics"))
    assert res.status_code == 200
    body = res.content.decode("utf-8")
    assert "minishop_http_requests_total" in body
    assert "minishop_http_request_duration_seconds" in body


@pytest.mark.django_db
@override_settings(ENABLE_CHAOS_ENDPOINTS=False)
def test_chaos_endpoints_disabled_by_default(client):
    assert client.get(reverse("ops_slow")).status_code == 404
    assert client.get(reverse("ops_error")).status_code == 404


@pytest.mark.django_db
@override_settings(ENABLE_CHAOS_ENDPOINTS=True)
def test_ops_error_when_enabled(client):
    res = client.get(reverse("ops_error"))
    assert res.status_code == 500


@pytest.mark.django_db
def test_product_list_and_filter(client, sample_product):
    res = client.get(reverse("product_list"))
    assert res.status_code == 200
    assert sample_product.name.encode() in res.content

    res_filtered = client.get(reverse("product_list"), {"q": "Laptop", "category": "accessories"})
    assert res_filtered.status_code == 200
    assert sample_product.name.encode() in res_filtered.content

    res_empty = client.get(reverse("product_list"), {"q": "DoesNotExist"})
    assert b"No products found" in res_empty.content


@pytest.mark.django_db
def test_product_detail(client, sample_product):
    res = client.get(reverse("product_detail", kwargs={"slug": sample_product.slug}))
    assert res.status_code == 200
    assert sample_product.description.encode() in res.content


@pytest.mark.django_db
def test_register_and_logout(client):
    res = client.post(
        reverse("register"),
        {
            "username": "bob",
            "email": "bob@example.com",
            "password1": "ComplexPass99!",
            "password2": "ComplexPass99!",
        },
        follow=True,
    )
    assert res.status_code == 200
    assert User.objects.filter(username="bob").exists()
    assert res.wsgi_request.user.is_authenticated

    client.post(reverse("logout"))
    res_orders = client.get(reverse("order_list"))
    assert res_orders.status_code == 302


@pytest.mark.django_db
def test_cart_add_remove_and_checkout(client, test_user, sample_product):
    # Add item to cart
    res = client.post(reverse("cart_add", kwargs={"product_id": sample_product.id}), {"quantity": 2})
    assert res.status_code == 302

    # Unauthenticated checkout redirects to login
    res_unauth = client.post(reverse("checkout"))
    assert res_unauth.status_code == 302
    assert "/login/" in res_unauth.url

    # Login and checkout
    client.force_login(test_user)
    res_checkout = client.post(reverse("checkout"), follow=True)
    assert res_checkout.status_code == 200

    sample_product.refresh_from_db()
    assert sample_product.stock == 3
    order = Order.objects.get(user=test_user)
    assert order.total_amount == Decimal("90.00")
    assert order.items.count() == 1

    # Add and remove from cart
    client.post(reverse("cart_add", kwargs={"product_id": sample_product.id}), {"quantity": 1})
    client.post(reverse("cart_remove", kwargs={"product_id": sample_product.id}))
    res_cart = client.get(reverse("cart_detail"))
    assert b"Your cart is empty" in res_cart.content


@pytest.mark.django_db
def test_checkout_insufficient_stock(client, test_user, sample_product):
    client.force_login(test_user)
    client.post(reverse("cart_add", kwargs={"product_id": sample_product.id}), {"quantity": 2})
    sample_product.stock = 1
    sample_product.save()

    res = client.post(reverse("checkout"), follow=True)
    assert b"Insufficient stock" in res.content
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_seed_products_idempotent():
    call_command("seed_products")
    count_first = Product.objects.count()
    assert count_first >= 5
    call_command("seed_products")
    assert Product.objects.count() == count_first
