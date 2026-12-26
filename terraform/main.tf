locals {
  name_prefix = "${var.project_name}-${var.environment}"
  common_tags = merge(var.tags, {
    environment = var.environment
  })
}

resource "azurerm_resource_group" "main" {
  name     = "rg-${local.name_prefix}"
  location = var.location
  tags     = local.common_tags
}

module "network" {
  source              = "./modules/network"
  name_prefix         = local.name_prefix
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  admin_cidr          = var.admin_cidr
  tags                = local.common_tags
}

module "storage" {
  source               = "./modules/storage"
  storage_account_name = replace("st${var.project_name}${var.storage_suffix}", "-", "")
  location             = azurerm_resource_group.main.location
  resource_group_name  = azurerm_resource_group.main.name
  tags                 = local.common_tags
}

module "compute" {
  source              = "./modules/compute"
  name_prefix         = local.name_prefix
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  subnet_id           = module.network.subnet_id
  vm_size             = var.vm_size
  admin_username      = var.admin_username
  ssh_public_key      = file(pathexpand(var.ssh_public_key_path))
  tags                = local.common_tags
}

# Automatically generate Ansible inventory so `scripts/up.sh` needs zero manual steps.
resource "local_file" "ansible_inventory" {
  filename = "${path.module}/../ansible/inventory.ini"
  content  = <<-EOT
    [k3s_server]
    ${module.compute.public_ip_address} ansible_user=${var.admin_username} ansible_ssh_common_args='-o StrictHostKeyChecking=no'
  EOT
}
