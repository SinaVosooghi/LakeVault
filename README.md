# Governed Lakehouse Data Platform

A production-style, governed Lakehouse platform on Azure for a multi-country bank, featuring Customer 360 data product with full data governance via Unity Catalog.

## Overview

This platform demonstrates enterprise-grade data engineering practices:

- **Infrastructure as Code**: All Azure resources provisioned via Terraform
- **Medallion Architecture**: Bronze → Silver → Gold data layers
- **Identity Resolution**: Cross-country customer matching and deduplication
- **Data Governance**: Unity Catalog for centralized access control and lineage
- **Data Products**: Customer 360 as the final consumable data product

## Architecture

```
┌──────────────────────┐
│   Source Systems     │
│──────────────────────│
│ Germany Customer DB  │
│ Netherlands Customer │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│   Ingestion Layer    │
│  (Databricks Jobs)   │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│   Azure Data Lake    │
│   (ADLS Gen2)        │
│──────────────────────│
│ Bronze (Raw)         │
│ Silver (Standard)    │
│ Gold (Curated)       │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  Databricks Lakehouse│
│  Delta Tables        │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│   Unity Catalog      │
│ Governance & Access  │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│  Data Consumers      │
│ Analysts / BI / ML   │
└──────────────────────┘
```

## Project Structure

```
GovernedLakeHouse/
├── terraform/                    # Infrastructure as Code
│   ├── main.tf                   # Root module
│   ├── variables.tf              # Input variables
│   ├── outputs.tf                # Output values
│   ├── providers.tf              # Provider configuration
│   └── modules/
│       ├── storage/              # ADLS Gen2 module
│       ├── databricks/           # Databricks workspace module
│       └── unity-catalog/        # Unity Catalog module
├── data/
│   └── sample/                   # Sample data for testing
│       ├── germany_customers.csv
│       └── netherlands_customers.json
├── notebooks/                    # Databricks notebooks
│   ├── 01_ingestion_bronze.py
│   ├── 02_standardization_silver.py
│   ├── 03_harmonization_identity.py
│   └── 04_customer_360_gold.py
├── governance/                   # Governance SQL scripts
│   └── access_control.sql
├── docs/                         # Documentation
│   ├── architecture.md
│   └── governance.md
└── README.md
```

## Prerequisites

- Azure Subscription with Owner/Contributor access
- Azure CLI >= 2.50.0 installed
- Terraform >= 1.5.0
- Databricks account with account-level admin access (for Unity Catalog)
- Databricks CLI (optional, for notebook deployment)

## Authentication Setup

### Step 1: Azure CLI Authentication

```bash
# Login to Azure
az login

# Set your subscription (if you have multiple)
az account list --output table
az account set --subscription "<subscription-id>"

# Verify authentication
az account show
```

### Step 2: Databricks Account ID

The Databricks provider requires your account ID for Unity Catalog operations:

