"""Prüft Steuerung, Speicher und Oberfläche zusammen, mit gestellter Uhr."""

from datetime import date, datetime, timedelta

import pytest
from PySide6.QtTest import QTest

from augenpause.app import Anwendung
from augenpause.daten.speicher import Speicher
from augenpause.kern.zeitmessung import Zustand
from augenpause.konfig import NORMAL, STANDARD, TEST
from augenpause.steuerung import Steuerung
from augenpause.system.ersatz import ErsatzSystem
from augenpause.ui import design


class Ablauf:
    def __init__(self, art=NORMAL, beginn=datetime(2026, 1, 5, 12, 0)):
        self.sekunden = 0.0
        self.system = ErsatzSystem()
        self.speicher = Speicher(":memory:", STANDARD)
        self.steuerung = Steuerung(
            self.system,
            self.speicher,
            art,
            uhr=lambda: self.sekunden,
            jetzt=lambda: beginn + timedelta(seconds=self.sekunden),
        )
        self.pausen = []
        self.steuerung.augenpause_starten.connect(self.pausen.append)
        self.steuerung.tick()

    def vorspulen(self, sekunden):
        for _ in range(sekunden):
            self.sekunden += 1
            self.steuerung.tick()


@pytest.fixture
def ablauf(app):
    return Ablauf()


def test_augenpause_nach_20_minuten(ablauf):
    ablauf.vorspulen(20 * 60 - 1)
    assert ablauf.pausen == []
    ablauf.vorspulen(1)
    assert ablauf.pausen == [20]


def test_testmodus_erinnert_nach_20_sekunden(app):
    ablauf = Ablauf(TEST)
    ablauf.vorspulen(19)
    assert ablauf.pausen == []
    ablauf.vorspulen(1)
    assert ablauf.pausen == [20]


def test_countdown_zaehlt_nicht_als_pc_zeit(ablauf):
    ablauf.vorspulen(20 * 60)
    ablauf.vorspulen(20)
    ablauf.steuerung.augenpause_gemacht()
    assert ablauf.steuerung.pc_zeit_heute_s == 20 * 60
    assert ablauf.steuerung.zustand is Zustand.AKTIV
    assert ablauf.steuerung.augenpausen_heute() == {"gemacht": 1}


def test_vollbild_haelt_erinnerung_zurueck(ablauf):
    ablauf.system.ist_vollbild = True
    ablauf.vorspulen(60 * 60)
    assert ablauf.pausen == []
    ablauf.system.ist_vollbild = False
    ablauf.vorspulen(1)
    assert ablauf.pausen == [20]


def test_mitternacht_trennt_die_tage(app):
    ablauf = Ablauf(beginn=datetime(2026, 1, 5, 23, 59, 0))
    ablauf.vorspulen(120)
    ablauf.steuerung.sichern()
    assert ablauf.speicher.pc_zeit(date(2026, 1, 5)) == 59
    assert ablauf.speicher.pc_zeit(date(2026, 1, 6)) == 61


def test_daten_bleiben_nach_neustart(tmp_path):
    pfad = tmp_path / "test.db"
    speicher = Speicher(pfad, STANDARD)
    speicher.pc_zeit_addieren(date(2026, 1, 5), 100)
    speicher.einstellung_setzen("augenpause_intervall_min", 30)
    speicher.schliessen()
    speicher = Speicher(pfad, STANDARD)
    speicher.pc_zeit_addieren(date(2026, 1, 5), 50)
    assert speicher.pc_zeit(date(2026, 1, 5)) == 150
    assert speicher.einstellung("augenpause_intervall_min") == 30
    assert speicher.einstellung("augenpause_dauer_s") == 20
    speicher.schliessen()


@pytest.fixture
def anwendung(app):
    a = Anwendung(app, ErsatzSystem(), Speicher(":memory:", STANDARD), TEST)
    yield a
    a._aufraeumen()


@pytest.mark.parametrize(
    ("knopf", "ergebnis"), [("spaeter", "verschoben"), ("ueberspringen", "uebersprungen")]
)
def test_knoepfe_im_pausenfenster(anwendung, knopf, ergebnis):
    s = anwendung.steuerung
    s.augenpause.aktive_zeit(20 * 60)
    s.tick()
    assert anwendung.pause.isVisible()
    getattr(anwendung.pause, knopf).click()
    assert not anwendung.pause.isVisible()
    assert s.augenpausen_heute() == {ergebnis: 1}


def test_countdown_laeuft_ab(anwendung):
    s = anwendung.steuerung
    s.augenpause.erscheint()
    anwendung.pause.starten(1)
    assert anwendung.pause.isVisible()
    QTest.qWait(1300)
    assert not anwendung.pause.isVisible()
    assert s.augenpausen_heute() == {"gemacht": 1}


def test_einstellungen_wirken(anwendung):
    seite = anwendung.fenster.einstellungen
    seite.intervall.setValue(45)
    assert anwendung.steuerung.augenpause.rest_s == 45 * 60
    seite.autostart.click()
    assert anwendung.steuerung.system.autostart_aktiv()
    assert anwendung.tray.autostart.isChecked()


def test_dunkelmodus_wirkt(anwendung):
    anwendung.steuerung.darstellung_setzen("dunkel")
    assert design.farben() is design.DUNKEL
    anwendung.steuerung.darstellung_setzen("hell")
    assert design.farben() is design.HELL
