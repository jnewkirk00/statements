"""CLI entry point for E*TRADE Statements Parser.

This module provides a command-line interface for parsing and analyzing E*TRADE
transaction history CSV files. It supports loading single files, multiple files
by pattern, and filtering transactions by description.

Usage:
    poetry run python -m statements [OPTIONS]
    
Examples:
    # Load multiple files with prefix
    poetry run python -m statements -p "DownloadTxnHistory"
    
    # Search for specific transactions
    poetry run python -m statements -p "DownloadTxnHistory" -d "Twin Lakes"
    
    # Load single file
    poetry run python -m statements -f "path/to/file.csv" -d "Chase"
"""

from typing import Optional
import click
from pathlib import Path
import pandas as pd
from statements.parser import TransactionParser


@click.command()
@click.option(
    "--file-path",
    "-f",
    default=None,
    type=click.Path(exists=True),
    help="Path to a single CSV transaction history file",
)
@click.option(
    "--directory",
    "-dir",
    default="C:\\Users\\jason\\Downloads",
    type=click.Path(exists=True),
    help="Directory to search for transaction files",
)
@click.option(
    "--filename-prefix",
    "-p",
    default='DownloadTxnHistory',
    help="Filename prefix to match multiple files (e.g., 'DownloadTxnHistory')",
)
@click.option(
    "--description",
    "-d",
    default='BILT',
    help="Search for transactions by description (partial match, case-insensitive)",
)
def main(
    file_path: Optional[str],
    directory: str,
    filename_prefix: str,
    description: str,
) -> None:
    """Parse and analyze E*TRADE transaction CSV files.
    
    This CLI tool loads transaction data from one or more E*TRADE CSV files
    and provides filtering and analysis capabilities.
    
    Args:
        file_path: Path to a single CSV file (optional).
        directory: Directory containing transaction files to search.
        filename_prefix: Prefix for matching multiple files.
        description: Transaction description to filter by (optional).
    """
    try:
        # Collection of dataframes to combine
        dfs: list[pd.DataFrame] = []
        
        # Load multiple files by prefix pattern if provided
        if filename_prefix:
            click.echo(click.style(f"\nLoading files from: {directory}\n", fg="green"))
            click.echo(f"Searching for files matching: '{filename_prefix}*'\n")
            
            # Load multiple files and add to collection
            dfs.append(TransactionParser.load_multiple_files(directory, filename_prefix))
        
        # Load single file if provided (can be combined with prefix matches)
        if file_path:
            parser: TransactionParser = TransactionParser(file_path)
            click.echo(click.style(f"\nSuccessfully parsed {file_path}\n", fg="green"))
            
            # Read transactions and add to collection
            dfs.append(parser.read_transactions())
        
        # Verify at least one data source was provided
        if not dfs:
            click.echo(
                click.style(
                    "Error: Please provide either --file-path or --filename-prefix",
                    fg="red"
                ),
                err=True
            )
            raise click.Exit(1)
        
        # Combine multiple dataframes if we have more than one
        if len(dfs) > 1:
            # Concatenate all dataframes, resetting index for continuity
            df: pd.DataFrame = pd.concat(dfs, ignore_index=True)
            click.echo(click.style(f"\nSuccessfully combined data\n", fg="green"))
        else:
            # Use single dataframe if only one source
            df = dfs[0]
        
        # Display total transaction count
        click.echo(f"Total transactions loaded: {len(df)}\n")
        
        # Filter by description if provided
        if description:
            click.echo(f"Searching for description: '{description}'\n")
            
            # Create temporary parser instance with combined data
            # (avoid full re-initialization with __new__)
            parser = TransactionParser.__new__(TransactionParser)
            parser.dataframe = df
            parser.account_number = None
            
            # Get detailed transaction view with dates
            result: pd.DataFrame = parser.group_by_description_with_dates(description)
            click.echo("Transactions by description with dates:")
            click.echo(result.to_string(index=False))
        else:
            # Display overview of all transactions if no filter specified
            click.echo("First few rows:")
            click.echo(df.head().to_string())
            click.echo(f"\nColumns: {list(df.columns)}")
            click.echo(f"\nShape: {df.shape}")
            click.echo(f"\nUnique accounts: {df['Account'].unique().tolist()}")
            
    except Exception as e:
        # Display error message in red and exit with error code
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        raise click.Exit(1)


if __name__ == "__main__":
    main()
