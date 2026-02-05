-- =============================================================================
-- Unity Catalog Access Control Configuration
-- Governed Lakehouse Data Platform
-- =============================================================================

-- This script configures role-based access control for the Banking Lakehouse
-- Execute these statements in Databricks SQL or a notebook with admin privileges

-- =============================================================================
-- SECTION 1: CREATE GROUPS
-- =============================================================================

-- Create groups for different user roles
-- Note: Groups should ideally be synced from Azure AD, but can be created manually

-- Data Engineers - Full access to all layers
CREATE GROUP IF NOT EXISTS data_engineers;

-- Data Analysts - Read access to Gold layer only
CREATE GROUP IF NOT EXISTS data_analysts;

-- Compliance Team - Read access to Silver and Gold for auditing
CREATE GROUP IF NOT EXISTS compliance_team;

-- Interns/Junior Staff - Limited access, no PII
CREATE GROUP IF NOT EXISTS interns;

-- Data Scientists - Read access to Silver and Gold for ML
CREATE GROUP IF NOT EXISTS data_scientists;

-- =============================================================================
-- SECTION 2: CATALOG-LEVEL PERMISSIONS
-- =============================================================================

-- Grant catalog usage permissions

-- Data Engineers: Full access to all catalogs
GRANT ALL PRIVILEGES ON CATALOG banking_raw TO data_engineers;
GRANT ALL PRIVILEGES ON CATALOG banking_standardized TO data_engineers;
GRANT ALL PRIVILEGES ON CATALOG banking_curated TO data_engineers;

-- Data Analysts: Only Gold layer
GRANT USAGE ON CATALOG banking_curated TO data_analysts;

-- Compliance Team: Silver and Gold
GRANT USAGE ON CATALOG banking_standardized TO compliance_team;
GRANT USAGE ON CATALOG banking_curated TO compliance_team;

-- Data Scientists: Silver and Gold
GRANT USAGE ON CATALOG banking_standardized TO data_scientists;
GRANT USAGE ON CATALOG banking_curated TO data_scientists;

-- Interns: Only specific Gold views (set below at table level)
GRANT USAGE ON CATALOG banking_curated TO interns;

-- =============================================================================
-- SECTION 3: SCHEMA-LEVEL PERMISSIONS
-- =============================================================================

-- -------------------------
-- banking_raw catalog
-- -------------------------

-- Data Engineers can manage all schemas in raw
GRANT ALL PRIVILEGES ON SCHEMA banking_raw.germany TO data_engineers;
GRANT ALL PRIVILEGES ON SCHEMA banking_raw.netherlands TO data_engineers;

-- -------------------------
-- banking_standardized catalog
-- -------------------------

-- Data Engineers: Full access
GRANT ALL PRIVILEGES ON SCHEMA banking_standardized.customers TO data_engineers;

-- Compliance Team: Read access for auditing
GRANT USAGE ON SCHEMA banking_standardized.customers TO compliance_team;
GRANT SELECT ON SCHEMA banking_standardized.customers TO compliance_team;

-- Data Scientists: Read access for analysis
GRANT USAGE ON SCHEMA banking_standardized.customers TO data_scientists;
GRANT SELECT ON SCHEMA banking_standardized.customers TO data_scientists;

-- -------------------------
-- banking_curated catalog
-- -------------------------

-- Data Engineers: Full access
GRANT ALL PRIVILEGES ON SCHEMA banking_curated.customer_analytics TO data_engineers;

-- Data Analysts: Read access to Gold
GRANT USAGE ON SCHEMA banking_curated.customer_analytics TO data_analysts;
GRANT SELECT ON SCHEMA banking_curated.customer_analytics TO data_analysts;

-- Compliance Team: Read access
GRANT USAGE ON SCHEMA banking_curated.customer_analytics TO compliance_team;
GRANT SELECT ON SCHEMA banking_curated.customer_analytics TO compliance_team;

-- Data Scientists: Read access
GRANT USAGE ON SCHEMA banking_curated.customer_analytics TO data_scientists;
GRANT SELECT ON SCHEMA banking_curated.customer_analytics TO data_scientists;

-- Interns: Limited schema access
GRANT USAGE ON SCHEMA banking_curated.customer_analytics TO interns;

-- =============================================================================
-- SECTION 4: TABLE-LEVEL PERMISSIONS
-- =============================================================================

