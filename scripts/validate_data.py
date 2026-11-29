"""
Check the cleaned datasets before they are analysed.

    python scripts/validate_data.py

Exits with code 1 if any check fails.
"""

import sys

from sp500.validate import run_checks

if __name__ == "__main__":
    sys.exit(0 if run_checks() else 1)
