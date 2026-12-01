"""Turns walmart_store_results.csv + walmart_store_detail.csv into one small JSON file for the API.
Usage: python phase2_export_walmart_json.py   (run inside phase2; writes new_sources_walmart_stores.json)"""
import json, pandas as pd
res = pd.read_csv('walmart_store_results.csv'); det = pd.read_csv('walmart_store_detail.csv').set_index('store_id')
best = res.sort_values('WAPE_pct').iloc[0].model
base = 'Naive: same week last year'
stores = pd.DataFrame({'baseline_mape_pct': det[base], 'best_model_mape_pct': det[best]})
stores['improvement_pts'] = (stores.baseline_mape_pct - stores.best_model_mape_pct).round(2)
rec = lambda df: [{'store_id': int(i), 'baseline_mape_pct': round(float(r.baseline_mape_pct), 2),
                   'best_model_mape_pct': round(float(r.best_model_mape_pct), 2)} for i, r in df.iterrows()]
out = {
    'holdout_weeks': 26, 'stores': int(len(det)), 'best_model': best,
    'summary': 'Per-store weekly forecasts for the last 26 weeks. Complex models and extra features did not beat '
               'a growth-adjusted seasonal baseline on this data.',
    'models': res.round(3).to_dict('records'),
    'hardest_stores': rec(stores.sort_values('best_model_mape_pct', ascending=False).head(5)),
    'easiest_stores': rec(stores.sort_values('best_model_mape_pct').head(5)),
}
json.dump(out, open('new_sources_walmart_stores.json', 'w'), indent=2)
print('Wrote new_sources_walmart_stores.json; best model:', best)
