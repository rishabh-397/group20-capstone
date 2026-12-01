
"""Phase 2 - Walmart per-store weekly forecasting (45 stores) with holiday and economic features.
Usage: python phase2_walmart_stores.py weekly_store_sales.csv
Outputs: walmart_store_results.csv (summary), walmart_store_detail.csv (per store), walmart_store_plot.png
Holdout: the last 26 weeks of every store. All models are scored on the same weeks.
"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge
from sklearn.ensemble import GradientBoostingRegressor

H = 26
w = pd.read_csv(sys.argv[1], parse_dates=['week_date']).sort_values(['store_id', 'week_date']).reset_index(drop=True)
w['t'] = w.groupby('store_id').cumcount()
w['woy'] = w.week_date.dt.isocalendar().week.astype(int).clip(upper=52)
for k in (1, 2, 3):
    w[f's{k}'] = np.sin(2 * np.pi * k * w.woy / 52); w[f'c{k}'] = np.cos(2 * np.pi * k * w.woy / 52)
w['lag52'] = w.groupby('store_id').weekly_sales.shift(52)
n_weeks = w.groupby('store_id').t.transform('max') + 1
w['is_test'] = w.t >= n_weeks - H
store_mean = w[~w.is_test].groupby('store_id').weekly_sales.mean()
w['mean'] = w.store_id.map(store_mean)
w['y_norm'] = w.weekly_sales / w['mean']; w['lag52_norm'] = w.lag52 / w['mean']
w['t_norm'] = w.t / 143
cal = ['t_norm', 'holiday_flag', 's1', 'c1', 's2', 'c2', 's3', 'c3', 'lag52_norm']
eco = ['temperature', 'fuel_price', 'cpi', 'unemployment']
tr = w[~w.is_test & w.lag52.notna()]; te = w[w.is_test].copy()
print(f'stores: {w.store_id.nunique()} | train rows (with lag): {len(tr)} | test rows: {len(te)} '
      f'({te.week_date.min().date()} to {te.week_date.max().date()}; holiday weeks in test: {int(te.holiday_flag.sum())})')

pred = {}
pred['Naive: same week last year'] = te.lag52.values
# last-year value scaled by the store's recent growth (last 52 train weeks vs the 52 before)
g = {}
for s, d in w[~w.is_test].groupby('store_id'):
    y = d.weekly_sales.values; g[s] = y[-52:].mean() / y[-104:-52].mean() if len(y) >= 104 else 1.0
pred['Naive x store growth'] = te.lag52.values * te.store_id.map(g).values
m = Ridge(1.0).fit(tr[cal], tr.y_norm); pred['Ridge (all stores): calendar + holiday + last year'] = m.predict(te[cal]) * te['mean'].values
m = GradientBoostingRegressor(random_state=0, n_estimators=300, max_depth=3, learning_rate=.05).fit(tr[cal], tr.y_norm)
pred['Gradient Boosting: calendar + holiday + last year'] = m.predict(te[cal]) * te['mean'].values
m = GradientBoostingRegressor(random_state=0, n_estimators=300, max_depth=3, learning_rate=.05).fit(tr[cal + eco], tr.y_norm)
pred['Gradient Boosting + temperature, fuel, CPI, unemployment'] = m.predict(te[cal + eco]) * te['mean'].values

y = te.weekly_sales.values; rows = []; detail = pd.DataFrame({'store_id': te.store_id.values})
base_err = None
for name, p in pred.items():
    ape = np.abs(y - p) / y
    d = pd.DataFrame({'store_id': te.store_id.values, 'ape': ape}).groupby('store_id').ape.mean() * 100
    detail[name] = detail.store_id.map(d)
    chain = te.assign(p=p).groupby('week_date')[['weekly_sales', 'p']].sum()
    r2 = 1 - ((chain.weekly_sales - chain.p) ** 2).sum() / ((chain.weekly_sales - chain.weekly_sales.mean()) ** 2).sum()
    rows.append([name, round(np.abs(y - p).sum() / y.sum() * 100, 2), round(float(d.median()), 2), round(r2, 3)])
res = pd.DataFrame(rows, columns=['model', 'WAPE_pct', 'median_store_MAPE_pct', 'chain_total_R2'])
b = res.iloc[0].median_store_MAPE_pct
d_base = detail.drop_duplicates('store_id').set_index('store_id')
res['stores_better_than_naive'] = [int((d_base[n] < d_base['Naive: same week last year']).sum()) for n in res.model]
res.to_csv('walmart_store_results.csv', index=False)
detail.drop_duplicates('store_id').round(2).to_csv('walmart_store_detail.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 70); print(res.to_string(index=False))
best = res.sort_values('WAPE_pct').iloc[0].model; print('Best overall (lowest WAPE):', best)

fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
chain = te.groupby('week_date').weekly_sales.sum(); ax[0].plot(chain.index, chain.values / 1e6, 'k-o', ms=3, label='Actual (all stores)')
for name in ['Naive: same week last year', best]:
    ax[0].plot(chain.index, te.assign(p=pred[name]).groupby('week_date').p.sum().values / 1e6, '--', label=name)
ax[0].set_ylabel('Weekly sales, all stores (USD millions)'); ax[0].legend(fontsize=7); ax[0].tick_params(axis='x', rotation=45)
ax[0].set_title('Holdout weeks: chain total')
ax[1].barh(res.model.str.slice(0, 40), res.WAPE_pct, color='#3b82f6'); ax[1].set_xlabel('WAPE % (lower is better)'); ax[1].set_title('Error by model')
fig.tight_layout(); fig.savefig('walmart_store_plot.png', dpi=150)
