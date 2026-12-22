"""CSV-Export: eine Zeile je Tag, passend für das deutsche Excel."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from ..kern.statistik import ABENDS, MORGENS, Tageswerte
from .speicher import AUGENPAUSE, GEMACHT, LANGE_PAUSE, UEBERSPRUNGEN, VERSCHOBEN

_ERGEBNISSE = {GEMACHT: "gemacht", VERSCHOBEN: "verschoben", UEBERSPRUNGEN: "übersprungen"}
_PAUSEN = {AUGENPAUSE: "Augenpausen", LANGE_PAUSE: "Lange Pausen"}
_CHECKS = {MORGENS: "Morgens", ABENDS: "Abends"}

KOPFZEILE = [
    "Datum",
    "PC-Zeit (Min.)",
    *(f"{art} {ergebnis}" for art in _PAUSEN.values() for ergebnis in _ERGEBNISSE.values()),
    "Bettzeit",
    "Aufstehzeit",
    "Schlaf (Min.)",
    *(
        f"{zeit}: {feld}"
        for zeit in _CHECKS.values()
        for feld in ("Müdigkeit", "Trockenheit", "Lidgefühl", "Seite", "Notiz")
    ),
]


def _zeile(t: Tageswerte) -> list:
    zeile: list = [t.tag.strftime("%d.%m.%Y"), round(t.pc_zeit_s / 60)]
    zeile += [t.pausen_anzahl(art, ergebnis) for art in _PAUSEN for ergebnis in _ERGEBNISSE]
    zeile += [t.schlaf.bett, t.schlaf.auf, t.schlaf.minuten] if t.schlaf else [""] * 3
    for zeit in _CHECKS:
        c = t.checks.get(zeit)
        zeile += [c.muedigkeit, c.trockenheit, c.lid, c.seite, c.notiz] if c else [""] * 5
    return zeile


def exportieren(pfad: Path | str, tage: Iterable[Tageswerte]) -> None:
    # utf-8-sig und Semikolon, damit Excel Umlaute und Spalten erkennt.
    with open(pfad, "w", encoding="utf-8-sig", newline="") as datei:
        schreiber = csv.writer(datei, delimiter=";")
        schreiber.writerow(KOPFZEILE)
        schreiber.writerows(_zeile(t) for t in tage)
