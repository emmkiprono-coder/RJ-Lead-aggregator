# Data Dictionary & ERD

## Entity Relationship Diagram (Text)

```
┌──────────┐       ┌──────────────┐       ┌──────────┐
│  Region   │1────*│   Property    │*────*│   Owner   │
│           │      │               │ (via  │           │
│ id (PK)   │      │ id (PK)       │OwnerP)│ id (PK)   │
│ slug      │      │ region_id(FK) │      │ region_id │
│ name      │      │ parcel_id     │      │ full_name │
│ county    │      │ site_addr     │      │ is_entity │
│ state     │      │ assessed_val  │      │ mail_addr │
│ fips_code │      │ property_type │      │ prop_count│
│ bbox_*    │      │ is_absentee   │      │ sunbiz_*  │
└──────────┘      └──────┬────────┘      └─────┬─────┘
                         │                      │
                         │1                     │1
                         │                      │
                  ┌──────▼────────┐      ┌──────▼─────┐
                  │  LeadScore     │      │  Contact    │
                  │                │      │             │
                  │ id (PK)        │      │ id (PK)     │
                  │ property_id(FK)│      │ owner_id(FK)│
                  │ total_score    │      │ type        │
                  │ absentee_score │      │ value       │
                  │ equity_score   │      │ confidence  │
                  │ score_reasons  │      │ source      │
                  └───────────────┘      └─────────────┘

            ┌────────────────────┐    ┌──────────────┐
            │ SourceAttribution   │    │   RunLog      │
            │                     │    │               │
            │ id (PK)             │    │ id (PK)       │
            │ property_id (FK)    │    │ region_slug   │
            │ owner_id (FK)       │    │ status        │
            │ field_name          │    │ records_in/out│
            │ source_name         │    │ error_count   │
            │ fetched_at          │    │ run_summary   │
            └────────────────────┘    └──────────────┘
```

## Table: regions

| Column      | Type         | Nullable | Description                        |
|-------------|-------------|----------|------------------------------------|
| id          | INTEGER PK  | No       | Auto-increment primary key         |
| slug        | VARCHAR(100)| No       | Unique region identifier           |
| name        | VARCHAR(200)| No       | Display name (e.g. "Fort Myers")   |
| county      | VARCHAR(100)| Yes      | County name                        |
| state       | VARCHAR(2)  | Yes      | State abbreviation                 |
| fips_code   | VARCHAR(10) | Yes      | FIPS county code                   |
| config_path | TEXT        | Yes      | Path to YAML config file           |
| bbox_north  | FLOAT       | Yes      | Bounding box north latitude        |
| bbox_south  | FLOAT       | Yes      | Bounding box south latitude        |
| bbox_east   | FLOAT       | Yes      | Bounding box east longitude        |
| bbox_west   | FLOAT       | Yes      | Bounding box west longitude        |
| is_active   | BOOLEAN     | No       | Whether region is currently active  |
| created_at  | DATETIME    | No       | Record creation timestamp          |
| updated_at  | DATETIME    | No       | Last update timestamp              |

## Table: properties

| Column                   | Type          | Nullable | Description                              |
|--------------------------|--------------|----------|------------------------------------------|
| id                       | INTEGER PK   | No       | Auto-increment primary key               |
| region_id                | INTEGER FK   | No       | Reference to regions.id                  |
| parcel_id                | VARCHAR(50)  | Yes      | County parcel/STRAP number               |
| site_address_line1       | VARCHAR(300) | Yes      | Property street address                  |
| site_address_line2       | VARCHAR(200) | Yes      | Address line 2                           |
| site_city                | VARCHAR(100) | Yes      | Property city                            |
| site_state               | VARCHAR(2)   | Yes      | Property state                           |
| site_zip                 | VARCHAR(10)  | Yes      | Property ZIP code                        |
| site_address_normalized  | VARCHAR(500) | Yes      | USPS-normalized full address             |
| property_type            | VARCHAR(50)  | Yes      | Classified type (residential, commercial)|
| zoning                   | VARCHAR(50)  | Yes      | Zoning designation                       |
| land_use_code            | VARCHAR(20)  | Yes      | DOR/land use code                        |
| land_use_desc            | VARCHAR(200) | Yes      | Land use description                     |
| assessed_value           | NUMERIC(14,2)| Yes      | Just/assessed value                      |
| taxable_value            | NUMERIC(14,2)| Yes      | Taxable value                            |
| market_value             | NUMERIC(14,2)| Yes      | Market value                             |
| last_sale_date           | DATE         | Yes      | Most recent sale date                    |
| last_sale_price          | NUMERIC(14,2)| Yes      | Most recent sale price                   |
| year_built               | INTEGER      | Yes      | Year property was built                  |
| total_sqft               | INTEGER      | Yes      | Total living area square footage         |
| lot_sqft                 | INTEGER      | Yes      | Lot size in square feet                  |
| units                    | INTEGER      | Yes      | Number of units                          |
| bedrooms                 | INTEGER      | Yes      | Number of bedrooms                       |
| bathrooms                | FLOAT        | Yes      | Number of bathrooms                      |
| legal_description        | TEXT         | Yes      | Legal description of property            |
| is_absentee              | BOOLEAN      | No       | Owner mailing != property address        |
| is_tax_delinquent        | BOOLEAN      | No       | Tax delinquency flag                     |
| is_recently_purchased    | BOOLEAN      | No       | Purchased within last 12 months          |
| has_recent_permits       | BOOLEAN      | No       | Building permits in last 12 months       |
| source                   | VARCHAR(100) | Yes      | Primary data source identifier           |
| ingested_at              | DATETIME     | No       | When record was first ingested           |
| updated_at               | DATETIME     | No       | Last update timestamp                    |
| raw_data                 | JSON         | Yes      | Original source record for audit         |

