# One-time bootstrap script for Azure remote Terraform state with native blob lease locking.
param(
    [string]$Location = "francecentral",
    [string]$ResourceGroup = "rg-minishop-tfstate",
    [string]$StorageAccount = "stminishoptfstate01",
    [string]$Container = "tfstate"
)

$ErrorActionPreference = "Stop"

Write-Host "Creating resource group '$ResourceGroup' in '$Location'..."
az group create --name $ResourceGroup --location $Location | Out-Null

Write-Host "Creating storage account '$StorageAccount'..."
az storage account create `
    --name $StorageAccount `
    --resource-group $ResourceGroup `
    --location $Location `
    --sku Standard_LRS `
    --encryption-services blob `
    --min-tls-version TLS1_2 `
    --allow-blob-public-access false | Out-Null

Write-Host "Enabling blob versioning..."
az storage account blob-service-properties update `
    --account-name $StorageAccount `
    --resource-group $ResourceGroup `
    --enable-versioning true | Out-Null

Write-Host "Creating private container '$Container'..."
az storage container create `
    --name $Container `
    --account-name $StorageAccount `
    --auth-mode login | Out-Null

Write-Host "`nDone! Initialize Terraform with:"
Write-Host "cd terraform"
Write-Host "terraform init -backend-config=`"resource_group_name=$ResourceGroup`" -backend-config=`"storage_account_name=$StorageAccount`" -backend-config=`"container_name=$Container`" -backend-config=`"key=minishop.terraform.tfstate`""
