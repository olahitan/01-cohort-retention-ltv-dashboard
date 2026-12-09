"""
Retention heatmap visualization component.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any


def render_retention_heatmap(cohort_data: pd.DataFrame, filter_state: Dict[str, Any]) -> None:
    """Render cohort retention heatmap and curves."""

    if cohort_data.empty:
        st.warning("No data available for selected filters.")
        return

    # Metrics row
    col1, col2, col3, col4 = st.columns(4)

    latest_cohort = cohort_data['cohort'].max()
    latest_retention = cohort_data[cohort_data['cohort'] == latest_cohort]['period_1_retention'].values
    avg_retention = cohort_data['period_1_retention'].mean()

    with col1:
        st.metric("Avg Period-1 Retention", f"{avg_retention:.1%}")
    with col2:
        st.metric("Latest Cohort Retention", f"{latest_retention[0]:.1%}" if len(latest_retention) > 0 else "N/A")
    with col3:
        st.metric("Cohorts Analyzed", f"{cohort_data['cohort'].nunique()}")
    with col4:
        st.metric("Total Users", f"{filter_state['n_users']:,}")

    st.markdown("---")

    # Retention Heatmap
    st.subheader("🔥 Retention Heatmap")

    # Pivot for heatmap
    heatmap_data = cohort_data.pivot_table(
        index='cohort',
        columns='period',
        values='retention_rate',
        aggfunc='mean'
    ).fillna(0)

    # Format cohort labels
    heatmap_data.index = heatmap_data.index.strftime('%Y-%m-%d')

    fig = px.imshow(
        heatmap_data.values,
        labels=dict(x="Periods Since Signup", y="Cohort", color="Retention Rate"),
        x=[f"Period {int(c)}" for c in heatmap_data.columns],
        y=heatmap_data.index,
        color_continuous_scale="RdYlGn",
        aspect="auto",
        text_auto=".1%"
    )

    fig.update_layout(
        height=500,
        xaxis_title="Periods Since Signup",
        yaxis_title="Cohort",
        coloraxis_colorbar=dict(title="Retention %")
    )

    st.plotly_chart(fig, use_container_width=True)

    # Retention Curves
    st.subheader("📈 Retention Curves by Cohort")

    # Line chart of retention over time
    curve_data = cohort_data.pivot_table(
        index='period',
        columns='cohort',
        values='retention_rate'
    ).fillna(0)

    fig_curves = go.Figure()

    for cohort in curve_data.columns:
        fig_curves.add_trace(go.Scatter(
            x=curve_data.index,
            y=curve_data[cohort],
            mode='lines+markers',
            name=cohort.strftime('%Y-%m-%d'),
            line=dict(width=2),
            marker=dict(size=6)
        ))

    fig_curves.update_layout(
        title="Retention Curves Across Cohorts",
        xaxis_title="Periods Since Signup",
        yaxis_title="Retention Rate",
        yaxis=dict(tickformat=".0%"),
        height=450,
        hovermode='x unified',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )

    st.plotly_chart(fig_curves, use_container_width=True)

    # Cohort size table
    st.subheader("📊 Cohort Sizes & Retention Table")

    summary = cohort_data.groupby('cohort').agg(
        cohort_size=('cohort_size', 'first'),
        period_1_retention=('period_1_retention', 'first'),
        period_2_retention=('period_2_retention', 'first'),
        period_3_retention=('period_3_retention', 'first')
    ).reset_index()

    summary['cohort'] = summary['cohort'].dt.strftime('%Y-%m-%d')
    summary.columns = ['Cohort', 'Size', 'Period 1', 'Period 2', 'Period 3']

    for col in ['Period 1', 'Period 2', 'Period 3']:
        summary[col] = summary[col].apply(lambda x: f"{x:.1%}")

    st.dataframe(summary, use_container_width=True, hide_index=True)