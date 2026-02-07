"""Example: Query transactions by description with fuzzy matching."""

from statements import TransactionParser
from pathlib import Path

# Example usage
if __name__ == "__main__":
    # Path to the CSV file
    csv_file = Path(r"c:\Users\jason\Downloads\DownloadTxnHistory.csv")
    
    # Initialize parser
    parser = TransactionParser(csv_file)
    
    # Example description to search for
    description_query = "Twin Lakes"
    
    print(f"\n{'='*60}")
    print(f"Searching for: '{description_query}'")
    print(f"{'='*60}\n")
    
    # Get totals grouped by actual description with overall total
    totals = parser.get_total_amount_by_description(description_query)
    print("Summary by matched descriptions:")
    print(totals.to_string(index=False))
    
    # Get all matching transactions
    print(f"\n\nAll matching transactions:")
    transactions = parser.get_transactions_by_description(description_query)
    print(transactions[['TransactionDate', 'Description', 'TransactionType', 'Amount', 'Balance']].to_string(index=False))
    
    print(f"\n\nTotal transactions found: {len(transactions)}")
