"""E*TRADE Statements Parser Package.

This package provides tools for parsing, analyzing, and managing E*TRADE account
transaction history CSV files. It supports loading single or multiple account files,
filtering transactions, and generating various reports.

Main Classes:
    TransactionParser: The primary class for parsing and analyzing transaction data.

Example:
    >>> from statements import TransactionParser
    >>> parser = TransactionParser("DownloadTxnHistory.csv")
    >>> transactions = parser.read_transactions()
    >>> summary = parser.group_by_description()
"""

from .parser import TransactionParser

__all__: list[str] = ["TransactionParser"]
__version__: str = "0.1.0"
