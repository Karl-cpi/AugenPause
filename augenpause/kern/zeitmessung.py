"""Misst aktive PC-Zeit. Kennt weder Qt noch Windows und ist dadurch testbar."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Zustand(Enum):
    AKTIV = "aktiv"
    LEERLAUF = "leerlauf"
    GESPERRT = "gesperrt"
    AUGENPAUSE = "augenpause"
    ANGEHALTEN = "angehalten"  # von Hand pausiert


@dataclass(frozen=True)
class Messung:
    zustand: Zustand
    aktive_sekunden: float


class Zeitmesser:
    """Wird etwa einmal pro Sekunde mit dem aktuellen Systemzustand aufgerufen.

    Zeit zählt nur, wenn der PC gerade aktiv ist. Die Minuten bis zum Erreichen
    der Leerlaufgrenze zählen mit (z. B. beim Lesen).
    """

    # Liegt mehr Zeit zwischen zwei Aufrufen, war der PC im Standby.
    MAX_LUECKE_S = 10.0

    def __init__(self, leerlauf_grenze_s: float = 180.0, faktor: float = 1.0) -> None:
        self.leerlauf_grenze_s = leerlauf_grenze_s
        self.faktor = faktor
        self._letzter: float | None = None

    def tick(
        self,
        uhr_s: float,
        leerlauf_s: float,
        gesperrt: bool = False,
        augenpause: bool = False,
        angehalten: bool = False,
        leerlauf_grenze_s: float | None = None,
    ) -> Messung:
        """`uhr_s` ist eine monotone Uhr, damit Zeitumstellungen nicht stören."""
        grenze = self.leerlauf_grenze_s if leerlauf_grenze_s is None else leerlauf_grenze_s
        vergangen = 0.0 if self._letzter is None else uhr_s - self._letzter
        self._letzter = uhr_s

        if angehalten:
            zustand = Zustand.ANGEHALTEN
        elif gesperrt:
            zustand = Zustand.GESPERRT
        elif augenpause:
            zustand = Zustand.AUGENPAUSE
        elif leerlauf_s >= grenze:
            zustand = Zustand.LEERLAUF
        else:
            zustand = Zustand.AKTIV

        zaehlt = zustand is Zustand.AKTIV and 0 < vergangen <= self.MAX_LUECKE_S
        return Messung(zustand, vergangen * self.faktor if zaehlt else 0.0)
