"""Fasst die gespeicherten Daten je Tag zusammen."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

MORGENS = "morgens"
ABENDS = "abends"


@dataclass(frozen=True)
class AugenCheck:
    muedigkeit: int
    trockenheit: int
    lid: str  # normal | schwer
    seite: str  # links | rechts | beide
    notiz: str = ""


@dataclass(frozen=True)
class Schlaf:
    bett: str
    auf: str
    minuten: int


@dataclass
class Tageswerte:
    tag: date
    pc_zeit_s: float = 0.0
    # Art der Pause -> Ergebnis -> Anzahl
    pausen: dict[str, dict[str, int]] = field(default_factory=dict)
    schlaf: Schlaf | None = None
    checks: dict[str, AugenCheck] = field(default_factory=dict)

    def pausen_anzahl(self, art: str, ergebnis: str) -> int:
        return self.pausen.get(art, {}).get(ergebnis, 0)

    @property
    def leer(self) -> bool:
        return not (self.pc_zeit_s or self.pausen or self.schlaf or self.checks)


def wochenbeginn(tag: date) -> date:
    return tag - timedelta(days=tag.weekday())


def mittel(werte: list[float | None]) -> float | None:
    """Durchschnitt der Tage, für die es Daten gibt."""
    vorhanden = [wert for wert in werte if wert is not None]
    return sum(vorhanden) / len(vorhanden) if vorhanden else None


def check_vorgabe(jetzt: datetime) -> tuple[date, str]:
    """Zu welchem Tag ein Augen-Check gehört. Nachts bis 4 Uhr zählt noch der Vorabend."""
    if jetzt.hour < 4:
        return jetzt.date() - timedelta(days=1), ABENDS
    return jetzt.date(), MORGENS if jetzt.hour < 14 else ABENDS
