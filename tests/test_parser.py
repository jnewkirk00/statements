"""Tests for the TransactionParser class."""

import pytest
import pandas as pd
from pathlib import Path
from statements.parser import TransactionParser


@pytest.fixture
def sample_csv_path():
    """Path to sample transaction history CSV."""
    return Path(r"c:\Users\jason\Downloads\DownloadTxnHistory.csv")


@pytest.fixture
def parser(sample_csv_path):
    """Create a parser instance with sample data."""
    if not sample_csv_path.exists():
        pytest.skip(f"Sample file not found: {sample_csv_path}")
    return TransactionParser(sample_csv_path)


class TestTransactionParserBasic:
    """Test basic parsing functionality."""
    
    def test_parser_initializes(self, sample_csv_path):
        """Test that parser initializes without errors."""
        parser = TransactionParser(sample_csv_path)
        assert parser.csv_file_path == sample_csv_path
        assert parser.dataframe is None
        assert parser.account_number is None
    
    def test_parse_transaction_csv(self, parser):
        """Test parsing CSV file."""
        df = parser.parse_transaction_csv()
        assert df is not None
        assert len(df) > 0
        assert 'Account' in df.columns
        assert 'Amount' in df.columns
    
    def test_account_number_extracted(self, parser):
        """Test that account number is extracted correctly."""
        parser.parse_transaction_csv()
        assert parser.account_number is not None
        assert parser.account_number.startswith('#####')
    
    def test_required_columns_present(self, parser):
        """Test that all required columns are present."""
        df = parser.read_transactions()
        required_columns = [
            'TransactionDate', 'TransactionType', 'Description',
            'Categories', 'Amount', 'Balance', 'Account'
        ]
        for col in required_columns:
            assert col in df.columns


class TestGrouping:
    """Test grouping and aggregation methods."""
    
    def test_group_by_description(self, parser):
        """Test grouping transactions by description."""
        result = parser.group_by_description()
        assert 'Description' in result.columns
        assert 'Total Amount' in result.columns
        assert 'Transaction Count' in result.columns
        # Last row should be TOTAL
        assert result.iloc[-1]['Description'] == 'TOTAL'
    
    def test_group_by_categories(self, parser):
        """Test grouping transactions by categories."""
        result = parser.group_by_categories()
        assert 'Categories' in result.columns
        assert 'Total Amount' in result.columns
        assert 'Transaction Count' in result.columns
        # Last row should be TOTAL
        assert result.iloc[-1]['Categories'] == 'TOTAL'
    
    def test_group_by_description_aggregates_correctly(self, parser):
        """Test that amounts are aggregated correctly in description grouping."""
        result = parser.group_by_description()
        # Total's Total Amount should be sum of all other rows
        total_row = result[result['Description'] == 'TOTAL'].iloc[0]
        data_rows = result[result['Description'] != 'TOTAL']
        assert abs(total_row['Total Amount'] - data_rows['Total Amount'].sum()) < 0.01


class TestDescriptionFiltering:
    """Test description filtering and searching."""
    
    def test_get_transactions_by_description_partial_match(self, parser):
        """Test partial description matching (case-insensitive)."""
        result = parser.get_transactions_by_description('Twin Lakes')
        assert len(result) > 0
        assert all('Twin Lakes' in desc for desc in result['Description'])
    
    def test_get_transactions_by_description_case_insensitive(self, parser):
        """Test case-insensitive matching."""
        result1 = parser.get_transactions_by_description('twin lakes')
        result2 = parser.get_transactions_by_description('TWIN LAKES')
        assert len(result1) == len(result2)
    
    def test_get_transactions_by_description_exact_match(self, parser):
        """Test exact matching when partial_match=False."""
        # Get at least one description first
        all_desc = parser.dataframe['Description'].unique()[0]
        result = parser.get_transactions_by_description(all_desc, partial_match=False)
        assert len(result) > 0
        assert all(desc == all_desc for desc in result['Description'])
    
    def test_get_transactions_by_description_no_match(self, parser):
        """Test searching for non-existent description."""
        result = parser.get_transactions_by_description('NONEXISTENT_DESCRIPTION_XYZ')
        assert len(result) == 0
    
    def test_get_total_amount_by_description(self, parser):
        """Test getting total amount for a description."""
        result = parser.get_total_amount_by_description('Twin Lakes')
        assert 'Description' in result.columns
        assert 'Total Amount' in result.columns
        # Last row should be TOTAL
        assert result.iloc[-1]['Description'] == 'TOTAL'
        # Should have Twin Lakes rows plus TOTAL row
        assert len(result) >= 2


