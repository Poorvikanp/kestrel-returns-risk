# Draft answers for the submission form (edit the bracketed bits)

**What did you build, and what business outcome does it move?**
A return-risk scorer (logistic regression, 12 dispatch-time inputs) with a JSON endpoint and a one-page screen. It ranks orders so Kestrel can phone the risky ones before dispatch. On the last unseen quarter (2,126 orders), calling orders above the Rs 45 / 35% / Rs 1,150 break-even risk (~11%) would net about Rs 35,900 per quarter, roughly Rs 12,000/month at 700 orders against ~Rs 92,000/month of return cost. Modest, not a fix.

**What score do you expect on the hidden outcomes?**
ROC-AUC about 0.77 (range 0.77-0.79), PR-AUC about 0.35-0.41, precision in the top 10% about 0.40-0.43 (base rate ~11.5%). Metric choice: only ~11% of orders return, so accuracy is meaningless (always-"no" scores 88.5%); ranking metrics match the "higher = more likely" score format. Estimated by training on earlier months and scoring the next 3 months, on three rolling folds (AUC 0.768, 0.776, 0.787). Expect a small drop on the real test because I tuned lightly on these folds.

**How do you know it works?**
Three time-ordered validation folds of ~2,100 orders each (6,300 total). Top-10% precision 0.38-0.43 vs 0.11-0.12 base. At a 0.5 threshold accuracy is ~89.3%, barely above always-"no" (88.5%), so accuracy is not the claim. It gets wrong: first-time customers with no history who return anyway (no signal for them), and low-risk-looking prepaid orders returned for reasons not in the data (wrong model, remorse).

**Did you change, narrow, or push back on the client's ask?**
Yes. Pushed back on 95% accuracy (impossible/meaningless at an 11% base rate), recommended confirmation calls instead of holds (holds cancel ~12% and hit Shield customers), used Finance's Rs 1,150 not Rs 600, and dropped the post-return service/pickup columns as leakage. Done in the first hour of the task, before modelling.

**What is wrong with what you are handing us?**
Shield status isn't in the order file so the API defaults it to N unless supplied. Probabilities are over-confident for customers with many prior returns (logistic extrapolation). No calibration step. The Rs 12k/month saving rests on the unverified 35% pilot figure and uses actual outcomes in a historical replay. No tests beyond smoke tests. Light hyperparameter tuning on the same folds I report. [add anything else you find]

**What did you deliberately leave out, and why?**
Gradient boosting / ensembles (scored lower, less explainable), LLM features on delivery_note (the notes are templated and carried no signal), hold-cost modelling (margin per order not given), customer-level cohort features.

**Anything you built or found that nobody asked for?**
Found the test file's `last_service_event_type` contains INSTALL_BOOKED, a value that never appears in train: the same column means different things at dispatch vs export day. Found Oct-2025 order values inflated exactly 100x. Break-even calculator for calls is built into the API's suggested action.

**What did you use AI for?**
[Claude (claude.ai chat)] to explore the data, write train.py / app.py / the screen / memo drafts. Helped: leakage spotting, boilerplate. Wasted time: [fill in]. Discarded: gradient-boosting model, interaction features. [Add recording link]

**Public Google Drive link:** [recording]
**Someone picks this up Monday, three things:** 1) never use service/pickup columns, they leak the outcome; 2) retrain with `python train.py --data data`, data stays out of git; 3) the 35% call-effect and 12% cancel rate are unverified policy figures, run the call pilot to confirm.
**Honest hours:** [your number]
**GitHub link:** [your repo]
**Cost per prediction:** Rs 0. Local model, no API calls. Month at 700 orders: 700 × Rs 0 = Rs 0 (hosting excluded).
