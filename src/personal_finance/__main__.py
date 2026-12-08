"""Allow execution via ``python -m personal_finance``."""

import sys

from personal_finance.cli.app import main

if __name__ == "__main__":
    sys.exit(main())
