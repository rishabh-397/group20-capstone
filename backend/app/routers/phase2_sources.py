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


ANOMALY_FILE = Path(__file__).resolve().parent.parent / "mock_data" / "new_sources_anomalies.json"

@router.get("/anomalies", summary="Unusual weeks and orders across the three datasets")
def get_anomalies():
    with open(ANOMALY_FILE) as f:
        return json.load(f)


QUALITY_FILE = Path(__file__).resolve().parent.parent / "mock_data" / "new_sources_quality.json"

@router.get("/quality", summary="Data quality checks for each dataset")
def get_quality():
    with open(QUALITY_FILE) as f:
        return json.load(f)


import math
import re

GUIDE_FILE = Path(__file__).resolve().parent.parent / "mock_data" / "project_guide.json"
_STOP = {"the", "a", "an", "is", "are", "of", "to", "in", "for", "and", "or", "what", "which", "how", "do", "does", "i",
         "we", "it", "this", "that", "on", "with", "about", "me", "tell", "show", "why", "can", "you", "our", "by", "be"}
_guide_cache = {}


def _tokens(text_):
    out = []
    for w in re.findall(r"[a-z0-9]+", text_.lower()):
        if w in _STOP:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def _load_guide():
    if not _guide_cache:
        with open(GUIDE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        for e in data["entries"]:
            e["_title"] = set(_tokens(e["title"]))
            e["_kw"] = set(_tokens(e["keywords"]))
            e["_body"] = set(_tokens(e["answer"]))
        n = len(data["entries"])
        df = {}
        for e in data["entries"]:
            for t in e["_title"] | e["_kw"] | e["_body"]:
                df[t] = df.get(t, 0) + 1
        data["_idf"] = {t: math.log(1 + n / c) for t, c in df.items()}
        _guide_cache.update(data)
    return _guide_cache


@router.get("/guide", summary="Search the project guide")
def search_guide(q: str = ""):
    g = _load_guide()
    q_tokens = set(_tokens(q))
    scored = []
    for e in g["entries"]:
        s = 0.0
        for t in q_tokens:
            idf = g["_idf"].get(t, 0)
            s += idf * (3 * (t in e["_title"]) + 2 * (t in e["_kw"]) + 1 * (t in e["_body"]))
        if s > 0:
            scored.append((s, e))
    scored.sort(key=lambda x: -x[0])
    results = [{"id": e["id"], "title": e["title"], "category": e["category"], "answer": e["answer"],
                "score": round(s, 2)} for s, e in scored[:3]]
    return {"query": q, "results": results, "suggestions": g["suggestions"]}


@router.get("/guide/overview", summary="Which dataset feeds which feature, plus suggested questions")
def guide_overview():
    g = _load_guide()
    cats = {}
    for e in g["entries"]:
        cats.setdefault(e["category"], []).append({"id": e["id"], "title": e["title"]})
    return {"matrix": g["matrix"], "suggestions": g["suggestions"], "topics": cats}