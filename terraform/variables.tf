variable "project_name" {
  description = "Short project prefix used in Azure resource names"
  type        = string
  default     = "minishop"
}

variable "environment" {
  description = "Environment label for tags and naming (e.g. shared, dev, recette, prod)"
  type        = string
  default     = "devops"
}

variable "location" {
  description = "Azure region (pick one allowed by your Azure for Students policy, e.g. francecentral, westeurope, spaincentral)"
  type        = string
  default     = "francecentral"
}

variable "vm_size" {
  description = "Azure VM size. Standard_B2s (2 vCPU / 4 GB RAM) handles K3s + Prometheus + Loki cheaply."
  type        = string
  default     = "Standard_B2s"
}

variable "admin_username" {
  description = "SSH admin username on the Ubuntu VM"
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key_path" {
  description = "Path to your SSH public key file"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "admin_cidr" {
  description = "CIDR allowed to SSH (22) and access K8s API (6443). Restrict to your IP/32 in production!"
  type        = string
  default     = "0.0.0.0/0"
}

variable "storage_suffix" {
  description = "Globally unique lowercase alphanumeric suffix (4-10 chars) for the Azure Storage Account"
  type        = string
  default     = "emsi01"
}

variable "tags" {
  description = "Common tags applied to all resources"
  type        = map(string)
  default = {
    project    = "emsi-devops-ecoms"
    managed_by = "terraform"
  }
}
