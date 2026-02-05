# Databricks notebook source
"""
Shared Transformations Module
=============================
Reusable transformation functions following KISS principle.
Each function does ONE thing well.

Usage:
    from utils.transformations import add_ingestion_metadata, standardize_customer
"""

from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col, concat_ws, to_date, trim, lower, md5, substring,
    current_timestamp, input_file_name, lit, row_number
)
from pyspark.sql.window import Window


# =============================================================================
# BRONZE LAYER FUNCTIONS
# =============================================================================

def add_ingestion_metadata(df: DataFrame, source_system: str) -> DataFrame:
    """
    Add standard metadata columns for Bronze layer.
    
    Args:
        df: Input DataFrame
        source_system: Name of the source system
        
    Returns:
        DataFrame with added columns: ingestion_timestamp, source_file, source_system
    """
    return (df
        .withColumn("ingestion_timestamp", current_timestamp())
        .withColumn("source_file", input_file_name())
        .withColumn("source_system", lit(source_system))
    )


# =============================================================================
# SILVER LAYER FUNCTIONS
# =============================================================================

def standardize_customer(
    df: DataFrame,
    columns: dict,
    date_format: str,
    country_code: str
) -> DataFrame:
    """
    Standardize customer data from any country to common schema.
    
    SOLID: Dependency Inversion - takes column mapping as parameter.
    KISS: One function handles all countries via configuration.
    
    Args:
        df: Raw customer DataFrame
        columns: Dict mapping standard names to source column names
        date_format: Date format string (e.g., "dd.MM.yyyy")
        country_code: ISO country code (e.g., "DE", "NL")
        
    Returns:
        Standardized DataFrame with common schema
    """
    return df.select(
        col(columns["id"]).alias("customer_local_id"),
        concat_ws(" ", 
            trim(col(columns["first_name"])), 
            trim(col(columns["last_name"]))
        ).alias("full_name"),
        to_date(col(columns["birth_date"]), date_format).alias("birth_date"),
        trim(col(columns["city"])).alias("city"),
        trim(col(columns["street"])).alias("street"),
        trim(col(columns["postal_code"])).alias("postal_code"),
        col(columns["account_id"]).alias("account_id"),
        lower(trim(col(columns["email"]))).alias("email"),
        col(columns["phone"]).alias("phone"),
        to_date(col(columns["created_date"]), date_format).alias("created_date"),
        lit(country_code).alias("country"),
        col("source_system"),
        col("ingestion_timestamp").alias("bronze_ingestion_timestamp"),
        current_timestamp().alias("silver_processed_timestamp")
    )


def create_matching_key(df: DataFrame) -> DataFrame:
    """
    Create deterministic matching key for identity resolution.
    
    Key = MD5(normalized_name | birth_date)
    
    Args:
        df: DataFrame with full_name and birth_date columns
        
    Returns:
        DataFrame with name_normalized and matching_key columns added
    """
    return (df
        .withColumn("name_normalized", lower(trim(col("full_name"))))
        .withColumn("matching_key", 
            md5(concat_ws("|", col("name_normalized"), col("birth_date").cast("string")))
        )
    )


def assign_global_ids(df: DataFrame) -> DataFrame:
    """
    Assign stable global customer IDs based on matching key.
    
    IDs are hash-based (not sequential) for stability across reprocessing.
    Format: GBL-<first 12 chars of matching_key>
    
    Args:
        df: DataFrame with matching_key column
        
    Returns:
        DataFrame with global_customer_id column added
    """
    return df.withColumn(
        "global_customer_id",
        concat_ws("-", lit("GBL"), substring(col("matching_key"), 1, 12))
    )


# =============================================================================
# GOLD LAYER FUNCTIONS
# =============================================================================

def get_primary_record(df: DataFrame, group_col: str) -> DataFrame:
    """
    Select deterministic "primary" record per group.
    
    Primary = earliest created_date, with customer_local_id as tie-breaker.
    
    Args:
        df: DataFrame with created_date and customer_local_id columns
        group_col: Column to group by (e.g., "global_customer_id")
        
    Returns:
        DataFrame with one row per group (the primary record)
    """
    window = Window.partitionBy(group_col).orderBy(
        col("created_date").asc_nulls_last(),
        col("customer_local_id").asc()
    )
    
    return (df
        .withColumn("_rank", row_number().over(window))
        .filter(col("_rank") == 1)
        .drop("_rank")
    )


def add_processing_timestamp(df: DataFrame, layer: str) -> DataFrame:
    """
    Add processing timestamp for a specific layer.
    
    Args:
        df: Input DataFrame
        layer: Layer name (bronze, silver, gold)
        
    Returns:
        DataFrame with {layer}_processed_timestamp column
    """
    return df.withColumn(f"{layer}_processed_timestamp", current_timestamp())
