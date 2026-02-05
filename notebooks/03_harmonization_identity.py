# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer - Identity Resolution
# MAGIC 
# MAGIC Detects and links duplicate customers across countries.
# MAGIC 
# MAGIC **KISS Principle:** Uses shared transformation functions for matching logic.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup

# COMMAND ----------

# MAGIC %run ./utils/config

# COMMAND ----------

# MAGIC %run ./utils/transformations

# COMMAND ----------

from pyspark.sql.functions import col, count, collect_set, collect_list, size, current_timestamp

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Standardized Data

# COMMAND ----------

spark.sql(f"USE CATALOG {Config.CATALOG_STANDARDIZED}")

source_table = f"{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_STANDARDIZED}"
df_customers = spark.table(source_table)

print(f"Standardized records: {df_customers.count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Matching Keys
# MAGIC 
# MAGIC Using shared `create_matching_key` function from transformations module.

# COMMAND ----------

# Add matching key using shared function
df_with_key = create_matching_key(df_customers)

display(df_with_key.select(
    "customer_local_id", "full_name", "name_normalized", 
    "birth_date", "country", "matching_key"
).limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Identify Cross-Country Matches

# COMMAND ----------

# Find customers in multiple countries
match_counts = df_with_key.groupBy("matching_key").agg(
    count("*").alias("occurrence_count"),
    collect_set("country").alias("countries"),
    collect_list("customer_local_id").alias("local_ids")
)

cross_country = match_counts.filter(size(col("countries")) > 1)
print(f"Cross-country customers: {cross_country.count()}")

# COMMAND ----------

display(cross_country.limit(20))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Assign Global IDs
# MAGIC 
# MAGIC Using hash-based IDs for stability (shared function).

# COMMAND ----------

# Assign stable global IDs using shared function
df_with_global_id = assign_global_ids(df_with_key)

print(f"Total records: {df_with_global_id.count()}")
print(f"Unique global IDs: {df_with_global_id.select('global_customer_id').distinct().count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Identity Map

# COMMAND ----------

df_identity_map = df_with_global_id.select(
    "customer_local_id",
    "country",
    "global_customer_id",
    "matching_key",
    "full_name",
    "name_normalized",
    "birth_date",
    "account_id",
    "source_system",
    current_timestamp().alias("identity_resolved_timestamp")
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Write Identity Map

# COMMAND ----------

target_table = f"{Config.SCHEMA_CUSTOMERS}.{Config.TABLE_IDENTITY_MAP}"

(df_identity_map
    .write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(target_table)
)

print(f"✓ Written to {target_table}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verification

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT 
# MAGIC   country,
# MAGIC   COUNT(*) as records,
# MAGIC   COUNT(DISTINCT global_customer_id) as unique_customers
# MAGIC FROM customers.customer_identity_map
# MAGIC GROUP BY country

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cross-country customers
# MAGIC SELECT global_customer_id, full_name, birth_date,
# MAGIC        collect_list(country) as countries,
# MAGIC        collect_list(customer_local_id) as local_ids
# MAGIC FROM customers.customer_identity_map
# MAGIC GROUP BY global_customer_id, full_name, birth_date
# MAGIC HAVING size(collect_set(country)) > 1
# MAGIC LIMIT 10

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC 
# MAGIC Identity resolution complete:
# MAGIC - Matching key: MD5(normalized_name | birth_date)
# MAGIC - Global ID: Hash-based for stability across reprocessing
# MAGIC - Cross-country customers linked via `global_customer_id`
# MAGIC 
# MAGIC **Next:** Run `04_customer_360_gold.py`
