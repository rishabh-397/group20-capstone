import json
import urllib.request
import urllib.parse

BASE = "http://127.0.0.1:8000/api/v1"
ENDPOINTS = [
    ("/phase2/sources", "Row counts, customers or stores, period and currency of each data source", "PostgreSQL"),
    ("/phase2/rfm", "RFM customer segments for Online Retail II", "PostgreSQL (rfm_segments)"),
    ("/phase2/forecast-sources", "Weekly forecast results for Online Retail II and Walmart", "JSON file (new_sources_forecast.json)"),
    ("/phase2/churn", "Churn model results and risk groups for Online Retail II", "JSON file (new_sources_churn.json)"),
    ("/phase2/walmart-stores", "Per-store forecast results for 45 Walmart stores", "JSON file (new_sources_walmart_stores.json)"),
    ("/phase2/anomalies", "Unusual weeks and orders across the three sources", "JSON file (new_sources_anomalies.json)"),
    ("/phase2/guide?q=what is rfm", "Project Guide search. Query parameter: q (text). Returns the top 3 matching entries", "JSON file (project_guide.json)"),
    ("/phase2/guide/overview", "Dataset-feature table, suggested questions and topics", "JSON file (project_guide.json)"),
]


def shape(v, depth=0):
    pad = "  " * depth
    if isinstance(v, dict):
        lines = []
        for k, x in v.items():
            if isinstance(x, (dict, list)) and depth < 2:
                lines.append(f"{pad}- `{k}` ({type(x).__name__})")
                lines += shape(x, depth + 1)
            else:
                lines.append(f"{pad}- `{k}`: {type(x).__name__}")
        return lines
    if isinstance(v, list):
        if v and isinstance(v[0], dict):
            return [f"{pad}- each item has:"] + shape(v[0], depth + 1)
        return [f"{pad}- list of {type(v[0]).__name__ if v else 'items'}"]
    return []


out = ["# API Contract - Phase 2 additions (Group 20)", "",
       "Base URL: `http://127.0.0.1:8000/api/v1`. All endpoints are GET and return JSON.",
       "The Phase 1 endpoints (/kpis/, /sales/overview, /sales/discount-margin, /segmentation/, /forecast/) are unchanged in shape.",
       "Field names below were read from the live responses.", ""]
for path, desc, src in ENDPOINTS:
    url = BASE + urllib.parse.quote(path, safe="/?=&")
    try:
        data = json.load(urllib.request.urlopen(url))
    except Exception as e:
        out += [f"## GET {path}", f"Could not read this endpoint: {e}", ""]
        continue
    out += [f"## GET {path.split('?')[0]}", desc + ".", f"Data source: {src}.", "", "Response fields:"]
    out += shape(data)
    out.append("")
open("API_Contract_Phase2_Group20.md", "w", encoding="utf-8").write("\n".join(out))
print("Written: API_Contract_Phase2_Group20.md")