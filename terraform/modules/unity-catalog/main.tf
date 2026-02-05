# -----------------------------------------------------------------------------
# Unity Catalog Module - Databricks Unity Catalog Configuration
# -----------------------------------------------------------------------------

terraform {
  required_providers {
    databricks = {
      source                = "databricks/databricks"
      configuration_aliases = [databricks.workspace, databricks.account]
    }
  }
}

# -----------------------------------------------------------------------------
# Metastore
# -----------------------------------------------------------------------------

resource "databricks_metastore" "main" {
  provider      = databricks.account
  name          = var.metastore_name
  region        = var.metastore_region
  storage_root  = "abfss://unity-catalog@${var.storage_account_name}.dfs.core.windows.net/"
  force_destroy = true
}

# Assign metastore to workspace
resource "databricks_metastore_assignment" "main" {
  provider     = databricks.account
  metastore_id = databricks_metastore.main.id
  workspace_id = var.databricks_workspace_id
}

# -----------------------------------------------------------------------------
# Storage Credential
# -----------------------------------------------------------------------------

resource "databricks_storage_credential" "main" {
  provider = databricks.workspace
  name     = "datalake-storage-credential"
  
  azure_managed_identity {
    access_connector_id = var.access_connector_id
  }
  
  comment = "Storage credential for ADLS Gen2 data lake access"
  
  depends_on = [databricks_metastore_assignment.main]
}

# -----------------------------------------------------------------------------
# External Locations
# -----------------------------------------------------------------------------

resource "databricks_external_location" "bronze" {
  provider        = databricks.workspace
  name            = "bronze-external-location"
  url             = "abfss://${var.bronze_container_name}@${var.storage_account_name}.dfs.core.windows.net/"
  credential_name = databricks_storage_credential.main.name
  comment         = "External location for Bronze layer (raw data)"
  
  depends_on = [databricks_storage_credential.main]
}

resource "databricks_external_location" "silver" {
  provider        = databricks.workspace
  name            = "silver-external-location"
  url             = "abfss://${var.silver_container_name}@${var.storage_account_name}.dfs.core.windows.net/"
  credential_name = databricks_storage_credential.main.name
  comment         = "External location for Silver layer (standardized data)"
  
  depends_on = [databricks_storage_credential.main]
}

resource "databricks_external_location" "gold" {
  provider        = databricks.workspace
  name            = "gold-external-location"
  url             = "abfss://${var.gold_container_name}@${var.storage_account_name}.dfs.core.windows.net/"
  credential_name = databricks_storage_credential.main.name
  comment         = "External location for Gold layer (curated data products)"
  
  depends_on = [databricks_storage_credential.main]
}

# -----------------------------------------------------------------------------
# Catalogs
# -----------------------------------------------------------------------------

resource "databricks_catalog" "banking_raw" {
  provider     = databricks.workspace
  name         = "banking_raw"
  comment      = "Catalog for raw/bronze layer data"
  storage_root = "abfss://${var.bronze_container_name}@${var.storage_account_name}.dfs.core.windows.net/"
  
  depends_on = [databricks_external_location.bronze]
}

resource "databricks_catalog" "banking_standardized" {
  provider     = databricks.workspace
  name         = "banking_standardized"
  comment      = "Catalog for standardized/silver layer data"
  storage_root = "abfss://${var.silver_container_name}@${var.storage_account_name}.dfs.core.windows.net/"
  
  depends_on = [databricks_external_location.silver]
}

resource "databricks_catalog" "banking_curated" {
  provider     = databricks.workspace
  name         = "banking_curated"
  comment      = "Catalog for curated/gold layer data products"
  storage_root = "abfss://${var.gold_container_name}@${var.storage_account_name}.dfs.core.windows.net/"
  
  depends_on = [databricks_external_location.gold]
}

# -----------------------------------------------------------------------------
# Schemas
# -----------------------------------------------------------------------------

# Bronze schemas - one per country
resource "databricks_schema" "germany" {
  provider     = databricks.workspace
  catalog_name = databricks_catalog.banking_raw.name
  name         = "germany"
  comment      = "Schema for Germany source data"
}

resource "databricks_schema" "netherlands" {
  provider     = databricks.workspace
  catalog_name = databricks_catalog.banking_raw.name
  name         = "netherlands"
  comment      = "Schema for Netherlands source data"
}

# Silver schema
resource "databricks_schema" "customers" {
  provider     = databricks.workspace
  catalog_name = databricks_catalog.banking_standardized.name
  name         = "customers"
  comment      = "Schema for standardized customer data"
}

# Gold schema
resource "databricks_schema" "customer_analytics" {
  provider     = databricks.workspace
  catalog_name = databricks_catalog.banking_curated.name
  name         = "customer_analytics"
  comment      = "Schema for customer analytics data products"
}
