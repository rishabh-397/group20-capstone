from pathlib import Path
import json

from fastapi import APIRouter
from sqlalchemy import create_engine, text

from app.core.config import settings

router = APIRouter(prefix="/phase2", tags=["Phase 2 sources"])

_engine = create_engine(settings.DATABASE_URL)
FORECAST_FILE = Path(__file__).resolve().parent.parent / "mock_data" / "new_sources_forecast.json"

RFM_QUERY = text("""
    SELECT segment_name,
           count(*)                                   AS customers,
           round(avg(recency_days)::numeric, 1)       AS avg_recency_days,
           round(avg(frequency)::numeric, 1)          AS avg_orders,
           round(avg(monetary_gbp)::numeric, 2)       AS avg_spend_gbp,
           round(sum(monetary_gbp)::numeric, 2)       AS total_spend_gbp
    FROM rfm_segments
    GROUP BY segment_name
    ORDER BY sum(monetary_gbp) DESC
""")


@router.get("/rfm", summary="RFM customer segments for Online Retail II")
def get_rfm():
    """RFM (recency, frequency, monetary) segments computed on the Online Retail II customers."""
    with _engine.connect() as conn:
        rows = [dict(r._mapping) for r in conn.execute(RFM_QUERY)]
    total_customers = sum(int(r["customers"]) for r in rows) or 1
    total_spend = sum(float(r["total_spend_gbp"]) for r in rows) or 1
    segments = []
    for r in rows:
        segments.append({
            "segment_name": r["segment_name"],
            "customers": int(r["customers"]),
            "customer_share_pct": round(int(r["customers"]) / total_customers * 100, 1),
            "avg_recency_days": float(r["avg_recency_days"]),
            "avg_orders": float(r["avg_orders"]),
            "avg_spend_gbp": float(r["avg_spend_gbp"]),
            "total_spend_gbp": float(r["total_spend_gbp"]),
            "spend_share_pct": round(float(r["total_spend_gbp"]) / total_spend * 100, 1),
        })
    return {
        "source": "Online Retail II (UCI)",
        "currency": "GBP",
        "method": "K-Means (k=4) on log-scaled recency, frequency and monetary value",
        "total_customers": total_customers,
        "segments": segments,
    }


@router.get("/sources", summary="Rows and date ranges for each data source")
def get_sources():
    with _engine.connect() as conn:
        orig = conn.execute(text(
            "SELECT count(*), count(DISTINCT customer_id), min(order_date), max(order_date) FROM fact_sales")).one()
        retail = conn.execute(text(
            "SELECT count(*), count(DISTINCT customer_id), min(order_date), max(order_date) FROM retail_invoices")).one()
        wal = conn.execute(text(
            "SELECT count(*), count(DISTINCT store_id), min(week_date), max(week_date) FROM walmart_weekly")).one()
    return {"sources": [
        {"name": "Original dataset (Group 20)", "grain": "orders", "rows": orig[0], "entities": orig[1],
         "first_date": str(orig[2]), "last_date": str(orig[3]), "currency": "INR"},
        {"name": "Online Retail II (UCI)", "grain": "invoices", "rows": retail[0], "entities": retail[1],
         "first_date": str(retail[2]), "last_date": str(retail[3]), "currency": "GBP"},
        {"name": "Walmart weekly sales (Kaggle)", "grain": "store-weeks", "rows": wal[0], "entities": wal[1],
         "first_date": str(wal[2]), "last_date": str(wal[3]), "currency": "USD"},
    ]}


@router.get("/forecast-sources", summary="Weekly forecast model comparison on the new datasets")
def get_forecast_sources():
    with open(FORECAST_FILE) as f:
        return json.load(f)


CHURN_FILE = Path(__file__).resolve().parent.parent / "mock_data" / "new_sources_churn.json"

@router.get("/churn", summary="Churn prediction results for Online Retail II customers")
def get_churn():
    with open(CHURN_FILE) as f:
        return json.load(f)


WALMART_STORES_FILE = Path(__file__).resolve().parent.parent / "mock_data" / "new_sources_walmart_stores.json"

@router.get("/walmart-stores", summary="Per-store weekly forecast results for Walmart")
def get_walmart_stores():
    with open(WALMART_STORES_FILE) as f:
        return json.load(f)