class TestDescriptionWithDates:
    """Test grouping by description with dates."""
    
    def test_group_by_description_with_dates(self, parser):
        """Test grouping with dates shows individual transactions."""
        result = parser.group_by_description_with_dates('Twin Lakes')
        assert 'Description' in result.columns
        assert 'TransactionDate' in result.columns
        assert 'Amount' in result.columns
        # Should have transactions plus total row
        assert len(result) > 1
    
    def test_group_by_description_with_dates_includes_total(self, parser):
        """Test that result includes total row."""
        result = parser.group_by_description_with_dates('Twin Lakes')
        assert any('TOTAL' in str(desc) for desc in result['Description'])
    
    def test_group_by_description_with_dates_sorted_descending(self, parser):
        """Test that dates are sorted in descending order (newest first)."""
        result = parser.group_by_description_with_dates('Twin Lakes')
        # Remove total rows for date comparison
        date_rows = result[~result['Description'].str.contains('TOTAL', na=False)].copy()
        if len(date_rows) > 1:
            # Convert dates for comparison
            dates = pd.to_datetime(date_rows['TransactionDate'], format='%m/%d/%y')
            assert all(dates[i] >= dates[i + 1] for i in range(len(dates) - 1))
    
    def test_group_by_description_with_dates_correct_total(self, parser):
        """Test that total is calculated correctly."""
        result = parser.group_by_description_with_dates('Twin Lakes')
        # Get total row
        total_row = result[result['Description'].str.contains('TOTAL', na=False)].iloc[-1]
        # Get data rows
        data_rows = result[~result['Description'].str.contains('TOTAL', na=False)]
        # Sum should match
        assert abs(total_row['Amount'] - data_rows['Amount'].sum()) < 0.01


class TestMultipleFiles:
    """Test loading multiple files."""
    
    def test_load_multiple_files(self):
        """Test loading multiple files by prefix."""
        directory = Path(r"c:\Users\jason\Downloads")
        if not directory.exists():
            pytest.skip(f"Directory not found: {directory}")
        
        try:
            result = TransactionParser.load_multiple_files(directory, "DownloadTxnHistory")
            assert result is not None
            assert len(result) > 0
            assert 'Account' in result.columns
        except FileNotFoundError:
            pytest.skip("No matching files found")
    
    def test_load_multiple_files_has_accounts(self):
        """Test that combined data has account column."""
        directory = Path(r"c:\Users\jason\Downloads")
        if not directory.exists():
            pytest.skip(f"Directory not found: {directory}")
        
        try:
            result = TransactionParser.load_multiple_files(directory, "DownloadTxnHistory")
            assert 'Account' in result.columns
            assert len(result['Account'].unique()) > 0
        except FileNotFoundError:
            pytest.skip("No matching files found")
    
    def test_load_multiple_files_not_found(self):
        """Test that FileNotFoundError is raised for non-existent prefix."""
        directory = Path(r"c:\Users\jason\Downloads")
        if not directory.exists():
            pytest.skip(f"Directory not found: {directory}")
        
        with pytest.raises(FileNotFoundError):
            TransactionParser.load_multiple_files(directory, "NONEXISTENT_PREFIX_XYZ")


class TestDataIntegrity:
    """Test data integrity and constraints."""
    
    def test_no_null_amounts(self, parser):
        """Test that Amount column has no nulls."""
        df = parser.read_transactions()
        assert df['Amount'].notna().all()
    
    def test_account_consistent_within_single_file(self, parser):
        """Test that all rows have the same account (single file)."""
        df = parser.read_transactions()
        assert len(df['Account'].unique()) == 1
    
    def test_columns_consistent_types(self, parser):
        """Test that columns have consistent types."""
        df = parser.read_transactions()
        assert pd.api.types.is_numeric_dtype(df['Amount'])
        assert pd.api.types.is_numeric_dtype(df['Balance'])
    
    def test_description_not_empty(self, parser):
        """Test that descriptions are not empty."""
        df = parser.read_transactions()
        assert df['Description'].notna().all()
        assert (df['Description'].str.len() > 0).all()
