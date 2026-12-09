"""
Filter components for the dashboard sidebar.
"""

import streamlit as st
import pandas as pd
from typing import Tuple, Dict, Any


def render_filters(users_df: pd.DataFrame, transactions_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Render sidebar filters and return filtered dataframes + filter state."""

    st.sidebar.markdown("### 🔍 Filters")

    # Date range filter
    min_date = users_df['signup_date'].min()
    max_date = users_df['signup_date'].max()

    date_range = st.sidebar.date_input(
        "Signup Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    # Acquisition channel filter
    channels = ['All'] + sorted(users_df['acquisition_channel'].unique().tolist())
    selected_channel = st.sidebar.selectbox("Acquisition Channel", channels)

    # Plan/Tier filter
    plans = ['All'] + sorted(users_df['plan'].unique().tolist())
    selected_plan = st.sidebar.selectbox("Subscription Plan", plans)

    # Region filter
    regions = ['All'] + sorted(users_df['region'].unique().tolist())
    selected_region = st.sidebar.selectbox("Region", regions)

    # Cohort granularity
    cohort_granularity = st.sidebar.radio(
        "Cohort Granularity",
        ["Weekly", "Monthly"],
        horizontal=True
    )

    # Apply filters
    filtered_users = users_df.copy()
    filtered_transactions = transactions_df.copy()

    if len(date_range) == 2:
        start_date, end_date = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        filtered_users = filtered_users[
            (filtered_users['signup_date'] >= start_date) &
            (filtered_users['signup_date'] <= end_date)
        ]
        filtered_transactions = filtered_transactions[
            filtered_transactions['user_id'].isin(filtered_users['user_id'])
        ]

    if selected_channel != 'All':
        filtered_users = filtered_users[filtered_users['acquisition_channel'] == selected_channel]
        filtered_transactions = filtered_transactions[
            filtered_transactions['user_id'].isin(filtered_users['user_id'])
        ]

    if selected_plan != 'All':
        filtered_users = filtered_users[filtered_users['plan'] == selected_plan]
        filtered_transactions = filtered_transactions[
            filtered_transactions['user_id'].isin(filtered_users['user_id'])
        ]

    if selected_region != 'All':
        filtered_users = filtered_users[filtered_users['region'] == selected_region]
        filtered_transactions = filtered_transactions[
            filtered_transactions['user_id'].isin(filtered_users['user_id'])
        ]

    filter_state = {
        'date_range': date_range,
        'channel': selected_channel,
        'plan': selected_plan,
        'region': selected_region,
        'cohort_granularity': cohort_granularity,
        'n_users': len(filtered_users),
        'n_transactions': len(filtered_transactions)
    }

    # Show filter summary
    st.sidebar.markdown("---")
    st.sidebar.caption(f"👥 {filter_state['n_users']:,} users | 💳 {filter_state['n_transactions']:,} transactions")

    return filtered_users, filtered_transactions, filter_state