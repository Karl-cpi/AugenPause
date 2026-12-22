"""Formatierung von Zeiten und Statustexten."""

from __future__ import annotations

import math
from datetime import date

from ..kern.erinnerungen import Erinnerung
from ..kern.zeitmessung import Zustand
from ..kern.zeitplan import BETT, ENDE, Hinweis, aktueller_zeitraum
from ..steuerung import Steuerung

WOCHENTAGE = (
    "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag",
)  # fmt: skip


def dauer(sekunden: float) -> str:
    minuten = int(sekunden // 60)
    if minuten < 60:
        return f"{minuten} Min."
    return f"{minuten // 60} Std. {minuten % 60:02d} Min."


def countdown(sekunden: float) -> str:
    rest = math.ceil(sekunden)
    return str(rest) if rest < 60 else f"{rest // 60}:{rest % 60:02d}"


def datum(tag: date) -> str:
    return f"{WOCHENTAGE[tag.weekday()]}, {tag:%d.%m.%Y}"


def naechste_pause(erinnerung: Erinnerung, vollbild: bool) -> str:
    if erinnerung.sichtbar:
        return "läuft gerade"
    if erinnerung.faellig:
        return "kommt nach dem Vollbild" if vollbild else "fällig"
    return f"in {math.ceil(erinnerung.rest_s / 60)} Min. aktiver Zeit"


def status(steuerung: Steuerung) -> str:
    match steuerung.zustand:
        case Zustand.ANGEHALTEN:
            return "Angehalten"
        case Zustand.GESPERRT:
            return "Pausiert: PC gesperrt"
        case Zustand.AUGENPAUSE:
            return "Augenpause läuft"
    if steuerung.lange_pause.sichtbar:
        return "Lange Pause läuft"
    if steuerung.zustand is Zustand.LEERLAUF:
        return "Pausiert: keine Eingabe"
    return "Aktiv, Vollbild: Erinnerungen warten" if steuerung.vollbild else "Aktiv: Zeit läuft"


def plan_heute(steuerung: Steuerung) -> str:
    plan = steuerung.zeitplan[steuerung.heute.weekday()]
    teile = []
    if plan.fenster:
        teile.append(f"Geplant: {plan.von} bis {plan.bis} Uhr")
        if aktueller_zeitraum(steuerung.zeitplan, steuerung.jetzt()) is None:
            teile[0] += " (gerade außerhalb)"
    if plan.limit:
        rest = plan.limit_min * 60 - steuerung.pc_zeit_heute_s
        stand = f"noch {dauer(rest)}" if rest > 0 else "erreicht"
        teile.append(f"Tageslimit: {dauer(plan.limit_min * 60)}, {stand}")
    return "\n".join(teile) or "Für heute ist nichts geplant."


def hinweis(h: Hinweis) -> tuple[str, str]:
    """Titel und Text eines Hinweises."""
    if h.art == BETT:
        if h.rest_min:
            return "Bald ist Bettzeit", f"Noch {h.rest_min} Min. bis {h.zeitpunkt:%H:%M} Uhr."
        return "Zeit zu schlafen", f"Deine Bettzeit war {h.zeitpunkt:%H:%M} Uhr."
    if h.art == ENDE:
        if h.rest_min:
            return (
                "PC-Zeit endet bald",
                f"Noch {h.rest_min} Min. bis zum geplanten Ende um {h.zeitpunkt:%H:%M} Uhr.",
            )
        return "PC-Zeit ist vorbei", f"Dein geplantes Ende war {h.zeitpunkt:%H:%M} Uhr."
    limit = dauer(h.limit_min * 60)
    if h.rest_min:
        return "Tageslimit fast erreicht", f"Noch {h.rest_min} Min. bis zu deinem Limit von {limit}"
    return "Tageslimit erreicht", f"Dein Limit für heute: {limit}"
