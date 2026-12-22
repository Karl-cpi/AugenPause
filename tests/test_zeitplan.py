from dataclasses import replace
from datetime import date, datetime, time

import pytest

from augenpause.kern.zeitplan import (
    Hinweis,
    Hinweisliste,
    Tagesplan,
    aktueller_zeitraum,
    hinweis_bettzeit,
    hinweis_ende,
    hinweis_limit,
)

MONTAG = date(2026, 1, 5)


def plan(**montag):
    """Nur der Montag ist geplant."""
    return [Tagesplan(**montag)] + [Tagesplan()] * 6


def um(stunde, minute=0, tag=5):
    return datetime(2026, 1, tag, stunde, minute)


@pytest.mark.parametrize(
    ("jetzt", "rest"),
    [
        (um(19, 49), None),
        (um(19, 50), 10),
        (um(19, 59), 1),
        (um(20, 0), 0),
        (um(22, 59), 0),  # nach langem Vollbild noch nachgeholt
        (um(23, 0), None),
    ],
)
def test_hinweis_zehn_minuten_vor_ende(jetzt, rest):
    hinweis = hinweis_ende(plan(fenster=True, von="14:00", bis="20:00"), jetzt)
    assert (hinweis.rest_min if hinweis else None) == rest


def test_andere_wochentage_bleiben_ohne_hinweis():
    assert hinweis_ende(plan(fenster=True, bis="20:00"), um(19, 55, tag=6)) is None


def test_ausgeschalteter_tag():
    assert hinweis_ende(plan(fenster=False, bis="20:00"), um(19, 55)) is None


def test_zeitraum_ueber_mitternacht():
    p = plan(fenster=True, von="20:00", bis="01:00")
    assert aktueller_zeitraum(p, um(0, 30, tag=6)) == (um(20), um(1, tag=6))
    assert hinweis_ende(p, um(23, 55)) is None
    assert hinweis_ende(p, um(0, 50, tag=6)).rest_min == 10


def test_ende_um_mitternacht():
    p = plan(fenster=True, von="18:00", bis="00:00")
    assert hinweis_ende(p, um(23, 50)).zeitpunkt == um(0, tag=6)


def test_neuer_zeitraum_verdraengt_alten_hinweis():
    p = plan(fenster=True, von="20:00", bis="01:00")
    p[1] = Tagesplan(fenster=True, von="02:00", bis="10:00")
    assert hinweis_ende(p, um(2, 30, tag=6)) is None


@pytest.mark.parametrize(
    ("minuten", "rest"), [(109, None), (110, 10), (119, 1), (120, 0), (200, 0)]
)
def test_tageslimit(minuten, rest):
    hinweis = hinweis_limit(plan(limit=True, limit_min=120), MONTAG, minuten * 60)
    assert (hinweis.rest_min if hinweis else None) == rest


def test_tageslimit_aus():
    assert hinweis_limit(plan(limit=False, limit_min=120), MONTAG, 99999) is None


@pytest.mark.parametrize(
    ("bett", "jetzt", "rest"),
    [
        (time(23), um(21, 59), None),
        (time(23), um(22, 0), 60),
        (time(23), um(0, 30, tag=6), 0),
        (time(0, 30), um(23, 29), None),
        (time(0, 30), um(23, 30), 60),  # Bettzeit am nächsten Tag
        (time(0, 30), um(0, 15), 15),
    ],
)
def test_bettzeit_sechzig_minuten_vorher(bett, jetzt, rest):
    hinweis = hinweis_bettzeit(bett, time(7), jetzt)
    assert (hinweis.rest_min if hinweis else None) == rest


def test_erledigter_hinweis_kommt_nicht_wieder():
    liste = Hinweisliste(verschieben_s=300)
    hinweis = Hinweis("ende", "a", 10)
    assert liste.naechster([None, hinweis], 0) == hinweis
    liste.erledigen(hinweis)
    assert liste.naechster([replace(hinweis, rest_min=5)], 1000) is None
    assert liste.naechster([replace(hinweis, schluessel="b")], 1000) is not None


def test_verschobener_hinweis_kommt_nach_fuenf_minuten():
    liste = Hinweisliste(verschieben_s=300)
    hinweis = Hinweis("ende", "a", 10)
    liste.verschieben(hinweis, 1000)
    assert liste.naechster([hinweis], 1299) is None
    assert liste.naechster([hinweis], 1300) == hinweis
