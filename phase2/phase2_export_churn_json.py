"""Turns churn_model_results.csv + churn_scores.csv into one small JSON file for the API.
Usage: python phase2_export_churn_json.py   (run inside phase2; writes new_sources_churn.json)"""
import json, pandas as pd
res = pd.read_csv('churn_model_results.csv'); sc = pd.read_csv('churn_scores.csv')
bands = [('High risk (score 0.7 or more)', sc.churn_probability >= .7),
         ('Medium risk (score 0.4 to 0.7)', (sc.churn_probability >= .4) & (sc.churn_probability < .7)),
         ('Low risk (score under 0.4)', sc.churn_probability < .4)]
risk = [{'band': n, 'customers': int(m.sum()), 'share_pct': round(m.mean() * 100, 1),
         'total_spend_gbp': round(float(sc.loc[m, 'total_spend_gbp'].sum()), 2)} for n, m in bands]
top = sc[(sc.churn_probability >= .7) & sc.days_since_last_order.between(30, 365)].sort_values('total_spend_gbp', ascending=False).head(15)
out = {
    'question': 'Will a customer who has bought before place no order in the next 90 days?',
    'currency': 'GBP', 'customers_scored': int(len(sc)),
    'evaluation': 'Trained on an earlier 90-day window, tested on the following window. The score ranks customers by risk; it is not an exact probability, and it runs about 10 points above the real churn rate.',
    'models': res.to_dict('records'), 'risk_bands': risk,
    'top_at_risk_customers': [{'customer_id': r.customer_id, 'churn_probability': float(r.churn_probability),
                               'days_since_last_order': int(r.days_since_last_order),
                               'orders': int(r.orders), 'total_spend_gbp': float(r.total_spend_gbp)}
                              for r in top.itertuples()],
}
json.dump(out, open('new_sources_churn.json', 'w'), indent=2)
print('Wrote new_sources_churn.json:', len(out['top_at_risk_customers']), 'top customers,', len(risk), 'risk bands')