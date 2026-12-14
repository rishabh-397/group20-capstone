"""Phase 2 - churn model: calibration check and alert-level (threshold) tuning.
Usage (inside the phase2 folder): python phase2_churn_calibration.py master_transactions.csv
Outputs: churn_calibration.csv, churn_threshold.csv

Three time windows, each 90 days apart, so no window is used twice:
  A (train)     features up to END-270 days, label = no order in the next 90 days
  B (calibrate) features up to END-180 days, label = same question
  C (test)      features up to END-90 days,  label = same question (the same test window as phase2_churn_model.py)

Part 1  Calibration. If the model says 70%, do about 70% of such customers really leave?
        Measured with the Brier score (lower is better) and the gap between predicted and real rate in 10 groups (ECE).
        Two fixes are fitted on window B and scored on C: Platt scaling and isotonic regression.
Part 2  Alert level. A wasted contact costs 1 unit; a missed leaver costs R units. The level with the lowest total cost is shown for R = 2, 5, 10.
        R is an assumption about the business, not something the data can tell us.
"""
import sys, numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, brier_score_loss

W = 90
t = pd.read_csv(sys.argv[1], parse_dates=['order_date'], low_memory=False)
t = t[t.source == 'online_retail_ii_uci'][['customer_id', 'order_date', 'sales']]
END = t.order_date.max()


def build(cut):
    past = t[t.order_date <= cut]; g = past.groupby('customer_id')
    f = pd.DataFrame({'recency': (cut - g.order_date.max()).dt.days, 'frequency': g.size(),
                      'monetary': g.sales.sum(), 'tenure': (cut - g.order_date.min()).dt.days})
    f['avg_order_value'] = f.monetary / f.frequency
    recent = past[past.order_date > cut - pd.Timedelta(days=W)].groupby('customer_id')
    f['orders_last_90d'] = recent.size().reindex(f.index).fillna(0)
    f['spend_last_90d'] = recent.sales.sum().reindex(f.index).fillna(0)
    f['avg_gap_days'] = f.tenure / f.frequency.clip(lower=1)
    f = np.log1p(f)
    fut = t[(t.order_date > cut) & (t.order_date <= cut + pd.Timedelta(days=W))].customer_id.unique()
    f['churn'] = (~f.index.isin(fut)).astype(int)
    return f


A, B, C = (build(END - pd.Timedelta(days=d)) for d in (3 * W, 2 * W, W))
X = [c for c in A.columns if c != 'churn']
m = GradientBoostingClassifier(random_state=0, n_estimators=150, max_depth=3).fit(A[X], A.churn)
pB, pC = m.predict_proba(B[X])[:, 1], m.predict_proba(C[X])[:, 1]
yB, yC = B.churn.values, C.churn.values
print(f'customers: train {len(A)} | calibrate {len(B)} | test {len(C)}; real churn rate in test = {yC.mean():.1%}; AUC on test = {roc_auc_score(yC, pC):.3f}')
print(f'real churn rate: train window {A.churn.mean():.1%} | calibrate window {B.churn.mean():.1%} | test window {yC.mean():.1%}')

# ---------------- part 1: calibration ----------------
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
platt = LogisticRegression().fit(logit(pB).reshape(-1, 1), yB)
iso = IsotonicRegression(out_of_bounds='clip', y_min=0, y_max=1).fit(pB, yB)
versions = {'Not corrected': pC, 'Platt scaling': platt.predict_proba(logit(pC).reshape(-1, 1))[:, 1], 'Isotonic regression': iso.predict(pC)}


def ece(y, p, bins=10):
    d = pd.DataFrame({'y': y, 'p': p}); d['b'] = pd.qcut(d.p.rank(method='first'), bins, labels=False)
    g = d.groupby('b').agg(n=('y', 'size'), p=('p', 'mean'), y=('y', 'mean'))
    return float((g.n * (g.p - g.y).abs()).sum() / g.n.sum()), g


rows = []
for name, p in versions.items():
    e, _ = ece(yC, p)
    rows.append((name, round(brier_score_loss(yC, p), 4), round(e * 100, 1), round(float(p.mean() * 100), 1), round(roc_auc_score(yC, p), 3)))
cal = pd.DataFrame(rows, columns=['version', 'Brier_score', 'avg_gap_pts_ECE', 'avg_predicted_churn_pct', 'AUC'])
cal.to_csv('churn_calibration.csv', index=False)
print('\nPart 1 - calibration on the test window (real churn rate %.1f%%)' % (yC.mean() * 100)); print(cal.to_string(index=False))
_, gtab = ece(yC, pC, bins=5)
print('\nNot corrected, 5 equal groups from lowest to highest predicted risk:')
print(pd.DataFrame({'customers': gtab.n, 'predicted_pct': (gtab.p * 100).round(1), 'real_churn_pct': (gtab.y * 100).round(1)}).to_string(index=False))

# ---------------- part 2: alert level ----------------
rows = []
for R in (2, 5, 10):
    best = None
    for th in np.arange(.10, .91, .05):
        flag = pC >= th
        fp = int((flag & (yC == 0)).sum()); fn = int((~flag & (yC == 1)).sum()); tp = int((flag & (yC == 1)).sum())
        cost = fp + R * fn
        row = (R, round(float(th), 2), int(flag.sum()), round(tp / max(flag.sum(), 1), 3), round(tp / yC.sum(), 3), fp, fn, cost)
        if best is None or cost < best[-1]: best = row
    rows.append(best)
base = []
for R in (2, 5, 10):
    flag = pC >= .5; fp = int((flag & (yC == 0)).sum()); fn = int((~flag & (yC == 1)).sum())
    base.append((R, fp + R * fn))
th = pd.DataFrame(rows, columns=['missed_leaver_costs_R_wasted_contacts', 'best_alert_level', 'customers_flagged', 'precision', 'recall', 'wasted_contacts', 'missed_leavers', 'total_cost'])
th['cost_at_0.5'] = [b[1] for b in base]
th.to_csv('churn_threshold.csv', index=False)
print('\nPart 2 - lowest-cost alert level (cost = wasted contacts + R x missed leavers)'); print(th.to_string(index=False))
print('\nWrote churn_calibration.csv and churn_threshold.csv')
