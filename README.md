# E-Commerce Sales & Business Intelligence Dashboard

An end-to-end, production-grade **E-Commerce Sales & Business Intelligence (BI) Platform** built with **Python, Pandas, NumPy, PostgreSQL, SQLAlchemy, Plotly, and Streamlit**.  
It provides an automated ETL pipeline (synthetic messy dataset generation, vectorized cleaning, schema & invariant validation, idempotent PostgreSQL loading), a parameterized SQL analytics layer (including window-function MoM growth and RFM customer segmentation), and an interactive executive Streamlit dashboard.

---

## Business Problem Statement

Fast-growing e-commerce businesses collect high-volume transactional data across multiple regions, product lines, and payment channels, but raw order logs frequently contain duplicates, malformed dates, inconsistent labels, missing cost data, and promotional discount anomalies. Without a reliable ETL pipeline and centralized analytical warehouse, leadership lacks real-time visibility into true net revenue, margin erosion from discounting, regional unit economics, and customer retention health.

## Project Objectives

1. **Automate Data Quality & Financial Feature Engineering:** Clean raw transactional logs with Pandas/NumPy, impute missing costs using category-level ratios, remediate invalid discounts, and produce a verifiable JSON cleaning audit report.
2. **Centralize Cleaned Data in PostgreSQL:** Store validated transactions in an indexed PostgreSQL schema (`ecommerce_orders`) with an analytical view (`vw_monthly_performance`) and idempotent upsert loading.
3. **Power All Metrics via Live Parameterized SQL:** Compute KPIs, Month-over-Month (MoM) growth, RFM customer segmentation, and margin analytics directly inside PostgreSQL—never hardcoding business figures.
4. **Deliver an Interactive Executive BI UI:** Enable stakeholders to slice 24 months of transactions dynamically by date range, region, category, and payment method with responsive Plotly visualizations and CSV export.

---

## Architecture Diagram

```mermaid
flowchart LR
    A["Raw CSV / Synthetic Generator<br/>(src/data/generator.py)"] --> B["Pandas & NumPy Cleaner<br/>(src/data/cleaner.py)"]
    B --> C["Schema & Business Validator<br/>(src/data/validator.py)"]
    C -->|Audit JSON + Clean CSV| D["data/processed/"]
    C -->|psycopg2 execute_values Upsert| E[("PostgreSQL 19<br/>ecommerce_orders &<br/>vw_monthly_performance")]
    E -->|SQLAlchemy Pooled Engine| F["Parameterized SQL Service<br/>(src/queries/analytics_queries.py)"]
    F -->|Cached Query Slices| G["Plotly Chart Builders<br/>(src/dashboard/charts.py)"]
    F -->|Executive Metrics| H["KPI Cards & Filters<br/>(src/dashboard/kpis.py, filters.py)"]
    G --> I["Streamlit BI Dashboard<br/>(app.py)"]
    H --> I
```

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Language** | Python 3.11+ |
| **Data Engineering & Cleaning** | Pandas, NumPy |
| **Database & Storage** | PostgreSQL 19, `psycopg2-binary`, SQLAlchemy 2.0 (Connection Pooling) |
| **SQL Analytics** | PostgreSQL Window Functions (`LAG`, `NTILE`, `OVER`), CTEs, Parameterized `text()` Queries |
| **Visualization** | Plotly (`graph_objects`, `express`, `make_subplots`) |
| **Frontend / Dashboard** | Streamlit (`st.cache_resource`, `st.cache_data`, Custom CSS) |
| **Configuration & Secrets** | `python-dotenv`, `.env` (excluded from Git) |
| **Testing** | `pytest`, `streamlit.testing.v1.AppTest` |

---

## Key Features

- **5 SQL-Driven Executive KPI Cards:** Total Revenue (with unit volume), Total Profit (with margin %), Total Orders, Average Order Value (AOV), and Total Customers (with orders/customer).
- **7+ Interactive Plotly Visualizations:**
  - **Monthly Revenue & Profit Trends** with Orders bar overlay and MoM growth tooltips
  - **Category-Wise Revenue & Profit** grouped comparison + **Category & Sub-Category Treemap**
  - **Regional Sales Performance** (Revenue, Profit, AOV, and Profit Margin %)
  - **Top 10 Products** with live **Revenue vs. Profit** ranking toggle
  - **Customer RFM Segmentation** (`Champions`, `Loyal Customers`, `Potential Loyalists`, `At Risk High-Value`, `Needs Attention`)
  - **Discount Band vs. Profit Margin Heatmap** across product categories
  - **Payment Method Breakdown** donut chart with AOV and revenue share
