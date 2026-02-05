# -----------------------------------------------------------------------------
# Governed Lakehouse Data Platform - Main Terraform Configuration
# -----------------------------------------------------------------------------

# Get current Azure client configuration
data "azurerm_client_config" "current" {}

# Get current Azure AD client configuration
data "azuread_client_config" "current" {}

# Random suffix for globally unique names
resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

locals {
  name_prefix = "${var.project_name}-${var.environment}"
  name_suffix = random_string.suffix.result
  
  # Storage account names must be lowercase, alphanumeric, 3-24 chars
  storage_account_name = lower(replace("${var.project_name}${var.environment}${local.name_suffix}", "-", ""))
}

# -----------------------------------------------------------------------------
# Resource Group
# -----------------------------------------------------------------------------

resource "azurerm_resource_group" "main" {
  name     = "${local.name_prefix}-rg"
  location = var.location
  tags     = var.tags
}

# -----------------------------------------------------------------------------
# Storage Module - ADLS Gen2
# -----------------------------------------------------------------------------

module "storage" {
  source = "./modules/storage"

  resource_group_name  = azurerm_resource_group.main.name
  location             = azurerm_resource_group.main.location
  storage_account_name = local.storage_account_name
  account_tier         = var.storage_account_tier
  replication_type     = var.storage_replication_type
  tags                 = var.tags
}

# -----------------------------------------------------------------------------
# Databricks Module
# -----------------------------------------------------------------------------

module "databricks" {
  source = "./modules/databricks"

  resource_group_name   = azurerm_resource_group.main.name
  location              = azurerm_resource_group.main.location
  workspace_name        = "${local.name_prefix}-dbw"
  sku                   = var.databricks_sku
  storage_account_id    = module.storage.storage_account_id
  storage_account_name  = module.storage.storage_account_name
  tags                  = var.tags
}

# -----------------------------------------------------------------------------
# Unity Catalog Module
# -----------------------------------------------------------------------------

module "unity_catalog" {
  source = "./modules/unity-catalog"

  providers = {
    databricks.workspace = databricks.workspace
    databricks.account   = databricks.account
  }

  metastore_name             = var.unity_catalog_metastore_name
  metastore_region           = var.location
  storage_account_id         = module.storage.storage_account_id
  storage_account_name       = module.storage.storage_account_name
  bronze_container_name      = module.storage.bronze_container_name
  silver_container_name      = module.storage.silver_container_name
  gold_container_name        = module.storage.gold_container_name
  databricks_workspace_id    = module.databricks.workspace_id
  access_connector_id        = module.databricks.access_connector_id

  depends_on = [module.databricks, module.storage]
}

# -----------------------------------------------------------------------------
# Role Assignments - Databricks Access to Storage
# -----------------------------------------------------------------------------

# Grant Databricks Access Connector access to storage
resource "azurerm_role_assignment" "databricks_storage_contributor" {
  scope                = module.storage.storage_account_id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = module.databricks.access_connector_principal_id
}
