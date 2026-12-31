# Explainable Fraud Risk Platform (Azure + Power BI)

An end-to-end fraud analytics project: a validated data pipeline, a cost-aware fraud model with
per-alert explanations, an Azure SQL / T-SQL serving layer, and a Power BI dashboard for triage.
Built to show data engineering, ML, BI and responsible-AI documentation in one repository.

## Business problem
A payments team can only investigate so many alerts. Missing a fraud costs its amount; each alert costs
analyst time. The goal is not the highest AUC but the **lowest expected cost**, with alerts a reviewer can understand.

## Architecture
```mermaid
flowchart LR
  A[PaySim CSV<br/>raw] --> B[Ingest + quality checks<br/>Python]
  B --> C[(ADLS Gen2<br/>curated / gold Parquet)]
  B --> R[rejected_rows.csv<br/>quality_report.json]
  C --> D[Star schema build<br/>hashed account IDs]
  D --> E[LightGBM<br/>time-based split]
  E --> F[Threshold by cost<br/>SHAP reasons per alert]
  D --> G[(Azure SQL Database)]
  F --> G
  R --> G
  G --> H[Power BI dashboard]
```

## Repository layout
```
src/frp/        pipeline code (ingest, build_gold, train, evaluate, load_sql, upload_adls, run_all)
sql/            optional strict T-SQL schema + views
dashboard/      Power BI guide (pages, DAX) + your .pbix and screenshots
docs/           architecture, model card, EU AI Act note, Azure setup
tests/          end-to-end smoke test on synthetic data (also runs in CI)
```

## Quick start (local demo, no Azure needed)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt && pip install -e .
python -m frp.run_all --synthetic --rows 60000          # writes to a local SQLite file
pytest -q
```
The synthetic data is a small stand-in for demos and CI. **Do not report its metrics as results.**

## Real run (PaySim + Azure)
1. Download PaySim from Kaggle into `data/raw/` (one CSV). Check the licence/terms on the dataset page.
2. Follow `docs/azure_setup.md` to create the storage account and Azure SQL database.
3. `cp .env.example .env` and fill it in (never commit `.env`).
4. Run the strict (recommended) feature set, then the leaky `full` set once for comparison (see `docs/model_card.md`):
```bash
python -m frp.run_all --feature-set strict --upload
python -m frp.run_all --feature-set full --upload     # comparison only; do NOT present as your headline result
```
   To stay inside a small Azure budget set `MAX_STEP` (keeps fraud prevalence, shrinks rows) and/or `LOAD_SCOPE=test_period`.
5. Open Power BI Desktop and follow `dashboard/README.md`.

## Design decisions worth explaining in an interview
- **Time-based split**, not random: fraud patterns drift and random splits leak future information.
- **Cost-based threshold**: a missed fraud costs its amount, an alert costs `REVIEW_COST`. Change the cost and the threshold moves.
- **No balance columns in the headline model**: the PaySim dataset page says fraud transactions are cancelled, so the four balance columns must not be used for fraud detection. The `strict` set (default) uses only amount, type, hour of day and merchant flag. The `full` set keeps balance-derived features purely to show how much they inflate results.
- **Hashed account IDs** in the gold layer; raw names never reach the database.
- **Segment metrics, not fairness claims**: PaySim has no demographic fields, so this checks performance by type, amount band and time of day only.

## Results
| Feature set | PR-AUC | Precision @ threshold | Recall @ threshold | Alerts | Cost with model | Cost (review none) | Cost (review all, unfeasible) |
|---|---|---|---|---|---|---|---|
| strict / conservative (headline) | 0.229 | 0.060 | 0.736 | 49,325 | $330,222,138 | $6,323,046,615 | $9,186,170 |
| full (leaky, comparison only) | 0.746 | 0.762 | 0.966 | 5,078 | $649,138,742 | $6,323,046,615 | $9,186,170 |

> **Run details:** 6,362,620 rows ingested (0 rejected); time-based split — train 4,463,587 / val 980,416 / test 918,617; 4,006 frauds in test set; `strict` threshold = 0.96 under a 5% analyst-capacity cap (`MAX_ALERT_RATE=0.05`, ROC-AUC = 0.945, 49,325 alerts, all 49,325 explained); `full` threshold = 0.34 (ROC-AUC = 0.971, 5,078 alerts). At `REVIEW_COST=$10` vs ~$1.58M average PaySim fraud, an unconstrained cost-minimiser would review all 918,617 transactions ($9.19M), which is operationally impossible for a human triage team — `MAX_ALERT_RATE=0.05` models realistic review capacity.
>
> **Local Azure emulation:** Storage upload (`azure-storage-blob`) and T-SQL serving (`9` tables + `2` views, `918,617` test-period transactions) were verified locally at $0 using [docker-compose.yml](docker-compose.yml) (Floci AZ + SQL Server 2022). See [docs/azure_setup.md](docs/azure_setup.md).

### Global SHAP Importance (`strict` headline model)
![Global SHAP Importance](docs/figures/shap_global_importance.png)

## Power BI Dashboard
Source project: [v1.pbip](v1.pbip) (with custom theme [dashboard/frp_theme.json](dashboard/frp_theme.json)).

| Executive Overview | Model Performance |
|---|---|
| ![Executive Overview](dashboard/01_overview.png) | ![Model Performance](dashboard/02_model_performance.png) |

| Alert Investigation | Segment Analysis |
|---|---|
| ![Alert Investigation](dashboard/03_alert_investigation.png) | ![Segment Analysis](dashboard/04_segment_analysis.png) |

| Data Quality |
|---|
| ![Data Quality](dashboard/05_data_quality.png) |

## Limitations
- Synthetic data: results will not transfer to real payment traffic.
- No streaming, live monitoring or drift detection; the model card describes a monitoring plan only.
- Alert reasons are SHAP attributions, not causal explanations.

## Licence
MIT (see `LICENSE`). Dataset licence is separate; check Kaggle.