- **Dynamic Multi-Dimensional Filtering:** Order date range, region, product category, and payment method with one-click filter reset.
- **Data Explorer & Pipeline Audit Tab:** Inspect filtered order records directly from PostgreSQL, export filtered slices to CSV, and review ETL cleaning retention metrics.
- **Resilience & UX:** Loading spinners, empty-slice placeholder states, custom domain exceptions (`DatabaseConnectionError`, `QueryExecutionError`, `DataValidationError`), and database retry controls.

---

## Project Folder Structure

```text
E-Commerce Sales & Business Intelligence Dashboard/
├── .env.example                    # Template for PostgreSQL & pipeline environment variables
├── .gitignore                      # Excludes .env, caches, generated CSV/JSON data, and logs
├── .streamlit/
│   └── config.toml                 # Dark BI theme & Streamlit server settings
├── requirements.txt                # Pinned minimum dependencies
├── README.md
├── app.py                          # Streamlit dashboard entrypoint
├── config/
│   ├── __init__.py
│   └── settings.py                 # Env-driven AppConfig & DatabaseConfig
├── data/
│   ├── raw/                        # Raw / generated source CSVs
│   └── processed/                  # Cleaned CSVs & cleaning_audit_report.json
├── scripts/
│   └── run_etl.py                  # CLI ETL runner (generate/load -> clean -> validate -> PostgreSQL)
├── src/
│   ├── __init__.py
│   ├── exceptions.py               # Domain-specific exception hierarchy
│   ├── logging_config.py           # Structured application logger
│   ├── data/
│   │   ├── __init__.py
│   │   ├── generator.py            # Synthetic messy e-commerce dataset generator
│   │   ├── cleaner.py              # Vectorized Pandas/NumPy cleaning & feature engineering
│   │   ├── validator.py            # Schema, uniqueness, null, and range validation
│   │   └── pipeline.py             # End-to-end ETL orchestration
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py           # Pooled SQLAlchemy DatabaseManager & health checks
│   │   ├── schema.sql              # PostgreSQL DDL (table, constraints, indexes, view)
│   │   └── repository.py           # Schema execution, execute_values upsert, filter metadata
│   ├── queries/
│   │   ├── __init__.py
│   │   ├── analytics.sql           # Reference PostgreSQL BI queries
│   │   └── analytics_queries.py    # Parameterized AnalyticsQueryService & DashboardFilters
│   └── dashboard/
│       ├── __init__.py
│       ├── styles.py               # Responsive dark BI CSS, header banner, empty states
│       ├── filters.py              # Sidebar controls & session state
│       ├── kpis.py                 # KPI formatting & card grid
│       └── charts.py               # Reusable Plotly figure builders
└── tests/
    ├── __init__.py
    ├── test_data_pipeline.py       # Generator, cleaner, validator, ETL pipeline tests
    ├── test_database_and_sql.py    # Schema, parameterization, error handling & live DB tests
    └── test_dashboard_charts.py    # KPI, Plotly figures, and Streamlit AppTest suite
```

---

## Dataset Description & ETL Pipeline

### Synthetic Dataset (`src/data/generator.py`)
If no raw CSV exists, the generator produces **6,000+ base transactional rows** across **2024-01-01 to 2025-12-31**, spanning **27 products**, **5 categories**, **5 global regions**, and **5 payment methods**, with realistic Q4 seasonality and Pareto-distributed repeat customers. To exercise the cleaning pipeline realistically, it injects:
- ~1.5% duplicate `order_id` records
- Inconsistent casing and trailing whitespace in categorical fields
- Missing `payment_method`, `unit_cost`, and `discount_rate` values
- Invalid/non-positive quantities and out-of-range discounts
- Mixed date formats and unparseable date strings

