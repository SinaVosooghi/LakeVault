# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer - Data Ingestion
# MAGIC 
# MAGIC Ingests raw customer data from multiple countries into the Bronze layer.
# MAGIC 
# MAGIC **KISS Principle:** Uses shared config and generic ingestion function.
# MAGIC Add new countries by updating `utils/config.py` - no code changes here.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup

# COMMAND ----------

# MAGIC %run ./utils/config

# COMMAND ----------

# MAGIC %run ./utils/transformations

# COMMAND ----------

from pyspark.sql.types import StructType, StructField, StringType

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

BRONZE_PATH = Config.get_container_path(spark, "bronze")
CHECKPOINT_BASE = Config.get_checkpoint_path(spark, "")

print(f"Bronze path: {BRONZE_PATH}")
print(f"Checkpoint base: {CHECKPOINT_BASE}")

# COMMAND ----------

spark.sql(f"USE CATALOG {Config.CATALOG_RAW}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Schema Definitions
# MAGIC 
# MAGIC Schemas are defined once here. For truly dynamic schemas, use Auto Loader's schema inference.

# COMMAND ----------

SCHEMAS = {
    "germany": StructType([
        StructField("cust_id_de", StringType(), True),
        StructField("vorname", StringType(), True),
        StructField("nachname", StringType(), True),
        StructField("birth_date", StringType(), True),
        StructField("stadt", StringType(), True),
        StructField("strasse", StringType(), True),
        StructField("plz", StringType(), True),
        StructField("konto_id", StringType(), True),
        StructField("email", StringType(), True),
        StructField("telefon", StringType(), True),
        StructField("erstellt_am", StringType(), True),
    ]),
    "netherlands": StructType([
        StructField("customer_id", StringType(), True),
        StructField("first_name", StringType(), True),
        StructField("last_name", StringType(), True),
        StructField("dob", StringType(), True),
        StructField("city", StringType(), True),
        StructField("street", StringType(), True),
        StructField("postal_code", StringType(), True),
        StructField("account_id", StringType(), True),
        StructField("email", StringType(), True),
        StructField("phone", StringType(), True),
        StructField("created_date", StringType(), True),
    ]),
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Generic Ingestion Function
# MAGIC 
# MAGIC **Single Responsibility:** One function handles all countries via configuration.

# COMMAND ----------

def ingest_country_streaming(country: str) -> None:
    """
    Ingest customer data for any configured country using Auto Loader.
    
    Args:
        country: Country key from COUNTRIES config
    """
    cfg = COUNTRIES[country]
    source_path = f"{BRONZE_PATH}/landing/{cfg['landing_folder']}/"
    checkpoint_path = f"{CHECKPOINT_BASE}/{country}_customers"
    target_table = f"{cfg['schema']}.customers_raw"
    
    print(f"Ingesting {country}:")
    print(f"  Source: {source_path}")
    print(f"  Target: {target_table}")
    
    # Build reader with format-specific options
    reader = (spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", cfg["format"])
        .option("cloudFiles.schemaLocation", f"{checkpoint_path}/schema")
        .schema(SCHEMAS[country])
    )
    
    # Add format-specific options
    if cfg["format"] == "csv":
        for key, value in cfg.get("csv_options", {}).items():
            reader = reader.option(key, value)
    elif cfg["format"] == "json":
        for key, value in cfg.get("json_options", {}).items():
            reader = reader.option(key, value)
    
    df = reader.load(source_path)
    
    # Add metadata using shared function
    df_with_metadata = add_ingestion_metadata(df, cfg["source_system"])
    
    # Write to Delta table
    query = (df_with_metadata.writeStream
        .format("delta")
        .option("checkpointLocation", checkpoint_path)
        .outputMode("append")
        .trigger(availableNow=True)
        .toTable(target_table)
    )
    
    query.awaitTermination()
    print(f"  ✓ {country} ingestion complete")


def ingest_country_batch(country: str) -> int:
    """
    Batch ingest customer data for any configured country.
    Use for initial load or reprocessing.
    
    Args:
        country: Country key from COUNTRIES config
        
    Returns:
        Number of records loaded
    """
    cfg = COUNTRIES[country]
    source_path = f"{BRONZE_PATH}/landing/{cfg['landing_folder']}/"
    target_table = f"{cfg['schema']}.customers_raw"
    
    # Build reader with format-specific options
    if cfg["format"] == "csv":
        df = (spark.read
            .format("csv")
            .schema(SCHEMAS[country])
            .options(**cfg.get("csv_options", {}))
            .load(source_path)
        )
    else:  # json
        df = (spark.read
            .format("json")
            .schema(SCHEMAS[country])
            .options(**cfg.get("json_options", {}))
            .load(source_path)
        )
    
    # Add metadata
    df_with_metadata = add_ingestion_metadata(df, cfg["source_system"])
    
    # Write to Delta
    df_with_metadata.write.format("delta").mode("overwrite").saveAsTable(target_table)
    
    return df_with_metadata.count()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Execute Ingestion
# MAGIC 
# MAGIC **Open/Closed:** Add countries to config.py - this loop handles them automatically.

# COMMAND ----------

# Streaming ingestion for all configured countries
for country in COUNTRIES:
    try:
        ingest_country_streaming(country)
    except Exception as e:
        print(f"  ✗ {country} failed: {e}")
        print(f"  Falling back to batch ingestion...")
        count = ingest_country_batch(country)
        print(f"  ✓ {country} batch loaded: {count} records")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verification

# COMMAND ----------

# Verify all tables
for country, cfg in COUNTRIES.items():
    table = f"{cfg['schema']}.customers_raw"
    count = spark.table(table).count()
    print(f"{table}: {count} records")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC 
# MAGIC Bronze ingestion complete. Raw data loaded with metadata columns:
# MAGIC - `ingestion_timestamp`: When the record was ingested
# MAGIC - `source_file`: Original file path  
# MAGIC - `source_system`: Source system identifier
# MAGIC 
# MAGIC **Next:** Run `02_standardization_silver.py`
