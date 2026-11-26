"""Phase 2 - Step 3: customer groups (clusters). Usage: python phase2_clustering.py master_sales.csv
Outputs: cluster_model_selection.csv, customer_clusters.csv, cluster_profiles.csv, cluster_plot.png"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score, davies_bouldin_score
d = pd.read_csv(sys.argv[1])
FEATS = ['discount', 'profit_margin']
X = StandardScaler().fit_transform(d[FEATS])
S = X[np.random.RandomState(0).choice(len(X), 5000, replace=False)]
rows = []
for k in range(2, 8):
    for name, m in [('KMeans', KMeans(k, n_init=10, random_state=0)),
                    ('GMM', GaussianMixture(k, random_state=0)),
                    ('Hierarchical', AgglomerativeClustering(k))]:
        l = m.fit_predict(S)
        rows.append((name, k, round(silhouette_score(S, l), 3), round(davies_bouldin_score(S, l), 3)))
sel = pd.DataFrame(rows, columns=['algorithm', 'k', 'silhouette', 'davies_bouldin'])
sel.to_csv('cluster_model_selection.csv', index=False); print(sel.to_string(index=False))
K = 3
km = KMeans(K, n_init=10, random_state=0).fit(X)
d['cluster'] = km.labels_
order = d.groupby('cluster')['profit_margin'].mean().sort_values(ascending=False).index.tolist()
names = {order[0]: 'Low discount / High margin', order[1]: 'Mid discount / Mid margin', order[2]: 'High discount / Low margin'}
d['segment_name'] = d['cluster'].map(names)
prof = d.groupby('segment_name').agg(orders=('order_id', 'count'), avg_sales=('sales', 'mean'), avg_discount=('discount', 'mean'),
        avg_margin=('profit_margin', 'mean'), total_profit=('profit', 'sum')).round(3)
prof['share_pct'] = (prof.orders / len(d) * 100).round(1)
prof.to_csv('cluster_profiles.csv'); print(prof)
d[['customer_id', 'order_id', 'discount', 'profit_margin', 'cluster', 'segment_name']].to_csv('customer_clusters.csv', index=False)
fig, ax = plt.subplots(figsize=(7, 5))
for n, g in d.sample(8000, random_state=0).groupby('segment_name'):
    ax.scatter(g.discount, g.profit_margin, s=5, label=n, alpha=.6)
ax.set_xlabel('Discount'); ax.set_ylabel('Profit margin'); ax.legend(); ax.set_title('Customer groups (k=3)')
fig.tight_layout(); fig.savefig('cluster_plot.png', dpi=150)
print('silhouette (k=3, KMeans, final):', round(silhouette_score(S, KMeans(K, n_init=10, random_state=0).fit_predict(S)), 3))