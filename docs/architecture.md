# Architecture Documentation

## Governed Lakehouse Data Platform for Multi-Country Banking

This document describes the technical architecture of the Governed Lakehouse Data Platform, designed to unify customer data from multiple countries while maintaining strict data governance.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SOURCE SYSTEMS                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐          ┌─────────────────────┐                   │
│  │   Germany Core      │          │   Netherlands       │                   │
│  │   Banking System    │          │   Customer Hub      │                   │
│  │   (CSV Export)      │          │   (JSON Export)     │                   │
│  └──────────┬──────────┘          └──────────┬──────────┘                   │
│             │                                 │                              │
└─────────────┼─────────────────────────────────┼──────────────────────────────┘
              │                                 │
              ▼                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AZURE DATA LAKE GEN2                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐           │
│  │  Bronze Layer    │  │  Silver Layer    │  │  Gold Layer      │           │
│  │  (Raw Data)      │  │  (Standardized)  │  │  (Data Products) │           │
│  │                  │  │                  │  │                  │           │
│  │  • DE Raw        │  │  • Standardized  │  │  • Customer 360  │           │
│  │  • NL Raw        │  │  • Identity Map  │  │  • Analytics     │           │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘           │
└─────────────────────────────────────────────────────────────────────────────┘
              │                                 │
              ▼                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        AZURE DATABRICKS                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                    Delta Lake Tables                                  │   │
│  │  ┌────────────┐    ┌────────────┐    ┌────────────┐                  │   │
│  │  │  Bronze    │───▶│  Silver    │───▶│   Gold     │                  │   │
│  │  │  Tables    │    │  Tables    │    │  Tables    │                  │   │
│  │  └────────────┘    └────────────┘    └────────────┘                  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                    Unity Catalog                                      │   │
│  │  • Metastore: banking-metastore                                      │   │
│  │  • Catalogs: banking_raw, banking_standardized, banking_curated      │   │
│  │  • Access Control: RBAC per role                                     │   │
│  │  • Data Lineage: Automatic tracking                                  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DATA CONSUMERS                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐              │
│  │   BI Tools      │  │   ML Models     │  │   Applications  │              │
│  │   (Power BI)    │  │   (MLflow)      │  │   (APIs)        │              │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Azure Infrastructure Components

### Resource Group

All platform resources are contained within a single Azure Resource Group for unified management and billing.

| Resource | Purpose |
|----------|---------|
| Resource Group | `govlakehouse-dev-rg` - Container for all resources |

### Storage Layer (ADLS Gen2)

Azure Data Lake Storage Gen2 provides the foundation for the data lake with hierarchical namespace enabled.

| Component | Configuration |
|-----------|---------------|
| Storage Account | Standard tier (configurable), hierarchical namespace enabled |
| Bronze Container | Raw data from source systems |
| Silver Container | Standardized and harmonized data |
| Gold Container | Business-ready data products |
| Unity Catalog Container | Unity Catalog metastore storage |

### Compute Layer (Databricks)

Azure Databricks Premium provides the compute and processing capabilities.

| Component | Configuration |
|-----------|---------------|
| Workspace SKU | Premium (required for Unity Catalog) |
| Access Connector | System-assigned managed identity |
| Runtime | Databricks Runtime 13.3 LTS or higher |

### Identity & Access

| Component | Purpose |
|-----------|---------|
| Access Connector | Databricks-to-ADLS authentication |
| Managed Identity | System-assigned for secure access |
| Role Assignments | Storage Blob Data Contributor |

---

## Medallion Architecture

### Bronze Layer (Raw)

**Purpose:** Store raw data exactly as received from source systems.

**Characteristics:**
- No transformations applied
- Original schema preserved
- Metadata columns added (ingestion timestamp, source file)
- Append-only writes

**Tables:**
- `banking_raw.germany.customers_raw`
- `banking_raw.netherlands.customers_raw`

### Silver Layer (Standardized)

**Purpose:** Clean, standardize, and harmonize data across sources.

**Characteristics:**
- Unified schema across countries
- Data type standardization
- Identity resolution
- Quality checks applied

**Tables:**
- `banking_standardized.customers.customers_standardized`
- `banking_standardized.customers.customer_identity_map`

### Gold Layer (Data Products)

**Purpose:** Business-ready data products optimized for consumption.

**Characteristics:**
- Aggregated and enriched data
- Business metrics calculated
- Optimized for query performance
- Ready for analytics and ML

**Tables:**
- `banking_curated.customer_analytics.customer_360`

---

## Data Flow

