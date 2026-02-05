# Databricks notebook source
"""
Debug Utilities Module
======================
Standalone debugging tools - import ONLY when debugging.
Does NOT modify any production code.

Usage in any notebook:
    %run ./utils/debug
    
    # Then use debug functions:
    debug_info(spark)
    inspect_df(my_dataframe, "after join")
    check_table("banking_raw.germany.customers_raw")
"""

from pyspark.sql import DataFrame, SparkSession
from typing import Optional
import traceback


# =============================================================================
# SPARK/CATALOG INSPECTION
# =============================================================================

def debug_info(spark: SparkSession) -> None:
    """Print current Spark session and catalog context."""
    print("=" * 60)
    print("🔍 DEBUG INFO")
    print("=" * 60)
    
    try:
        print(f"\n📦 Current Catalog: {spark.catalog.currentCatalog()}")
        print(f"📁 Current Database: {spark.catalog.currentDatabase()}")
    except:
        print("⚠️  Could not get catalog info (Unity Catalog may not be configured)")
    
    print(f"\n⚙️  Spark Version: {spark.version}")
    print(f"🔧 App Name: {spark.sparkContext.appName}")
    
    # Show relevant spark configs
    print("\n📋 Key Configs:")
    for key in ["spark.databricks.storage.accountName", "spark.sql.catalog.spark_catalog"]:
        try:
            val = spark.conf.get(key, "[not set]")
            print(f"   {key}: {val}")
        except:
            print(f"   {key}: [error reading]")


def list_catalogs(spark: SparkSession) -> None:
    """List all available catalogs."""
    print("\n📦 Available Catalogs:")
    try:
        catalogs = spark.catalog.listCatalogs()
        for cat in catalogs:
            print(f"   • {cat.name}")
    except Exception as e:
        print(f"   ⚠️  Error: {e}")


def list_schemas(spark: SparkSession, catalog: str) -> None:
    """List schemas in a catalog."""
    print(f"\n📁 Schemas in '{catalog}':")
    try:
        spark.sql(f"USE CATALOG {catalog}")
        schemas = spark.catalog.listDatabases()
        for schema in schemas:
            print(f"   • {schema.name}")
    except Exception as e:
        print(f"   ⚠️  Error: {e}")


def list_tables(spark: SparkSession, catalog: str, schema: str) -> None:
    """List tables in a schema."""
    print(f"\n📊 Tables in '{catalog}.{schema}':")
    try:
        tables = spark.sql(f"SHOW TABLES IN {catalog}.{schema}").collect()
        for t in tables:
            print(f"   • {t.tableName}")
    except Exception as e:
        print(f"   ⚠️  Error: {e}")


# =============================================================================
# DATAFRAME INSPECTION
# =============================================================================

def inspect_df(
    df: DataFrame, 
    label: str = "DataFrame",
    show_rows: int = 5,
    show_schema: bool = True,
    show_nulls: bool = True
) -> None:
    """
    Comprehensive DataFrame inspection.
    
    Args:
        df: DataFrame to inspect
        label: Description for logging
        show_rows: Number of rows to display
        show_schema: Whether to print schema
        show_nulls: Whether to check for nulls
    """
    print("\n" + "=" * 60)
    print(f"🔍 INSPECT: {label}")
    print("=" * 60)
    
    # Basic stats
    try:
        count = df.count()
        cols = len(df.columns)
        print(f"\n📊 Shape: {count:,} rows × {cols} columns")
    except Exception as e:
        print(f"⚠️  Could not count rows: {e}")
        return
    
    # Schema
    if show_schema:
        print(f"\n📋 Schema:")
        for field in df.schema.fields:
            nullable = "nullable" if field.nullable else "not null"
            print(f"   • {field.name}: {field.dataType.simpleString()} ({nullable})")
    
    # Null check
    if show_nulls and count > 0:
        print(f"\n🔎 Null Counts:")
        from pyspark.sql.functions import col, sum as spark_sum, when
        null_counts = df.select([
            spark_sum(when(col(c).isNull(), 1).otherwise(0)).alias(c)
            for c in df.columns
        ]).collect()[0]
        
        has_nulls = False
        for c in df.columns:
            null_count = null_counts[c]
            if null_count > 0:
                has_nulls = True
                pct = (null_count / count) * 100
                print(f"   ⚠️  {c}: {null_count:,} nulls ({pct:.1f}%)")
        if not has_nulls:
            print("   ✅ No nulls found")
    
    # Sample data
    print(f"\n📄 Sample Data ({show_rows} rows):")
    df.show(show_rows, truncate=50)


