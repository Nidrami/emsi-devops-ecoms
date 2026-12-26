#!/bin/sh
set -e

echo "[entrypoint] Running database migrations..."
python manage.py migrate --noinput

echo "[entrypoint] Seeding initial products (idempotent)..."
python manage.py seed_products

echo "[entrypoint] Starting application server..."
exec "$@"
