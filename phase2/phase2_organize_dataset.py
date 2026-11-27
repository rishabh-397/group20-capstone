"""Phase 2 - Step 1: sort and organize the dataset.
Usage: python phase2_organize_dataset.py cleaned_data2.csv master_sales.csv
"""
import sys, pandas as pd
src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(src)
n0 = len(d)
d = d.drop(columns=['Unnamed: 0', 'Year'], errors='ignore')
d = d.rename(columns={'Customer ID':'customer_id','Sales':'sales','Outlet Type':'outlet_type','City Type':'city_type',
    'Category of Goods':'category','Region':'region','Segment':'segment','Sales Date':'sales_date','Order ID':'order_id',
    'Order Date':'order_date','State':'state','Product ID':'product_id','Sub-Category':'sub_category',
    'Product Name':'product_name','Quantity':'quantity','Discount':'discount','Profit':'profit','Age':'age'})
d['order_date'] = pd.to_datetime(d['order_date']); d['sales_date'] = pd.to_datetime(d['sales_date'])
d = d.drop_duplicates(subset='order_id')
for c in ['outlet_type','city_type','category','region','segment','state','sub_category']:
    d[c] = d[c].astype(str).str.strip()
STATE_REGION = {'Delhi':'North','Punjab':'North','Rajasthan':'North','Uttar Pradesh':'North',
                'Gujarat':'West','Maharashtra':'West','Madhya Pradesh':'West',
                'Karnataka':'South','Tamil Nadu':'South','West Bengal':'East'}
d['region_original'] = d['region']
d['region'] = d['state'].map(STATE_REGION)
assert d['region'].notna().all(), 'state missing from STATE_REGION'
d['profit_margin'] = (d['profit'] / d['sales']).round(4)
d['order_year'] = d['order_date'].dt.year; d['order_month'] = d['order_date'].dt.month
d['source'] = 'original_group20'
d = d.sort_values(['order_date','order_id']).reset_index(drop=True)
assert d['sales'].gt(0).all() and d['discount'].between(0,1).all() and d['quantity'].gt(0).all()
assert d.groupby('sub_category')['category'].nunique().eq(1).all(), 'sub-category maps to several categories'
cols = ['order_id','order_date','sales_date','customer_id','age','segment','state','region','region_original','city_type','outlet_type',
        'category','sub_category','product_id','product_name','quantity','sales','discount','profit','profit_margin',
        'order_year','order_month','source']
d[cols].to_csv(out, index=False)
print(f'rows in {n0}, rows out {len(d)}, columns {len(cols)}; range {d.order_date.min().date()} to {d.order_date.max().date()}')