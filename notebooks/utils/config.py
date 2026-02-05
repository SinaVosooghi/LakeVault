# Databricks notebook source
"""
Shared Configuration Module
===========================
Single source of truth for all pipeline settings.
Import this in any notebook: from utils.config import Config, COUNTRIES

SOLID Principles Applied:
- Single Responsibility: All config in one place
- Open/Closed: Add countries via COUNTRIES dict, no code changes needed
"""

class Config:
    """
    Central configuration for the Governed Lakehouse pipeline.
    Modify values here - changes apply to all notebooks.
    """
    
    # Default storage account (override via spark.conf in production)
    STORAGE_ACCOUNT_DEFAULT = "govlakehousedevXXXXXX"
    
    # Unity Catalog names
    CATALOG_RAW = "banking_raw"
    CATALOG_STANDARDIZED = "banking_standardized"
    CATALOG_CURATED = "banking_curated"
    
    # Schema names
    SCHEMA_CUSTOMERS = "customers"
    SCHEMA_ANALYTICS = "customer_analytics"
    
    # Table names
    TABLE_STANDARDIZED = "customers_standardized"
    TABLE_IDENTITY_MAP = "customer_identity_map"
    TABLE_CUSTOMER_360 = "customer_360"
    
    @classmethod
    def get_storage_account(cls, spark) -> str:
        """Get storage account from spark config or use default."""
        return spark.conf.get(
            "spark.databricks.storage.accountName", 
            cls.STORAGE_ACCOUNT_DEFAULT
        )
    
    @classmethod
    def get_container_path(cls, spark, container: str) -> str:
        """Build ABFSS path for a container."""
        account = cls.get_storage_account(spark)
        return f"abfss://{container}@{account}.dfs.core.windows.net"
    
    @classmethod
    def get_checkpoint_path(cls, spark, pipeline_name: str) -> str:
        """Get checkpoint path for streaming pipelines."""
        base = cls.get_container_path(spark, "bronze")
        return f"{base}/_checkpoints/{pipeline_name}"


# Country configurations - add new countries here without changing code
COUNTRIES = {
    "germany": {
        "code": "DE",
        "source_system": "GERMANY_CORE_BANKING",
        "format": "csv",
        "date_format": "dd.MM.yyyy",
        "schema": "germany",
        "landing_folder": "germany",
        "columns": {
            "id": "cust_id_de",
            "first_name": "vorname",
            "last_name": "nachname",
            "birth_date": "birth_date",
            "city": "stadt",
            "street": "strasse",
            "postal_code": "plz",
            "account_id": "konto_id",
            "email": "email",
            "phone": "telefon",
            "created_date": "erstellt_am",
        },
        "csv_options": {
            "header": "true",
            "delimiter": ",",
        }
    },
    "netherlands": {
        "code": "NL",
        "source_system": "NETHERLANDS_CUSTOMER_HUB",
        "format": "json",
        "date_format": "yyyy-MM-dd",
        "schema": "netherlands",
        "landing_folder": "netherlands",
        "columns": {
            "id": "customer_id",
            "first_name": "first_name",
            "last_name": "last_name",
            "birth_date": "dob",
            "city": "city",
            "street": "street",
            "postal_code": "postal_code",
            "account_id": "account_id",
            "email": "email",
            "phone": "phone",
            "created_date": "created_date",
        },
        "json_options": {
            "multiLine": "true",
        }
    },
}


def get_full_table_name(catalog: str, schema: str, table: str) -> str:
    """Build fully qualified table name."""
    return f"{catalog}.{schema}.{table}"
