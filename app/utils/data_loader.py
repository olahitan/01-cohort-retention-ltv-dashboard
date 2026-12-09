"""
Data loading and sample data generation utilities.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple


def load_data(users_path: Path, transactions_path: Path) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load users and transactions from CSV files."""
    users_df = pd.read_csv(users_path, parse_dates=['signup_date'])
    transactions_df = pd.read_csv(transactions_path, parse_dates=['transaction_date'])
    return users_df, transactions_df


def generate_sample_data(n_users: int = 50000, n_months: int = 12, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Generate synthetic fintech user and transaction data for demo purposes."""

    np.random.seed(seed)

    # User attributes
    channels = ['Organic', 'Paid Social', 'Referral', 'Email', 'Display', 'Affiliate']
    plans = ['Basic', 'Pro', 'Enterprise']
    regions = ['North', 'South', 'East', 'West', 'Central']

    # Channel weights (some channels bring better users)
    channel_weights = [0.25, 0.20, 0.15, 0.15, 0.15, 0.10]
    plan_weights = [0.50, 0.35, 0.15]
    region_weights = [0.20, 0.20, 0.20, 0.20, 0.20]

    # Generate users
    user_ids = np.arange(1, n_users + 1)
    signup_dates = pd.date_range(
        start='2023-01-01',
        end='2023-12-31',
        periods=n_users
    )
    np.random.shuffle(signup_dates)

    users_df = pd.DataFrame({
        'user_id': user_ids,
        'signup_date': signup_dates,
        'acquisition_channel': np.random.choice(channels, n_users, p=channel_weights),
        'plan': np.random.choice(plans, n_users, p=plan_weights),
        'region': np.random.choice(regions, n_users, p=region_weights),
        'age': np.random.normal(35, 10, n_users).astype(int).clip(18, 70),
        'is_active': True
    })

    # Generate transactions
    transactions_list = []

    for _, user in users_df.iterrows():
        user_id = user['user_id']
        plan = user['plan']
        channel = user['acquisition_channel']
        signup = user['signup_date']

        # Base transaction frequency and value by plan
        plan_params = {
            'Basic': {'freq': 0.8, 'value': 25, 'churn_risk': 0.15},
            'Pro': {'freq': 1.5, 'value': 75, 'churn_risk': 0.08},
            'Enterprise': {'freq': 3.0, 'value': 250, 'churn_risk': 0.03}
        }

        # Channel quality modifier
        channel_mod = {
            'Organic': 1.2, 'Referral': 1.3, 'Email': 1.1,
            'Paid Social': 0.9, 'Display': 0.8, 'Affiliate': 0.85
        }[channel]

        freq = plan_params[plan]['freq'] * channel_mod
        base_value = plan_params[plan]['value'] * channel_mod
        churn_prob = plan_params[plan]['churn_risk'] / channel_mod

        # Generate monthly transactions
        current_date = signup
        end_date = signup + pd.DateOffset(months=n_months)
        max_date = pd.Timestamp('2024-12-31')

        while current_date < min(end_date, max_date):
            # Churn check
            if np.random.random() < churn_prob:
                break

            # Number of transactions this month (Poisson)
            n_txns = max(1, np.random.poisson(freq))

            for _ in range(n_txns):
                txn_date = current_date + pd.DateOffset(days=np.random.randint(0, 28))
                if txn_date > max_date:
                    break

                # Transaction value (log-normal)
                value = np.random.lognormal(np.log(base_value), 0.4)
                value = round(value, 2)

                transactions_list.append({
                    'user_id': user_id,
                    'transaction_date': txn_date,
                    'amount': value,
                    'transaction_type': np.random.choice(['subscription', 'addon', 'usage'], p=[0.7, 0.2, 0.1])
                })

            current_date += pd.DateOffset(months=1)

    transactions_df = pd.DataFrame(transactions_list)

    return users_df, transactions_df


def get_cohort_label(date: pd.Timestamp, granularity: str = 'Monthly') -> pd.Timestamp:
    """Get cohort label for a given date."""
    if granularity == 'Weekly':
        return date.to_period('W').start_time
    else:
        return date.to_period('M').start_time