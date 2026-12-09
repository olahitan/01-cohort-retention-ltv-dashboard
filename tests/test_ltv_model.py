"""
Tests for LTV model.
"""

import pandas as pd
import numpy as np
import pytest
from app.utils.ltv_model import calculate_ltv, _simple_ltv_calculation


@pytest.fixture
def sample_users():
    return pd.DataFrame({
        'user_id': [1, 2, 3, 4, 5],
        'signup_date': pd.to_datetime([
            '2023-01-05', '2023-01-15', '2023-02-10', '2023-02-20', '2023-03-01'
        ]),
        'acquisition_channel': ['Organic', 'Paid Social', 'Referral', 'Email', 'Organic'],
        'plan': ['Basic', 'Pro', 'Basic', 'Enterprise', 'Pro'],
        'region': ['North', 'South', 'East', 'West', 'Central']
    })


@pytest.fixture
def sample_transactions():
    return pd.DataFrame({
        'user_id': [1, 1, 1, 2, 2, 3, 3, 4, 4, 4, 5, 5],
        'transaction_date': pd.to_datetime([
            '2023-01-10', '2023-02-10', '2023-03-10',  # User 1: 3 months
            '2023-01-20', '2023-02-20',                  # User 2: 2 months
            '2023-02-15', '2023-03-15',                  # User 3: 2 months
            '2023-02-25', '2023-03-25', '2023-04-25',   # User 4: 3 months
            '2023-03-05', '2023-04-05'                   # User 5: 2 months
        ]),
        'amount': [50, 50, 50, 100, 100, 50, 50, 250, 250, 250, 100, 100],
        'transaction_type': ['subscription'] * 12
    })


def test_calculate_ltv_returns_dataframe(sample_users, sample_transactions):
    result = calculate_ltv(sample_users, sample_transactions)
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 5


def test_ltv_columns_present(sample_users, sample_transactions):
    result = calculate_ltv(sample_users, sample_transactions)
    expected_cols = ['user_id', 'cohort', 'predicted_ltv', 'predicted_transactions', 'predicted_aov']
    for col in expected_cols:
        assert col in result.columns


def test_ltv_non_negative(sample_users, sample_transactions):
    result = calculate_ltv(sample_users, sample_transactions)
    assert (result['predicted_ltv'] >= 0).all()


def test_ltv_with_segment_columns(sample_users, sample_transactions):
    result = calculate_ltv(sample_users, sample_transactions)
    assert 'acquisition_channel' in result.columns
    assert 'plan' in result.columns
    assert 'region' in result.columns


def test_simple_ltv_fallback(sample_users, sample_transactions):
    """Test fallback when not enough repeat customers."""
    # Only 1 transaction per user - not enough for BG/NBD
    single_txn = sample_transactions.drop_duplicates(subset='user_id', keep='first')
    result = calculate_ltv(sample_users, single_txn)
    assert len(result) == 5
    assert 'predicted_ltv' in result.columns


def test_simple_ltv_calculation_direct(sample_users, sample_transactions):
    result = _simple_ltv_calculation(sample_users, sample_transactions)
    assert len(result) == 5
    assert (result['predicted_ltv'] >= 0).all()
    assert 'cohort' in result.columns