### ETL Cleaning & Validation (`src/data/cleaner.py`, `src/data/validator.py`)
1. **Text Normalization:** Trims whitespace and maps `region`, `category`, and `payment_method` to canonical labels.
2. **Deduplication:** Drops duplicate `order_id` rows while retaining the first valid record.
3. **Date & Numeric Coercion:** Parses mixed date strings (`errors="coerce"`) and removes unparseable dates or non-positive `quantity`/`unit_price` rows.
4. **Imputation & Remediation:** Imputes missing `payment_method` as `"Other"`, missing `unit_cost` using category-level median cost-to-price ratios, and clips `discount_rate` to `[0.0, 0.60]`.
5. **Derived Financial Metrics:** Computes `gross_sales`, `discount_amount`, `revenue`, `total_cost`, `profit`, `profit_margin_pct`, `order_year`, `order_month`, and `order_quarter`.
6. **Validation & Audit:** Enforces zero-null, uniqueness, and range constraints before saving `data/processed/ecommerce_orders_clean.csv` and `data/processed/cleaning_audit_report.json`.

---

## PostgreSQL Schema & SQL Analytics

### Database Objects (`src/database/schema.sql`)
- **`ecommerce_orders` (Table):** Stores cleaned order transactions with `order_id` primary key, `CHECK` constraints (`quantity > 0`, `unit_price > 0`, `unit_cost > 0`, `0 <= discount_rate <= 0.60`, `revenue >= 0`), and 7 analytical indexes (`order_date`, `order_month`, `region`, `category`, `payment_method`, `customer_id`, `product_id`).
- **`vw_monthly_performance` (View):** Pre-aggregated monthly revenue, profit, order volume, customer count, AOV, and profit margin.

### Parameterized SQL Analytics (`src/queries/analytics_queries.py` & `src/queries/analytics.sql`)
- **Monthly Trends:** Uses `LAG(revenue) OVER (ORDER BY order_month)` to compute Month-over-Month revenue growth %.
- **Category & Regional Share:** Uses `SUM(SUM(revenue)) OVER ()` window expressions for revenue share percentages.
- **Customer RFM Segmentation:** Uses multi-step CTEs and `NTILE(4)` window functions on Recency, Frequency, and Monetary value to classify customers into 5 actionable segments.
- **Discount vs. Profitability:** Categorizes orders into 4 discount bands (`0% (Full Price)`, `1% - 10%`, `11% - 20%`, `21%+`) via `CASE` expressions.

---

## Dashboard Screenshots

> Add screenshots of your live local run here when publishing to GitHub (e.g., `docs/screenshots/`):
> - **Executive Overview:** KPI cards, Monthly Revenue & Profit Trend, Category & Regional comparisons, Sub-Category Treemap
> - **Products & Profitability:** Top 10 Products ranking toggle, Discount vs. Profit Margin Heatmap, Payment Method Donut
> - **Customer Segmentation:** RFM Segment Revenue vs. Customer Count & Segment LTV table
> - **Data Explorer & Audit:** Live filtered SQL order table, CSV export, and ETL quality audit metrics

---

## Installation & Environment Configuration

### Prerequisites
- Python **3.11+**
- PostgreSQL **14+** (verified on **PostgreSQL 19.0**)

### 1. Clone & Install Dependencies
```bash
git clone <your-repository-url>
cd "E-Commerce Sales & Business Intelligence Dashboard"
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure PostgreSQL & `.env`
Create a database in PostgreSQL (e.g., `ecommerce_analytics` via pgAdmin 4 or `psql`), then copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Edit `.env` with your local PostgreSQL settings (never commit `.env` to Git):
```ini
PGHOST=localhost
PGPORT=5432
PGDATABASE=ecommerce_analytics
PGUSER=postgres
PGPASSWORD=your_actual_postgres_password
```
### 3. Launch the Streamlit Dashboard

Run the following command from the project root:

```powershell
streamlit run app.py
---

## Execution & Testing Commands

### 1. Run the ETL Pipeline (Generate/Clean -> PostgreSQL)
```bash
python scripts/run_etl.py
```
Optional flags:
- `--csv path/to/orders.csv` — ingest your own raw CSV matching the expected columns
- `--regenerate` — force regeneration of a fresh synthetic raw dataset
- `--append` — upsert without truncating existing rows in `ecommerce_orders`

### 2. Run the Full Test Suite
```bash
pytest tests/ -v
```
All 16 tests cover:
- `tests/test_data_pipeline.py` (5 tests): synthetic generation, cleaning rules, financial formulas, validator, ETL pipeline
- `tests/test_database_and_sql.py` (6 tests): DDL checks, SQL filter parameterization, error wrapping, live PostgreSQL ingestion & SQL analytics
- `tests/test_dashboard_charts.py` (5 tests): KPI formatting, empty-state handling, all 8 Plotly chart builders, and live Streamlit `AppTest` filter reactivity