-- -------------------------
-- Bronze Layer Tables
-- -------------------------

-- Only Data Engineers should access raw data
GRANT ALL PRIVILEGES ON TABLE banking_raw.germany.customers_raw TO data_engineers;
GRANT ALL PRIVILEGES ON TABLE banking_raw.netherlands.customers_raw TO data_engineers;

-- -------------------------
-- Silver Layer Tables
-- -------------------------

-- Standardized customers table
GRANT ALL PRIVILEGES ON TABLE banking_standardized.customers.customers_standardized TO data_engineers;
GRANT SELECT ON TABLE banking_standardized.customers.customers_standardized TO compliance_team;
GRANT SELECT ON TABLE banking_standardized.customers.customers_standardized TO data_scientists;

-- Identity map table
GRANT ALL PRIVILEGES ON TABLE banking_standardized.customers.customer_identity_map TO data_engineers;
GRANT SELECT ON TABLE banking_standardized.customers.customer_identity_map TO compliance_team;
GRANT SELECT ON TABLE banking_standardized.customers.customer_identity_map TO data_scientists;

-- -------------------------
-- Gold Layer Tables
-- -------------------------

-- Customer 360 main table
GRANT ALL PRIVILEGES ON TABLE banking_curated.customer_analytics.customer_360 TO data_engineers;
GRANT SELECT ON TABLE banking_curated.customer_analytics.customer_360 TO data_analysts;
GRANT SELECT ON TABLE banking_curated.customer_analytics.customer_360 TO compliance_team;
GRANT SELECT ON TABLE banking_curated.customer_analytics.customer_360 TO data_scientists;

-- -------------------------
-- Gold Layer Views
-- -------------------------

-- Premium customers view
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_premium_customers TO data_analysts;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_premium_customers TO compliance_team;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_premium_customers TO data_scientists;

-- International customers view
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_international_customers TO data_analysts;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_international_customers TO compliance_team;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_international_customers TO data_scientists;

-- Summary stats view - safe for interns (no PII)
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_customer_summary_stats TO data_analysts;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_customer_summary_stats TO compliance_team;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_customer_summary_stats TO data_scientists;
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_customer_summary_stats TO interns;

-- =============================================================================
-- SECTION 4.5: EXTERNAL LOCATIONS AND STORAGE CREDENTIALS
-- =============================================================================
-- 
-- These grants are required for users who need to access underlying storage
-- directly (e.g., for external tools or direct file access). Most users only
-- need table-level access, but data engineers may need these for troubleshooting.

-- -------------------------
-- Storage Credentials
-- -------------------------

-- Grant data engineers access to the storage credential
GRANT READ FILES, WRITE FILES ON STORAGE CREDENTIAL `datalake-storage-credential` TO data_engineers;

-- -------------------------
-- External Locations
-- -------------------------

-- Bronze external location - data engineers only (raw data access)
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION `bronze-external-location` TO data_engineers;

-- Silver external location - data engineers full, compliance read
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION `silver-external-location` TO data_engineers;
GRANT READ FILES ON EXTERNAL LOCATION `silver-external-location` TO compliance_team;

-- Gold external location - broader read access for analytics
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION `gold-external-location` TO data_engineers;
GRANT READ FILES ON EXTERNAL LOCATION `gold-external-location` TO data_analysts;
GRANT READ FILES ON EXTERNAL LOCATION `gold-external-location` TO compliance_team;
GRANT READ FILES ON EXTERNAL LOCATION `gold-external-location` TO data_scientists;

-- =============================================================================
-- SECTION 5: CREATE PII-FREE VIEW FOR INTERNS
-- =============================================================================

-- Create a view that masks PII data for intern access
CREATE OR REPLACE VIEW banking_curated.customer_analytics.v_customer_360_no_pii AS
SELECT
    global_customer_id,
    -- Mask name: show only initials
    CONCAT(SUBSTRING(full_name, 1, 1), '***') AS full_name_masked,
    -- Show only year of birth for age-related analysis
    YEAR(birth_date) AS birth_year,
    age,
    -- Mask email
    CONCAT(SUBSTRING(primary_email, 1, 2), '***@***') AS email_masked,
    -- Show only city (no street address)
    primary_city,
    -- Geographic data
    countries_present_in,
    countries_string,
    country_count,
    is_multi_country_customer,
    -- Account metrics (aggregate, not IDs)
    total_accounts,
    source_system_count,
    -- Timeline
    first_seen_date,
    last_seen_date,
    customer_tenure_days,
    -- Segmentation
    customer_segment,
    total_records
