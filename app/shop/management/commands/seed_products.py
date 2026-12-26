from decimal import Decimal

from django.core.management.base import BaseCommand

from shop.models import Product

SAMPLE_PRODUCTS = [
    {
        "name": "DevOps Mechanical Keyboard",
        "slug": "devops-mechanical-keyboard",
        "description": "Compact 75% tactile mechanical keyboard built for long pipeline debugging sessions.",
        "price": Decimal("89.99"),
        "stock": 25,
        "category": "electronics",
        "image_emoji": "⌨️",
    },
    {
        "name": "Cloud Noise-Canceling Headset",
        "slug": "cloud-noise-canceling-headset",
        "description": "Wireless headset with 40h battery life for crisp standups and focused coding.",
        "price": Decimal("129.00"),
        "stock": 15,
        "category": "electronics",
        "image_emoji": "🎧",
    },
    {
        "name": "Kubernetes in Action Book",
        "slug": "kubernetes-in-action-book",
        "description": "Practical guide to pods, deployments, ingress, HPA, and production orchestration.",
        "price": Decimal("42.50"),
        "stock": 40,
        "category": "books",
        "image_emoji": "📘",
    },
    {
        "name": "Terraform Up & Running Book",
        "slug": "terraform-up-and-running",
        "description": "Master Infrastructure as Code, modules, and remote state locking on Azure & AWS.",
        "price": Decimal("39.99"),
        "stock": 30,
        "category": "books",
        "image_emoji": "📗",
    },
    {
        "name": "Docker Whale Hoodie",
        "slug": "docker-whale-hoodie",
        "description": "Heavyweight cotton hoodie featuring minimalist container artwork.",
        "price": Decimal("49.00"),
        "stock": 50,
        "category": "apparel",
        "image_emoji": "🧥",
    },
    {
        "name": "USB-C Multi-Port Dock",
        "slug": "usb-c-multi-port-dock",
        "description": "7-in-1 aluminum hub with HDMI 4K, Ethernet, and 100W Power Delivery.",
        "price": Decimal("54.90"),
        "stock": 20,
        "category": "accessories",
        "image_emoji": "🔌",
    },
]


class Command(BaseCommand):
    help = "Seed initial sample products idempotently."

    def handle(self, *args, **options):
        created_count = 0
        for data in SAMPLE_PRODUCTS:
            _, created = Product.objects.get_or_create(slug=data["slug"], defaults=data)
            if created:
                created_count += 1
        self.stdout.write(
            self.style.SUCCESS(f"Seed complete: {created_count} new product(s) created.")
        )
