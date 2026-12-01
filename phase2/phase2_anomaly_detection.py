"""Phase 2 - anomaly detection on all three datasets.
Usage: python phase2_anomaly_detection.py master_sales.csv master_transactions.csv weekly_store_sales.csv
Output: new_sources_anomalies.json (copy it to backend/app/mock_data/), anomaly_summary.csv

Method (same for every weekly series): compare each week with the median of the surrounding weeks (centred 13-week
window, on a log scale), and flag it when the gap is more than 3.5 robust standard deviations (MAD-based z-score).
Orders in the original dataset are checked with an Isolation Forest.
"""
import sys, json, numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

Z = 3.5
orig = pd.read_csv(sys.argv[1], parse_dates=['order_date', 'sales_date'])
tx = pd.read_csv(sys.argv[2], parse_dates=['order_date'], low_memory=False)
wal = pd.read_csv(sys.argv[3], parse_dates=['week_date'])


def detect(s):
    """s: Series indexed by week. Returns DataFrame with expected, ratio, z, flag."""
    ls = np.log1p(s.astype(float))
    med = ls.rolling(13, center=True, min_periods=7).median()
    res = ls - med
    mad = 1.4826 * np.median(np.abs(res.dropna() - np.median(res.dropna())))
    z = res / (mad if mad > 0 else 1e-9)
    out = pd.DataFrame({'actual': s, 'expected': np.expm1(med), 'z': z})
    out['ratio'] = out.actual / out.expected.replace(0, np.nan)
    out['flag'] = out.z.abs() > Z
    return out


def reason(row, week, holiday=False, retail=False):
    hi = row.z > 0
    base = f"Sales were {row.ratio:.2f}x the level of the surrounding weeks ({'higher' if hi else 'lower'} than usual)."
    m, d = week.month, week.day
    if holiday and hi:
        base += " The week is marked as a holiday week in the data."
    elif holiday:
        base += " It is a holiday week, so the dip is unusual."
    if retail and not hi and ((m == 12 and d >= 20) or (m == 1 and d <= 7)):
        base += " It falls in the Christmas and New Year break."
    if retail and hi and m in (11, 12):
        base += " It falls in the November-December holiday shopping season."
    return base


def top(df, n=8, holiday=None, retail=False):
    f = df[df.flag].copy(); f['mag'] = f.z.abs(); f = f.sort_values('mag', ascending=False).head(n)
    rows = []
    for w, r in f.iterrows():
        rows.append({'week': str(w.date()), 'actual': round(float(r.actual), 2), 'expected': round(float(r.expected), 2),
                     'ratio': round(float(r.ratio), 2) if np.isfinite(r.ratio) else None, 'z_score': round(float(r.z), 1),
                     'reason': reason(r, w, bool(holiday is not None and holiday.get(w, 0)), retail)})
    return rows


datasets = []
# 1) original dataset: weekly total sales by order date
o = orig.set_index('order_date').resample('W-SUN').sales.sum()
o = o.iloc[1:-1]; od = detect(o)
datasets.append({'key': 'original', 'name': 'Original dataset (Group 20)', 'currency': 'INR', 'weeks': int(len(od)),
                 'flagged': int(od.flag.sum()), 'top_anomalies': top(od)})
# 2) Online Retail II: weekly sales (drop the first and last, partial, weeks)
r = tx[tx.source == 'online_retail_ii_uci'].set_index('order_date').resample('W-SUN').sales.sum()
r = r.iloc[1:-1]; rd = detect(r)
datasets.append({'key': 'online_retail', 'name': 'Online Retail II (UCI)', 'currency': 'GBP', 'weeks': int(len(rd)),
                 'flagged': int(rd.flag.sum()), 'top_anomalies': top(rd, retail=True)})
# 3) Walmart: chain total per week, plus the number of flagged weeks per store
chain = wal.groupby('week_date').weekly_sales.sum(); hol = wal.groupby('week_date').holiday_flag.max().to_dict()
wd = detect(chain)
datasets.append({'key': 'walmart', 'name': 'Walmart weekly (all 45 stores)', 'currency': 'USD', 'weeks': int(len(wd)),
                 'flagged': int(wd.flag.sum()), 'top_anomalies': top(wd, holiday=hol, retail=True)})
per = []
for s, g in wal.groupby('store_id'):
    d = detect(g.set_index('week_date').weekly_sales)
    per.append({'store_id': int(s), 'flagged_weeks': int(d.flag.sum()),
                'flagged_holiday_weeks': int((d.flag & d.index.map(lambda x: bool(hol.get(x, 0)))).sum())})
stores = sorted(per, key=lambda x: -x['flagged_weeks'])[:8]
holiday_weeks = int(sum(1 for v in hol.values() if v))
flag_on_hol = int(sum(1 for w in wd.index[wd.flag] if hol.get(w, 0)))

# orders in the original dataset
feat = orig[['sales', 'discount', 'profit_margin', 'quantity']]
Xs = StandardScaler().fit_transform(feat)
iso = IsolationForest(contamination=0.005, random_state=0).fit(Xs)
orig['score'] = -iso.score_samples(Xs); flagged = orig.nlargest(8, 'score')
zf = pd.DataFrame(Xs, columns=feat.columns, index=orig.index)
orders = []
for i, rw in flagged.iterrows():
    col = zf.loc[i].abs().idxmax()
    orders.append({'order_id': rw.order_id, 'order_date': str(rw.order_date.date()), 'sales': round(float(rw.sales), 2),
                   'discount_pct': round(float(rw.discount) * 100, 1), 'margin_pct': round(float(rw.profit_margin) * 100, 1),
                   'quantity': int(rw.quantity), 'main_driver': col})
out = {
    'method': 'Each week is compared with the median of the 13 surrounding weeks (log scale). A week is flagged when it is '
              f'more than {Z} robust standard deviations away. Orders are checked with an Isolation Forest.',
    'datasets': datasets, 'walmart_stores': stores,
    'walmart_holiday_check': {'holiday_weeks': holiday_weeks, 'flagged_weeks_that_are_holiday_weeks': flag_on_hol,
                              'flagged_weeks_total': int(wd.flag.sum())},
    'orders': {'dataset': 'Original dataset (Group 20)', 'checked': int(len(orig)), 'flagged_share_pct': 0.5, 'top': orders,
               'note': 'Order values in this dataset are spread almost evenly, so flagged orders sit at the edges of the range '
                       'rather than being true outliers.'},
}
json.dump(out, open('new_sources_anomalies.json', 'w'), indent=2)
pd.DataFrame([{'dataset': d['name'], 'weeks': d['weeks'], 'flagged': d['flagged']} for d in datasets]).to_csv('anomaly_summary.csv', index=False)
for d in datasets: print(f"{d['name']}: {d['flagged']} of {d['weeks']} weeks flagged")
print(f"Walmart: {flag_on_hol} of {int(wd.flag.sum())} flagged chain weeks are holiday weeks ({holiday_weeks} holiday weeks in total)")
print('Wrote new_sources_anomalies.json')
