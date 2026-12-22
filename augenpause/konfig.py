"""Feste Werte und die beiden Betriebsarten (normal und Testmodus)."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "AugenPause"

VERSCHIEBEN_S = 5 * 60

STANDARD = {
    "augenpause_intervall_min": 20,
    "augenpause_dauer_s": 20,
    "lange_pause_intervall_min": 60,
    "lange_pause_dauer_min": 5,
    "zeitplan": [{} for _ in range(7)],  # Montag bis Sonntag, siehe kern.zeitplan.Tagesplan
    "schlafplan": {"erinnern": True, "bett": "23:00", "auf": "07:00"},
    "darstellung": "system",  # system | hell | dunkel
}


@dataclass(frozen=True)
class Betriebsart:
    testmodus: bool
    faktor: float  # App-Sekunden je echter Sekunde
    leerlauf_grenze_s: float  # in echten Sekunden
    datenbank: str


NORMAL = Betriebsart(False, 1.0, 180.0, "augenpause.db")
# Im Testmodus wären 3 Minuten nur 3 Sekunden. Dann würde die Messung schon beim
# bloßen Zuschauen pausieren, deshalb gelten dort 30 echte Sekunden.
TEST = Betriebsart(True, 60.0, 30.0, "augenpause-test.db")


def datenordner() -> Path:
    if sys.platform == "win32":
        basis = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        basis = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    ordner = basis / APP_NAME
    ordner.mkdir(parents=True, exist_ok=True)
    return ordner
