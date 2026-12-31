# Model card: Fraud risk model (LightGBM)

## Intended use
Rank transactions for analyst review in a demonstration setting. **Not** for production decisions or any use on real customers.

## Data
- Source: PaySim synthetic mobile-money transactions (Kaggle). Rows used: 6,362,620 (`MAX_STEP` unset; full dataset).
- Fraud prevalence: 0.129% (8,213 / 6,362,620). Label: `isFraud`. `isFlaggedFraud` is not used.
- Personal data: none (synthetic). Account IDs are salted-hashed in the gold layer anyway.

## Model
- LightGBM, `scale_pos_weight` from the training split, early stopping on validation PR-AUC.
- Chronological split: train <= 323, validation <= 378, test > 378 (steps).
- Feature sets: `strict` (headline: amount, type, hour of day, merchant flag; no balance-derived features, because the dataset page says balance columns must not be used for fraud detection) and `full` (adds balance-derived features; comparison only, shown to quantify leakage). See README.
- Alert threshold: minimises validation cost = missed-fraud amount + `REVIEW_COST` x alerts subject to analyst capacity (`MAX_ALERT_RATE = 0.05`, `REVIEW_COST = 10`).

## Performance (test period only)
| Feature set | PR-AUC | ROC-AUC | Precision | Recall | Alerts | Cost with model | Cost (review none) | Cost (review all) |
|---|---|---|---|---|---|---|---|---|
| strict (headline) | 0.229 | 0.945 | 0.060 | 0.736 | 49,325 | $330,222,138 | $6,323,046,615 | $9,186,170 |
| full (leaky, comparison only) | 0.746 | 0.971 | 0.762 | 0.966 | 5,078 | $649,138,742 | $6,323,046,615 | $9,186,170 |

Accuracy is not reported: with extreme class imbalance it is uninformative.

## Explainability
Global SHAP importance: `docs/figures/shap_global_importance.png`. Each alert stores its top 3 SHAP reasons in `fact_alerts`.
SHAP shows what drove the score, not why fraud happened.

## Segment analysis
See `segment_metrics` (for the headline `strict` model across type, amount band, and time of day):
- **Transaction type:** Fraud only occurs in `TRANSFER` (2,003 test frauds; recall 1.000, precision 0.025) and `CASH_OUT` (2,003 test frauds; recall 0.715, precision 0.055) — `CASH_OUT` accounts for all missed frauds.
- **Amount band:** Highest recall on `>1M` (1.000, precision 0.071) and `<1k` (0.926, precision 0.084); lowest recall on `1k-10k` and `10k-100k` (0.721).
- **Time of day:** Strongest at `night 00-05` (recall 1.000, precision 0.324); weakest recall in `afternoon 12-17` (0.725) and lowest precision in `evening 18-23` (0.018).
This is **not** a protected-attribute fairness test because the dataset has no such fields.

## Limitations and risks
- Synthetic data. Balance-derived features leak the outcome in PaySim, so the `full` results are inflated and must not be presented as performance.
- Threshold depends on the assumed cost ratio, which is invented here.
- No drift monitoring, no human-in-the-loop measurement.
- Only load `model.joblib` files produced by your own training runs; never deserialise untrusted LightGBM/joblib model files.

## Monitoring plan (proposed, not implemented)
Track alert volume, precision on reviewed alerts, score distribution drift, and cost per period; retrain on a schedule
and whenever drift or precision degrades beyond agreed limits.
