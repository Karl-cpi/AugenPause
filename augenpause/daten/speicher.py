"""Lokale SQLite-Datenbank. Gespeichert werden nur Summen, Pausen und Einstellungen."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from ..kern.statistik import AugenCheck, Schlaf, Tageswerte

SCHEMA_VERSION = 2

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
CREATE TABLE IF NOT EXISTS schlaf (
    tag TEXT PRIMARY KEY,
    bett TEXT NOT NULL,
    auf TEXT NOT NULL,
    minuten INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS augen_check (
    tag TEXT NOT NULL,
    tageszeit TEXT NOT NULL,
    muedigkeit INTEGER NOT NULL,
    trockenheit INTEGER NOT NULL,
    lid TEXT NOT NULL,
    seite TEXT NOT NULL,
    notiz TEXT NOT NULL,
    PRIMARY KEY (tag, tageszeit)
);
CREATE TABLE IF NOT EXISTS einstellungen (
    schluessel TEXT PRIMARY KEY,
    wert TEXT NOT NULL
);
"""

AUGENPAUSE = "augenpause"
LANGE_PAUSE = "lange_pause"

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

    # Schlaf und Augen-Check (je Tag bzw. Tageszeit ein Eintrag, erneutes Speichern ersetzt)

    def schlaf_setzen(self, tag: date, schlaf: Schlaf) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO schlaf (tag, bett, auf, minuten) VALUES (?, ?, ?, ?)",
                (tag.isoformat(), schlaf.bett, schlaf.auf, schlaf.minuten),
            )

    def check_setzen(self, tag: date, tageszeit: str, c: AugenCheck) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO augen_check "
                "(tag, tageszeit, muedigkeit, trockenheit, lid, seite, notiz) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (tag.isoformat(), tageszeit, c.muedigkeit, c.trockenheit, c.lid, c.seite, c.notiz),
            )

    # Auswertung

    def tageswerte(self, von: date, bis: date) -> list[Tageswerte]:
        """Alle Tage von `von` bis `bis` einschließlich, auch Tage ohne Daten."""
        anzahl = (bis - von).days + 1
        tage = {
            tag.isoformat(): Tageswerte(tag)
            for tag in (von + timedelta(days=i) for i in range(anzahl))
        }
        grenzen = (von.isoformat(), bis.isoformat())
        lesen = self._db.execute
        for tag, sekunden in lesen(
            "SELECT tag, sekunden FROM pc_zeit WHERE tag BETWEEN ? AND ?", grenzen
        ):
            tage[tag].pc_zeit_s = sekunden
        for tag, art, ergebnis, zahl in lesen(
            "SELECT substr(zeitpunkt, 1, 10) AS tag, art, ergebnis, COUNT(*) FROM pausen "
            "WHERE tag BETWEEN ? AND ? GROUP BY tag, art, ergebnis",
            grenzen,
        ):
            tage[tag].pausen.setdefault(art, {})[ergebnis] = zahl
        for tag, *werte in lesen(
            "SELECT tag, bett, auf, minuten FROM schlaf WHERE tag BETWEEN ? AND ?", grenzen
        ):
            tage[tag].schlaf = Schlaf(*werte)
        for tag, tageszeit, *werte in lesen(
            "SELECT tag, tageszeit, muedigkeit, trockenheit, lid, seite, notiz "
            "FROM augen_check WHERE tag BETWEEN ? AND ?",
            grenzen,
        ):
            tage[tag].checks[tageszeit] = AugenCheck(*werte)
        return list(tage.values())

    def alle_tage(self) -> list[Tageswerte]:
        """Alle Tage, für die es Daten gibt."""
        erster, letzter = self._db.execute(
            "SELECT MIN(tag), MAX(tag) FROM ("
            "SELECT tag FROM pc_zeit UNION SELECT substr(zeitpunkt, 1, 10) FROM pausen "
            "UNION SELECT tag FROM schlaf UNION SELECT tag FROM augen_check)"
        ).fetchone()
        if erster is None:
            return []
        tage = self.tageswerte(date.fromisoformat(erster), date.fromisoformat(letzter))
        return [t for t in tage if not t.leer]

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