def compare_schemas(df1: DataFrame, df2: DataFrame, name1: str = "df1", name2: str = "df2") -> None:
    """Compare schemas of two DataFrames."""
    print("\n" + "=" * 60)
    print(f"🔄 SCHEMA COMPARISON: {name1} vs {name2}")
    print("=" * 60)
    
    cols1 = set(df1.columns)
    cols2 = set(df2.columns)
    
    only_in_1 = cols1 - cols2
    only_in_2 = cols2 - cols1
    common = cols1 & cols2
    
    if only_in_1:
        print(f"\n⚠️  Only in {name1}: {only_in_1}")
    if only_in_2:
        print(f"\n⚠️  Only in {name2}: {only_in_2}")
    
    print(f"\n✅ Common columns ({len(common)}):")
    for col_name in sorted(common):
        type1 = df1.schema[col_name].dataType.simpleString()
        type2 = df2.schema[col_name].dataType.simpleString()
        if type1 == type2:
            print(f"   • {col_name}: {type1}")
        else:
            print(f"   ⚠️  {col_name}: {type1} vs {type2}")


# =============================================================================
# TABLE CHECKS
# =============================================================================

def check_table(spark: SparkSession, full_table_name: str) -> bool:
    """
    Check if a table exists and show basic info.
    
    Args:
        spark: SparkSession
        full_table_name: Fully qualified table name (catalog.schema.table)
        
    Returns:
        True if table exists
    """
    print(f"\n🔍 Checking table: {full_table_name}")
    
    try:
        df = spark.table(full_table_name)
        count = df.count()
        print(f"   ✅ Exists - {count:,} rows, {len(df.columns)} columns")
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def check_all_tables(spark: SparkSession) -> None:
    """Check all expected tables from config."""
    from utils.config import Config, COUNTRIES
    
    print("\n" + "=" * 60)
    print("📊 TABLE HEALTH CHECK")
    print("=" * 60)
    
    tables = []
    
    # Bronze tables
    for country, cfg in COUNTRIES.items():
        tables.append(f"{Config.CATALOG_RAW}.{cfg['schema']}.customers_raw")
    
    # Silver tables
    tables.append(f"{Config.CATALOG_STANDARDIZED}.{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_STANDARDIZED}")
    tables.append(f"{Config.CATALOG_STANDARDIZED}.{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_IDENTITY_MAP}")
    
    # Gold tables
    tables.append(f"{Config.CATALOG_CURATED}.{Config.SCHEMA_ANALYTICS}.{Config.TABLE_CUSTOMER_360}")
    
    for table in tables:
        check_table(spark, table)


# =============================================================================
# ERROR HELPERS
# =============================================================================

def safe_run(func, *args, **kwargs):
    """
    Run a function with error catching and detailed traceback.
    
    Usage:
        result = safe_run(my_function, arg1, arg2, key=value)
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        print("\n" + "=" * 60)
        print("❌ ERROR OCCURRED")
        print("=" * 60)
        print(f"\n🔴 Exception: {type(e).__name__}")
        print(f"📝 Message: {e}")
        print(f"\n📋 Traceback:")
        traceback.print_exc()
        print("=" * 60)
        return None


# =============================================================================
# QUICK DEBUG COMMANDS
# =============================================================================

def debug_all(spark: SparkSession) -> None:
    """Run all debug checks at once."""
    debug_info(spark)
    list_catalogs(spark)
    check_all_tables(spark)


# Print available functions when module is loaded
print("""
╔══════════════════════════════════════════════════════════════╗
║  🛠️  DEBUG UTILITIES LOADED                                  ║
╠══════════════════════════════════════════════════════════════╣
║  Available functions:                                        ║
║                                                              ║
║  debug_info(spark)        - Show Spark/catalog context       ║
║  list_catalogs(spark)     - List all catalogs                ║
║  list_schemas(spark, cat) - List schemas in catalog          ║
║  list_tables(spark, c, s) - List tables in schema            ║
║                                                              ║
║  inspect_df(df, "label")  - Full DataFrame inspection        ║
║  compare_schemas(df1,df2) - Compare two DataFrame schemas    ║
║                                                              ║
║  check_table(spark, name) - Check if table exists            ║
║  check_all_tables(spark)  - Check all pipeline tables        ║
║                                                              ║
║  safe_run(func, args)     - Run with error catching          ║
║  debug_all(spark)         - Run all checks at once           ║
╚══════════════════════════════════════════════════════════════╝
""")
