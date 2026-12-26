#!/usr/bin/env bash
# ==============================================================================
# ONE-COMMAND FULL ENVIRONMENT CREATION (IaC success criterion!)
# Run inside WSL2 / Linux / macOS after `az login` and `bootstrap-tfstate.sh`.
# Required env vars:
#   GITHUB_USER   - your lowercase GitHub username (for GHCR image)
#   GRAFANA_PASS  - password for Grafana admin user
# Optional env vars:
#   TFSTATE_RG    - remote state RG (default: rg-minishop-tfstate)
#   TFSTATE_SA    - remote state Storage Account (default: stminishoptfstate01)
# ==============================================================================
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
GITHUB_USER="${GITHUB_USER:?Set GITHUB_USER (lowercase) before running up.sh}"
GRAFANA_PASS="${GRAFANA_PASS:-$(openssl rand -base64 12)}"
TFSTATE_RG="${TFSTATE_RG:-rg-minishop-tfstate}"
TFSTATE_SA="${TFSTATE_SA:-stminishoptfstate01}"
IMAGE="ghcr.io/${GITHUB_USER}/emsi-devops-ecoms:latest"

echo "==> [1/6] Provisioning Azure infrastructure with Terraform..."
cd "$ROOT_DIR/terraform"
terraform init \
  -backend-config="resource_group_name=$TFSTATE_RG" \
  -backend-config="storage_account_name=$TFSTATE_SA" \
  -backend-config="container_name=tfstate" \
  -backend-config="key=minishop.terraform.tfstate"
terraform apply -auto-approve

VM_IP="$(terraform output -raw vm_public_ip)"
ADMIN_USER="azureuser"
echo "    VM Public IP: $VM_IP"

echo "==> [2/6] Waiting for SSH on $VM_IP..."
until nc -zw3 "$VM_IP" 22 2>/dev/null; do
  sleep 5
done

echo "==> [3/6] Configuring OS, K3s, and Helm with Ansible (idempotent)..."
cd "$ROOT_DIR/ansible"
ansible-playbook -i inventory.ini playbook.yml

echo "==> [4/6] Fetching kubeconfig..."
mkdir -p "$HOME/.kube"
scp -o StrictHostKeyChecking=no "${ADMIN_USER}@${VM_IP}:~/.kube/config" "$ROOT_DIR/kubeconfig"
chmod 600 "$ROOT_DIR/kubeconfig"
export KUBECONFIG="$ROOT_DIR/kubeconfig"

echo "==> [5/6] Deploying isolated Kubernetes environments (dev, recette, prod)..."
cd "$ROOT_DIR"
for ENV in dev recette prod; do
  kubectl create namespace "$ENV" --dry-run=client -o yaml | kubectl apply -f -

  # Generate unique secrets per namespace if not already present (never stored in Git!)
  if ! kubectl get secret minishop-secrets -n "$ENV" >/dev/null 2>&1; then
    PG_PASS="$(openssl rand -hex 16)"
    DJ_KEY="$(openssl rand -hex 32)"
    kubectl create secret generic minishop-secrets -n "$ENV" \
      --from-literal=SECRET_KEY="$DJ_KEY" \
      --from-literal=POSTGRES_PASSWORD="$PG_PASS" \
      --from-literal=DATABASE_URL="postgres://minishop:${PG_PASS}@postgres:5432/minishop"
  fi

  TMP_DIR="$(mktemp -d)"
  cp -r k8s/* "$TMP_DIR/"
  sed -i "s|REPLACE_GITHUB_USER|${GITHUB_USER}|g" "$TMP_DIR/base/deployment.yaml"
  sed -i "s|REPLACE_IP|${VM_IP}|g" "$TMP_DIR/overlays/${ENV}/kustomization.yaml"
  kubectl apply -k "$TMP_DIR/overlays/${ENV}"
  kubectl set image deployment/minishop minishop="$IMAGE" -n "$ENV" || true
  rm -rf "$TMP_DIR"
done

echo "==> [6/6] Installing Monitoring stack (Prometheus, Grafana, Alertmanager, Loki)..."
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null 2>&1 || true
helm repo add grafana https://grafana.github.io/helm-charts >/dev/null 2>&1 || true
helm repo update

kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -

TMP_MON="$(mktemp -d)"
cp -r monitoring/* "$TMP_MON/"
sed -i "s|REPLACE_IP|${VM_IP}|g" "$TMP_MON/prometheus-values.yaml"

helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  -n monitoring -f "$TMP_MON/prometheus-values.yaml" \
  --set grafana.adminPassword="$GRAFANA_PASS"

helm upgrade --install loki grafana/loki-stack \
  -n monitoring -f "$TMP_MON/loki-values.yaml"

kubectl apply -f monitoring/servicemonitor.yaml
kubectl apply -f monitoring/alert-rules.yaml
rm -rf "$TMP_MON"

echo ""
echo "=================================================================="
echo " DEPLOYMENT COMPLETE!"
echo "  dev     : http://dev.${VM_IP}.nip.io"
echo "  recette : http://recette.${VM_IP}.nip.io"
echo "  prod    : http://prod.${VM_IP}.nip.io"
echo "  grafana : http://grafana.${VM_IP}.nip.io  (user: admin)"
echo "  kubeconfig saved to: $ROOT_DIR/kubeconfig"
echo "=================================================================="