1. Go to [accounts.azuredatabricks.net](https://accounts.azuredatabricks.net)
2. Log in with your Azure AD credentials
3. Find your Account ID in the URL or account settings
4. Add it to your `terraform.tfvars` file

### Step 3: Terraform Provider Authentication

The Terraform configuration uses Azure CLI authentication. Ensure you're logged in before running Terraform:

```bash
# Verify Azure CLI is authenticated
az account show

# The Databricks providers will use Azure CLI auth automatically
# No additional configuration needed if you're logged in
```

## Quick Start

### 1. Configure Variables

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` with your values:

```hcl
# Required: Your Databricks account ID
databricks_account_id = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

# Optional: Customize these as needed
project_name = "govlakehouse"
environment  = "dev"
location     = "westeurope"
```

### 2. Deploy Infrastructure

```bash
# Initialize Terraform (downloads providers)
terraform init

# Preview changes
terraform plan

# Apply infrastructure
terraform apply

# Note the outputs - you'll need the storage account name and workspace URL
terraform output
```

### 3. Configure Databricks Workspace

After Terraform completes:

```bash
# Get the workspace URL from Terraform outputs
WORKSPACE_URL=$(terraform output -raw databricks_workspace_url)

# Open the workspace in your browser
open "$WORKSPACE_URL"
```

### 4. Upload Sample Data

```bash
# Get storage account name from Terraform
STORAGE_ACCOUNT=$(terraform output -raw storage_account_name)

# Upload Germany data to landing zone
az storage blob upload \
  --account-name $STORAGE_ACCOUNT \
  --container-name bronze \
  --name landing/germany/germany_customers.csv \
  --file ../data/sample/germany_customers.csv \
  --auth-mode login

# Upload Netherlands data to landing zone
az storage blob upload \
  --account-name $STORAGE_ACCOUNT \
  --container-name bronze \
  --name landing/netherlands/netherlands_customers.json \
  --file ../data/sample/netherlands_customers.json \
  --auth-mode login
```

### 5. Import and Run Notebooks

1. Open your Databricks workspace
2. Navigate to Workspace → Users → Your Username
3. Import notebooks from `notebooks/` directory
4. Execute in order:
   - `01_ingestion_bronze.py` - Load raw data
   - `02_standardization_silver.py` - Standardize schemas  
   - `03_harmonization_identity.py` - Resolve customer identities
   - `04_customer_360_gold.py` - Build Customer 360 data product

### 6. Apply Governance Policies

After notebooks complete, run the governance SQL in a Databricks SQL warehouse:

```sql
-- Import and execute governance/access_control.sql
-- This creates groups, grants permissions, and applies tags
```

## Operational Runbook

### Creating User Groups

**Option A: Manual (for demo/testing)**

Run the SQL in `governance/access_control.sql` which includes `CREATE GROUP` statements.

**Option B: Azure AD Sync (recommended for production)**

1. Create groups in Azure AD:
   - `data_engineers`
   - `data_analysts`
   - `compliance_team`
   - `data_scientists`
   - `interns`

2. Configure SCIM provisioning in Databricks:
   - Go to Admin Console → Identity & access → SCIM provisioning
   - Follow the Azure AD SCIM setup guide

3. Groups will auto-sync; only run the `GRANT` statements from the SQL file.

### Adding New Users

1. Add user to appropriate Azure AD group
2. Wait for SCIM sync (or trigger manual sync)
3. User will inherit permissions from group membership

### Monitoring Pipeline Health

```sql
-- Check last processing timestamps
SELECT 
  MAX(gold_processed_timestamp) as last_gold_run,
  MAX(silver_processed_timestamp) as last_silver_run
FROM banking_curated.customer_analytics.customer_360;

-- Check record counts
SELECT COUNT(*) as total_customers 
FROM banking_curated.customer_analytics.customer_360;
```

### Troubleshooting

**Authentication Errors**

```bash
# Re-authenticate Azure CLI
az login --tenant <your-tenant-id>
az account set --subscription <subscription-id>
```

**Terraform State Issues**

```bash
# Refresh state
terraform refresh

# Import existing resources if needed
terraform import <resource> <id>
```

**Unity Catalog Access Issues**

```sql
-- Check your current identity
SELECT current_user();

-- Check grants on a table
SHOW GRANTS ON TABLE banking_curated.customer_analytics.customer_360;
```

## Data Layers

| Layer | Purpose | Tables |
|-------|---------|--------|
| **Bronze** | Raw ingestion | `germany_customers_raw`, `netherlands_customers_raw` |
| **Silver** | Standardized | `customers_standardized` (partitioned by country), `customer_identity_map` |
| **Gold** | Data Products | `customer_360` (Z-ordered by global_customer_id) |

## Identity Resolution

### Matching Logic

Customers are matched across countries using **exact match** on:
- `full_name` (case-insensitive, trimmed)
- `birth_date` (exact date match)

### Global Customer ID Stability

Global IDs are **hash-based** (derived from matching key), ensuring:
- Same customer always gets the same ID across reprocessing
- IDs don't shift when new customers are added
- Format: `GBL-<first 12 chars of MD5 hash>`

### Known Limitations

This implementation uses strict exact matching. In production, consider:

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| Typos in names | False negatives (missed matches) | Fuzzy matching algorithms |
| Common names + same DOB | False positives (wrong matches) | Add secondary attributes (address, email) |
| Name transliterations | Missed international matches | Phonetic algorithms (Soundex, Metaphone) |
| Middle name variations | "John Smith" ≠ "John A Smith" | Name normalization rules |

For production systems, consider:
- Probabilistic matching with confidence scores
- Human review workflow for uncertain matches
- Survivorship rules for selecting "golden" record values

## Governance Model

| Role | Access Level |
|------|--------------|
| Data Engineers | Full access to all catalogs |
| Data Analysts | Read access to Gold layer only |
| Compliance | Read access to Silver and Gold |
| Interns | No access to PII tables |

## Key Technologies

- **Azure Data Lake Storage Gen2**: Scalable data lake storage
- **Azure Databricks**: Unified analytics platform with Apache Spark
- **Delta Lake**: ACID transactions and time travel for data lakes
- **Unity Catalog**: Unified governance for data and AI assets
- **Terraform**: Infrastructure as Code for reproducible deployments

## License

MIT License - See LICENSE file for details.