### 3. Launch the Streamlit Dashboard
```bash
streamlit run app.py
```
Then open `http://localhost:8501` in your browser.

---

## Cloud Deployment (Streamlit Community Cloud & Managed PostgreSQL)

Streamlit Community Cloud provides stateless Python app hosting, so a **managed external PostgreSQL database** (such as **Neon**, **Supabase**, **Render PostgreSQL**, or **Railway**) is required for production storage.

### 1. Provision Managed PostgreSQL & Load Data
1. Create a PostgreSQL database on your cloud provider and copy its connection URI (or host, port, database, user, and password).
2. Run the ETL script once from your local machine targeting the cloud database (SSL is supported via `PGSSLMODE=require` or `?sslmode=require`):
   ```bash
   # PowerShell example:
   $env:DATABASE_URL="postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
   python scripts/run_etl.py
   ```
   `config/settings.py` automatically normalizes `postgres://` and `postgresql://` URIs to `postgresql+psycopg2://`.

### 2. Deploy to Streamlit Community Cloud
1. Push your repository to GitHub (ensure `.env` and `.streamlit/secrets.toml` are never committed).
2. Sign in to [share.streamlit.io](https://share.streamlit.io) and select **New app**:
   - **Repository:** `<your-github-username>/<your-repo-name>`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **Python version:** `3.11` (under **Advanced settings**)
3. Paste your database credentials into **App settings → Secrets** following [.streamlit/secrets.toml.example](.streamlit/secrets.toml.example):
   ```toml
   DATABASE_URL = "postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
   ```
   *(Or configure `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`, and `PGSSLMODE = "require"` individually.)*
4. Click **Deploy**—`config/settings.py` reads environment variables first and seamlessly falls back to `st.secrets` on Streamlit Cloud.

---

## Verified Results & Business Insights (Sample Run)

- **ETL Data Quality Audit:** Ingested **6,090** raw records and retained **5,952** validated records (**97.73%** retention), removing 90 duplicates, 18 invalid dates, and 30 invalid quantities/prices while imputing 72 missing payment methods, 60 missing unit costs, and 119 discount anomalies.
- **Overall Performance (2024-01-01 to 2025-12-31):**
  - **Total Revenue:** `$1,529,359.07` (`10,989` units sold)
  - **Total Profit:** `$673,374.89` (**44.03%** overall profit margin)
  - **Total Orders:** `5,952` | **Average Order Value:** `$256.95` | **Unique Customers:** `1,125`
- **Category Leaders:** **Home & Living** generated the highest revenue (`$473,324.36`, `30.95%` share), followed by **Electronics** (`$418,964.67`, `27.39%` share), whereas **Beauty & Personal Care** delivered the highest profit margin (**56.41%**).
- **Regional Footprint:** **North America** accounted for **36.55%** of revenue (`$558,919.43`, `$263.02` AOV), followed by **Europe** (`$396,834.66`, `25.95%`) and **Asia-Pacific** (`$343,899.95`, `22.49%`).
- **Top Product:** *Espresso Barista Machine* (`PRD-203`) ranked #1 with `$183,558.42` in revenue and `$65,499.93` in profit (`439` units).
- **Customer RFM Concentration:** **Champions** (`325` customers) drove **63.23%** of total revenue (`$967,012.89`, average LTV `$2,975.42`, `11.27` orders/customer), while `58` **At Risk High-Value** customers (`$1,158.37` average LTV, `285.5` days average recency) represent an immediate retention opportunity.
- **Payment Preferences:** **Credit Card** (`$608,558.95`, `2,352` orders) and **Digital Wallet** (`$365,228.73`, highest AOV at `$262.38`) lead checkout volume.

---

## Future Enhancements

- **Automated Scheduling:** Orchestrate daily incremental ETL ingestion using Apache Airflow, Prefect, or GitHub Actions.
- **Normalized Star Schema:** Split `ecommerce_orders` into `dim_customers`, `dim_products`, and `fact_orders` tables as order volume scales beyond millions of rows.
- **Cohort Retention & Churn Modeling:** Add monthly acquisition cohort heatmaps and predictive churn probability scoring via `scikit-learn`.
- **Role-Based Access & Cloud Deployment:** Containerize with `Dockerfile` / `docker-compose.yml` (Streamlit + PostgreSQL) and deploy behind reverse-proxy authentication.
