# Remote state with native Azure Blob Lease locking (IaC-04 / IaC-05).
# Run scripts/bootstrap-tfstate.ps1 (or .sh) once before `terraform init`,
# then pass your values via `-backend-config` or update the placeholders below.
terraform {
  backend "azurerm" {
    # Configured at init time via:
    #   terraform init \
    #     -backend-config="resource_group_name=<RG>" \
    #     -backend-config="storage_account_name=<SA>" \
    #     -backend-config="container_name=tfstate" \
    #     -backend-config="key=minishop.terraform.tfstate"
  }
}
