"""Phase 2 - turn data_quality_report.csv into a JSON file for the website.
Usage (inside the phase2 folder): python phase2_export_quality_json.py
Reads data_quality_report.csv, writes ..\\backend\\app\\mock_data\\new_sources_quality.json
"""
import json
from pathlib import Path
import pandas as pd

rep = pd.read_csv('data_quality_report.csv', keep_default_na=False)
sources = []
for name, g in rep.groupby('source', sort=False):
    sources.append({
        'name': name,
        'checks': [{'check': r.check, 'column': r.column, 'value': str(r.value), 'note': r.note}
                   for r in g.itertuples()],
    })
out = {
    'note': ('Each dataset was checked for missing values, duplicates and outliers (outside 1.5 x IQR). '
             'Outliers are kept when they are real events, for example Walmart holiday weeks, and removed '
             'only when they are errors. Run on 14 Dec 2026.'),
    'sources': sources,
}
dest = Path('..') / 'backend' / 'app' / 'mock_data' / 'new_sources_quality.json'
dest.write_text(json.dumps(out, indent=2), encoding='utf-8')
print('Wrote', dest.resolve(), '-', len(sources), 'datasets,', len(rep), 'checks')
