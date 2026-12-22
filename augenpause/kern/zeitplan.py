"""Wochenplan mit Tageslimit und die Hinweise, die sich daraus ergeben."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta

VORLAUF_ENDE = timedelta(minutes=10)
VORLAUF_BETT = timedelta(minutes=60)
# So lange nach dem Zeitpunkt wird ein Hinweis noch nachgeholt, z. B. nach Vollbild.
NACHLAUF = timedelta(hours=3)

ENDE = "ende"
LIMIT = "limit"
BETT = "bett"


@dataclass(frozen=True)
class Tagesplan:
    fenster: bool = False
    von: str = "14:00"
    bis: str = "20:00"
    limit: bool = False
    limit_min: int = 120

    def als_dict(self) -> dict:
        return asdict(self)

    def zeitraum(self, tag: date) -> tuple[datetime, datetime] | None:
        """Geplante PC-Zeit. Liegt das Ende nicht nach dem Beginn, gilt der Folgetag."""
        if not self.fenster:
            return None
        beginn = datetime.combine(tag, time.fromisoformat(self.von))
        ende = datetime.combine(tag, time.fromisoformat(self.bis))
        if ende <= beginn:
            ende += timedelta(days=1)
        return beginn, ende


@dataclass(frozen=True)
class Hinweis:
    art: str
    schluessel: str  # gleich, solange es um denselben Anlass geht
    rest_min: int  # 0, sobald der Zeitpunkt erreicht ist
    zeitpunkt: datetime | None = None
    limit_min: int = 0


def _rest_min(sekunden: float) -> int:
    return max(0, -int(-sekunden // 60))


def aktueller_zeitraum(
    plan: Sequence[Tagesplan], jetzt: datetime
) -> tuple[datetime, datetime] | None:
    """Der laufende Zeitraum, auch wenn er gestern begonnen hat."""
    for tag in (jetzt.date(), jetzt.date() - timedelta(days=1)):
        zeitraum = plan[tag.weekday()].zeitraum(tag)
        if zeitraum and zeitraum[0] <= jetzt < zeitraum[1]:
            return zeitraum
    return None


def hinweis_ende(plan: Sequence[Tagesplan], jetzt: datetime) -> Hinweis | None:
    zeitraum = aktueller_zeitraum(plan, jetzt)
    if zeitraum is None:
        # Vor Kurzem zu Ende gegangen?
        for tag in (jetzt.date(), jetzt.date() - timedelta(days=1)):
            kandidat = plan[tag.weekday()].zeitraum(tag)
            if kandidat and kandidat[1] <= jetzt < kandidat[1] + NACHLAUF:
                zeitraum = kandidat
                break
    if zeitraum is None or jetzt < zeitraum[1] - VORLAUF_ENDE:
        return None
    ende = zeitraum[1]
    return Hinweis(
        ENDE, f"{ENDE} {ende.isoformat()}", _rest_min((ende - jetzt).total_seconds()), ende
    )


def hinweis_limit(
    plan: Sequence[Tagesplan], tag: date, pc_zeit_s: float
) -> Hinweis | None:
    heute = plan[tag.weekday()]
    rest_s = heute.limit_min * 60 - pc_zeit_s
    if not heute.limit or rest_s > VORLAUF_ENDE.total_seconds():
        return None
    return Hinweis(
        LIMIT, f"{LIMIT} {tag} {heute.limit_min}", _rest_min(rest_s), limit_min=heute.limit_min
    )


def hinweis_bettzeit(bett: time, auf: time, jetzt: datetime) -> Hinweis | None:
    for versatz in (-1, 0, 1):
        beginn = datetime.combine(jetzt.date() + timedelta(days=versatz), bett)
        aufstehen = datetime.combine(beginn.date(), auf)
        if aufstehen <= beginn:
            aufstehen += timedelta(days=1)
        if beginn - VORLAUF_BETT <= jetzt < min(beginn + NACHLAUF, aufstehen):
            rest = _rest_min((beginn - jetzt).total_seconds())
            return Hinweis(BETT, f"{BETT} {beginn.isoformat()}", rest, beginn)
    return None


class Hinweisliste:
    """Merkt sich, welche Hinweise erledigt oder verschoben sind."""

    def __init__(self, verschieben_s: float) -> None:
        self._verschieben_s = verschieben_s
        self._erledigt: set[str] = set()
        self._wieder_ab: dict[str, float] = {}

    def naechster(self, hinweise: Sequence[Hinweis | None], uhr_s: float) -> Hinweis | None:
        for hinweis in hinweise:
            if (
                hinweis
                and hinweis.schluessel not in self._erledigt
                and uhr_s >= self._wieder_ab.get(hinweis.schluessel, uhr_s)
            ):
                return hinweis
        return None

    def erledigen(self, hinweis: Hinweis) -> None:
        self._erledigt.add(hinweis.schluessel)

    def verschieben(self, hinweis: Hinweis, uhr_s: float) -> None:
        self._wieder_ab[hinweis.schluessel] = uhr_s + self._verschieben_s
