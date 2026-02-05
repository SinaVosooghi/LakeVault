# Data Governance Documentation

## Governed Lakehouse Data Platform - Governance Model

This document describes the data governance framework implemented using Unity Catalog for the multi-country banking data platform.

---

## Governance Overview

### Principles

1. **Least Privilege:** Users only access data required for their role
2. **Data Classification:** All data classified by sensitivity level
3. **Audit Trail:** All access logged and auditable
4. **Data Quality:** Quality checks at each layer transition
5. **Lineage Tracking:** Full visibility into data origins and transformations

---

## Unity Catalog Structure

### Hierarchy

```
Unity Catalog Metastore: banking-metastore
│
├── Catalog: banking_raw (Bronze Layer)
│   ├── Schema: germany
│   │   └── Table: customers_raw
│   └── Schema: netherlands
│       └── Table: customers_raw
│
├── Catalog: banking_standardized (Silver Layer)
│   └── Schema: customers
│       ├── Table: customers_standardized
│       ├── Table: customer_identity_map
│       ├── View: v_germany_customers
│       ├── View: v_netherlands_customers
│       └── View: v_cross_country_customers
│
└── Catalog: banking_curated (Gold Layer)
    └── Schema: customer_analytics
        ├── Table: customer_360
        ├── View: v_premium_customers
        ├── View: v_international_customers
        ├── View: v_customer_summary_stats
        └── View: v_customer_360_no_pii
```

---

## Access Control Model

### User Roles

| Role | Description | Use Case |
|------|-------------|----------|
| `data_engineers` | Platform administrators | Build and maintain pipelines |
| `data_analysts` | Business analysts | Create reports and dashboards |
| `compliance_team` | Audit and compliance | Regulatory reporting |
| `data_scientists` | ML engineers | Build predictive models |
| `interns` | Junior staff | Limited analytics |

### Access Matrix

| Role | Bronze | Silver | Gold (Full) | Gold (No PII) |
|------|--------|--------|-------------|---------------|
| data_engineers | ✅ FULL | ✅ FULL | ✅ FULL | ✅ FULL |
| data_analysts | ❌ NONE | ❌ NONE | ✅ READ | ✅ READ |
| compliance_team | ❌ NONE | ✅ READ | ✅ READ | ✅ READ |
| data_scientists | ❌ NONE | ✅ READ | ✅ READ | ✅ READ |
| interns | ❌ NONE | ❌ NONE | ❌ NONE | ✅ READ |

### Permission Levels

- **FULL:** SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP
- **READ:** SELECT only
- **NONE:** No access

---

## Data Classification

### Classification Levels

| Level | Description | Example Data |
|-------|-------------|--------------|
| **Confidential** | Contains PII, restricted access | Customer names, emails, birth dates |
| **Internal** | Business data, internal use only | Aggregate statistics, segments |
| **Public** | No restrictions | Documentation, metadata |

### Table Classifications

| Table | Classification | Contains PII |
|-------|---------------|--------------|
| `germany.customers_raw` | Confidential | Yes |
| `netherlands.customers_raw` | Confidential | Yes |
| `customers.customers_standardized` | Confidential | Yes |
| `customers.customer_identity_map` | Confidential | Yes |
| `customer_analytics.customer_360` | Confidential | Yes |
| `customer_analytics.v_customer_360_no_pii` | Internal | No |
| `customer_analytics.v_customer_summary_stats` | Internal | No |

---

## PII Protection

### PII Fields

| Field | Table(s) | Protection Method |
|-------|----------|-------------------|
| `full_name` | All customer tables | Role-based access |
| `email` | All customer tables | Role-based access |
| `birth_date` | All customer tables | Role-based access |
| `phone` | Bronze, Silver | Role-based access |
| `street` | Bronze, Silver | Role-based access |

### PII-Free View

For users who need aggregate data without PII exposure, a masked view is provided:

```sql
v_customer_360_no_pii
├── full_name_masked    -- "J***" (first initial only)
├── birth_year          -- Year only (no full date)
├── email_masked        -- "jo***@***"
├── primary_city        -- City retained (not street)
└── [All aggregate fields unchanged]
```

---

## Data Quality Framework

### Quality Rules

| Rule | Type | Applied To | Severity |
|------|------|------------|----------|
| `birth_date NOT NULL` | Completeness | Silver | Error |
| `birth_date < current_date` | Validity | Silver | Error |
| `birth_date > '1900-01-01'` | Validity | Silver | Warning |
| `global_customer_id UNIQUE` | Uniqueness | Gold | Error |
| `email format valid` | Format | Silver | Warning |

### Quality Check Locations

```
Bronze Layer
│   └── [No quality checks - raw data preserved]
│
Silver Layer
│   ├── Standardization Notebook
│   │   ├── NULL checks on critical columns
│   │   ├── Date range validation
│   │   └── Schema conformance
│   │
│   └── Harmonization Notebook
│       ├── Duplicate detection
│       └── Cross-country matching validation
│
Gold Layer
    └── Customer 360 Notebook
        ├── Global ID uniqueness
        ├── Referential integrity
        └── Business rule validation
```

