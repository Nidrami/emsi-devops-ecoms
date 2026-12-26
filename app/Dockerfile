# ==============================================================================
# Stage 1: Build Python wheels
# ==============================================================================
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip wheel --wheel-dir /wheels -r requirements.txt

# ==============================================================================
# Stage 2: Minimal non-root runtime image
# ==============================================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOME=/app \
    PATH="/home/appuser/.local/bin:$PATH"

# Create non-root user & group (UID/GID 10001)
RUN groupadd --gid 10001 appgroup && \
    useradd --uid 10001 --gid appgroup --shell /usr/sbin/nologin --create-home appuser

WORKDIR ${APP_HOME}

# Copy prebuilt wheels and install without cache
COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && \
    rm -rf /wheels

# Copy application code
COPY --chown=appuser:appgroup manage.py ./
COPY --chown=appuser:appgroup ecoms ./ecoms
COPY --chown=appuser:appgroup shop ./shop
COPY --chown=appuser:appgroup static ./static
COPY --chown=appuser:appgroup templates ./templates
COPY --chown=appuser:appgroup entrypoint.sh ./entrypoint.sh

# Normalize line endings just in case built from Windows, and make executable
RUN sed -i 's/\r$//' entrypoint.sh && chmod +x entrypoint.sh && \
    mkdir -p /app/staticfiles && chown -R appuser:appgroup /app

USER appuser

# Collect static assets at build time using a safe build-only dummy key (not persisted in ENV)
RUN DEBUG=true python manage.py collectstatic --noinput

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)" || exit 1

ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "ecoms.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", "--timeout", "60", "--access-logfile", "-"]
