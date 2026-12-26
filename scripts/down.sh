#!/usr/bin/env bash
# ONE-COMMAND FULL ENVIRONMENT DESTROY
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR/terraform"

echo "==> Destroying Azure infrastructure provisioned by Terraform..."
terraform destroy -auto-approve
rm -f "$ROOT_DIR/kubeconfig" "$ROOT_DIR/ansible/inventory.ini"
echo "==> Done. (Remote tfstate storage account is preserved.)"
