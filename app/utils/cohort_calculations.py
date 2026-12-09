"""
Cohort retention calculation utilities.
"""

import pandas as pd
import numpy as np
from typing import Optional


def calculate_cohort_retention(
    users_df: pd.DataFrame,
    transactions_df: pd.DataFrame,
    granularity: str = 'Monthly',
    max_periods: int = 12
) -> pd.DataFrame:
    """
    Calculate cohort retention rates.

    Returns DataFrame with columns:
    - cohort: cohort start date
    - period: periods since signup (0 = signup period)
    - cohort_size: number of users in cohort
    - active_users: number of active users in period
    - retention_rate: active_users / cohort_size
    """

    # Assign cohort to each user
    users_df = users_df.copy()
    if granularity == 'Weekly':
        users_df['cohort'] = users_df['signup_date'].dt.to_period('W').dt.start_time
    else:
        users_df['cohort'] = users_df['signup_date'].dt.to_period('M').dt.start_time

    # Assign period to each transaction
    transactions_df = transactions_df.copy()
    transactions_df = transactions_df.merge(
        users_df[['user_id', 'cohort', 'signup_date']],
        on='user_id',
        how='left'
    )

    if granularity == 'Weekly':
        transactions_df['period'] = (
            (transactions_df['transaction_date'].dt.to_period('W') - transactions_df['cohort'].dt.to_period('W'))
            .apply(lambda x: x.n)
        )
    else:
        transactions_df['period'] = (
            (transactions_df['transaction_date'].dt.to_period('M') - transactions_df['cohort'].dt.to_period('M'))
            .apply(lambda x: x.n)
        )

    # Keep only periods within range
    transactions_df = transactions_df[
        (transactions_df['period'] >= 0) & (transactions_df['period'] <= max_periods)
    ]

    # Count active users per cohort per period
    active_users = transactions_df.groupby(['cohort', 'period'])['user_id'].nunique().reset_index()
    active_users.columns = ['cohort', 'period', 'active_users']

    # Get cohort sizes
    cohort_sizes = users_df.groupby('cohort')['user_id'].count().reset_index()
    cohort_sizes.columns = ['cohort', 'cohort_size']

    # Merge and calculate retention
    cohort_retention = active_users.merge(cohort_sizes, on='cohort', how='right')
    cohort_retention['active_users'] = cohort_retention['active_users'].fillna(0).astype(int)
    cohort_retention['retention_rate'] = cohort_retention['active_users'] / cohort_retention['cohort_size']

    # Ensure all periods exist for each cohort (fill with 0)
    all_cohorts = cohort_retention['cohort'].unique()
    all_periods = range(0, max_periods + 1)

    full_index = pd.MultiIndex.from_product([all_cohorts, all_periods], names=['cohort', 'period'])
    cohort_retention = cohort_retention.set_index(['cohort', 'period']).reindex(full_index, fill_value=0).reset_index()

    # Re-merge cohort sizes
    cohort_retention = cohort_retention.merge(cohort_sizes, on='cohort', how='left')
    cohort_retention['retention_rate'] = np.where(
        cohort_retention['cohort_size'] > 0,
        cohort_retention['active_users'] / cohort_retention['cohort_size'],
        0
    )

    # Add period-specific retention columns for easy table display
    pivot_retention = cohort_retention.pivot_table(
        index='cohort',
        columns='period',
        values='retention_rate'
    ).fillna(0)

    for period in range(1, min(4, max_periods + 1)):
        if period in pivot_retention.columns:
            cohort_retention[f'period_{period}_retention'] = cohort_retention['cohort'].map(pivot_retention[period])
        else:
            cohort_retention[f'period_{period}_retention'] = 0

    return cohort_retention.sort_values(['cohort', 'period'])


def calculate_retention_curves(cohort_retention: pd.DataFrame) -> pd.DataFrame:
    """Calculate average retention curve across all cohorts."""
    return cohort_retention.groupby('period')['retention_rate'].mean().reset_index()


def calculate_weighted_retention(cohort_retention: pd.DataFrame) -> pd.DataFrame:
    """Calculate retention weighted by cohort size."""
    weighted = cohort_retention.copy()
    weighted['weighted_retention'] = weighted['retention_rate'] * weighted['cohort_size']
    return weighted.groupby('period').apply(
        lambda x: x['weighted_retention'].sum() / x['cohort_size'].sum()
    ).reset_index(name='weighted_retention_rate')