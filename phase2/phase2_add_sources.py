"""Phase 2 - add new sources next to the original dataset.

Usage:
  python phase2_add_sources.py master_sales.csv online_retail_II.xlsx Walmart.csv

Inputs
  master_sales.csv      output of phase2_organize_dataset.py (original data)
  online_retail_II.xlsx (or .csv)  UCI Online Retail II (both year sheets are read)
  Walmart.csv           Kaggle walmart-dataset (Store, Date, Weekly_Sales, Holiday_Flag, ...)

Outputs
  master_transactions.csv   original + Online Retail II, one row per order/invoice, with a `source` column
  weekly_store_sales.csv    Walmart weekly store sales (no customers, used for forecasting)
  source_summary.csv        rows, customers, date range and cleaning counts per source
"""
import sys
import pandas as pd

orig_path, retail_path, walmart_path = sys.argv[1:4]
summary = []

# ---------- original ----------
orig = pd.read_csv(orig_path, parse_dates=['order_date'])
orig['currency'] = 'INR'
summary.append(('original_group20', len(orig), orig.customer_id.nunique(), orig.order_date.min().date(),
                orig.order_date.max().date(), 'no cleaning needed'))

# ---------- Online Retail II ----------
if retail_path.lower().endswith(('.xlsx', '.xls')):
    r = pd.concat(pd.read_excel(retail_path, sheet_name=None).values(), ignore_index=True)
else:
    r = pd.read_csv(retail_path)
r.columns = [c.strip().lower().replace(' ', '_') for c in r.columns]
r = r.rename(columns={'invoice': 'invoiceno', 'invoicedate': 'invoice_date', 'customer_id': 'customer_id',
                      'customerid': 'customer_id', 'price': 'unit_price', 'unitprice': 'unit_price'})
need = {'invoiceno', 'quantity', 'invoice_date', 'unit_price', 'customer_id', 'country'}
missing = need - set(r.columns)
if missing:
    sys.exit(f'Online Retail II: missing columns {missing}. Found: {list(r.columns)}')
n0 = len(r)
r = r.drop_duplicates()
n_dups = n0 - len(r)
r['invoiceno'] = r['invoiceno'].astype(str)
is_cancel = r['invoiceno'].str.upper().str.startswith('C')
n_cancel = int(is_cancel.sum())
r = r[~is_cancel]
n_bad = int(((r.quantity <= 0) | (r.unit_price <= 0)).sum())
r = r[(r.quantity > 0) & (r.unit_price > 0)]
n_nocust = int(r.customer_id.isna().sum())
r = r.dropna(subset=['customer_id'])
r['customer_id'] = 'UK' + r['customer_id'].astype(int).astype(str)
r['invoice_date'] = pd.to_datetime(r['invoice_date'])
r['line_total'] = r.quantity * r.unit_price
inv = r.groupby('invoiceno').agg(order_date=('invoice_date', 'min'), customer_id=('customer_id', 'first'),
                                 country=('country', 'first'), quantity=('quantity', 'sum'),
                                 sales=('line_total', 'sum'), n_items=('quantity', 'size')).reset_index()
inv = inv.rename(columns={'invoiceno': 'order_id'})
inv['order_date'] = inv['order_date'].dt.normalize()
inv['order_year'] = inv.order_date.dt.year; inv['order_month'] = inv.order_date.dt.month
inv['source'] = 'online_retail_ii_uci'; inv['currency'] = 'GBP'
summary.append(('online_retail_ii_uci', len(inv), inv.customer_id.nunique(), inv.order_date.min().date(),
                inv.order_date.max().date(),
                f'dropped: {n_dups} duplicate lines, {n_cancel} cancellations, {n_bad} non-positive qty/price, '
                f'{n_nocust} lines without Customer ID; lines grouped to invoices'))
rep = inv.groupby('customer_id').size()
print(f'Online Retail II: {len(inv)} invoices, {inv.customer_id.nunique()} customers, '
      f'{(rep > 1).mean() * 100:.0f}% of customers ordered more than once')

master = pd.concat([orig, inv], ignore_index=True, sort=False).sort_values('order_date').reset_index(drop=True)
master.to_csv('master_transactions.csv', index=False)

# ---------- Walmart weekly ----------
w = pd.read_csv(walmart_path)
w.columns = [c.strip().lower() for c in w.columns]
need = {'store', 'date', 'weekly_sales'}
if need - set(w.columns):
    sys.exit(f'Walmart: missing columns {need - set(w.columns)}. Found: {list(w.columns)}')
w['date'] = pd.to_datetime(w['date'], dayfirst=True)   # Kaggle file uses dd-mm-yyyy
w = w.rename(columns={'store': 'store_id', 'date': 'week_date'}).sort_values(['store_id', 'week_date'])
w['source'] = 'walmart_weekly_kaggle'; w['currency'] = 'USD'
w.to_csv('weekly_store_sales.csv', index=False)
summary.append(('walmart_weekly_kaggle', len(w), w.store_id.nunique(), w.week_date.min().date(),
                w.week_date.max().date(), 'store-level weekly series (entities are stores, not customers)'))

pd.DataFrame(summary, columns=['source', 'rows', 'customers_or_stores', 'first_date', 'last_date', 'cleaning']
             ).to_csv('source_summary.csv', index=False)
print(pd.DataFrame(summary, columns=['source', 'rows', 'customers_or_stores', 'first', 'last', 'cleaning']).to_string(index=False))
