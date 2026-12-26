#!/usr/bin/env bash
# Helper to trigger MiniShop alerts in `recette` (or `dev`) for demo & screenshots.
set -euo pipefail

BASE_URL="${1:?Usage: ./scripts/trigger-alerts.sh http://recette.<VM_IP>.nip.io}"

echo "==> [1/2] Triggering HTTP 5xx Error Rate alert (/ops/error)..."
for i in $(seq 1 30); do
  curl -s -o /dev/null "${BASE_URL}/ops/error" &
done
wait

echo "==> [2/2] Triggering High p95 Latency alert (>300ms via /ops/slow)..."
for i in $(seq 1 20); do
  curl -s -o /dev/null "${BASE_URL}/ops/slow" &
done
wait

echo "==> Done! Check Prometheus /alerts, Alertmanager, and Slack/Email within ~1-2 minutes."
echo "==> To test Alert 3 (MiniShopAppDown): kubectl scale deployment/minishop -n recette --replicas=0"
echo "==> Remember to restore: kubectl scale deployment/minishop -n recette --replicas=1"
