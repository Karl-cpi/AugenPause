"""Lokale SQLite-Datenbank. Gespeichert werden nur Summen, Pausen und Einstellungen."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS pc_zeit (
    tag TEXT PRIMARY KEY,
    sekunden REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS pausen (
    id INTEGER PRIMARY KEY,
    zeitpunkt TEXT NOT NULL,
    art TEXT NOT NULL,
    ergebnis TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pausen_zeitpunkt ON pausen (zeitpunkt);
CREATE TABLE IF NOT EXISTS einstellungen (
    schluessel TEXT PRIMARY KEY,
    wert TEXT NOT NULL
);
"""

GEMACHT = "gemacht"
VERSCHOBEN = "verschoben"
UEBERSPRUNGEN = "uebersprungen"


class Speicher:
    def __init__(self, pfad: Path | str, standard: dict[str, Any] | None = None) -> None:
        self._standard = dict(standard or {})
        self._db = sqlite3.connect(pfad)
        self._db.executescript(_SCHEMA)
        self._db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        self._db.commit()

    def schliessen(self) -> None:
        self._db.close()

    # PC-Zeit

    def pc_zeit_addieren(self, tag: date, sekunden: float) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO pc_zeit (tag, sekunden) VALUES (?, ?) "
                "ON CONFLICT (tag) DO UPDATE SET sekunden = sekunden + excluded.sekunden",
                (tag.isoformat(), sekunden),
            )

    def pc_zeit(self, tag: date) -> float:
        zeile = self._db.execute(
            "SELECT sekunden FROM pc_zeit WHERE tag = ?", (tag.isoformat(),)
        ).fetchone()
        return zeile[0] if zeile else 0.0

    # Pausen

    def pause_eintragen(self, zeitpunkt: datetime, art: str, ergebnis: str) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO pausen (zeitpunkt, art, ergebnis) VALUES (?, ?, ?)",
                (zeitpunkt.isoformat(timespec="seconds"), art, ergebnis),
            )

    def pausen_zaehlen(self, tag: date, art: str) -> dict[str, int]:
        zeilen = self._db.execute(
            "SELECT ergebnis, COUNT(*) FROM pausen "
            "WHERE substr(zeitpunkt, 1, 10) = ? AND art = ? GROUP BY ergebnis",
            (tag.isoformat(), art),
        )
        return dict(zeilen.fetchall())

    # Einstellungen

    def einstellung(self, schluessel: str) -> Any:
        zeile = self._db.execute(
            "SELECT wert FROM einstellungen WHERE schluessel = ?", (schluessel,)
        ).fetchone()
        return json.loads(zeile[0]) if zeile else self._standard.get(schluessel)

    def einstellung_setzen(self, schluessel: str, wert: Any) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO einstellungen (schluessel, wert) VALUES (?, ?) "
                "ON CONFLICT (schluessel) DO UPDATE SET wert = excluded.wert",
                (schluessel, json.dumps(wert)),
            )
