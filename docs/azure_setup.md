# Azure setup (portal names may differ slightly; follow the current UI)

## Option A — Local zero-cost setup (Floci AZ + SQL Server 2022)
You can test the exact same `azure-storage-blob` upload and T-SQL serving layer locally with $0 cloud spend using [docker-compose.yml](../docker-compose.yml):
- **`floci-az`** emulates Azure Blob Storage / ADLS Gen2 on `http://127.0.0.1:4577`.
- **`sqlserver`** runs real Microsoft SQL Server 2022 (T-SQL) on `127.0.0.1:1433`.

1. Start Docker Desktop, then run `docker compose up -d`.
2. Copy `.env.example` to `.env` and uncomment the local `DATABASE_URL` and `AZURE_STORAGE_CONNECTION_STRING` lines.
   - Inside `.venv`, installing `pymssql` lets you connect via `mssql+pymssql://...` without installing ODBC Driver 18 globally on Windows.
   - If you use ODBC Driver 18 instead, use the `mssql+pyodbc://...&TrustServerCertificate=yes` URL in `.env.example`.
3. Create the database `frpdb` (if it doesn't exist yet), then run `python -m frp.upload_adls` and `python -m frp.load_sql` (or `python -m frp.run_all --feature-set strict --upload`).
   - Optionally run `sql/schema.sql` and `sql/views.sql` first and set `LOAD_MODE=append`.
   - **Verified limitations on full 6.36M-row PaySim:**
     - Floci AZ (`0.20.0`, `hybrid` mode) stores blobs base64-encoded inside a single `/app/data/blob.json` file; curated reports and small/medium gold files (e.g. `fact_alerts.parquet` at 1.1 MB) round-trip cleanly, whereas 300+ MB Parquet blobs (`transactions.parquet`, `fact_transactions.parquet`) can bloat RAM/disk.
     - For `fact_transactions` (918k test-period rows), SQL Server's `bcp` loads ~65k rows/s (14s) vs `pandas.to_sql` via `pymssql`.
     - `dim_account` has 9.07M rows on full PaySim (Power BI doesn't require it; see `dashboard/README.md`).
4. In Power BI Desktop, connect via **SQL Server** to `127.0.0.1,1433` / database `frpdb` (**Import** mode).

## Option B — Live Azure cloud setup

## 0. Account and budget
1. Sign up for **Azure for Students** with a personal Microsoft account and verify student status.
   It provides $100 credit (valid 12 months) with no credit card; services stop when credit runs out.
2. In **Cost Management > Budgets**, add a budget with email alerts at 50% and 80%.
3. Put everything in ONE resource group (e.g. `rg-frp`) so you can delete it all at the end.

## 1. Storage (ADLS Gen2)
- Create a Storage account in a nearby region (e.g. North/West Europe) with **Hierarchical namespace** enabled, Standard, LRS.
- Containers `curated` and `gold` are created automatically by `upload_adls.py`.
- Copy the **connection string** (Access keys) into `.env` as `AZURE_STORAGE_CONNECTION_STRING`.

## 2. Azure SQL Database
- Create a SQL server (SQL authentication) and a database. Prefer a **serverless / auto-pause** option or the smallest tier.
  Check whether a free database offer is currently available for your subscription.
- **Networking:** add a firewall rule for your current public IP. Keep "Allow Azure services" off unless needed.
- Put server name, database, user and password into `.env` (`AZURE_SQL_*`).
- Install **ODBC Driver 18 for SQL Server** on your machine (needed by `pyodbc`).

## 3. Run
```bash
python -m frp.run_all --feature-set strict --upload
```
Watch Cost Management after the first load. Loading millions of rows through SQL is slow; use `MAX_STEP` or `LOAD_SCOPE=test_period` if needed.

## 4. Power BI
Connect to the database (Azure SQL Database connector, **Import** mode). See `dashboard/README.md`.

## 5. Clean up
When done and screenshots/recording are captured, delete the resource group (or pause/delete the database).
Never commit `.env`, keys, or connection strings. If a secret ever lands in git history, rotate it.