```
┌───────────────────────────────────────────────────────────────────────────┐
│                            DATA FLOW PIPELINE                              │
└───────────────────────────────────────────────────────────────────────────┘

Step 1: INGESTION (Bronze)
┌─────────────┐     ┌─────────────┐
│  Germany    │     │ Netherlands │
│  CSV Files  │     │ JSON Files  │
└──────┬──────┘     └──────┬──────┘
       │                   │
       │  Auto Loader      │  Auto Loader
       │                   │
       ▼                   ▼
┌─────────────────────────────────────┐
│         BRONZE LAYER                │
│  ┌───────────────┐ ┌──────────────┐ │
│  │ germany.      │ │ netherlands. │ │
│  │ customers_raw │ │ customers_raw│ │
│  └───────────────┘ └──────────────┘ │
└─────────────────────────────────────┘
                 │
                 │ Standardization
                 ▼
Step 2: STANDARDIZATION (Silver)
┌─────────────────────────────────────┐
│         SILVER LAYER                │
│  ┌────────────────────────────────┐ │
│  │ customers.customers_standardized│ │
│  │ - Unified schema              │ │
│  │ - Date format normalized      │ │
│  │ - Country code added          │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
                 │
                 │ Identity Resolution
                 ▼
Step 3: HARMONIZATION (Silver)
┌─────────────────────────────────────┐
│         SILVER LAYER                │
│  ┌────────────────────────────────┐ │
│  │ customers.customer_identity_map │ │
│  │ - Match: name + birth_date    │ │
│  │ - Assign: global_customer_id  │ │
│  │ - Link: cross-country records │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
                 │
                 │ Aggregation
                 ▼
Step 4: DATA PRODUCT (Gold)
┌─────────────────────────────────────┐
│         GOLD LAYER                  │
│  ┌────────────────────────────────┐ │
│  │ customer_analytics.customer_360 │ │
│  │ - One row per customer        │ │
│  │ - Aggregated metrics          │ │
│  │ - Business segmentation       │ │
│  │ - Ready for analytics         │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
```

---

## Identity Resolution Logic

### Matching Criteria

Customers are matched across countries using a deterministic matching approach:

```
matching_key = MD5(LOWER(TRIM(full_name)) + "|" + birth_date)
```

### Match Rules

| Criterion | Method | Weight |
|-----------|--------|--------|
| Full Name | Case-insensitive exact match | Required |
| Birth Date | Exact date match | Required |

### Global Customer ID Assignment

1. Generate `matching_key` for each record
2. Group records by `matching_key`
3. Assign sequential `global_customer_id` (GBL-1, GBL-2, etc.)
4. Records with same key get same global ID

---

## Technology Stack

| Layer | Technology | Version |
|-------|------------|---------|
| Infrastructure | Terraform | >= 1.5.0 |
| Cloud | Azure | N/A |
| Storage | ADLS Gen2 | N/A |
| Compute | Azure Databricks | Premium |
| Processing | Apache Spark | 3.4+ |
| Table Format | Delta Lake | 2.4+ |
| Governance | Unity Catalog | N/A |
| Language | Python/PySpark | 3.10+ |
| Language | SQL | ANSI SQL |

---

## Scalability Considerations

### Data Volume

| Metric | Current | Scalable To |
|--------|---------|-------------|
| Countries | 2 | 50+ |
| Customers | 200 | 100M+ |
| Daily Records | 200 | 10M+ |

### Performance Optimizations

1. **Partitioning:** Tables partitioned by `country` for efficient queries
2. **Z-Ordering:** Gold tables Z-ordered by `global_customer_id`
3. **Auto Loader:** Incremental ingestion for streaming
4. **Delta Caching:** Enabled for frequently accessed tables

---

## Disaster Recovery

### Backup Strategy

| Component | Strategy | RPO | RTO |
|-----------|----------|-----|-----|
| ADLS Gen2 | GRS Replication | 0 | 1 hour |
| Delta Tables | Time Travel (30 days) | 0 | Minutes |
| Unity Catalog | Metastore backup | 24 hours | 2 hours |
| Terraform State | Remote backend | 0 | 30 minutes |

### Recovery Procedures

1. **Data Recovery:** Use Delta time travel to restore to point-in-time
2. **Infrastructure Recovery:** Re-run Terraform apply
3. **Metadata Recovery:** Restore Unity Catalog from backup

---

## Security Architecture

See [Governance Documentation](governance.md) for detailed security controls.

### Summary

- **Authentication:** Azure AD / Managed Identity
- **Authorization:** Unity Catalog RBAC
- **Encryption:** At-rest (Azure SSE) and in-transit (TLS 1.2+)
- **Network:** Optional VNet injection and private endpoints
- **Audit:** Unity Catalog audit logs