**Unique constraint**: (region_id, parcel_id)

## Table: owners

| Column                | Type          | Nullable | Description                           |
|-----------------------|--------------|----------|---------------------------------------|
| id                    | INTEGER PK   | No       | Auto-increment primary key            |
| region_id             | INTEGER FK   | No       | Reference to regions.id               |
| full_name             | VARCHAR(300) | No       | Original owner name as recorded       |
| name_normalized       | VARCHAR(300) | Yes      | Normalized name for matching          |
| first_name            | VARCHAR(100) | Yes      | Parsed first name                     |
| last_name             | VARCHAR(100) | Yes      | Parsed last name                      |
| is_entity             | BOOLEAN      | No       | True if LLC/Corp/Trust/etc.           |
| entity_type           | VARCHAR(50)  | Yes      | LLC, CORP, TRUST, etc.                |
| mail_address_line1    | VARCHAR(300) | Yes      | Mailing address street                |
| mail_address_line2    | VARCHAR(200) | Yes      | Mailing address line 2                |
| mail_city             | VARCHAR(100) | Yes      | Mailing city                          |
| mail_state            | VARCHAR(2)   | Yes      | Mailing state                         |
| mail_zip              | VARCHAR(10)  | Yes      | Mailing ZIP                           |
| mail_address_normalized| VARCHAR(500)| Yes      | Normalized mailing address            |
| sunbiz_doc_number     | VARCHAR(50)  | Yes      | FL Sunbiz document number             |
| registered_agent      | VARCHAR(300) | Yes      | Sunbiz registered agent               |
| principal_address     | TEXT         | Yes      | Sunbiz principal address              |
| property_count        | INTEGER      | No       | Number of properties owned            |
| is_multi_property_owner| BOOLEAN     | No       | Owns 2+ properties                    |
| is_investor           | BOOLEAN      | No       | Identified as investor                |
| source                | VARCHAR(100) | Yes      | Primary data source                   |
| ingested_at           | DATETIME     | No       | First ingestion timestamp             |
| updated_at            | DATETIME     | No       | Last update timestamp                 |

## Table: owner_properties (junction)

| Column           | Type        | Nullable | Description                      |
|------------------|------------|----------|----------------------------------|
| id               | INTEGER PK | No       | Auto-increment primary key       |
| owner_id         | INTEGER FK | No       | Reference to owners.id           |
| property_id      | INTEGER FK | No       | Reference to properties.id       |
| ownership_pct    | FLOAT      | Yes      | Ownership percentage             |
| is_primary_owner | BOOLEAN    | No       | Primary owner flag               |
| source           | VARCHAR    | Yes      | Data source for this link        |
| ingested_at      | DATETIME   | No       | Timestamp                        |

**Unique constraint**: (owner_id, property_id)

## Table: contacts

