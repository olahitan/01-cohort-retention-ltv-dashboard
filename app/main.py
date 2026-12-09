"""
Cohort Retention & LTV Dashboard — Main Entry Point
Streamlit multi-page dashboard for cohort analysis and lifetime value modeling.
"""

import streamlit as st
import pandas as pd
from pathlib import Path

# Page config
st.set_page_config(
    page_title="Cohort Retention & LTV Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Import components
from app.components.filters import render_filters
from app.components.retention_heatmap import render_retention_heatmap
from app.components.ltv_chart import render_ltv_chart
from app.components.cac_payback import render_cac_payback
from app.utils.data_loader import load_data, generate_sample_data
from app.utils.cohort_calculations import calculate_cohort_retention
from app.utils.ltv_model import calculate_ltv

# Sidebar navigation
st.sidebar.title("📊 Cohort & LTV Dashboard")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigate",
    ["📈 Retention Analysis", "💰 LTV Modeling", "🎯 CAC Payback", "📋 Data Explorer"],
    label_visibility="collapsed"
)

# Load data
@st.cache_data(ttl=3600)
def get_data():
    data_path = Path(__file__).parent.parent.parent / "data"
    users_file = data_path / "sample_users.csv"
    transactions_file = data_path / "sample_transactions.csv"

    if users_file.exists() and transactions_file.exists():
        return load_data(users_file, transactions_file)
    else:
        # Generate sample data on first run
        users, transactions = generate_sample_data(n_users=50000, n_months=12)
        users.to_csv(users_file, index=False)
        transactions.to_csv(transactions_file, index=False)
        return users, transactions

users_df, transactions_df = get_data()

# Apply filters
filtered_users, filtered_transactions, filter_state = render_filters(users_df, transactions_df)

# Calculate cohort metrics
cohort_retention = calculate_cohort_retention(filtered_users, filtered_transactions)
ltv_results = calculate_ltv(filtered_users, filtered_transactions)

# Render pages
if page == "📈 Retention Analysis":
    st.title("📈 Cohort Retention Analysis")
    st.markdown("Track user retention across acquisition cohorts and segments.")
    render_retention_heatmap(cohort_retention, filter_state)

elif page == "💰 LTV Modeling":
    st.title("💰 Lifetime Value Modeling")
    st.markdown("Predict and visualize customer lifetime value by cohort and segment.")
    render_ltv_chart(ltv_results, filter_state)

elif page == "🎯 CAC Payback":
    st.title("🎯 CAC Payback Period")
    st.markdown("Analyze customer acquisition cost recovery timeline.")
    render_cac_payback(filtered_users, filtered_transactions, filter_state)

elif page == "📋 Data Explorer":
    st.title("📋 Data Explorer")
    st.markdown("Explore the underlying user and transaction data.")

    tab1, tab2 = st.tabs(["Users", "Transactions"])
    with tab1:
        st.dataframe(filtered_users.head(100), use_container_width=True)
        st.caption(f"Showing 100 of {len(filtered_users):,} users")
    with tab2:
        st.dataframe(filtered_transactions.head(100), use_container_width=True)
        st.caption(f"Showing 100 of {len(filtered_transactions):,} transactions")

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Built for portfolio** | "
    "[GitHub](https://github.com) | "
    "[LinkedIn](https://linkedin.com)"
)