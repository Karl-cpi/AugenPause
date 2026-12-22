"""Startet AugenPause. Mit --testmodus vergehen 20 Minuten in 20 Sekunden."""

import sys

from augenpause.app import main

if __name__ == "__main__":
    sys.exit(main())
