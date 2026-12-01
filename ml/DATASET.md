# CRM Lead Conversion Dataset Documentation

## Overview
This project uses a documented synthetic CRM Lead Conversion dataset (`ml/data/crm_leads_dataset.csv`, 2,500 records) designed specifically for B2B/B2C CRM lead scoring, alongside an optional adapter note for the public **UCI Bank Marketing Dataset** (`https://archive.ics.uci.edu/dataset/222/bank+marketing`).

> **Note on UCI Bank Marketing Dataset vs. CRM Dataset:**
> When using the UCI Bank Marketing dataset, the target variable (`y` = term deposit subscription) is a *marketing campaign subscription proxy* rather than actual CRM B2B/B2C sales pipeline conversion. Our primary dataset aligns directly with CRM lead attributes (`lead_source`, `customer_type`, `engagement_score`, `previous_interactions`, `previous_campaign_response`, `expected_deal_value`, `days_since_creation`, `days_since_last_contact`) and models realistic conversion behavior with intentional missing values (~4%) and noise.

## Feature Schema

| Feature | Type | Description |
| :--- | :--- | :--- |
| `lead_source` | Categorical | Acquisition channel (`Website`, `Referral`, `Cold Call`, `Email Campaign`, `Social Media`, `Trade Show`, `Partner`) |
| `customer_type` | Categorical | Account tier (`Enterprise`, `SMB`, `Startup`, `Individual`) |
| `previous_campaign_response` | Categorical | Prior marketing response (`Positive`, `Neutral`, `No Response`, `Negative`) |
| `engagement_score` | Numeric (0–100) | Composite behavioral engagement score |
| `previous_interactions` | Numeric (0–30) | Count of logged calls, emails, meetings, and demos |
| `expected_deal_value` | Numeric (USD) | Estimated opportunity value |
| `days_since_creation` | Numeric (Days) | Age of the lead in the pipeline |
| `days_since_last_contact` | Numeric (Days) | Days elapsed since most recent sales contact |
| `converted` | Binary Target (`0`/`1`) | `1` if lead converted to a closed-won customer, `0` otherwise |

## Data Leakage Prevention
- Raw dataset contains intentional missing values and outliers.
- `train_test_split(..., test_size=0.2, stratify=y, random_state=42)` is performed **before** any imputation, scaling, encoding, or feature selection.
- All preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) and feature selection (`SelectFromModel`) are encapsulated inside a `scikit-learn` `Pipeline` fitted strictly on training data.
- Model probabilities are **configurable decision-support estimates**, never guaranteed conversion outcomes.
