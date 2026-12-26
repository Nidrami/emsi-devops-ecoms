output "resource_group_name" {
  value = azurerm_resource_group.main.name
}

output "vm_public_ip" {
  description = "Public IP of the K3s host VM"
  value       = module.compute.public_ip_address
}

output "storage_account_name" {
  description = "Azure Storage Account created for backups/artifacts"
  value       = module.storage.storage_account_name
}

output "ssh_command" {
  value = "ssh ${var.admin_username}@${module.compute.public_ip_address}"
}

output "app_urls" {
  description = "Zero-DNS HTTPS URLs powered by nip.io"
  value = {
    dev     = "http://dev.${module.compute.public_ip_address}.nip.io"
    recette = "http://recette.${module.compute.public_ip_address}.nip.io"
    prod    = "http://prod.${module.compute.public_ip_address}.nip.io"
    grafana = "http://grafana.${module.compute.public_ip_address}.nip.io"
  }
}
