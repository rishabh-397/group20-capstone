"""Phase 2 - weekly forecasting on Walmart and Online Retail II.
Usage: python phase2_forecasting_new.py weekly_store_sales.csv master_transactions.csv
Outputs: model_comparison_new_sources.csv, forecast_new_sources.png"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error as mae
H = 26  # holdout weeks
w = pd.read_csv(sys.argv[1], parse_dates=['week_date'])
walmart = w.groupby('week_date').agg(y=('weekly_sales', 'sum'), hol=('holiday_flag', 'max')).reset_index().rename(columns={'week_date': 'ds'})
t = pd.read_csv(sys.argv[2], parse_dates=['order_date'], low_memory=False)
t = t[t.source == 'online_retail_ii_uci']
retail = t.set_index('order_date').resample('W-SUN').sales.sum().reset_index().rename(columns={'order_date': 'ds', 'sales': 'y'})
retail['hol'] = 0

def run(df, name):
    df = df.sort_values('ds').reset_index(drop=True)
    df['t'] = range(len(df)); df['woy'] = df.ds.dt.isocalendar().week.astype(int).clip(upper=52)
    df['lag52'] = df.y.shift(52)
    for k in (1, 2, 3):
        df[f's{k}'] = np.sin(2 * np.pi * k * df.woy / 52); df[f'c{k}'] = np.cos(2 * np.pi * k * df.woy / 52)
    fcols = ['t', 'hol'] + [f'{a}{k}' for k in (1, 2, 3) for a in 'sc']
    tr, te = df[:-H], df[-H:]
    p = {}
    p['Naive: same week last year'] = te.lag52.values
    p['Naive: last 4-week average'] = np.repeat(tr.y.tail(4).mean(), H)
    p['Ridge: trend + yearly cycle + holiday'] = Ridge(1.0).fit(tr[fcols], tr.y).predict(te[fcols])
    ok = tr.dropna(subset=['lag52'])
    g = GradientBoostingRegressor(random_state=0, n_estimators=150, max_depth=2).fit(ok[fcols + ['lag52', 'woy']], ok.y)
    p['Gradient Boosting (+ last-year lag)'] = g.predict(te[fcols + ['lag52', 'woy']])
    y = te.y.values; out = []
    for m, pr in p.items():
        mask = ~np.isnan(pr)
        out.append((name, m, round(r2_score(y[mask], pr[mask]), 3), round(mae(y[mask], pr[mask])),
                    round(np.mean(abs(y[mask] - pr[mask]) / y[mask]) * 100, 2)))
    return out, te, p

res = []; fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
for ax, (df, name) in zip(axes, [(walmart, 'Walmart weekly (USD)'), (retail, 'Online Retail II weekly (GBP)')]):
    o, te, p = run(df, name); res += o
    ax.plot(te.ds, te.y, 'k-o', ms=3, label='Actual')
    for m, pr in p.items(): ax.plot(te.ds, pr, '--', label=m)
    ax.set_title(f'{name}: last {H} weeks'); ax.legend(fontsize=6); ax.tick_params(axis='x', rotation=45)
r = pd.DataFrame(res, columns=['dataset', 'model', 'R2', 'MAE', 'MAPE_pct'])
r.to_csv('model_comparison_new_sources.csv', index=False); print(r.to_string(index=False))
fig.tight_layout(); fig.savefig('forecast_new_sources.png', dpi=150)
