"""Train returns-risk model. Usage: python train.py --data DIR  (DIR holds train.csv, test_unlabelled.csv, products.csv, customers.csv)"""
import argparse, json, glob, os, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score
from features import load, build

ap_ = argparse.ArgumentParser(); ap_.add_argument('--data', default='data'); ap_.add_argument('--out', default='.')
A = ap_.parse_args()
f = lambda n: glob.glob(os.path.join(A.data, f'*{n}.csv'))[0]
tr, te, p, c = load(f('train'), f('test_unlabelled'), f('products'), f('customers'))

CATS = {'payment_mode': ['cod','emi','prepaid_card','prepaid_upi'],
        'family': sorted(p.family.unique()), 'sales_channel': ['app','marketplace','partner_outlet','web']}
def design(d):
    X = pd.DataFrame(index=d.index)
    X['log_prior_returns'] = np.log1p(d.customer_prior_returns); X['log_prior_orders'] = np.log1p(d.customer_prior_orders)
    X['prior_return_rate'] = d.customer_prior_returns / d.customer_prior_orders.clip(lower=1)
    X['promised_delivery_days'] = d.promised_delivery_days; X['discount_pct'] = d.discount_pct
    X['is_gift'] = d.is_gift; X['log_unit_price'] = np.log(d.unit_price); X['qty'] = d.qty
    X['shield'] = (d.shield_member == 'Y').astype(int)
    for k, vs in CATS.items():
        for v in vs: X[f'{k}={v}'] = (d[k].astype(str) == v).astype(int)
    return X

D = build(tr, p, c); y = D.returned.values; X = design(D)
# --- honest evaluation: train before the cut, score the 3 months after it (test is the 3 months after training data)
metrics = {}
def fit(Xa, ya):
    mu, sd = Xa.mean(), Xa.std().replace(0, 1)
    m = LogisticRegression(C=0.2, max_iter=3000).fit((Xa - mu) / sd, ya); return m, mu, sd
folds = {'val_2026Q2': ('2026-04-01', '2026-07-01'), 'val_2026Q1': ('2026-01-01', '2026-04-01'), 'val_2025Q4': ('2025-10-01', '2026-01-01')}
for name, (s, e) in folds.items():
    a = (D.order_placed_at < s).values; b = ((D.order_placed_at >= s) & (D.order_placed_at < e)).values
    m, mu, sd = fit(X[a], y[a]); sc = m.predict_proba((X[b] - mu) / sd)[:, 1]; yb = y[b]
    k = int(len(sc) * .1); top = np.argsort(-sc)[:k]
    metrics[name] = dict(n=int(b.sum()), base_rate=float(yb.mean()), auc=float(roc_auc_score(yb, sc)), pr_auc=float(average_precision_score(yb, sc)),
                         precision_top10pct=float(yb[top].mean()), recall_top10pct=float(yb[top].sum() / yb.sum()),
                         accuracy_at_0_5=float(((sc > .5) == yb).mean()), accuracy_always_no=float(1 - yb.mean()))
    if name == 'val_2026Q2':   # money: call every order with p above break-even, using policy costs
        RET, CALL, PREV = 1150, 45, .35
        be = CALL / (PREV * RET); called = sc > be
        net = float((PREV * RET * yb[called]).sum() - CALL * called.sum())
        allnet = float(PREV * RET * yb.sum() - CALL * len(yb))
        top20 = np.argsort(-sc)[:int(len(sc) * .2)]
        metrics['economics_Q2'] = dict(break_even_p=be, orders=int(len(yb)), returns=int(yb.sum()), return_cost_rs=int(yb.sum() * RET),
            call_if_p_above_be=dict(calls=int(called.sum()), returns_in_called=int(yb[called].sum()), net_saving_rs=net),
            call_top20pct=dict(calls=len(top20), returns_in_called=int(yb[top20].sum()), net_saving_rs=float(PREV * RET * yb[top20].sum() - CALL * len(top20))),
            call_everyone=dict(calls=len(yb), net_saving_rs=allnet),
            hold_top10pct=dict(held=k, returns_in_held=int(yb[top[:k]].sum()), non_returners_held=int(k - yb[top[:k]].sum()), expected_cancellations_of_held=round(.12 * k, 1)))
# --- final model on everything
m, mu, sd = fit(X, y)
model = dict(features=list(X.columns), mean=mu.tolist(), std=sd.tolist(), coef=m.coef_[0].tolist(), intercept=float(m.intercept_[0]),
             base_rate=float(y.mean()), trained_on=len(y), break_even_p=45 / (.35 * 1150))
os.makedirs(os.path.join(A.out, 'artifacts'), exist_ok=True)
json.dump(model, open(os.path.join(A.out, 'artifacts/model.json'), 'w'), indent=1)
json.dump(p.assign(launch_date=p.launch_date.astype(str)).to_dict('records'), open(os.path.join(A.out, 'artifacts/products.json'), 'w'), indent=1)
json.dump(metrics, open(os.path.join(A.out, 'artifacts/metrics.json'), 'w'), indent=1)
# --- predictions (service-snapshot columns last_service_event_type / pickup_scheduled_at are NOT used)
T = build(te, p, c); sc = m.predict_proba((design(T) - mu) / sd)[:, 1]
pd.DataFrame({'order_id': te.order_id, 'score': sc.round(6)}).to_csv(os.path.join(A.out, 'predictions.csv'), index=False)
print(json.dumps(metrics, indent=1)); print('test mean score', sc.mean(), 'rows', len(sc), 'dupe ids', te.order_id.duplicated().sum())
