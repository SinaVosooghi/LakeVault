# -----------------------------------------------------------------------------
# Databricks Module - Azure Databricks Workspace
# -----------------------------------------------------------------------------

# Databricks Access Connector for Unity Catalog
resource "azurerm_databricks_access_connector" "unity" {
  name                = "${var.workspace_name}-access-connector"
  resource_group_name = var.resource_group_name
  location            = var.location

  identity {
    type = "SystemAssigned"
  }

  tags = var.tags
}

# Databricks Workspace (Premium for Unity Catalog)
resource "azurerm_databricks_workspace" "main" {
  name                        = var.workspace_name
  resource_group_name         = var.resource_group_name
  location                    = var.location
  sku                         = var.sku
  managed_resource_group_name = "${var.workspace_name}-managed-rg"

  # Enable features required for Unity Catalog
  custom_parameters {
    no_public_ip                                         = false
    public_subnet_network_security_group_association_id  = null
    private_subnet_network_security_group_association_id = null
    storage_account_name                                 = null
    storage_account_sku_name                             = "Standard_GRS"
  }

  tags = var.tags
}

# Note: Role assignment for Access Connector is managed in the root module
# to centralize IAM management and avoid duplicate assignments
