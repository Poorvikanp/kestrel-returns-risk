# Kestrel Home – Returns risk (Variant A)

Scores every order for return risk **before dispatch** and suggests an action. No paid API, no network calls, no keys.

## Run it (clean machine, Python 3.10+)
```bash
pip install -r requirements.txt
uvicorn app:app --port 8000        # open http://localhost:8000
```
The trained model is committed (`artifacts/model.json`), so you do **not** need the data to run the service.

Example: `curl -X POST localhost:8000/predict -H 'content-type: application/json' -d '{"sku":"KH-RV-01","payment_mode":"cod","shield_member":"Y","customer_prior_orders":4,"customer_prior_returns":2}'`

## Retrain / regenerate predictions.csv
Raw data is **not** in this repo (Kestrel policy §10: no customer data in public repos). Put `train.csv, test_unlabelled.csv, products.csv, customers.csv` in `./data` then:
```bash
python train.py --data data      # writes predictions.csv, artifacts/model.json, artifacts/metrics.json
```

## What the model does
Logistic regression on 9 numeric + 3 categorical inputs known at dispatch: payment mode, product family, channel, Shield status, prior orders/returns, promised days, discount, gift flag, unit price. Chosen over gradient boosting because it scored higher on time-split validation (AUC 0.78 vs 0.75) and gives readable reasons.

## Data decisions (see MEMO.md)
- **Dropped** `last_service_event_type` and `pickup_scheduled_at`: they are written after a return is approved (policy §7) and, in train, are pulled "as of export day". In train REVERSE_PICKUP = 100% returned; in test the column only holds INSTALL_BOOKED/NONE, i.e. a different distribution. Using them would give a great train score and a useless model.
- Deduped 651 `partner_feed` re-imports (kept the CRM copy). Fixed Oct-2025 order values stored 100x too high (value / (list price × qty × discount) was exactly 100). Walk-in pincode 000000 treated as "no address".
- Zoho UTC timestamps only affect service/resolution events, which are not used, so no time features depend on them.
- Validation is by time (train earlier months, score the next 3), never random.

## Known issues
- Shield status is not in the order export: the API takes `shield_member` (defaults to N). Join `customers.csv` upstream.
- Probabilities at the extremes (very high prior-return counts) are over-confident; trust the ranking, not 95%.
- The 35% "call prevents return" and 12% "hold cancels" figures come from the policy doc / spring pilot and were not verified.