FROM banking_curated.customer_analytics.customer_360;

-- Grant intern access to the PII-free view
GRANT SELECT ON TABLE banking_curated.customer_analytics.v_customer_360_no_pii TO interns;

-- =============================================================================
-- SECTION 6: ROW-LEVEL SECURITY (Optional Advanced Feature)
-- =============================================================================

-- Example: Restrict access by country for specific teams
-- Uncomment and modify as needed

-- -- Create Germany-only group
-- CREATE GROUP IF NOT EXISTS germany_analysts;
-- 
-- -- Create row filter function
-- CREATE OR REPLACE FUNCTION banking_curated.customer_analytics.germany_filter(country_list ARRAY<STRING>)
-- RETURNS BOOLEAN
-- RETURN array_contains(country_list, 'DE') OR is_member('data_engineers');
-- 
-- -- Apply row filter to Customer 360
-- ALTER TABLE banking_curated.customer_analytics.customer_360 
-- SET ROW FILTER banking_curated.customer_analytics.germany_filter ON (countries_present_in);

-- =============================================================================
-- SECTION 7: COLUMN-LEVEL MASKING (Optional Advanced Feature)
-- =============================================================================

-- Example: Dynamic column masking for email
-- Uncomment and modify as needed

-- CREATE OR REPLACE FUNCTION banking_curated.customer_analytics.mask_email(email STRING)
-- RETURNS STRING
-- RETURN CASE 
--     WHEN is_member('data_engineers') OR is_member('compliance_team') THEN email
--     ELSE CONCAT(SUBSTRING(email, 1, 2), '****@', SUBSTRING_INDEX(email, '@', -1))
-- END;
-- 
-- ALTER TABLE banking_curated.customer_analytics.customer_360 
-- ALTER COLUMN primary_email SET MASK banking_curated.customer_analytics.mask_email;

-- =============================================================================
-- SECTION 8: AUDIT AND VERIFICATION
-- =============================================================================

-- View current grants on a table
-- SHOW GRANTS ON TABLE banking_curated.customer_analytics.customer_360;

-- View all grants for a group
-- SHOW GRANTS TO data_analysts;

-- View catalog permissions
-- SHOW GRANTS ON CATALOG banking_curated;

-- =============================================================================
-- SECTION 9: DATA LINEAGE TAGS (Optional)
-- =============================================================================

-- Add tags for data classification and lineage tracking

-- Tag tables with data classification
ALTER TABLE banking_raw.germany.customers_raw SET TAGS ('data_classification' = 'confidential', 'pii' = 'true');
ALTER TABLE banking_raw.netherlands.customers_raw SET TAGS ('data_classification' = 'confidential', 'pii' = 'true');
ALTER TABLE banking_standardized.customers.customers_standardized SET TAGS ('data_classification' = 'confidential', 'pii' = 'true');
ALTER TABLE banking_standardized.customers.customer_identity_map SET TAGS ('data_classification' = 'confidential', 'pii' = 'true');
ALTER TABLE banking_curated.customer_analytics.customer_360 SET TAGS ('data_classification' = 'confidential', 'pii' = 'true', 'data_product' = 'customer_360');

-- Tag the PII-free view (Note: use ALTER VIEW for views in Unity Catalog)
ALTER VIEW banking_curated.customer_analytics.v_customer_360_no_pii SET TAGS ('data_classification' = 'internal', 'pii' = 'false');

-- =============================================================================
-- SUMMARY: ACCESS CONTROL MATRIX
-- =============================================================================
-- 
-- | Role            | Bronze | Silver | Gold (Full) | Gold (No PII) |
-- |-----------------|--------|--------|-------------|---------------|
-- | data_engineers  | FULL   | FULL   | FULL        | FULL          |
-- | data_analysts   | NONE   | NONE   | READ        | READ          |
-- | compliance_team | NONE   | READ   | READ        | READ          |
-- | data_scientists | NONE   | READ   | READ        | READ          |
-- | interns         | NONE   | NONE   | NONE        | READ          |
--
-- =============================================================================
