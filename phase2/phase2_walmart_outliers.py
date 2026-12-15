"""Are the Walmart outliers real holiday peaks?  Usage: python phase2_walmart_outliers.py weekly_store_sales.csv"""
import sys
import pandas as pd

wk = pd.read_csv(sys.argv[1], parse_dates=['week_date'])
s = wk.weekly_sales
q1, q3 = s.quantile(.25), s.quantile(.75)
hi, lo = q3 + 1.5 * (q3 - q1), q1 - 1.5 * (q3 - q1)
out = wk[(s > hi) | (s < lo)].copy()
print('Outliers: %d of %d rows (%.2f%%)  | above %.0f: %d, below %.0f: %d'
      % (len(out), len(wk), len(out) / len(wk) * 100, hi, (s > hi).sum(), lo, (s < lo).sum()))

def tag(d):
    if d.month == 11 and d.day >= 20: return 'Thanksgiving week'
    if d.month == 12 and d.day >= 17: return 'Christmas week'
    if d.month == 12: return 'Early December'
    return 'Other'
out['reason'] = [tag(d) for d in out.week_date]
if len(out) == 0:
    sys.exit('No outliers found.')
print('\nBy reason:'); print(out.reason.value_counts().to_string())
print('\nBy week date:'); print(out.groupby('week_date').size().to_string())
print('\nBy store (top 10):'); print(out.store_id.value_counts().head(10).to_string())
out.sort_values('weekly_sales', ascending=False).to_csv('walmart_outliers.csv', index=False)
print('\nSaved walmart_outliers.csv')
