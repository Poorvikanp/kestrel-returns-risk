import pandas as pd, numpy as np
CAT = ['sales_channel','payment_mode','family','sku','state','city','shield_member','pin3']
NUM = ['discount_pct','qty','value_ratio','promised_delivery_days','no_address','is_gift','customer_prior_orders',
       'customer_prior_returns','prior_return_rate','list_price_inr','warranty_months','product_age_days',
       'tenure_days','hour','dow','has_note','landmark_note','unit_price']
FEATURES = CAT + NUM

def load(train_p, test_p, prod_p, cust_p):
    tr = pd.read_csv(train_p, parse_dates=['order_placed_at'])
    te = pd.read_csv(test_p, parse_dates=['order_placed_at'])
    p = pd.read_csv(prod_p, parse_dates=['launch_date']); c = pd.read_csv(cust_p, parse_dates=['signup_date'])
    # partner_feed rows are re-imports of CRM orders: keep the CRM copy
    tr = tr.sort_values('source').drop_duplicates('order_id', keep='first').sort_values('order_placed_at').reset_index(drop=True)
    return tr, te, p, c

def build(df, p, c):
    d = df.merge(p, on='sku', how='left').merge(c, on='customer_id', how='left')
    exp = d.list_price_inr * d.qty * (1 - d.discount_pct / 100)
    ratio = d.order_value_inr / exp
    # Oct-2025 gateway bug: values stored x100
    d['value_fixed'] = np.where(ratio > 50, d.order_value_inr / 100, d.order_value_inr)
    d['value_ratio'] = d.value_fixed / exp
    d['unit_price'] = d.value_fixed / d.qty
    d['no_address'] = (d.delivery_pincode == 0).astype(int)
    d['pin3'] = np.where(d.no_address == 1, 'NA', d.delivery_pincode.astype(str).str.zfill(6).str[:3])
    d['is_gift'] = (d.is_gift == 'Y').astype(int)
    d['prior_return_rate'] = d.customer_prior_returns / d.customer_prior_orders.clip(lower=1)
    d['product_age_days'] = (d.order_placed_at - d.launch_date).dt.days
    d['tenure_days'] = (d.order_placed_at - d.signup_date).dt.days
    d['hour'] = d.order_placed_at.dt.hour; d['dow'] = d.order_placed_at.dt.dayofweek
    d['has_note'] = d.delivery_note.notna().astype(int)
    d['landmark_note'] = d.delivery_note.fillna('').str.startswith('Landmark').astype(int)
    for k in CAT: d[k] = d[k].astype('category')
    return d
