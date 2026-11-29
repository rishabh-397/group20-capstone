"""Phase 2 - customer churn prediction on Online Retail II.
Question: will a customer who has bought before place NO order in the next 90 days?
Usage: python phase2_churn_model.py master_transactions.csv
Outputs: churn_model_results.csv, churn_scores.csv, churn_plot.png

Honest evaluation: the model is trained on one time window and tested on a LATER window.
  train: features up to END-180d, label = bought in (END-180d, END-90d]
  test : features up to END-90d,  label = bought in (END-90d, END]
"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, average_precision_score, precision_score, recall_score, f1_score

W = 90
t = pd.read_csv(sys.argv[1], parse_dates=['order_date'], low_memory=False)
t = t[t.source == 'online_retail_ii_uci'][['customer_id', 'order_date', 'sales']]
END = t.order_date.max()

def build(cut, with_label=True):
    past = t[t.order_date <= cut]
    g = past.groupby('customer_id')
    f = pd.DataFrame({
        'recency': (cut - g.order_date.max()).dt.days,
        'frequency': g.size(),
        'monetary': g.sales.sum(),
        'tenure': (cut - g.order_date.min()).dt.days,
    })
    f['avg_order_value'] = f.monetary / f.frequency
    recent = past[past.order_date > cut - pd.Timedelta(days=W)].groupby('customer_id')
    f['orders_last_90d'] = recent.size().reindex(f.index).fillna(0)
    f['spend_last_90d'] = recent.sales.sum().reindex(f.index).fillna(0)
    f['avg_gap_days'] = (f.tenure / f.frequency.clip(lower=1))
    f = np.log1p(f)
    if with_label:
        fut = t[(t.order_date > cut) & (t.order_date <= cut + pd.Timedelta(days=W))].customer_id.unique()
        f['churn'] = (~f.index.isin(fut)).astype(int)
    return f

tr = build(END - pd.Timedelta(days=2 * W)); te = build(END - pd.Timedelta(days=W))
X = [c for c in tr.columns if c != 'churn']
print(f'train customers {len(tr)} (churn rate {tr.churn.mean():.1%}) | test customers {len(te)} (churn rate {te.churn.mean():.1%})')

models = {
    'Rule: no order in last 90 days': None,
    'Logistic Regression': make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    'Gradient Boosting': GradientBoostingClassifier(random_state=0, n_estimators=150, max_depth=3),
}
rows, probs = [], {}
for name, m in models.items():
    if m is None:
        p = (np.expm1(te.recency) > W).astype(float).values
    else:
        m.fit(tr[X], tr.churn); p = m.predict_proba(te[X])[:, 1]
    pred = (p >= .5).astype(int); probs[name] = p
    rows.append((name, round(roc_auc_score(te.churn, p), 3), round(average_precision_score(te.churn, p), 3),
                 round(precision_score(te.churn, pred, zero_division=0), 3), round(recall_score(te.churn, pred), 3),
                 round(f1_score(te.churn, pred), 3)))
res = pd.DataFrame(rows, columns=['model', 'AUC', 'avg_precision', 'precision', 'recall', 'F1'])
res.to_csv('churn_model_results.csv', index=False); print(res.to_string(index=False))
print(f'(baseline for avg_precision = churn rate = {te.churn.mean():.3f})')

# score every customer as of the last date in the data (best model = highest AUC among trained models)
best = res[res.model.isin(['Logistic Regression', 'Gradient Boosting'])].sort_values('AUC', ascending=False).iloc[0].model
m = models[best]; m.fit(pd.concat([tr, te])[X], pd.concat([tr, te]).churn)
now = build(END, with_label=False)
now['churn_probability'] = m.predict_proba(now[X])[:, 1].round(3)
out = pd.DataFrame({'customer_id': now.index, 'churn_probability': now.churn_probability.values,
                    'days_since_last_order': np.expm1(now.recency).round().astype(int).values,
                    'total_spend_gbp': np.expm1(now.monetary).round(2).values,
                    'orders': np.expm1(now.frequency).round().astype(int).values}).sort_values('churn_probability', ascending=False)
out.to_csv('churn_scores.csv', index=False)
print(f'Model used for scoring: {best}. Customers scored: {len(out)}; high risk (>=0.7): {(out.churn_probability >= .7).sum()}')
fig, ax = plt.subplots(figsize=(6, 4)); ax.barh(res.model, res.AUC, color='#3b82f6')
for i, v in enumerate(res.AUC): ax.text(v + .005, i, f'{v:.3f}', va='center')
ax.set_xlim(.4, 1); ax.set_xlabel('AUC (higher is better, 0.5 = random)'); ax.set_title('Churn prediction on a later time window')
fig.tight_layout(); fig.savefig('churn_plot.png', dpi=150)