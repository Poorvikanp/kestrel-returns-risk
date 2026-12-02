**To:** Ritu Deshpande  **Re:** Returns model – what it can do, and what I'd do next week

**The decision.** Don't hold orders. Instead, phone the riskiest orders before dispatch. A hold stops nobody from returning; it only delays the order, and about 1 in 8 held orders gets cancelled. Your own pilot says a confirmation call prevents about 35% of returns on the orders called.

**The number.** I can't promise 95% accuracy, and you shouldn't promise it to the board. Only about 11 in 100 orders come back, so a model that predicts "nothing returns" is already 89% accurate and useless. What the model *can* do is rank orders: the riskiest 10% of orders contain about 43% returned orders (4x the average), and that was tested on three months of orders the model had never seen. It is right about which orders are riskier; it cannot say for certain which specific order will return.

**The rupees.** A return costs Rs 1,150 (Finance's figure, not Rs 600). At your ~700 orders a month that's roughly Rs 92,000 a month in returns. Calling every order whose risk is above about 11% (about 30% of orders) would have saved about **Rs 12,000 a month** on last quarter's orders, after paying for the calls (Rs 45 each). That is a real but modest gain (about 13% of return cost), not a fix. Holding the top 10% (about 70 orders a month) would hold about 6 non-returners for every 4 real returns and lose roughly 8 orders a month to cancellations, and we don't know the margin on those, so I can't show it as a saving.

**Next week.**
1. Restart the confirmation-call pilot on the orders the model flags, and compare returns on called vs. not-called orders for four weeks. That tests the 35% claim on current data.
2. Keep Shield customers out of holds. They return more (19% vs 9%) but they are your best customers.
3. Ask Tanmay to include Shield status in the dispatch export, and to stop exporting service/pickup fields, which only exist after a return starts.
4. Tell the board the target is "return cost down by a measured amount", not 95% accuracy.
