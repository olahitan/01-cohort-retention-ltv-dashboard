"""
LTV calculation utilities using BG/NBD + Gamma-Gamma model.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from lifetimes import BetaGeoFitter, GammaGammaFitter
from lifetimes.utils import summary_data_from_transaction_data


def calculate_ltv(
    users_df: pd.DataFrame,
    transactions_df: pd.DataFrame,
    prediction_period: int = 12,  # months
    discount_rate: float = 0.10,  # annual
    gross_margin: float = 0.70
) -> pd.DataFrame:
    """
    Calculate predicted LTV using BG/NBD + Gamma-Gamma model.

    Returns DataFrame with LTV predictions per user.
    """

    # Prepare summary data for lifetimes
    # Need: frequency, recency, T (age), monetary_value
    summary = summary_data_from_transaction_data(
        transactions_df,
        customer_id_col='user_id',
        datetime_col='transaction_date',
        monetary_value_col='amount',
        observation_period_end=transactions_df['transaction_date'].max()
    )

    # Merge with user data
    summary = summary.reset_index().merge(
        users_df[['user_id', 'signup_date', 'acquisition_channel', 'plan', 'region']],
        on='user_id',
        how='left'
    )

    # Filter users with at least 1 repeat transaction for Gamma-Gamma
    repeat_customers = summary[summary['frequency'] > 0].copy()

    if len(repeat_customers) < 10:
        # Fallback: simple LTV calculation
        return _simple_ltv_calculation(users_df, transactions_df, gross_margin)

    # Fit BG/NBD model
    bgf = BetaGeoFitter(penalizer_coef=0.1)
    bgf.fit(repeat_customers['frequency'], repeat_customers['recency'], repeat_customers['T'])

    # Fit Gamma-Gamma model
    ggf = GammaGammaFitter(penalizer_coef=0.1)
    ggf.fit(repeat_customers['frequency'], repeat_customers['monetary_value'])

    # Predict for all users
    all_summary = summary.copy()

    # Predict expected transactions in prediction period
    all_summary['predicted_transactions'] = bgf.conditional_expected_number_of_purchases_up_to_time(
        prediction_period * 30,  # convert to days
        all_summary['frequency'],
        all_summary['recency'],
        all_summary['T']
    )

    # Predict expected average order value
    # For users with no repeat transactions, use overall mean
    mean_monetary = repeat_customers['monetary_value'].mean()
    all_summary['predicted_aov'] = np.where(
        all_summary['frequency'] > 0,
        ggf.conditional_expected_average_profit(
            all_summary['frequency'],
            all_summary['monetary_value']
        ),
        mean_monetary
    )

    # Calculate LTV
    # LTV = Predicted Transactions * Predicted AOV * Gross Margin * Discount Factor
    monthly_discount = (1 + discount_rate) ** (1/12) - 1
    discount_factor = sum(1 / (1 + monthly_discount) ** t for t in range(1, prediction_period + 1))

    all_summary['predicted_ltv'] = (
        all_summary['predicted_transactions'] *
        all_summary['predicted_aov'] *
        gross_margin *
        discount_factor
    )

    # Add cohort info
    all_summary['cohort'] = all_summary['signup_date'].dt.to_period('M').dt.start_time

    # Add model parameters for transparency
    all_summary['bg_nbd_params'] = str({
        'r': float(bgf.params_['r']),
        'alpha': float(bgf.params_['alpha']),
        'a': float(bgf.params_['a']),
        'b': float(bgf.params_['b'])
    })
    all_summary['ggf_params'] = str({
        'p': float(ggf.params_['p']),
        'q': float(ggf.params_['q']),
        'v': float(ggf.params_['v'])
    })

    return all_summary[[
        'user_id', 'cohort', 'acquisition_channel', 'plan', 'region',
        'frequency', 'recency', 'T', 'monetary_value',
        'predicted_transactions', 'predicted_aov', 'predicted_ltv',
        'bg_nbd_params', 'ggf_params'
    ]]


def _simple_ltv_calculation(
    users_df: pd.DataFrame,
    transactions_df: pd.DataFrame,
    gross_margin: float = 0.70
) -> pd.DataFrame:
    """Fallback simple LTV calculation when insufficient data for BG/NBD."""

    # Monthly revenue per user
    transactions_df['month'] = transactions_df['transaction_date'].dt.to_period('M')
    monthly_rev = transactions_df.groupby(['user_id', 'month'])['amount'].sum().reset_index()
    avg_monthly = monthly_rev.groupby('user_id')['amount'].mean().reset_index()
    avg_monthly.columns = ['user_id', 'avg_monthly_revenue']

    # Merge with users
    result = users_df.merge(avg_monthly, on='user_id', how='left')
    result['avg_monthly_revenue'] = result['avg_monthly_revenue'].fillna(0)

    # Simple churn estimation
    user_lifespan = transactions_df.groupby('user_id')['month'].agg(['min', 'max']).reset_index()
    user_lifespan['lifespan_months'] = (user_lifespan['max'] - user_lifespan['min']).apply(lambda x: x.n)
    user_lifespan = user_lifespan[['user_id', 'lifespan_months']]

    result = result.merge(user_lifespan, on='user_id', how='left')
    result['lifespan_months'] = result['lifespan_months'].fillna(1).clip(lower=1)

    # Estimate monthly churn rate
    result['monthly_churn'] = 1 / result['lifespan_months'].clip(lower=1)
    result['monthly_churn'] = result['monthly_churn'].clip(upper=0.5)

    # Simple LTV = Monthly Revenue * Gross Margin / Monthly Churn
    result['predicted_ltv'] = (
        result['avg_monthly_revenue'] * gross_margin / result['monthly_churn']
    ).replace([np.inf, -np.inf], 0).fillna(0)

    result['cohort'] = result['signup_date'].dt.to_period('M').dt.start_time
    result['predicted_transactions'] = result['lifespan_months']
    result['predicted_aov'] = result['avg_monthly_revenue']

    return result[[
        'user_id', 'cohort', 'acquisition_channel', 'plan', 'region',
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