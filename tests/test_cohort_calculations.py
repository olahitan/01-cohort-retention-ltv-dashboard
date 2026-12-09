"""
Tests for cohort calculations.
"""

import pandas as pd
import numpy as np
import pytest
from app.utils.cohort_calculations import calculate_cohort_retention


@pytest.fixture
def sample_users():
    return pd.DataFrame({
        'user_id': [1, 2, 3, 4, 5],
        'signup_date': pd.to_datetime([
            '2023-01-05', '2023-01-15', '2023-02-10', '2023-02-20', '2023-03-01'
        ])
    })


@pytest.fixture
def sample_transactions():
    return pd.DataFrame({
        'user_id': [1, 1, 2, 3, 3, 4, 5, 5, 5],
        'transaction_date': pd.to_datetime([
            '2023-01-10', '2023-02-10',  # User 1: period 0, 1
            '2023-01-20',                 # User 2: period 0
            '2023-02-15', '2023-03-15',   # User 3: period 0, 1
            '2023-02-25',                 # User 4: period 0
            '2023-03-05', '2023-04-05', '2023-05-05'  # User 5: period 0, 1, 2
        ]),
        'amount': [50, 50, 50, 50, 50, 50, 50, 50, 50]
    })


def test_cohort_retention_basic(sample_users, sample_transactions):
    result = calculate_cohort_retention(sample_users, sample_transactions, granularity='Monthly')

    assert len(result) > 0
    assert 'cohort' in result.columns
    assert 'period' in result.columns
    assert 'retention_rate' in result.columns
    assert 'cohort_size' in result.columns


def test_cohort_sizes(sample_users, sample_transactions):
    result = calculate_cohort_retention(sample_users, sample_transactions, granularity='Monthly')

    # Jan cohort: users 1, 2 (size 2)
    # Feb cohort: users 3, 4 (size 2)
    # Mar cohort: user 5 (size 1)
    cohort_sizes = result.groupby('cohort')['cohort_size'].first()
    assert cohort_sizes.get(pd.Timestamp('2023-01-01'), 0) == 2
    assert cohort_sizes.get(pd.Timestamp('2023-02-01'), 0) == 2
    assert cohort_sizes.get(pd.Timestamp('2023-03-01'), 0) == 1


def test_period_0_retention_always_100(sample_users, sample_transactions):
    result = calculate_cohort_retention(sample_users, sample_transactions, granularity='Monthly')

    period_0 = result[result['period'] == 0]
    assert (period_0['retention_rate'] == 1.0).all()


def test_retention_rates_bounded(sample_users, sample_transactions):
    result = calculate_cohort_retention(sample_users, sample_transactions, granularity='Monthly')

    assert (result['retention_rate'] >= 0).all()
    assert (result['retention_rate'] <= 1).all()


def test_weekly_granularity(sample_users, sample_transactions):
    result = calculate_cohort_retention(sample_users, sample_transactions, granularity='Weekly')
    assert len(result) > 0