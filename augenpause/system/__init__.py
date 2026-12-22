"""Zugriff auf das Betriebssystem. Außerhalb von Windows dient ein Ersatz zum Entwickeln."""

import sys


def system_erstellen():
    if sys.platform == "win32":
        from .windows import WindowsSystem

        return WindowsSystem()
    from .ersatz import ErsatzSystem

    return ErsatzSystem()
