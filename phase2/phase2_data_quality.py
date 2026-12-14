"""Phase 2 - data quality report for the three sources (before and after cleaning).
Usage (inside the phase2 folder):
  python phase2_data_quality.py master_sales.csv master_transactions.csv weekly_store_sales.csv Walmart.csv online_retail_II.xlsx
The last two files are optional: they give the BEFORE-cleaning numbers. Reading the Excel file takes a minute or two.
Outputs: data_quality_report.csv (one row per check) and a short summary printed on screen.

Checks per source: size, missing values, duplicate rows or IDs, impossible values (zero or negative, discount outside 0-1),
outliers (outside 1.5 x IQR) and how concentrated the value is in the top 1% of rows.
"""
import sys, numpy as np, pandas as pd

rows = []          # (source, check, column, value, note)


def add(source, check, column, value, note=''):
    rows.append((source, check, column, value, note))


def outliers(s):
    s = s.dropna(); q1, q3 = s.quantile(.25), s.quantile(.75); i = q3 - q1
    return int(((s < q1 - 1.5 * i) | (s > q3 + 1.5 * i)).sum())


def general(src, d, id_col=None, date_col=None, num_cols=()):
    empty = [c for c in d.columns if d[c].isna().all()]
    if empty: add(src, 'columns that do not apply to this source (all empty)', '', len(empty), ', '.join(empty))
    d = d.drop(columns=empty)
    add(src, 'rows', '', len(d)); add(src, 'columns', '', d.shape[1])
    miss = d.isna().sum(); miss = miss[miss > 0]
    add(src, 'cells with a missing value', '', int(d.isna().sum().sum()), 'share of all cells: %.3f%%' % (d.isna().sum().sum() / d.size * 100))
    for c, n in miss.items(): add(src, 'missing values', c, int(n), '%.2f%% of rows' % (n / len(d) * 100))
    add(src, 'fully duplicated rows', '', int(d.duplicated().sum()))
    if id_col: add(src, 'repeated ' + id_col, id_col, int(d[id_col].duplicated().sum()))
    if date_col:
        dt = pd.to_datetime(d[date_col]); add(src, 'first date', date_col, str(dt.min().date())); add(src, 'last date', date_col, str(dt.max().date()))
    for c in num_cols:
        s = d[c]
        add(src, 'zero or negative values', c, int((s <= 0).sum()))
        o = outliers(s); add(src, 'outliers (outside 1.5 x IQR)', c, o, '%.2f%% of rows' % (o / len(d) * 100))
    return d


# ---------------- original ----------------
orig = pd.read_csv(sys.argv[1], parse_dates=['order_date'])
general('Original (Group 20)', orig, 'order_id', 'order_date', ['sales', 'quantity', 'profit_margin'])
add('Original (Group 20)', 'discount outside 0 to 1', 'discount', int((~orig.discount.between(0, 1)).sum()))
add('Original (Group 20)', 'customers with exactly one order', 'customer_id', int((orig.customer_id.value_counts() == 1).sum()),
    'of %d customers' % orig.customer_id.nunique())
add('Original (Group 20)', 'states mapped to more than one region (original column)', 'region_original',
    int((orig.groupby('state').region_original.nunique() > 1).sum()), 'of %d states' % orig.state.nunique())
add('Original (Group 20)', 'states mapped to more than one region (fixed column)', 'region',
    int((orig.groupby('state').region.nunique() > 1).sum()), 'of %d states' % orig.state.nunique())

# ---------------- Online Retail II (after) ----------------
tx = pd.read_csv(sys.argv[2], parse_dates=['order_date'], low_memory=False)
ret = tx[tx.source == 'online_retail_ii_uci'].copy()
general('Online Retail II (after cleaning)', ret, 'order_id', 'order_date', ['sales', 'quantity'])
top = ret.groupby('customer_id').sales.sum().sort_values(ascending=False)
n1 = max(1, int(len(top) * .01))
add('Online Retail II (after cleaning)', 'share of total spend from the top 1% of customers', 'sales', round(float(top.head(n1).sum() / top.sum() * 100), 1), '%d customers' % n1)
add('Online Retail II (after cleaning)', 'customers with more than one invoice', 'customer_id', round(float((ret.customer_id.value_counts() > 1).mean() * 100), 1), 'percent of customers')

# ---------------- Walmart (after) ----------------
wk = pd.read_csv(sys.argv[3], parse_dates=['week_date'])
general('Walmart (after cleaning)', wk, None, 'week_date', ['weekly_sales'])
add('Walmart (after cleaning)', 'repeated store and week', 'store_id, week_date', int(wk.duplicated(['store_id', 'week_date']).sum()))
wps = wk.groupby('store_id').size()
add('Walmart (after cleaning)', 'weeks per store (min to max)', 'store_id', '%d to %d' % (wps.min(), wps.max()), '%d stores' % wk.store_id.nunique())
gaps = wk.sort_values(['store_id', 'week_date']).groupby('store_id').week_date.diff().dt.days.dropna()
add('Walmart (after cleaning)', 'weeks that are not exactly 7 days after the previous week', 'week_date', int((gaps != 7).sum()))

# ---------------- before cleaning (optional files) ----------------
if len(sys.argv) > 4:
    w0 = pd.read_csv(sys.argv[4]); w0.columns = [c.strip().lower() for c in w0.columns]
    add('Walmart (before cleaning)', 'rows', '', len(w0))
    add('Walmart (before cleaning)', 'cells with a missing value', '', int(w0.isna().sum().sum()))
    add('Walmart (before cleaning)', 'fully duplicated rows', '', int(w0.duplicated().sum()))
    add('Walmart (before cleaning)', 'zero or negative weekly sales', 'weekly_sales', int((w0.weekly_sales <= 0).sum()))
if len(sys.argv) > 5:
    p = sys.argv[5]
    r = pd.concat(pd.read_excel(p, sheet_name=None).values(), ignore_index=True) if p.lower().endswith(('.xlsx', '.xls')) else pd.read_csv(p)
    r.columns = [c.strip().lower().replace(' ', '_') for c in r.columns]
    r = r.rename(columns={'invoice': 'invoiceno', 'price': 'unit_price', 'unitprice': 'unit_price', 'customerid': 'customer_id'})
    s = 'Online Retail II (before cleaning)'
    add(s, 'rows (invoice lines)', '', len(r))
    add(s, 'fully duplicated lines', '', int(r.duplicated().sum()))
    add(s, 'lines without a customer ID', 'customer_id', int(r.customer_id.isna().sum()), '%.1f%% of lines' % (r.customer_id.isna().mean() * 100))
    add(s, 'cancellation lines (invoice starts with C)', 'invoiceno', int(r.invoiceno.astype(str).str.upper().str.startswith('C').sum()))
    add(s, 'lines with zero or negative quantity or price', 'quantity, unit_price', int(((r.quantity <= 0) | (r.unit_price <= 0)).sum()))

rep = pd.DataFrame(rows, columns=['source', 'check', 'column', 'value', 'note'])
rep.to_csv('data_quality_report.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 70); pd.set_option('display.max_rows', 500)
for src, g in rep.groupby('source', sort=False):
    print('\n' + src); print(g[['check', 'column', 'value', 'note']].to_string(index=False))
print('\nWrote data_quality_report.csv')
