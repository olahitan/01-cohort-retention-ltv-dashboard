"""
LTV calculation utilities - Simple model (no external dependencies).
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional


def calculate_ltv(
    users_df: pd.DataFrame,
    transactions_df: pd.DataFrame,
    prediction_period: int = 12,  # months
    discount_rate: float = 0.10,  # annual
    gross_margin: float = 0.70
) -> pd.DataFrame:
    """
    Calculate predicted LTV using simple probabilistic model.

    Returns DataFrame with LTV predictions per user.
    """

    # Monthly revenue per user
    transactions_df = transactions_df.copy()
    transactions_df['month'] = transactions_df['transaction_date'].dt.to_period('M')
    monthly_rev = transactions_df.groupby(['user_id', 'month'])['amount'].sum().reset_index()
    avg_monthly = monthly_rev.groupby('user_id')['amount'].mean().reset_index()
    avg_monthly.columns = ['user_id', 'avg_monthly_revenue']

    # User lifespan (months active)
    user_lifespan = monthly_rev.groupby('user_id')['month'].agg(['min', 'max']).reset_index()
    user_lifespan['lifespan_months'] = (user_lifespan['max'] - user_lifespan['min']).apply(lambda x: x.n)
    user_lifespan = user_lifespan[['user_id', 'lifespan_months']]

    # Merge with users
    result = users_df.merge(avg_monthly, on='user_id', how='left')
    result['avg_monthly_revenue'] = result['avg_monthly_revenue'].fillna(0)
    result = result.merge(user_lifespan, on='user_id', how='left')
    result['lifespan_months'] = result['lifespan_months'].fillna(1).clip(lower=1)

    # Estimate monthly churn rate from lifespan
    result['monthly_churn'] = 1 / result['lifespan_months'].clip(lower=1)
    result['monthly_churn'] = result['monthly_churn'].clip(upper=0.5)

    # Frequency (transactions per month)
    txn_freq = transactions_df.groupby('user_id').size().reset_index(name='frequency')
    result = result.merge(txn_freq, on='user_id', how='left')
    result['frequency'] = result['frequency'].fillna(0)

    # Recency (months since last transaction)
    last_txn = transactions_df.groupby('user_id')['transaction_date'].max().reset_index()
    last_txn.columns = ['user_id', 'last_txn_date']
    result = result.merge(last_txn, on='user_id', how='left')
    max_date = transactions_df['transaction_date'].max()
    result['recency'] = (max_date - result['last_txn_date']).dt.days / 30
    result['recency'] = result['recency'].fillna(result['lifespan_months'])

    # T (age in months)
    result['T'] = (max_date - result['signup_date']).dt.days / 30
    result['T'] = result['T'].clip(lower=1)

    # Monetary value (avg transaction value)
    monetary = transactions_df.groupby('user_id')['amount'].mean().reset_index()
    monetary.columns = ['user_id', 'monetary_value']
    result = result.merge(monetary, on='user_id', how='left')
    result['monetary_value'] = result['monetary_value'].fillna(0)

    # Simple LTV = Monthly Revenue * Gross Margin / Monthly Churn
    result['predicted_ltv'] = (
        result['avg_monthly_revenue'] * gross_margin / result['monthly_churn']
    ).replace([np.inf, -np.inf], 0).fillna(0)

    # Predicted transactions in prediction period
    result['predicted_transactions'] = result['frequency'] * (prediction_period / result['T'].clip(lower=1))

    # Predicted AOV
    result['predicted_aov'] = result['monetary_value']

    # Add cohort info
    result['cohort'] = result['signup_date'].dt.to_period('M').dt.start_time

    return result[[
        'user_id', 'cohort', 'acquisition_channel', 'plan', 'region',
        'frequency', 'recency', 'T', 'monetary_value',
        'predicted_transactions', 'predicted_aov', 'predicted_ltv'
    ]]


def calculate_cohort_ltv(ltv_data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate LTV by cohort."""
    return ltv_data.groupby('cohort').agg(
        avg_ltv=('predicted_ltv', 'mean'),
        median_ltv=('predicted_ltv', 'median'),
        total_ltv=('predicted_ltv', 'sum'),
        user_count=('user_id', 'count')
    ).reset_index()


def calculate_segment_ltv(ltv_data: pd.DataFrame, segment_col: str) -> pd.DataFrame:
    """Aggregate LTV by segment."""
    return ltv_data.groupby(segment_col).agg(
        avg_ltv=('predicted_ltv', 'mean'),
        median_ltv=('predicted_ltv', 'median'),
        total_ltv=('predicted_ltv', 'sum'),
        user_count=('user_id', 'count')
    ).reset_index().sort_values('avg_ltv', ascending=False)