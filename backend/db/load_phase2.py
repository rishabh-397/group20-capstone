"""
Phase 2: loads Online Retail II invoices, RFM segments and Walmart weekly sales into PostgreSQL.
Run AFTER db/phase2_schema.sql has been applied.
Usage (from the backend folder): python db/load_phase2.py
Needs these files in backend/data/: master_transactions.csv, rfm_customers.csv, weekly_store_sales.csv
"""
import os
import sys
import pandas as pd
from sqlalchemy import create_engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.core.config import settings

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def main(engine=None):
    engine = engine or create_engine(settings.DATABASE_URL)

    t = pd.read_csv(os.path.join(DATA, "master_transactions.csv"), parse_dates=["order_date"], low_memory=False)
    inv = t[t["source"] == "online_retail_ii_uci"]
    retail = pd.DataFrame({
        "order_id": inv["order_id"].astype(str),
        "customer_id": inv["customer_id"],
        "order_date": inv["order_date"].dt.date,
        "country": inv["country"],
        "quantity": inv["quantity"].astype(int),
        "n_items": inv["n_items"].astype(int),
        "sales_gbp": inv["sales"].round(2),
    })
    retail.to_sql("retail_invoices", engine, if_exists="append", index=False, chunksize=5000)
    print(f"Loaded retail_invoices: {len(retail)} rows")

    r = pd.read_csv(os.path.join(DATA, "rfm_customers.csv"))
    rfm = pd.DataFrame({
        "customer_id": r["customer_id"],
        "recency_days": r["recency"].astype(int),
        "frequency": r["frequency"].astype(int),
        "monetary_gbp": r["monetary"].round(2),
        "segment_name": r["segment_name"],
    })
    rfm.to_sql("rfm_segments", engine, if_exists="append", index=False, chunksize=5000)
    print(f"Loaded rfm_segments: {len(rfm)} rows")

    w = pd.read_csv(os.path.join(DATA, "weekly_store_sales.csv"), parse_dates=["week_date"])
    walmart = pd.DataFrame({
        "store_id": w["store_id"].astype(int),
        "week_date": w["week_date"].dt.date,
        "weekly_sales_usd": w["weekly_sales"].round(2),
        "holiday_flag": w["holiday_flag"].astype(int),
        "temperature": w["temperature"],
        "fuel_price": w["fuel_price"],
        "cpi": w["cpi"],
        "unemployment": w["unemployment"],
    })
    walmart.to_sql("walmart_weekly", engine, if_exists="append", index=False)
    print(f"Loaded walmart_weekly: {len(walmart)} rows")
    print("\nDone.")


if __name__ == "__main__":
    main()