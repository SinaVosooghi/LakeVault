variable "project_name" {
  description = "Name of the project, used as prefix for all resources"
  type        = string
  default     = "govlakehouse"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "location" {
  description = "Azure region for resources"
  type        = string
  default     = "westeurope"
}

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default = {
    Project     = "GovernedLakehouse"
    Environment = "Development"
    ManagedBy   = "Terraform"
  }
}

# Databricks variables
variable "databricks_account_id" {
  description = "Databricks account ID for Unity Catalog"
  type        = string
  sensitive   = true
}

variable "databricks_sku" {
  description = "Databricks workspace SKU (standard, premium, trial)"
  type        = string
  default     = "premium"
}

# Storage variables
variable "storage_account_tier" {
  description = "Storage account tier"
  type        = string
  default     = "Standard"
}

variable "storage_replication_type" {
  description = "Storage replication type"
  type        = string
  default     = "LRS"
}

# Unity Catalog variables
variable "unity_catalog_metastore_name" {
  description = "Name of the Unity Catalog metastore"
  type        = string
  default     = "banking-metastore"
}

variable "unity_admin_group" {
  description = "Admin group for Unity Catalog (must match group names in governance SQL)"
  type        = string
  default     = "data_engineers"
}

# -----------------------------------------------------------------------------
# RESERVED FOR FUTURE USE - Advanced Configuration
# These variables are defined for documentation and future implementation.
# They are not currently wired up in the Terraform configuration.
# -----------------------------------------------------------------------------

# Network variables (optional - not implemented in base configuration)
# To enable: Create a networking module with VNet, subnets, and private endpoints
variable "enable_private_endpoints" {
  description = "[NOT IMPLEMENTED] Enable private endpoints for storage. Requires additional networking module."
  type        = bool
  default     = false
}

variable "vnet_address_space" {
  description = "[NOT IMPLEMENTED] Address space for VNet (if private endpoints enabled)"
  type        = list(string)
  default     = ["10.0.0.0/16"]
}
