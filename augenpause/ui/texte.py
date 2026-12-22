"""Formatierung von Zeiten und Statustexten."""

from __future__ import annotations

import math

from ..kern.zeitmessung import Zustand
from ..steuerung import Steuerung


def dauer(sekunden: float) -> str:
    minuten = int(sekunden // 60)
    if minuten < 60:
        return f"{minuten} Min."
    return f"{minuten // 60} Std. {minuten % 60:02d} Min."


def naechste_pause(steuerung: Steuerung) -> str:
    erinnerung = steuerung.augenpause
    if erinnerung.sichtbar:
        return "Läuft gerade"
    if erinnerung.faellig:
        return "Kommt nach dem Vollbild" if steuerung.vollbild else "Fällig"
    return f"in {math.ceil(erinnerung.rest_s / 60)} Min. aktiver Zeit"


def status(steuerung: Steuerung) -> str:
    match steuerung.zustand:
        case Zustand.ANGEHALTEN:
            return "Angehalten"
        case Zustand.GESPERRT:
            return "Pausiert: PC gesperrt"
        case Zustand.LEERLAUF:
            return "Pausiert: keine Eingabe"
        case Zustand.AUGENPAUSE:
            return "Augenpause läuft"
    return "Aktiv, Vollbild: Erinnerungen warten" if steuerung.vollbild else "Aktiv: Zeit läuft"
