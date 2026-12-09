# Cohort Retention & LTV Dashboard

**Portfolio Project** — End-to-end cohort analysis and lifetime value dashboard for subscription/fintech products.

## What This Demonstrates
- Cohort retention curves (weekly/monthly)
- LTV prediction by cohort and segment
- CAC payback period visualization
- Interactive filtering by acquisition channel, plan, region
- Production-ready code structure with tests

## Stack
- **Frontend:** Streamlit
- **Data:** Python (pandas, numpy), SQL (PostgreSQL/DuckDB)
- **Deploy:** Streamlit Cloud, Render, or Railway
- **CI/CD:** GitHub Actions

## Quick Start

```bash
# Clone and setup
git clone <your-fork-url>
cd 01-cohort-retention-ltv-dashboard

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run locally
streamlit run app/main.py
```

## Project Structure
```
01-cohort-retention-ltv-dashboard/
├── app/
│   ├── main.py                 # Streamlit entry point
│   ├── components/
│   │   ├── retention_heatmap.py
│   │   ├── ltv_chart.py
│   │   ├── cac_payback.py
│   │   └── filters.py
│   └── utils/
│       ├── data_loader.py
│       ├── cohort_calculations.py
│       └── ltv_model.py
├── data/
│   ├── sample_transactions.csv # Synthetic sample data
│   └── sample_users.csv
├── sql/
│   ├── cohort_retention.sql
│   ├── ltv_calculation.sql
│   └── cac_payback.sql
├── tests/
│   ├── test_cohort_calculations.py
│   └── test_ltv_model.py
├── .github/workflows/
│   └── ci.yml
├── requirements.txt
├── Dockerfile
├── .streamlit/config.toml
└── README.md
```

## Key Metrics Implemented
| Metric | Description |
|--------|-------------|
| **Retention Rate** | % of cohort active in each subsequent period |
| **LTV (Simple)** | ARPU × (1 / Churn Rate) |
| **LTV (Predictive)** | BG/NBD + Gamma-Gamma model |
| **CAC Payback** | Months to recover CAC from gross margin |
| **Net Revenue Retention** | Expansion - Contraction - Churn |

## Sample Data
Generates synthetic fintech data:
- 50,000 users across 6 acquisition channels
- 12 months of transaction history
- 3 subscription tiers (Basic, Pro, Enterprise)
- Churn patterns by segment

## Customization for Your Portfolio
1. Replace sample data with your domain (telco, fintech, SaaS)
2. Add your MTN/MoMo context in `app/components/narrative.py`
3. Customize color scheme in `.streamlit/config.toml`
4. Write a case study blog post linking to deployed demo

## Deploy to Streamlit Cloud
1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo, set `app/main.py` as entry point
4. Add secrets for database connections if needed

## License
MIT — Free to use, modify, and showcase in your portfolio.