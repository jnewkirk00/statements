# E*TRADE Statements Parser

A Python package for parsing and analyzing E*TRADE account transaction history CSV files. This tool helps you extract, filter, analyze, and organize transaction data from multiple E*TRADE accounts.

## Features

- **Parse E*TRADE CSV statements** - Automatically extracts account numbers and transaction data
- **Account tracking** - Preserves account numbers across combined datasets
- **Multi-file support** - Load and combine transactions from multiple CSV files
- **Flexible filtering** - Search transactions by description with partial/fuzzy matching
- **Detailed reporting** - View transactions grouped by description with individual dates
- **Data aggregation** - Get summaries by description or category with totals
- **CLI interface** - Command-line tool for quick analysis

## Installation

### Prerequisites
- Python 3.8 or higher
- Poetry (for dependency management)

### Setup

1. Clone or download the repository
2. Navigate to the project directory
3. Install dependencies:

```bash
poetry install
```

## Usage

### Command Line Interface

The package includes a CLI for querying your transaction data:

#### Basic Usage - Show All Transactions

```bash
poetry run python -m statements -p "DownloadTxnHistory"
```

This loads all CSV files matching the prefix from the default directory (`C:\Users\jason\Downloads`) and shows the first few rows.

#### Search by Description

```bash
poetry run python -m statements -p "DownloadTxnHistory" -d "Twin Lakes"
```

Output:
```
Searching for description: 'Twin Lakes'

Transactions by description with dates:
                           Description TransactionDate   Amount
            Twin Lakes Golf 3178723387        02/05/26  -413.00
            Twin Lakes Golf 3178723387        01/07/26  -413.00
            Twin Lakes Golf 3178723387        12/04/25  -353.00
            Twin Lakes Golf 3178723387        11/05/25  -428.00
            Twin Lakes Golf 3178723387        10/08/25  -519.13
  TOTAL for Twin Lakes Golf 3178723387                 -2126.13
```

#### Combine Single File + Multiple Files

```bash
poetry run python -m statements \
  -p "DownloadTxnHistory" \
  -f "C:\Users\jason\Downloads\DownloadTxnHistory.csv" \
  -d "PAYPAL"
```

#### Custom Directory

```bash
poetry run python -m statements \
  -dir "C:\path\to\statements" \
  -p "MyStatements" \
  -d "CHASE"
```

#### CLI Help

```bash
poetry run python -m statements --help
```

### Python API

Import and use the parser directly in your Python code:

```python
from statements import TransactionParser
```

## API Reference

### TransactionParser Class

#### Constructor

```python
parser = TransactionParser(csv_file_path)
```

**Parameters:**
- `csv_file_path` (str or Path): Path to a single E*TRADE CSV file

**Attributes:**
- `csv_file_path`: Path to the CSV file
- `dataframe`: Pandas DataFrame containing parsed transactions (None until parsed)
- `account_number`: Extracted account number from the file

#### Methods

##### `parse_transaction_csv()`

Parses the CSV file and extracts transactions.

```python
df = parser.parse_transaction_csv()
```

**Returns:** DataFrame with transaction data and Account column

**Columns:** TransactionDate, TransactionType, Description, Categories, Amount, Balance, Account

##### `read_transactions()`

Convenience method that caches the parsed data.

```python
df = parser.read_transactions()
```

**Returns:** DataFrame (cached after first call)

##### `group_by_description()`

Groups transactions by description and sums amounts.

```python
summary = parser.group_by_description()
```

**Returns:** DataFrame with columns [Description, Total Amount, Transaction Count]

**Example:**
```
Description                                   Total Amount  Transaction Count
JPMORGAN CHASE CHASE ACH                            -3790.32                  5
PAYPAL INST XFER                                     -598.46                 15
Twin Lakes Golf 3178723387                         -2126.13                  5
TOTAL                                             -46683.37                100
```

##### `group_by_categories()`

Groups transactions by category and sums amounts.

```python
summary = parser.group_by_categories()
```

**Returns:** DataFrame with columns [Categories, Total Amount, Transaction Count]

##### `get_transactions_by_description(description, partial_match=True)`

Filters transactions by description with optional partial/exact matching.

```python
# Partial match (case-insensitive)
df = parser.get_transactions_by_description("Twin Lakes")

# Exact match only
df = parser.get_transactions_by_description("Twin Lakes Golf 3178723387", partial_match=False)
```

**Parameters:**
- `description` (str): Description to search for
- `partial_match` (bool): If True, performs substring matching; if False, requires exact match

**Returns:** DataFrame with matching transactions

##### `get_total_amount_by_description(description, partial_match=True)`

Gets total amount for transactions matching description, grouped by actual description.

```python
totals = parser.get_total_amount_by_description("CHASE")
```

**Returns:** DataFrame with columns [Description, Total Amount] including a TOTAL row

