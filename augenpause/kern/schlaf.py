"""Berechnet die Schlafdauer, auch über Mitternacht und bei Zeitumstellung."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone, tzinfo


def dauer_min(bett: time, auf: time) -> int:
    """Dauer nach der Uhr, ohne Datum. Gleiche Zeiten ergeben 0."""
    return ((auf.hour - bett.hour) * 60 + auf.minute - bett.minute) % (24 * 60)


def zeitraum(aufwachtag: date, bett: time, auf: time) -> tuple[datetime, datetime]:
    """Liegt die Bettzeit nach der Aufstehzeit, begann der Schlaf am Vortag."""
    beginn = datetime.combine(aufwachtag, bett)
    if bett > auf:
        beginn -= timedelta(days=1)
    return beginn, datetime.combine(aufwachtag, auf)


def dauer_am_tag_min(aufwachtag: date, bett: time, auf: time, zone: tzinfo | None = None) -> int:
    """Tatsächliche Dauer an einem bestimmten Tag. Ohne `zone` gilt die des PCs."""
    beginn, ende = (
        (zeit.replace(tzinfo=zone) if zone else zeit).astimezone(timezone.utc)
        for zeit in zeitraum(aufwachtag, bett, auf)
    )
    return round((ende - beginn).total_seconds() / 60)