| Column            | Type        | Nullable | Description                          |
|-------------------|------------|----------|--------------------------------------|
| id                | INTEGER PK | No       | Auto-increment primary key           |
| owner_id          | INTEGER FK | No       | Reference to owners.id               |
| contact_type      | VARCHAR(20)| No       | "email" or "phone"                   |
| value             | VARCHAR(200)| No      | Email address or phone number        |
| confidence_score  | FLOAT      | No       | 0.0 to 1.0 confidence in accuracy    |
| source            | VARCHAR    | Yes      | Where this contact was obtained      |
| is_verified       | BOOLEAN    | No       | Has been verified                    |
| is_do_not_contact | BOOLEAN    | No       | On DNC or opt-out list               |
| ingested_at       | DATETIME   | No       | Timestamp                            |
| updated_at        | DATETIME   | No       | Last update                          |

**Unique constraint**: (owner_id, contact_type, value)

## Table: lead_scores

| Column                  | Type        | Nullable | Description                        |
|-------------------------|------------|----------|------------------------------------|
| id                      | INTEGER PK | No       | Auto-increment primary key         |
| property_id             | INTEGER FK | No       | Reference to properties.id (1:1)   |
| total_score             | INTEGER    | No       | Composite score 0-100              |
| absentee_score          | INTEGER    | No       | Points from absentee flag          |
| multi_property_score    | INTEGER    | No       | Points from multi-property count   |
| equity_score            | INTEGER    | No       | Points from high equity proxy      |
| tax_delinquent_score    | INTEGER    | No       | Points from tax delinquency        |
| commercial_score        | INTEGER    | No       | Points from commercial zoning      |
| contact_reachable_score | INTEGER    | No       | Points from contact availability   |
| recent_purchase_score   | INTEGER    | No       | Points from recent purchase        |
| long_hold_score         | INTEGER    | No       | Points from long hold period       |
| permit_score            | INTEGER    | No       | Points from recent permits         |
| score_reasons           | JSON       | Yes      | Human-readable explanation list    |
| computed_at             | DATETIME   | No       | When score was last computed        |

## Table: source_attributions

| Column       | Type        | Nullable | Description                           |
|--------------|------------|----------|---------------------------------------|
| id           | INTEGER PK | No       | Auto-increment primary key            |
| property_id  | INTEGER FK | Yes      | Reference to properties.id            |
| owner_id     | INTEGER FK | Yes      | Reference to owners.id                |
| field_name   | VARCHAR    | No       | Which field this attribution is for   |
| source_name  | VARCHAR    | No       | Source identifier                     |
| source_url   | TEXT       | Yes      | URL where data was obtained           |
| fetched_at   | DATETIME   | No       | When data was fetched                 |
| confidence   | FLOAT      | No       | Confidence in this data point (0-1)   |

## Table: run_logs

| Column                 | Type        | Nullable | Description                        |
|------------------------|------------|----------|------------------------------------|
| id                     | INTEGER PK | No       | Auto-increment primary key         |
| region_slug            | VARCHAR    | No       | Region this run was for            |
| started_at             | DATETIME   | No       | Pipeline start time                |
| finished_at            | DATETIME   | Yes      | Pipeline end time                  |
| status                 | VARCHAR(20)| No       | running / success / failed         |
| records_ingested       | INTEGER    | No       | Total raw records ingested         |
| records_new            | INTEGER    | No       | New records added                  |
| records_updated        | INTEGER    | No       | Existing records updated           |
| records_deduped        | INTEGER    | No       | Duplicate records merged           |
| records_scored         | INTEGER    | No       | Records with computed scores       |
| records_exported       | INTEGER    | No       | Records exported                   |
| errors_count           | INTEGER    | No       | Number of errors                   |
| missing_fields_summary | JSON       | Yes      | {field: count_missing}             |
| source_summary         | JSON       | Yes      | {source: record_count}             |
| log_text               | TEXT       | Yes      | Full log output                    |

## Lead Score Weights

| Component             | Max Points | Condition                                  |
|-----------------------|------------|---------------------------------------------|
| Absentee owner        | 15         | Mailing address != property address         |
| Multi-property owner  | 20         | +2 per extra property (capped at 20)        |
| High equity proxy     | 15         | Assessed value > 1.5x last sale price       |
| Tax delinquent        | 10         | Tax delinquency flag present                |
| Commercial zoning     | 5          | Property type is commercial or industrial   |
| Email reachable       | 10         | Email found with confidence >= 0.5          |
| Phone reachable       | 10         | Phone found with confidence >= 0.5          |
| Recently purchased    | 5          | Sale within last 12 months                  |
| Long hold period      | 10         | Owned for > 10 years                        |
| Recent permits        | 5          | Building permits in last 12 months          |
| **Total Maximum**     | **100**    |                                              |