**Example:**
```
                         Description  Total Amount
            CHASE CREDIT CRD AUTOPAY    -131962.22
            JPMORGAN CHASE CHASE ACH      -3790.32
                               TOTAL    -135752.54
```

##### `group_by_description_with_dates(description)`

Shows all transactions matching description with individual dates and amounts, plus totals.

```python
transactions = parser.group_by_description_with_dates("Twin Lakes")
```

**Parameters:**
- `description` (str): Description to filter by (partial/case-insensitive match)

**Returns:** DataFrame with columns [Description, TransactionDate, Amount]
- Transactions sorted by date (newest first)
- Includes TOTAL row for each description group

**Example:**
```
                           Description TransactionDate   Amount
            Twin Lakes Golf 3178723387        02/05/26  -413.00
            Twin Lakes Golf 3178723387        01/07/26  -413.00
            Twin Lakes Golf 3178723387        12/04/25  -353.00
            Twin Lakes Golf 3178723387        11/05/25  -428.00
            Twin Lakes Golf 3178723387        10/08/25  -519.13
  TOTAL for Twin Lakes Golf 3178723387                 -2126.13
```

##### `load_multiple_files(directory, filename_prefix)` (Static Method)

Loads and combines multiple CSV files matching a prefix.

```python
combined_df = TransactionParser.load_multiple_files(
    r"C:\Users\jason\Downloads",
    "DownloadTxnHistory"
)
```

**Parameters:**
- `directory` (str or Path): Directory to search
- `filename_prefix` (str): Prefix that filenames must start with

**Returns:** Combined DataFrame with all transactions from matching files

**Notes:**
- Each file's transactions retain their original account number
- Useful for tracking transactions across multiple accounts
- Files are loaded in alphabetical order

**Raises:**
- `FileNotFoundError`: If no files matching the prefix are found
- `ValueError`: If found files are not valid CSV format

## Examples

### Example 1: Analyze Your Spending on a Specific Vendor

```python
from statements import TransactionParser

parser = TransactionParser(r"C:\Users\jason\Downloads\DownloadTxnHistory.csv")

# See all Duke Energy payments with dates
duke_payments = parser.group_by_description_with_dates("Duke Energy")
print(duke_payments)

# Get just the total
total_df = parser.get_total_amount_by_description("Duke Energy")
total = total_df.iloc[-1]['Total Amount']  # Last row is TOTAL
print(f"Total spent on Duke Energy: ${abs(total):.2f}")
```

### Example 2: Compare Multiple Accounts

```python
from statements import TransactionParser

# Load all E*TRADE statements from downloads folder
combined = TransactionParser.load_multiple_files(
    r"C:\Users\jason\Downloads",
    "DownloadTxnHistory"
)

# See which accounts have Chase payments
chase_transactions = combined[combined['Description'].str.contains('Chase', case=False)]
for account in chase_transactions['Account'].unique():
    account_data = chase_transactions[chase_transactions['Account'] == account]
    total = account_data['Amount'].sum()
    print(f"Account {account}: {len(account_data)} Chase transactions, ${abs(total):.2f} total")
```

### Example 3: Monthly Spending Summary by Category

```python
from statements import TransactionParser

parser = TransactionParser(r"C:\Users\jason\Downloads\DownloadTxnHistory.csv")

# Get all transactions
df = parser.read_transactions()

# Group by category
summary = parser.group_by_categories()
print(summary)
```

### Example 4: Export Filtered Transactions to Excel

```python
from statements import TransactionParser

parser = TransactionParser(r"C:\Users\jason\Downloads\DownloadTxnHistory.csv")

# Get all PAYPAL transactions
paypal_trans = parser.get_transactions_by_description("PAYPAL")

# Export to CSV
paypal_trans.to_csv("paypal_transactions.csv", index=False)

# Or export to Excel (requires openpyxl)
# paypal_trans.to_excel("paypal_transactions.xlsx", index=False)
```

## CSV Format

E*TRADE statements should have this format:

```
For Account:,#####2604



TransactionDate,TransactionType,Description,Categories,Amount,Balance

02/05/26,Direct Debit,Twin Lakes Golf 3178723387,Unassigned,-413.000000,10357.790000
02/03/26,Direct Debit,NSM DBAMR.COOPER NSM DBAMR,Unassigned,-4423.430000,10770.790000
...
```

The parser automatically:
- Extracts the account number from line 1
- Skips empty lines
- Finds and parses the headers and transaction data
- Adds the Account number as an additional column

## Development

### Running Tests

```bash
poetry run pytest tests/ -v
```

### Project Structure

```
statements/
├── pyproject.toml           # Project configuration
├── README.md               # This file
├── src/
│   └── statements/
│       ├── __init__.py     # Package exports
│       ├── __main__.py     # CLI entry point
│       └── parser.py       # TransactionParser class
└── tests/
    ├── __init__.py
    └── test_parser.py      # Unit tests
```

## License

This project is provided "as-is" for personal use.

## Support

For issues or improvements, please check the code and tests for more details about how each function works.
