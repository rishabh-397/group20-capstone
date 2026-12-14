"""Phase 2 - sensitivity check: do RFM segments and the churn model change when the biggest customers are capped or removed?
Usage (inside the phase2 folder): python phase2_sensitivity.py master_transactions.csv
Outputs: sensitivity_rfm.csv, sensitivity_churn.csv

Three versions of the data are compared for Online Retail II:
  as is       - exactly what the main scripts use
  capped      - money values above the 99th percentile are cut down to that value
  top1% out   - the 1% of customers with the highest total spend are removed
"""
import sys, numpy as np, pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score, roc_auc_score, precision_score, recall_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.pipeline import make_pipeline

t = pd.read_csv(sys.argv[1], parse_dates=['order_date'], low_memory=False)
t = t[t.source == 'online_retail_ii_uci'][['customer_id', 'order_date', 'order_id', 'sales']]
END = t.order_date.max()
spend = t.groupby('customer_id').sales.sum()
top_ids = set(spend.sort_values(ascending=False).head(max(1, int(len(spend) * .01))).index)

# ---------------- RFM ----------------
snap = END + pd.Timedelta(days=1)
rfm0 = t.groupby('customer_id').agg(recency=('order_date', lambda s: (snap - s.max()).days),
                                    frequency=('order_id', 'nunique'), monetary=('sales', 'sum'))
K = 4


def segment(rfm):
    X = StandardScaler().fit_transform(np.log1p(rfm[['recency', 'frequency', 'monetary']]))
    lab = KMeans(K, n_init=10, random_state=0).fit_predict(X)
    sil = silhouette_score(X, lab, sample_size=min(5000, len(X)), random_state=0)
    r = rfm.assign(c=lab)
    g = r.groupby('c')[['recency', 'frequency', 'monetary']].mean()
    z = (np.log1p(g) - np.log1p(g).mean()) / np.log1p(g).std(ddof=0)
    champ = (z.frequency + z.monetary - z.recency).sort_values(ascending=False).index[0]
    return pd.Series(lab, index=rfm.index), champ, sil


rows = []
base_lab, base_champ, base_sil = segment(rfm0)
variants = {'as is': rfm0,
            'capped at 99th percentile': rfm0.assign(monetary=rfm0.monetary.clip(upper=rfm0.monetary.quantile(.99)),
                                                      frequency=rfm0.frequency.clip(upper=rfm0.frequency.quantile(.99))),
            'top 1% of customers removed': rfm0[~rfm0.index.isin(top_ids)]}
for name, v in variants.items():
    lab, champ, sil = segment(v)
    common = lab.index.intersection(base_lab.index)
    is_c = lab == champ
    rows.append((name, len(v), int(is_c.sum()), round(float(is_c.mean() * 100), 1),
                 round(float(rfm0.loc[is_c[is_c].index, 'monetary'].sum() / rfm0.loc[v.index, 'monetary'].sum() * 100), 1),   # real spend, not the capped values
                 round(float(adjusted_rand_score(base_lab.loc[common], lab.loc[common])), 3), round(float(sil), 3)))
rr = pd.DataFrame(rows, columns=['version', 'customers', 'champions', 'champions_pct_of_customers',
                                 'champions_pct_of_spend', 'agreement_with_as_is (ARI, 1 = same)', 'silhouette'])
rr.to_csv('sensitivity_rfm.csv', index=False)
print('RFM segments (K-Means, k = 4)'); print(rr.to_string(index=False))


# ---------------- churn ----------------
W = 90


def build_raw(cut, with_label=True, keep=None):
    past = t[t.order_date <= cut]
    if keep is not None: past = past[~past.customer_id.isin(keep)]
    g = past.groupby('customer_id')
    f = pd.DataFrame({'recency': (cut - g.order_date.max()).dt.days, 'frequency': g.size(),
                      'monetary': g.sales.sum(), 'tenure': (cut - g.order_date.min()).dt.days})
    f['avg_order_value'] = f.monetary / f.frequency
    recent = past[past.order_date > cut - pd.Timedelta(days=W)].groupby('customer_id')
    f['orders_last_90d'] = recent.size().reindex(f.index).fillna(0)
    f['spend_last_90d'] = recent.sales.sum().reindex(f.index).fillna(0)
    f['avg_gap_days'] = f.tenure / f.frequency.clip(lower=1)
    if with_label:
        fut = t[(t.order_date > cut) & (t.order_date <= cut + pd.Timedelta(days=W))].customer_id.unique()
        f['churn'] = (~f.index.isin(fut)).astype(int)
    return f


MONEY = ['monetary', 'avg_order_value', 'spend_last_90d']


def prep(f, caps=None):
    f = f.copy()
    if caps is not None:
        for c in MONEY: f[c] = f[c].clip(upper=caps[c])
    y = f.pop('churn')
    return np.log1p(f), y


def run(name, caps_on=False, keep=None):
    tr_raw = build_raw(END - pd.Timedelta(days=2 * W), keep=keep); te_raw = build_raw(END - pd.Timedelta(days=W), keep=keep)
    caps = {c: tr_raw[c].quantile(.99) for c in MONEY} if caps_on else None   # caps come from the training window only
    Xtr, ytr = prep(tr_raw, caps); Xte, yte = prep(te_raw, caps)
    out = []
    for mname, m in [('Logistic Regression', make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))),
                     ('Gradient Boosting', GradientBoostingClassifier(random_state=0, n_estimators=150, max_depth=3))]:
        m.fit(Xtr, ytr); p = m.predict_proba(Xte)[:, 1]; pred = (p >= .5).astype(int)
        out.append((name, mname, len(Xte), round(roc_auc_score(yte, p), 3), round(precision_score(yte, pred, zero_division=0), 3),
                    round(recall_score(yte, pred), 3)))
    return out


crow = run('as is') + run('capped at 99th percentile', caps_on=True) + run('top 1% of customers removed', keep=top_ids)
cr = pd.DataFrame(crow, columns=['version', 'model', 'customers_tested', 'AUC', 'precision', 'recall'])
cr.to_csv('sensitivity_churn.csv', index=False)
print('\nChurn model (trained on an earlier window, tested on the next)'); print(cr.to_string(index=False))
print('\nWrote sensitivity_rfm.csv and sensitivity_churn.csv')
