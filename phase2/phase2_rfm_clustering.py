"""Phase 2 - RFM customer segmentation on Online Retail II.
Usage: python phase2_rfm_clustering.py master_transactions.csv
Outputs: rfm_model_selection.csv, rfm_profiles.csv, rfm_customers.csv, rfm_plot.png"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score, davies_bouldin_score

d = pd.read_csv(sys.argv[1], parse_dates=['order_date'], low_memory=False)
d = d[d.source == 'online_retail_ii_uci']
snap = d.order_date.max() + pd.Timedelta(days=1)
rfm = d.groupby('customer_id').agg(recency=('order_date', lambda s: (snap - s.max()).days),
                                   frequency=('order_id', 'nunique'), monetary=('sales', 'sum')).reset_index()
X = StandardScaler().fit_transform(np.log1p(rfm[['recency', 'frequency', 'monetary']]))
S = X[np.random.RandomState(0).choice(len(X), min(5000, len(X)), replace=False)]
rows = []
for k in range(2, 8):
    for name, m in [('KMeans', KMeans(k, n_init=10, random_state=0)), ('GMM', GaussianMixture(k, random_state=0)),
                    ('Hierarchical', AgglomerativeClustering(k))]:
        l = m.fit_predict(S)
        rows.append((name, k, round(silhouette_score(S, l), 3), round(davies_bouldin_score(S, l), 3)))
sel = pd.DataFrame(rows, columns=['algorithm', 'k', 'silhouette', 'davies_bouldin'])
sel.to_csv('rfm_model_selection.csv', index=False); print(sel.to_string(index=False))
km_rows = sel[(sel.algorithm == 'KMeans') & sel.k.between(3, 6)]
K = int(km_rows.sort_values('silhouette', ascending=False).iloc[0].k)
print('Chosen k (best K-Means silhouette among 3-6):', K)
rfm['cluster'] = KMeans(K, n_init=10, random_state=0).fit_predict(X)
g = rfm.groupby('cluster')[['recency', 'frequency', 'monetary']].mean()
z = (np.log1p(g) - np.log1p(g).mean()) / np.log1p(g).std(ddof=0)
score = (z.frequency + z.monetary - z.recency).sort_values(ascending=False)
labels = ['Champions', 'Active customers', 'At-risk regulars', 'Lapsed customers', 'Occasional buyers', 'Inactive']
names = {c: labels[i] if i < K - 1 else 'Lapsed' for i, c in enumerate(score.index)}
rfm['segment_name'] = rfm.cluster.map(names)
prof = rfm.groupby('segment_name').agg(customers=('customer_id', 'count'), avg_recency_days=('recency', 'mean'),
        avg_orders=('frequency', 'mean'), avg_spend=('monetary', 'mean'), total_spend=('monetary', 'sum')).round(1)
prof['share_pct'] = (prof.customers / len(rfm) * 100).round(1)
prof = prof.sort_values('total_spend', ascending=False); prof.to_csv('rfm_profiles.csv'); print(prof)
rfm.to_csv('rfm_customers.csv', index=False)
fig, ax = plt.subplots(figsize=(7, 5))
for n, gg in rfm.groupby('segment_name'): ax.scatter(gg.frequency, gg.monetary, s=6, label=n, alpha=.6)
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlabel('Orders (log)'); ax.set_ylabel('Total spend GBP (log)')
ax.legend(fontsize=8); ax.set_title(f'Online Retail II customer segments (k={K})'); fig.tight_layout(); fig.savefig('rfm_plot.png', dpi=150)
