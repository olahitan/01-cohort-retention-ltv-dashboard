"""
LTV chart visualization component.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any


def render_ltv_chart(ltv_data: pd.DataFrame, filter_state: Dict[str, Any]) -> None:
    """Render LTV visualizations."""

    if ltv_data.empty:
        st.warning("No LTV data available for selected filters.")
        return

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    avg_ltv = ltv_data['predicted_ltv'].mean()
    median_ltv = ltv_data['predicted_ltv'].median()
    total_ltv = ltv_data['predicted_ltv'].sum()

    with col1:
        st.metric("Avg Predicted LTV", f"${avg_ltv:,.0f}")
    with col2:
        st.metric("Median LTV", f"${median_ltv:,.0f}")
    with col3:
        st.metric("Total Portfolio LTV", f"${total_ltv:,.0f}")
    with col4:
        st.metric("Users Modeled", f"{len(ltv_data):,}")

    st.markdown("---")

    # LTV Distribution
    st.subheader("📊 LTV Distribution")

    fig_dist = px.histogram(
        ltv_data,
        x='predicted_ltv',
        nbins=50,
        title="Predicted LTV Distribution",
        labels={'predicted_ltv': 'Predicted LTV ($)', 'count': 'Number of Users'}
    )
    fig_dist.add_vline(x=avg_ltv, line_dash="dash", line_color="red",
                       annotation_text=f"Mean: ${avg_ltv:,.0f}")
    fig_dist.add_vline(x=median_ltv, line_dash="dash", line_color="green",
                       annotation_text=f"Median: ${median_ltv:,.0f}")
    st.plotly_chart(fig_dist, use_container_width=True)

    # LTV by Segment
    st.subheader("🎯 LTV by Segment")

    segment_col = st.selectbox(
        "Segment by",
        ["acquisition_channel", "plan", "region"],
        format_func=lambda x: x.replace('_', ' ').title()
    )

    segment_ltv = ltv_data.groupby(segment_col).agg(
        avg_ltv=('predicted_ltv', 'mean'),
        median_ltv=('predicted_ltv', 'median'),
        user_count=('user_id', 'count')
    ).reset_index().sort_values('avg_ltv', ascending=True)

    fig_segment = px.bar(
        segment_ltv,
        x='avg_ltv',
        y=segment_col,
        orientation='h',
        title=f"Average LTV by {segment_col.replace('_', ' ').title()}",
        labels={'avg_ltv': 'Average LTV ($)', segment_col: segment_col.replace('_', ' ').title()},
        text='avg_ltv'
    )
    fig_segment.update_traces(texttemplate='$%{text:,.0f}', textposition='outside')
    fig_segment.update_layout(height=400)
    st.plotly_chart(fig_segment, use_container_width=True)

    # LTV vs Cohort Age
    st.subheader("📈 LTV by Cohort")

    cohort_ltv = ltv_data.groupby('cohort').agg(
        avg_ltv=('predicted_ltv', 'mean'),
        user_count=('user_id', 'count')
    ).reset_index()

    cohort_ltv['cohort_str'] = cohort_ltv['cohort'].dt.strftime('%Y-%m-%d')

    fig_cohort = px.line(
        cohort_ltv,
        x='cohort_str',
        y='avg_ltv',
        markers=True,
        title="Average LTV by Acquisition Cohort",
        labels={'cohort_str': 'Cohort', 'avg_ltv': 'Average LTV ($)'}
    )
    fig_cohort.update_layout(height=400, xaxis_tickangle=-45)
    st.plotly_chart(fig_cohort, use_container_width=True)

    # LTV Model Details
    with st.expander("🔬 Model Details"):
        st.markdown("""
        **Model:** Simple Probabilistic LTV

        - **Formula:** LTV = (Avg Monthly Revenue × Gross Margin) / Monthly Churn Rate
        - **Churn Rate:** Estimated from user lifespan (1 / lifespan_months)
        - **Prediction Horizon:** 12 months
        - **Gross Margin:** 70%

        This model uses observed transaction patterns to estimate customer lifetime value
        without requiring complex Bayesian models. Suitable for early-stage products with
        limited historical data.
        """)

        # Show sample of underlying data
        st.dataframe(ltv_data[['user_id', 'avg_monthly_revenue', 'monthly_churn', 'predicted_ltv']].head(10))