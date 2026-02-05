# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer - Customer 360
# MAGIC 
# MAGIC Creates the Customer 360 data product by aggregating customer data.
# MAGIC 
# MAGIC **KISS Principle:** Uses shared functions for deterministic primary record selection.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup

# COMMAND ----------

# MAGIC %run ./utils/config

# COMMAND ----------

# MAGIC %run ./utils/transformations

# COMMAND ----------

from pyspark.sql.functions import (
    col, count, countDistinct, min, max,
    collect_list, array_distinct, size,
    concat_ws, current_timestamp, datediff, current_date,
    when, lit
)
from pyspark.sql.types import IntegerType

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Silver Data

# COMMAND ----------

# Read identity map and standardized customers
df_identity = spark.table(
    f"{Config.CATALOG_STANDARDIZED}.{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_IDENTITY_MAP}"
)
df_customers = spark.table(
    f"{Config.CATALOG_STANDARDIZED}.{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_STANDARDIZED}"
)

print(f"Identity map: {df_identity.count()} records")
print(f"Customers: {df_customers.count()} records")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Join Data

# COMMAND ----------

df_enriched = df_customers.join(
    df_identity.select("customer_local_id", "country", "global_customer_id"),
    on=["customer_local_id", "country"],
    how="inner"
)

print(f"Enriched: {df_enriched.count()} records")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Build Customer 360
# MAGIC 
# MAGIC **Single Responsibility:** Separate functions for aggregation and primary record selection.

# COMMAND ----------

def aggregate_customer_metrics(df):
    """Aggregate metrics per customer - no demographics."""
    return df.groupBy("global_customer_id").agg(
        # Geographic
        array_distinct(collect_list("country")).alias("countries_present_in"),
        countDistinct("country").alias("country_count"),
        
        # Accounts
        countDistinct("account_id").alias("total_accounts"),
        array_distinct(collect_list("account_id")).alias("account_ids"),
        
        # Sources
        array_distinct(collect_list("source_system")).alias("source_systems"),
        countDistinct("source_system").alias("source_system_count"),
        
        # Timeline
        min("created_date").alias("first_seen_date"),
        max("created_date").alias("last_seen_date"),
        
        # Counts
        count("*").alias("total_records"),
        
        # Lineage
        min("bronze_ingestion_timestamp").alias("first_ingestion_timestamp"),
        max("silver_processed_timestamp").alias("last_processing_timestamp")
    )


def get_primary_demographics(df):
    """Get demographics from primary record (deterministic)."""
    primary = get_primary_record(df, "global_customer_id")
    return primary.select(
        "global_customer_id",
        "full_name",
        "birth_date",
        col("email").alias("primary_email"),
        col("city").alias("primary_city"),
        col("postal_code").alias("primary_postal_code")
    )

# COMMAND ----------

# Build aggregates and primary demographics separately, then join
df_aggregated = aggregate_customer_metrics(df_enriched)
df_demographics = get_primary_demographics(df_enriched)

df_customer_360 = df_aggregated.join(df_demographics, on="global_customer_id", how="left")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Add Derived Metrics

# COMMAND ----------

df_final = (df_customer_360
    .withColumn("customer_tenure_days", 
        datediff(current_date(), col("first_seen_date")))
    .withColumn("age", 
        (datediff(current_date(), col("birth_date")) / 365.25).cast(IntegerType()))
    .withColumn("is_multi_country_customer", 
        when(col("country_count") > 1, True).otherwise(False))
    .withColumn("customer_segment",
        when((col("total_accounts") >= 3) & (col("country_count") > 1), "Premium International")
        .when(col("total_accounts") >= 3, "Premium Domestic")
        .when(col("country_count") > 1, "International")
        .otherwise("Standard"))
    .withColumn("countries_string", 
        concat_ws(", ", col("countries_present_in")))
    .withColumn("gold_processed_timestamp", 
        current_timestamp())
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Quality Validation

# COMMAND ----------

# Check uniqueness
duplicates = df_final.groupBy("global_customer_id").count().filter(col("count") > 1)
if duplicates.count() > 0:
    print(f"ERROR: {duplicates.count()} duplicate global_customer_ids!")
else:
    print("✓ All global_customer_ids unique")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Write to Gold Layer

# COMMAND ----------

spark.sql(f"USE CATALOG {Config.CATALOG_CURATED}")

target_table = f"{Config.SCHEMA_ANALYTICS}.{Config.TABLE_CUSTOMER_360}"

(df_final
    .write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(target_table)
)

print(f"✓ Written to {target_table}")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Optimize with Z-ORDER for query performance
# MAGIC OPTIMIZE customer_analytics.customer_360 ZORDER BY (global_customer_id)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Analytics Views

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE VIEW customer_analytics.v_premium_customers AS
# MAGIC SELECT * FROM customer_analytics.customer_360
# MAGIC WHERE customer_segment IN ('Premium International', 'Premium Domestic');

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE VIEW customer_analytics.v_international_customers AS
# MAGIC SELECT * FROM customer_analytics.customer_360
# MAGIC WHERE is_multi_country_customer = true;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE VIEW customer_analytics.v_customer_summary_stats AS
# MAGIC SELECT
# MAGIC   COUNT(*) as total_customers,
# MAGIC   SUM(CASE WHEN is_multi_country_customer THEN 1 ELSE 0 END) as multi_country_customers,
# MAGIC   AVG(total_accounts) as avg_accounts,
# MAGIC   AVG(age) as avg_age,
# MAGIC   AVG(customer_tenure_days) as avg_tenure_days
# MAGIC FROM customer_analytics.customer_360;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verification

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT customer_segment, COUNT(*) as count
# MAGIC FROM customer_analytics.customer_360
# MAGIC GROUP BY customer_segment
# MAGIC ORDER BY count DESC

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM customer_analytics.v_customer_summary_stats

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC 
# MAGIC Customer 360 data product complete:
# MAGIC - One row per unique customer
# MAGIC - Deterministic primary record selection (earliest created_date)
# MAGIC - Stable global IDs (hash-based)
# MAGIC - Z-Ordered for query performance
# MAGIC 
# MAGIC **Available for:** BI dashboards, ML models, customer analytics
