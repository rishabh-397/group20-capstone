"""Phase 2 - forecast bias check and bias correction on the weekly forecasts.
Usage: python phase2_bias_check.py weekly_store_sales.csv master_transactions.csv
Output: bias_check_results.csv

What it does (same data, same models and same 26 held-out weeks as phase2_forecasting_new.py):
  1. Bias = average of (actual - predicted). Positive = the model forecasts too LOW, negative = too HIGH.
  2. Correction: the bias is estimated on the FIRST 13 held-out weeks and applied to the LAST 13 held-out weeks.
     So the correction never sees the weeks it is scored on.
  3. Two simple corrections are compared: additive (add the average miss) and scale (multiply by actual/predicted).
  4. A growth-adjusted seasonal forecast is added: last year's value x year-on-year growth. The growth is measured on
     TRAINING weeks only (last 26 training weeks vs the same weeks a year earlier), so it can be scored on all 26 held-out weeks.
Outputs: bias_check_results.csv and bias_growth_results.csv
"""
import sys, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error as mae

H = 26           # held-out weeks (same as the forecasting script)
CAL = 13         # first 13 held-out weeks estimate the bias
w = pd.read_csv(sys.argv[1], parse_dates=['week_date'])
walmart = w.groupby('week_date').agg(y=('weekly_sales', 'sum'), hol=('holiday_flag', 'max')).reset_index().rename(columns={'week_date': 'ds'})
t = pd.read_csv(sys.argv[2], parse_dates=['order_date'], low_memory=False)
t = t[t.source == 'online_retail_ii_uci']
retail = t.set_index('order_date').resample('W-SUN').sales.sum().reset_index().rename(columns={'order_date': 'ds', 'sales': 'y'})
retail['hol'] = 0


def predictions(df):
    """Same four models as phase2_forecasting_new.py. Returns the held-out weeks and a dict of predictions."""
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
    return te, p


def scores(y, p):
    return (round(r2_score(y, p), 3), round(mae(y, p)), round(np.mean(np.abs(y - p) / y) * 100, 2),
            round(float(np.mean(y - p))), round(float(np.mean(y - p) / np.mean(y) * 100), 2))


rows = []
for df, name in [(walmart, 'Walmart weekly (USD)'), (retail, 'Online Retail II weekly (GBP)')]:
    te, p = predictions(df)
    y = te.y.values
    for model, pr in p.items():
        ok = ~np.isnan(pr)
        yv, pv = y[ok], pr[ok]
        a, b = slice(0, CAL), slice(CAL, None)            # a = estimate the bias, b = score
        if len(yv[a]) < 5 or len(yv[b]) < 5:
            continue
        bias_add = np.mean(yv[a] - pv[a])                 # additive correction
        bias_mul = np.sum(yv[a]) / np.sum(pv[a])          # scale correction
        r2, m, mape, bias, bias_pct = scores(yv[b], pv[b])
        r2a, ma, mapea, biasa, bias_pcta = scores(yv[b], pv[b] + bias_add)
        r2m, mm, mapem, biasm, bias_pctm = scores(yv[b], pv[b] * bias_mul)
        rows.append([name, model, len(yv[b]), bias, bias_pct, m, mape, r2,
                     biasa, bias_pcta, ma, mapea, r2a, biasm, bias_pctm, mm, mapem, r2m])

cols = ['dataset', 'model', 'weeks_scored',
        'bias', 'bias_pct', 'MAE', 'MAPE_pct', 'R2',
        'add_bias', 'add_bias_pct', 'add_MAE', 'add_MAPE_pct', 'add_R2',
        'scale_bias', 'scale_bias_pct', 'scale_MAE', 'scale_MAPE_pct', 'scale_R2']
r = pd.DataFrame(rows, columns=cols)
r.to_csv('bias_check_results.csv', index=False)
pd.set_option('display.width', 250)
print('bias = average(actual - predicted); positive means the model forecasts too low.')
print('Columns without a prefix = before correction; add_ = additive correction; scale_ = scale correction.\n')
for name, g in r.groupby('dataset', sort=False):
    print(name)
    print(g[['model', 'bias_pct', 'MAPE_pct', 'add_bias_pct', 'add_MAPE_pct', 'scale_bias_pct', 'scale_MAPE_pct']].to_string(index=False))
    print()
print('Wrote bias_check_results.csv')


# ---------- growth-adjusted seasonal forecast ----------
def growth_table(df, name):
    df = df.sort_values('ds').reset_index(drop=True)
    df['lag52'] = df.y.shift(52)
    tr, te = df[:-H], df[-H:]
    last = tr.tail(26)
    growth = last.y.sum() / last.lag52.sum()          # year-on-year growth, from training weeks only
    y = te.y.values
    out = []
    for label, pr in [('Naive: same week last year', te.lag52.values),
                      (f'Naive x growth (growth = {growth:.3f})', te.lag52.values * growth)]:
        ok = ~np.isnan(pr)
        r2, m, mape, bias, bias_pct = scores(y[ok], pr[ok])
        out.append([name, label, int(ok.sum()), bias_pct, mape, m, r2])
    return out


g_rows = []
for df, name in [(walmart, 'Walmart weekly (USD)'), (retail, 'Online Retail II weekly (GBP)')]:
    g_rows += growth_table(df, name)
gr = pd.DataFrame(g_rows, columns=['dataset', 'model', 'weeks_scored', 'bias_pct', 'MAPE_pct', 'MAE', 'R2'])
gr.to_csv('bias_growth_results.csv', index=False)
print('Growth-adjusted seasonal forecast, scored on all held-out weeks (growth measured on training weeks only):')
print(gr.to_string(index=False))
print('\nWrote bias_growth_results.csv')