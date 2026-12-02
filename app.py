"""Kestrel returns-risk service. Run: uvicorn app:app --port 8000   (no API key, no network needed)"""
import json, math, os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(f'{HERE}/artifacts/model.json'))
PROD = {r['sku']: r for r in json.load(open(f'{HERE}/artifacts/products.json'))}
BE = M['break_even_p']
app = FastAPI(title='Kestrel returns risk')

class Order(BaseModel):
    sku: str
    sales_channel: str = 'app'
    payment_mode: str = 'prepaid_upi'
    discount_pct: float = 0
    qty: int = 1
    order_value_inr: Optional[float] = None
    promised_delivery_days: int = 5
    is_gift: str = 'N'
    customer_prior_orders: int = 0
    customer_prior_returns: int = 0
    shield_member: str = 'N'          # not in the order export; look it up in customers.csv. Defaults to N.
    order_id: Optional[str] = None

# plain-English wording for each model input: (label when pushing risk up)
WHY = {
 'log_prior_returns': 'Customer has returned {pr} earlier order(s)', 'prior_return_rate': 'High share of this customer\'s past orders were returned',
 'log_prior_orders': 'Customer order history', 'promised_delivery_days': 'Long promised delivery ({d} days)',
 'discount_pct': 'Heavy discount ({disc}%)', 'is_gift': 'Order is a gift', 'log_unit_price': 'Higher-priced item', 'qty': 'Multiple units',
 'shield': 'Kestrel Shield member (free returns)', 'payment_mode=cod': 'Cash on delivery', 'payment_mode=emi': 'EMI payment',
 'payment_mode=prepaid_card': 'Prepaid by card', 'payment_mode=prepaid_upi': 'Prepaid by UPI',
 'sales_channel=app': 'Ordered via app', 'sales_channel=marketplace': 'Ordered on a marketplace', 'sales_channel=web': 'Ordered on website',
 'sales_channel=partner_outlet': 'Partner-outlet order'}

def score(o: Order):
    p = PROD.get(o.sku)
    if not p: raise HTTPException(422, f'Unknown sku {o.sku}')
    exp = p['list_price_inr'] * o.qty * (1 - o.discount_pct / 100)
    val = o.order_value_inr if o.order_value_inr else exp
    notes = []
    if val / exp > 50: val /= 100; notes.append('Order value looked 100x too high (known gateway issue) and was corrected.')
    x = {'log_prior_returns': math.log1p(o.customer_prior_returns), 'log_prior_orders': math.log1p(o.customer_prior_orders),
         'prior_return_rate': o.customer_prior_returns / max(o.customer_prior_orders, 1), 'promised_delivery_days': o.promised_delivery_days,
         'discount_pct': o.discount_pct, 'is_gift': 1 if o.is_gift == 'Y' else 0, 'log_unit_price': math.log(val / o.qty), 'qty': o.qty,
         'shield': 1 if o.shield_member == 'Y' else 0}
    for k, v in {'payment_mode': o.payment_mode, 'family': p['family'], 'sales_channel': o.sales_channel}.items():
        for f in M['features']:
            if f.startswith(k + '='): x[f] = 1 if f == f'{k}={v}' else 0
    z = M['intercept']; contrib = {}
    for f, mu, sd, w in zip(M['features'], M['mean'], M['std'], M['coef']):
        c = w * (x[f] - mu) / (sd or 1); contrib[f] = c; z += c
    prob = 1 / (1 + math.exp(-z))
    reasons = []
    for f, c in sorted(contrib.items(), key=lambda kv: -abs(kv[1])):
        if abs(c) < 0.08: continue
        if f.startswith('family='): txt = f"Product type: {f.split('=')[1]}"
        else: txt = WHY.get(f, f).format(pr=o.customer_prior_returns, d=o.promised_delivery_days, disc=int(o.discount_pct))
        reasons.append({'reason': txt, 'effect': 'raises risk' if c > 0 else 'lowers risk', 'weight': round(c, 2)})
        if len(reasons) == 5: break
    action = ('Confirmation call before dispatch (Rs 45; expected to save ~Rs %d)' % round(.35 * 1150 * prob - 45)) if prob > BE else 'Dispatch normally - a call would cost more than it is expected to save'
    return {'order_id': o.order_id, 'return_probability': round(prob, 4), 'score': round(prob, 4), 'risk_band': 'high' if prob > 2 * BE else 'elevated' if prob > BE else 'normal',
            'baseline_return_rate': round(M['base_rate'], 3), 'suggested_action': action, 'reasons': reasons, 'notes': notes,
            'caveat': 'Model is a ranking aid (about 4x better than random at the top 10%); it is NOT 95% accurate. Do not hold orders on this alone.'}

@app.post('/predict')
def predict(o: Order): return score(o)

@app.get('/skus')
def skus(): return [{'sku': k, 'name': v['model_name'], 'family': v['family'], 'list_price_inr': v['list_price_inr']} for k, v in PROD.items()]

@app.get('/')
def index(): return FileResponse(f'{HERE}/static/index.html')
