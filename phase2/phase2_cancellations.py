"""Phase 2 - cancellations check: what changes if returned items are subtracted instead of dropped?
Usage (inside the phase2 folder): python phase2_cancellations.py online_retail_II.xlsx
Output: cancellations_check.csv

Two versions of Online Retail II are compared:
  dropped - cancellation invoices (start with C) are removed. This is what the main scripts do.
  netted  - cancellation lines are kept with negative sales, so each customer's spend is purchases minus returns.
Both versions use the same other cleaning: duplicate lines, lines with no customer ID, and
non-cancellation lines with zero or negative quantity or price are removed.
Frequency and recency count real purchases only, in both versions.
"""
import sys, numpy as np, pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

p = sys.argv[1]
r = pd.concat(pd.read_excel(p, sheet_name=None).values(), ignore_index=True) if p.lower().endswith(('.xlsx', '.xls')) else pd.read_csv(p)
r.columns = [c.strip().lower().replace(' ', '_') for c in r.columns]
r = r.rename(columns={'invoice': 'invoiceno', 'price': 'unit_price', 'unitprice': 'unit_price', 'customerid': 'customer_id'})
r = r.drop_duplicates().dropna(subset=['customer_id'])
r['invoiceno'] = r.invoiceno.astype(str).str.upper()
r['cancel'] = r.invoiceno.str.startswith('C')
r['sales'] = r.quantity * r.unit_price
buy = r[~r.cancel & (r.quantity > 0) & (r.unit_price > 0)]
ret = r[r.cancel & (r.unit_price > 0)]
print('Purchases: %d lines, %.0f | Cancellations: %d lines, %.0f (%.1f%% of purchase value)'
      % (len(buy), buy.sales.sum(), len(ret), -ret.sales.sum(), -ret.sales.sum() / buy.sales.sum() * 100))

snap = pd.to_datetime(buy.invoicedate).max() + pd.Timedelta(days=1)
g = buy.groupby('customer_id').agg(last=('invoicedate', 'max'), frequency=('invoiceno', 'nunique'), bought=('sales', 'sum'))
g['recency'] = (snap - pd.to_datetime(g['last'])).dt.days
g['returned'] = (-ret.groupby('customer_id').sales.sum()).reindex(g.index).fillna(0)
g['net'] = g.bought - g.returned
print('Customers: %d | with any cancellation: %d (%.1f%%) | net spend at or below 0: %d'
      % (len(g), (g.returned > 0).sum(), (g.returned > 0).mean() * 100, (g.net <= 0).sum()))

K = 4
def segment(monetary):
    f = pd.DataFrame({'recency': g.recency, 'frequency': g.frequency, 'monetary': monetary.clip(lower=0)})
    X = StandardScaler().fit_transform(np.log1p(f))
    lab = KMeans(K, n_init=10, random_state=0).fit_predict(X)
    sil = silhouette_score(X, lab, sample_size=min(5000, len(X)), random_state=0)
    z = f.assign(c=lab).groupby('c').mean()
    z = (np.log1p(z) - np.log1p(z).mean()) / np.log1p(z).std(ddof=0)
    champ = (z.frequency + z.monetary - z.recency).idxmax()
    return pd.Series(lab, index=f.index), champ, sil

lab_d, champ_d, sil_d = segment(g.bought)
lab_n, champ_n, sil_n = segment(g.net)
rows = []
for name, lab, champ, sil, m in [('dropped (as used now)', lab_d, champ_d, sil_d, g.bought), ('netted (returns subtracted)', lab_n, champ_n, sil_n, g.net)]:
    c = lab == champ
    rows.append((name, round(float(m.clip(lower=0).sum())), int(c.sum()), round(float(c.mean() * 100), 1),
                 round(float(m.clip(lower=0)[c].sum() / m.clip(lower=0).sum() * 100), 1), round(float(sil), 3)))
res = pd.DataFrame(rows, columns=['version', 'total_spend', 'champions', 'champions_pct_of_customers', 'champions_pct_of_spend', 'silhouette'])
ari = adjusted_rand_score(lab_d, lab_n)
champ_overlap = ((lab_d == champ_d) & (lab_n == champ_n)).sum() / max(1, ((lab_d == champ_d) | (lab_n == champ_n)).sum())
res['agreement_ARI'] = [1.0, round(float(ari), 3)]
res['champions_overlap'] = [1.0, round(float(champ_overlap), 3)]
res.to_csv('cancellations_check.csv', index=False)
pd.set_option('display.width', 220)
print('\nRFM segments (k = 4)'); print(res.to_string(index=False))
print('Wrote cancellations_check.csv')