---

## Lineage Tracking

Unity Catalog automatically tracks data lineage. The following lineage is captured:

### Table Lineage

```
┌──────────────────────────────────────────────────────────────────────┐
│                         DATA LINEAGE                                  │
└──────────────────────────────────────────────────────────────────────┘

Source Files (CSV/JSON)
         │
         ▼
┌─────────────────────┐
│ germany.customers_  │────────────────────┐
│ raw                 │                    │
└─────────────────────┘                    │
                                           ▼
┌─────────────────────┐          ┌─────────────────────┐
│ netherlands.        │─────────▶│ customers.          │
│ customers_raw       │          │ customers_          │
└─────────────────────┘          │ standardized        │
                                 └──────────┬──────────┘
                                            │
                                            ▼
                                 ┌─────────────────────┐
                                 │ customers.          │
                                 │ customer_identity_  │
                                 │ map                 │
                                 └──────────┬──────────┘
                                            │
                                            ▼
                                 ┌─────────────────────┐
                                 │ customer_analytics. │
                                 │ customer_360        │
                                 └─────────────────────┘
```

### Column Lineage

| Gold Column | Silver Source | Bronze Source |
|-------------|---------------|---------------|
| `global_customer_id` | `customer_identity_map` | Generated |
| `full_name` | `customers_standardized` | `vorname` + `nachname` (DE), `first_name` + `last_name` (NL) |
| `birth_date` | `customers_standardized` | `birth_date` (DE), `dob` (NL) |
| `country` | `customers_standardized` | Derived from source |

---

## Audit Logging

### Logged Events

Unity Catalog captures the following audit events:

| Event Type | Description |
|------------|-------------|
| Table Access | SELECT queries with user, timestamp |
| Schema Changes | CREATE, ALTER, DROP operations |
| Permission Changes | GRANT, REVOKE operations |
| Data Modifications | INSERT, UPDATE, DELETE operations |

### Audit Log Location

Audit logs are stored in:
- **Azure:** Azure Monitor / Log Analytics
- **Databricks:** System tables in Unity Catalog

### Sample Audit Query

```sql
-- Find who accessed customer data in the last 7 days
SELECT
    event_time,
    user_identity.email as user,
    action_name,
    request_params.full_name_arg as table_name
FROM system.access.audit
WHERE 
    event_date >= current_date() - INTERVAL 7 DAYS
    AND request_params.full_name_arg LIKE '%customer%'
ORDER BY event_time DESC;
```

---

## Compliance Considerations

### GDPR Compliance

| Requirement | Implementation |
|-------------|----------------|
| Right to Access | Query `customer_360` by customer ID |
| Right to Erasure | Soft delete + Delta time travel |
| Data Minimization | PII-free views for non-essential access |
| Purpose Limitation | Role-based access per use case |
| Data Portability | Export via Databricks SQL |

### Banking Regulations

| Regulation | Implementation |
|------------|----------------|
| Data Residency | ADLS in European regions |
| Retention | Delta Lake time travel (configurable) |
| Audit Trail | Unity Catalog audit logs |
| Access Control | RBAC via Unity Catalog |

---

## Operational Procedures

### Adding New Users

1. Add user to Azure AD group
2. Sync group to Databricks
3. Add user to appropriate Unity Catalog group
4. Verify access with test queries

### Adding New Data Sources

1. Create new schema in `banking_raw` catalog
2. Define ingestion pipeline (Bronze notebook)
3. Update standardization logic (Silver notebook)
4. Update identity resolution if needed
5. Verify Gold layer aggregation
6. Apply appropriate permissions

### Access Review Process

| Frequency | Action |
|-----------|--------|
| Monthly | Review group memberships |
| Quarterly | Audit access patterns |
| Annually | Full permission review |

---

## Tags and Metadata

### Applied Tags

| Tag | Values | Purpose |
|-----|--------|---------|
| `data_classification` | confidential, internal, public | Sensitivity level |
| `pii` | true, false | Contains personal data |
| `data_product` | customer_360, etc. | Business context |

### Viewing Tags

```sql
-- View tags on a table
DESCRIBE EXTENDED banking_curated.customer_analytics.customer_360;

-- Query tables by tag
SELECT * FROM system.information_schema.table_tags
WHERE tag_name = 'pii' AND tag_value = 'true';
```

---

## Governance Checklist

### Pre-Production Checklist

- [ ] All tables classified and tagged
- [ ] RBAC configured for all roles
- [ ] PII-free views created where needed
- [ ] Data quality rules implemented
- [ ] Audit logging enabled
- [ ] Documentation complete
- [ ] Access review process defined
- [ ] Incident response plan documented

### Ongoing Governance

- [ ] Weekly: Review data quality metrics
- [ ] Monthly: Audit user access
- [ ] Quarterly: Review and update permissions
- [ ] Annually: Full governance assessment
