"""Phase 2 - Step 4: forecasting model comparison. Usage: python phase2_forecasting.py master_sales.csv
Outputs: model_comparison.csv, forecast_comparison.png"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error as mae
d = pd.read_csv(sys.argv[1], parse_dates=['sales_date'])
d = d[d.sales_date < '2024-01-01']          # drop the incomplete tail month
m = d.groupby(d.sales_date.dt.to_period('M')).sales.sum().reset_index()
m['t'] = range(len(m)); m['dim'] = m.sales_date.dt.days_in_month; m['mo'] = m.sales_date.dt.month
tr, te = m[:-12].copy(), m[-12:].copy()     # 12-month holdout
X = lambda df: pd.get_dummies(df[['t', 'mo']], columns=['mo'], drop_first=True).astype(float).reindex(columns=Xc, fill_value=0)
Xc = pd.get_dummies(tr[['t', 'mo']], columns=['mo'], drop_first=True).astype(float).columns
preds = {}
preds['Naive: same month last year'] = tr.sales.values[-12:]
preds['Days in month only'] = LinearRegression().fit(tr[['dim']], tr.sales).predict(te[['dim']])
preds['Phase 1: time + month dummies'] = LinearRegression().fit(X(tr), tr.sales).predict(X(te))
try:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    r = SARIMAX(tr.sales.values, order=(1, 0, 0), seasonal_order=(1, 1, 0, 12)).fit(disp=False)
    preds['SARIMA(1,0,0)(1,1,0,12)'] = r.forecast(12)
except Exception as e:
    print('statsmodels not installed, skipping SARIMA (pip install statsmodels):', e)
g = GradientBoostingRegressor(random_state=0, n_estimators=100, max_depth=2).fit(tr[['t', 'mo', 'dim']], tr.sales)
preds['Gradient Boosting'] = g.predict(te[['t', 'mo', 'dim']])
y = te.sales.values
rows = [(n, round(r2_score(y, p), 3), round(mae(y, p)), round(np.mean(abs(y - p) / y) * 100, 2)) for n, p in preds.items()]
res = pd.DataFrame(rows, columns=['model', 'R2', 'MAE', 'MAPE_pct']).sort_values('MAPE_pct')
res.to_csv('model_comparison.csv', index=False); print(res.to_string(index=False))
fig, ax = plt.subplots(figsize=(9, 5)); xs = te.sales_date.astype(str)
ax.plot(xs, y, 'k-o', label='Actual')
for n, p in preds.items(): ax.plot(xs, p, '--', label=n)
ax.set_title('12-month holdout: actual vs predicted'); ax.legend(fontsize=7); plt.xticks(rotation=45)
fig.tight_layout(); fig.savefig('forecast_comparison.png', dpi=150)