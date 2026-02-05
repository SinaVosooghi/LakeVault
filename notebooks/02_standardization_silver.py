# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer - Data Standardization
# MAGIC 
# MAGIC Transforms raw Bronze data into standardized Silver format.
# MAGIC 
# MAGIC **KISS Principle:** Generic standardization via config - same code handles all countries.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup

# COMMAND ----------

# MAGIC %run ./utils/config

# COMMAND ----------

# MAGIC %run ./utils/transformations

# COMMAND ----------

from pyspark.sql.functions import col, when, current_date
from pyspark.sql.functions import sum as spark_sum
from functools import reduce

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Bronze Data

# COMMAND ----------

def read_bronze_table(country: str):
    """Read Bronze table for a country."""
    cfg = COUNTRIES[country]
    table = f"{Config.CATALOG_RAW}.{cfg['schema']}.customers_raw"
    df = spark.table(table)
    print(f"Read {country}: {df.count()} records")
    return df

# COMMAND ----------

# Read all countries
bronze_data = {country: read_bronze_table(country) for country in COUNTRIES}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Standardize All Countries
# MAGIC 
# MAGIC **Open/Closed Principle:** Add countries in config.py - this code handles them automatically.

# COMMAND ----------

def standardize_country(country: str, df):
    """Standardize data for any configured country."""
    cfg = COUNTRIES[country]
    return standardize_customer(
        df=df,
        columns=cfg["columns"],
        date_format=cfg["date_format"],
        country_code=cfg["code"]
    )

# COMMAND ----------

# Standardize all countries
standardized_data = {
    country: standardize_country(country, df) 
    for country, df in bronze_data.items()
}

# Preview schemas
for country, df in standardized_data.items():
    print(f"\n{country.upper()} standardized schema:")
    df.printSchema()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Union All Countries

# COMMAND ----------

# Combine all country data into single DataFrame
df_all = reduce(
    lambda a, b: a.unionByName(b), 
    standardized_data.values()
)

print(f"Total standardized records: {df_all.count()}")
for country, cfg in COUNTRIES.items():
    count = df_all.filter(col("country") == cfg["code"]).count()
    print(f"  {cfg['code']}: {count}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Quality Checks

# COMMAND ----------

# Check for NULL values in critical columns
null_checks = df_all.select(
    spark_sum(when(col("customer_local_id").isNull(), 1).otherwise(0)).alias("null_customer_local_id"),
    spark_sum(when(col("full_name").isNull(), 1).otherwise(0)).alias("null_full_name"),
    spark_sum(when(col("birth_date").isNull(), 1).otherwise(0)).alias("null_birth_date"),
    spark_sum(when(col("country").isNull(), 1).otherwise(0)).alias("null_country")
)

display(null_checks)

# COMMAND ----------

# Validate date ranges
invalid_dates = df_all.filter(
    (col("birth_date") > current_date()) | 
    (col("birth_date") < "1900-01-01")
)

invalid_count = invalid_dates.count()
if invalid_count > 0:
    print(f"WARNING: {invalid_count} records with invalid birth dates")
else:
    print("✓ All birth dates valid")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Write to Silver Layer

# COMMAND ----------

spark.sql(f"USE CATALOG {Config.CATALOG_STANDARDIZED}")

# COMMAND ----------

# Write with partitioning by country for query performance
target_table = f"{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_STANDARDIZED}"

(df_all
    .write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .partitionBy("country")
    .saveAsTable(target_table)
)

print(f"✓ Written to {target_table} (partitioned by country)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verification

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT country, COUNT(*) as count 
# MAGIC FROM customers.customers_standardized 
# MAGIC GROUP BY country

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM customers.customers_standardized LIMIT 5

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC 
# MAGIC Silver standardization complete:
# MAGIC - Unified schema across all countries
# MAGIC - Dates normalized to DATE type
# MAGIC - Names combined into `full_name`
# MAGIC - Partitioned by `country` for performance
# MAGIC 
# MAGIC **Next:** Run `03_harmonization_identity.py`
