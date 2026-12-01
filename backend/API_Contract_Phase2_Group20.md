# API Contract - Phase 2 additions (Group 20)

Base URL: `http://127.0.0.1:8000/api/v1`. All endpoints are GET and return JSON.
The Phase 1 endpoints (/kpis/, /sales/overview, /sales/discount-margin, /segmentation/, /forecast/) are unchanged in shape.
Field names below were read from the live responses.

## GET /phase2/sources
Row counts, customers or stores, period and currency of each data source.
Data source: PostgreSQL.

Response fields:
- `sources` (list)
  - each item has:
    - `name`: str
    - `grain`: str
    - `rows`: int
    - `entities`: int
    - `first_date`: str
    - `last_date`: str
    - `currency`: str

## GET /phase2/rfm
RFM customer segments for Online Retail II.
Data source: PostgreSQL (rfm_segments).

Response fields:
- `source`: str
- `currency`: str
- `method`: str
- `total_customers`: int
- `segments` (list)
  - each item has:
    - `segment_name`: str
    - `customers`: int
    - `customer_share_pct`: float
    - `avg_recency_days`: float
    - `avg_orders`: float
    - `avg_spend_gbp`: float
    - `total_spend_gbp`: float
    - `spend_share_pct`: float

## GET /phase2/forecast-sources
Weekly forecast results for Online Retail II and Walmart.
Data source: JSON file (new_sources_forecast.json).

Response fields:
- `holdout_weeks`: int
- `note`: str
- `results` (list)
  - each item has:
    - `dataset`: str
    - `model`: str
    - `r2`: float
    - `mae`: int
    - `mape_pct`: float

## GET /phase2/churn
Churn model results and risk groups for Online Retail II.
Data source: JSON file (new_sources_churn.json).

Response fields:
- `question`: str
- `currency`: str
- `customers_scored`: int
- `evaluation`: str
- `models` (list)
  - each item has:
    - `model`: str
    - `AUC`: float
    - `avg_precision`: float
    - `precision`: float
    - `recall`: float
    - `F1`: float
- `risk_bands` (list)
  - each item has:
    - `band`: str
    - `customers`: int
    - `share_pct`: float
    - `total_spend_gbp`: float
- `top_at_risk_customers` (list)
  - each item has:
    - `customer_id`: str
    - `churn_probability`: float
    - `days_since_last_order`: int
    - `orders`: int
    - `total_spend_gbp`: float

## GET /phase2/walmart-stores
Per-store forecast results for 45 Walmart stores.
Data source: JSON file (new_sources_walmart_stores.json).

Response fields:
- `holdout_weeks`: int
- `stores`: int
- `best_model`: str
- `summary`: str
- `models` (list)
  - each item has:
    - `model`: str
    - `WAPE_pct`: float
    - `median_store_MAPE_pct`: float
    - `chain_total_R2`: float
    - `stores_better_than_naive`: int
- `hardest_stores` (list)
  - each item has:
    - `store_id`: int
    - `baseline_mape_pct`: float
    - `best_model_mape_pct`: float
- `easiest_stores` (list)
  - each item has:
    - `store_id`: int
    - `baseline_mape_pct`: float
    - `best_model_mape_pct`: float

## GET /phase2/anomalies
Unusual weeks and orders across the three sources.
Data source: JSON file (new_sources_anomalies.json).

Response fields:
- `method`: str
- `datasets` (list)
  - each item has:
    - `key`: str
    - `name`: str
    - `currency`: str
    - `weeks`: int
    - `flagged`: int
    - `top_anomalies`: list
- `walmart_stores` (list)
  - each item has:
    - `store_id`: int
    - `flagged_weeks`: int
    - `flagged_holiday_weeks`: int
- `walmart_holiday_check` (dict)
  - `holiday_weeks`: int
  - `flagged_weeks_that_are_holiday_weeks`: int
  - `flagged_weeks_total`: int
- `orders` (dict)
  - `dataset`: str
  - `checked`: int
  - `flagged_share_pct`: float
  - `top` (list)
    - each item has:
      - `order_id`: str
      - `order_date`: str
      - `sales`: float
      - `discount_pct`: float
      - `margin_pct`: float
      - `quantity`: int
      - `main_driver`: str
  - `note`: str

## GET /phase2/guide
Project Guide search. Query parameter: q (text). Returns the top 3 matching entries.
Data source: JSON file (project_guide.json).

Response fields:
- `query`: str
- `results` (list)
  - each item has:
    - `id`: str
    - `title`: str
    - `category`: str
    - `answer`: str
    - `score`: float
- `suggestions` (list)
  - list of str

## GET /phase2/guide/overview
Dataset-feature table, suggested questions and topics.
Data source: JSON file (project_guide.json).

Response fields:
- `matrix` (dict)
  - `columns` (list)
    - list of str
  - `rows` (list)
    - each item has:
      - `feature`: str
      - `uses`: list
- `suggestions` (list)
  - list of str
- `topics` (dict)
  - `Dataset` (list)
    - each item has:
      - `id`: str
      - `title`: str
  - `Feature` (list)
    - each item has:
      - `id`: str
      - `title`: str
  - `Method` (list)
    - each item has:
      - `id`: str
      - `title`: str
  - `Limitation` (list)
    - each item has:
      - `id`: str
      - `title`: str
  - `How it works` (list)
    - each item has:
      - `id`: str
      - `title`: str
