"""
CAC Payback visualization component.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any


def render_cac_payback(users_df: pd.DataFrame, transactions_df: pd.DataFrame, filter_state: Dict[str, Any]) -> None:
    """Render CAC payback analysis."""

    st.subheader("💰 CAC Payback Analysis")

    # CAC Inputs (in real app, these would come from marketing data)
    st.markdown("#### CAC Assumptions")
    cac_col1, cac_col2, cac_col3 = st.columns(3)

    with cac_col1:
        cac_per_channel = st.number_input("Blended CAC ($)", value=45, min_value=1, step=5)
    with cac_col2:
        gross_margin = st.slider("Gross Margin (%)", 0, 100, 70) / 100
    with cac_col3:
        discount_rate = st.slider("Monthly Discount Rate (%)", 0, 20, 10) / 100 / 12

    # Calculate monthly revenue per user
    transactions_df['month'] = transactions_df['transaction_date'].dt.to_period('M')
    monthly_revenue = transactions_df.groupby(['user_id', 'month'])['amount'].sum().reset_index()
    user_monthly = monthly_revenue.groupby('user_id')['amount'].mean().reset_index()
    user_monthly.columns = ['user_id', 'avg_monthly_revenue']

    users_with_rev = users_df.merge(user_monthly, on='user_id', how='left')
    users_with_rev['avg_monthly_revenue'] = users_with_rev['avg_monthly_revenue'].fillna(0)
    users_with_rev['monthly_gross_profit'] = users_with_rev['avg_monthly_revenue'] * gross_margin

    # Payback calculation
    users_with_rev['payback_months'] = cac_per_channel / users_with_rev['monthly_gross_profit']
    users_with_rev['payback_months'] = users_with_rev['payback_months'].replace([float('inf'), -float('inf')], None)

    # Metrics
    col1, col2, col3, col4 = st.columns(4)

    valid_payback = users_with_rev['payback_months'].dropna()
    median_payback = valid_payback.median() if len(valid_payback) > 0 else 0
    pct_paid_back_12m = (valid_payback <= 12).mean() * 100 if len(valid_payback) > 0 else 0
    avg_monthly_gp = users_with_rev['monthly_gross_profit'].mean()

    with col1:
        st.metric("Median Payback", f"{median_payback:.1f} months" if median_payback else "Never")
    with col2:
        st.metric("% Payback ≤ 12mo", f"{pct_paid_back_12m:.0f}%")
    with col3:
        st.metric("Avg Monthly Gross Profit", f"${avg_monthly_gp:.2f}")
    with col4:
        st.metric("Blended CAC", f"${cac_per_channel}")

    st.markdown("---")

    # Payback by Segment
    st.subheader("📊 Payback Period by Segment")

    segment_col = st.selectbox(
        "Segment by",
        ["acquisition_channel", "plan", "region"],
        format_func=lambda x: x.replace('_', ' ').title(),
        key="cac_segment"
    )

    segment_payback = users_with_rev.groupby(segment_col).agg(
        median_payback=('payback_months', 'median'),
        avg_monthly_gp=('monthly_gross_profit', 'mean'),
        user_count=('user_id', 'count')
    ).reset_index().sort_values('median_payback')

    fig_payback = px.bar(
        segment_payback,
        x='median_payback',
        y=segment_col,
        orientation='h',
        title=f"Median Payback Period by {segment_col.replace('_', ' ').title()}",
        labels={'median_payback': 'Median Payback (months)', segment_col: segment_col.replace('_', ' ').title()},
        text='median_payback',
        color='median_payback',
        color_continuous_scale='RdYlGn_r'
    )
    fig_payback.update_traces(texttemplate='%{text:.1f}mo', textposition='outside')
    fig_payback.update_layout(height=400, coloraxis_showscale=False)
    st.plotly_chart(fig_payback, use_container_width=True)

    # Payback Distribution
    st.subheader("📈 Payback Distribution")

    fig_dist = px.histogram(
        users_with_rev.dropna(subset=['payback_months']),
        x='payback_months',
        nbins=30,
        title="Payback Period Distribution",
        labels={'payback_months': 'Payback Period (months)', 'count': 'Number of Users'}
    )
    fig_dist.add_vline(x=median_payback, line_dash="dash", line_color="red",
                       annotation_text=f"Median: {median_payback:.1f}mo")
    fig_dist.add_vline(x=12, line_dash="dot", line_color="orange",
                       annotation_text="12-month threshold")
    st.plotly_chart(fig_dist, use_container_width=True)

    # Cumulative payback curve
    st.subheader("📉 Cumulative Payback Curve")

    sorted_payback = valid_payback.sort_values()
    cumulative_pct = (sorted_payback.rank() / len(sorted_payback)) * 100

    fig_cum = go.Figure()
    fig_cum.add_trace(go.Scatter(
        x=sorted_payback,
        y=cumulative_pct,
        mode='lines',
        fill='tozeroy',
        line=dict(color='#0066CC', width=2),
        name='Cumulative %'
    ))
    fig_cum.add_vline(x=12, line_dash="dot", line_color="orange",
                      annotation_text="12 months")
    fig_cum.update_layout(
        title="Cumulative % of Users Reached Payback",
        xaxis_title="Payback Period (months)",
        yaxis_title="Cumulative % of Users",
        height=400
    )
    st.plotly_chart(fig_cum, use_container_width=True)

    # Channel-level unit economics table
    st.subheader("📋 Unit Economics by Channel")

    unit_econ = users_with_rev.groupby('acquisition_channel').agg(
        users=('user_id', 'count'),
        cac=('payback_months', lambda x: cac_per_channel),
        avg_monthly_rev=('avg_monthly_revenue', 'mean'),
        avg_monthly_gp=('monthly_gross_profit', 'mean'),
        median_payback=('payback_months', 'median'),
        pct_12m=('payback_months', lambda x: (x.dropna() <= 12).mean() * 100)
    ).reset_index().round(2)

    unit_econ.columns = ['Channel', 'Users', 'CAC ($)', 'Avg Monthly Rev ($)',
                         'Avg Monthly GP ($)', 'Median Payback (mo)', '% ≤12mo']

    st.dataframe(unit_econ, use_container_width=True, hide_index=True)