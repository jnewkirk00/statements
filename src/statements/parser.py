"""Parser for E*TRADE transaction history CSV files.

This module provides the TransactionParser class for parsing, filtering, and analyzing
E*TRADE transaction history CSV files. It supports both single and multiple file operations,
with flexible description-based searching and account tracking.
"""

from typing import Optional
import pandas as pd
from pathlib import Path


class TransactionParser:
    """Parser for E*TRADE transaction history CSV files.
    
    This class handles parsing CSV files exported from E*TRADE, extracting transaction
    data, and providing various methods for filtering, grouping, and analyzing transactions.
    
    Attributes:
        csv_file_path (Path): Path to the CSV file being parsed.
        dataframe (Optional[pd.DataFrame]): Parsed transaction data (cached after first parse).
        account_number (Optional[str]): E*TRADE account number extracted from the file.
    """
    
    def __init__(self, csv_file_path: str | Path) -> None:
        """Initialize the parser with a CSV file path.
        
        Args:
            csv_file_path: Path to the E*TRADE CSV transaction history file.
            
        Raises:
            FileNotFoundError: If the CSV file does not exist.
        """
        self.csv_file_path: Path = Path(csv_file_path)
        self.dataframe: Optional[pd.DataFrame] = None
        self.account_number: Optional[str] = None
    
    def parse_transaction_csv(self) -> pd.DataFrame:
        """Parse the E*TRADE CSV file and return a DataFrame with transaction data.
        
        E*TRADE CSV files have a specific format:
        - Line 1: Account header (e.g., "For Account:,#####2604")
        - Lines 2-5: Empty or formatting lines
        - Line 6: Column headers (TransactionDate, TransactionType, etc.)
        - Lines 7+: Transaction data rows
        
        This method:
        1. Extracts the account number from line 1
        2. Skips empty lines
        3. Parses headers and transaction data
        4. Adds the account number as an additional column for tracking
        
        Returns:
            pd.DataFrame: Parsed transaction data with columns:
                - TransactionDate: Date of the transaction (MM/DD/YY format)
                - TransactionType: Type of transaction (e.g., Direct Debit, Direct Deposit)
                - Description: Transaction description/merchant name
                - Categories: Transaction category (e.g., Unassigned)
                - Amount: Transaction amount (negative for debits, positive for credits)
                - Balance: Account balance after transaction
                - Account: E*TRADE account number (added by parser)
        """
        # Read the raw file header to extract account number
        with open(self.csv_file_path, 'r') as f:
            first_line: str = f.readline().strip()
        
        # Extract account number from first line (e.g., "For Account:,#####2604" -> "#####2604")
        self.account_number: Optional[str] = (
            first_line.split(',')[-1].strip() if ',' in first_line else None
        )
        
        # Read CSV starting from line 6 (0-indexed as line 5), skipping the account line,
        # empty lines, and header positioning lines
        df: pd.DataFrame = pd.read_csv(self.csv_file_path, skiprows=5)
        
        # Remove any completely empty rows that may exist in the data
        df = df.dropna(how='all')
        
        # Add account number as a column for tracking transactions across multiple files
        if self.account_number:
            df['Account']: str = self.account_number
        
        # Cache the dataframe for subsequent operations
        self.dataframe = df
        return df
    
    def read_transactions(self) -> pd.DataFrame:
        """Convenience method to retrieve parsed transaction data with caching.
        
        On first call, this method parses the CSV file using parse_transaction_csv().
        Subsequent calls return the cached dataframe for performance.
        
        Returns:
            pd.DataFrame: DataFrame with transaction data and Account column.
        """
        if self.dataframe is None:
            return self.parse_transaction_csv()
        return self.dataframe
    
    def group_by_description(self) -> pd.DataFrame:
        """Group transactions by description and aggregate amounts.
        
        Creates a summary view grouped by unique transaction descriptions, showing:
        - Total amount for each description
        - Count of transactions for each description
        - Overall total row at the bottom
        
        Returns:
            pd.DataFrame: Results with columns [Description, Total Amount, Transaction Count],
                sorted by Total Amount in ascending order (most negative first).
        """
        # Ensure data is loaded
        if self.dataframe is None:
            self.parse_transaction_csv()
        
        # Group by description, summing amounts and counting transactions
        grouped: pd.DataFrame = self.dataframe.groupby('Description').agg({
            'Amount': ['sum', 'count']
        }).reset_index()
        
        # Flatten column names and rename for clarity
        grouped.columns = ['Description', 'Total Amount', 'Transaction Count']
        
        # Sort by amount to see largest expenses/deposits first
        return grouped.sort_values('Total Amount', ascending=True)
    
    def group_by_categories(self) -> pd.DataFrame:
        """Group transactions by category and aggregate amounts.
        
        Creates a summary view grouped by transaction category, showing:
        - Total amount for each category
        - Count of transactions for each category
        - Overall total row at the bottom
        
        Returns:
            pd.DataFrame: Results with columns [Categories, Total Amount, Transaction Count],
                sorted by Total Amount in ascending order.
        """
        # Ensure data is loaded
        if self.dataframe is None:
            self.parse_transaction_csv()
        
        # Group by category, summing amounts and counting transactions
        grouped: pd.DataFrame = self.dataframe.groupby('Categories').agg({
            'Amount': ['sum', 'count']
        }).reset_index()
        
        # Flatten column names and rename for clarity
        grouped.columns = ['Categories', 'Total Amount', 'Transaction Count']
        
        # Sort by amount to show largest category totals first
        return grouped.sort_values('Total Amount', ascending=True)
    
    def get_transactions_by_description(
        self, 
        description: str, 
        partial_match: bool = True
    ) -> pd.DataFrame:
        """Filter transactions by description with optional fuzzy matching.
        
        Supports two matching modes:
        - Partial match (default): Case-insensitive substring matching
        - Exact match: Only exact description matches
        
        Args:
            description: The description text to search for.
            partial_match: If True, performs substring matching (case-insensitive).
                          If False, only exact matches are returned.
            
        Returns:
            pd.DataFrame: All transactions with descriptions matching the filter.
        """
        # Ensure data is loaded
        if self.dataframe is None:
            self.parse_transaction_csv()
        
        if partial_match:
            # Case-insensitive substring matching using pandas string methods
            mask: pd.Series = self.dataframe['Description'].str.lower().str.contains(
                description.lower(), 
                na=False  # Don't match NaN values
            )
            return self.dataframe[mask]
        else:
            # Exact match only
            return self.dataframe[self.dataframe['Description'] == description]
    
    def get_total_amount_by_description(
        self, 
        description: str, 
        partial_match: bool = True
    ) -> pd.DataFrame:
        """Get total amounts for transactions matching a description, grouped by actual description.
        
        This method is useful when you search for a partial description (e.g., "CHASE")
        but want to see how much was spent at each related merchant (e.g.,
        "CHASE CREDIT CRD AUTOPAY" vs "JPMORGAN CHASE CHASE ACH").
        
        Args:
            description: The description text to search for.
            partial_match: If True, performs substring matching (case-insensitive).
                          If False, only exact matches are included.
            
        Returns:
            pd.DataFrame: Results with columns [Description, Total Amount] including:
                - One row for each unique matched description with its total
                - Final row with "TOTAL" and the overall sum
                Sorted by Total Amount in ascending order.
        """
        # Get all transactions matching the filter
        transactions: pd.DataFrame = self.get_transactions_by_description(
            description, 
            partial_match=partial_match
        )
        
        # Return empty result if no matches found
        if transactions.empty:
            return pd.DataFrame(columns=['Description', 'Total Amount'])
        
        # Group by actual Description values and sum the Amount column
        grouped: pd.DataFrame = transactions.groupby('Description')['Amount'].sum().reset_index()
        grouped.columns = ['Description', 'Total Amount']
        
        # Sort by amount (most negative first) for easier reading
        grouped = grouped.sort_values('Total Amount', ascending=True)
        
        # Calculate overall total and add as final row
        overall_total: float = grouped['Total Amount'].sum()
        total_row: pd.DataFrame = pd.DataFrame({
            'Description': ['TOTAL'],
            'Total Amount': [overall_total]
        })
        
        # Concatenate grouped results with total row
        return pd.concat([grouped, total_row], ignore_index=True)
    
    def group_by_description_with_dates(self, description: str) -> pd.DataFrame:
        """Get detailed transaction view by description, showing individual dates and amounts.
        
        Useful for seeing transaction history for a specific merchant or category.
        Results are sorted by date (newest first) within each description group.
        
        Args:
            description: The description text to search for (partial/case-insensitive).
            
        Returns:
            pd.DataFrame: Results with columns [Description, TransactionDate, Amount] including:
                - Individual transaction rows with dates and amounts
                - Total rows (indented) for each matched description
                - Empty TransactionDate for total rows
                Dates sorted in descending order (most recent first).
        """
        # Ensure data is loaded and filter by description
        transactions: pd.DataFrame = self.get_transactions_by_description(
            description, 
            partial_match=True
        )
        
        # Return empty result if no matches found
        if transactions.empty:
            return pd.DataFrame(columns=['Description', 'TransactionDate', 'Amount'])
        
        # Prepare copy of needed columns for sorting
        transactions_copy: pd.DataFrame = transactions[
            ['Description', 'TransactionDate', 'Amount']
        ].copy()
        
        # Convert date strings to datetime for proper chronological sorting
        transactions_copy['_date_sort']: pd.Series = pd.to_datetime(
            transactions_copy['TransactionDate'], 
            format='%m/%d/%y'
        )
        
        # Sort by description (ascending) then by date (descending - newest first)
        sorted_df: pd.DataFrame = transactions_copy.sort_values(
            by=['Description', '_date_sort'],
            ascending=[True, False]
        )[['Description', 'TransactionDate', 'Amount']]
        
        # Build result rows with totals for each description group
        result_rows: list = []
        current_description: Optional[str] = None
        description_total: float = 0
        
        for idx, row in sorted_df.iterrows():
            desc: str = row['Description']
            
            # When description changes, save total for previous description
            if current_description is not None and desc != current_description:
                result_rows.append({
                    'Description': f"  TOTAL for {current_description}",
                    'TransactionDate': '',
                    'Amount': description_total
                })
            
            # Add the transaction row
            result_rows.append({
                'Description': desc,
                'TransactionDate': row['TransactionDate'],
                'Amount': row['Amount']
            })
            
            # Update tracking for current description
            if desc != current_description:
                current_description = desc
                description_total = row['Amount']
            else:
                description_total += row['Amount']
        
        # Add final total row
        if current_description is not None:
            result_rows.append({
                'Description': f"  TOTAL for {current_description}",
                'TransactionDate': '',
                'Amount': description_total
            })
        
        return pd.DataFrame(result_rows)

    @staticmethod
    def load_multiple_files(
        directory: str | Path, 
        filename_prefix: str
    ) -> pd.DataFrame:
        """Load and combine multiple E*TRADE CSV files from a directory.
        
        This static method is useful for analyzing transactions across multiple
        E*TRADE accounts or multiple downloads from the same account.
        
        Process:
        1. Searches for all files in the directory matching the prefix
        2. Parses each CSV file individually
        3. Preserves the account number from each file
        4. Combines all transactions into a single DataFrame
        
        Args:
            directory: Directory path containing the CSV files.
            filename_prefix: Prefix that filenames must start with (e.g., "DownloadTxnHistory").
            
        Returns:
            pd.DataFrame: Combined transaction data from all matching files, with Account
                column preserved so you can track which transactions came from which account.
                
        Raises:
            FileNotFoundError: If no files matching the prefix are found in the directory.
            ValueError: If no valid CSV files are found in the matching files.
        """
        directory: Path = Path(directory)
        
        # Find all files matching the prefix pattern, sorted alphabetically
        matching_files: list = sorted(directory.glob(f"{filename_prefix}*"))
        
        # Raise error if no matching files found
        if not matching_files:
            raise FileNotFoundError(
                f"No files found in {directory} starting with '{filename_prefix}'"
            )
        
        # Parse each matching CSV file and collect dataframes
        dataframes: list = []
        for file_path in matching_files:
            try:
                # Only process CSV files (skip directories and other file types)
                if file_path.suffix.lower() == '.csv':
                    parser: TransactionParser = TransactionParser(file_path)
                    df: pd.DataFrame = parser.parse_transaction_csv()
                    dataframes.append(df)
                    
                    # Print status message for user feedback
                    print(
                        f"Loaded {file_path.name} - Account: {parser.account_number} - "
                        f"{len(df)} transactions"
                    )
            except Exception as e:
                # Continue processing other files even if one fails
                print(f"Warning: Failed to load {file_path.name}: {e}")
        
        # Raise error if no valid CSV files were successfully loaded
        if not dataframes:
            raise ValueError(
                f"No valid CSV files found in {directory} starting with '{filename_prefix}'"
            )
        
        # Combine all dataframes into a single DataFrame, preserving all rows
        combined_df: pd.DataFrame = pd.concat(dataframes, ignore_index=True)
        
        return combined_df
