"""Prüft Steuerung, Speicher und Oberfläche zusammen, mit gestellter Uhr."""

import csv
from datetime import date, datetime, time, timedelta

import pytest
from PySide6.QtTest import QTest

from augenpause.app import Anwendung
from augenpause.daten.speicher import (
    AUGENPAUSE,
    GEMACHT,
    LANGE_PAUSE,
    UEBERSPRUNGEN,
    VERSCHOBEN,
    Speicher,
)
from augenpause.kern.statistik import ABENDS, MORGENS, AugenCheck, Schlaf
from augenpause.kern.zeitmessung import Zustand
from augenpause.kern.zeitplan import Tagesplan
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
        self.steuerung.pause_starten.connect(lambda *p: self.pausen.append(p))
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
    assert ablauf.pausen == [(AUGENPAUSE, 20)]


def test_testmodus_erinnert_nach_20_sekunden(app):
    ablauf = Ablauf(TEST)
    ablauf.vorspulen(19)
    assert ablauf.pausen == []
    ablauf.vorspulen(1)
    assert ablauf.pausen == [(AUGENPAUSE, 20)]


def test_countdown_zaehlt_nicht_als_pc_zeit(ablauf):
    ablauf.vorspulen(20 * 60)
    ablauf.vorspulen(20)
    ablauf.steuerung.pause_beenden(AUGENPAUSE, GEMACHT)
    assert ablauf.steuerung.pc_zeit_heute_s == 20 * 60
    assert ablauf.steuerung.zustand is Zustand.AKTIV
    assert ablauf.steuerung.werte_heute().pausen == {AUGENPAUSE: {GEMACHT: 1}}


def test_vollbild_haelt_erinnerung_zurueck(ablauf):
    ablauf.system.ist_vollbild = True
    ablauf.vorspulen(60 * 60)
    assert ablauf.pausen == []
    ablauf.system.ist_vollbild = False
    ablauf.vorspulen(1)
    # Beides wurde gesammelt und kommt nacheinander, die lange Pause zuerst.
    assert ablauf.pausen == [(LANGE_PAUSE, 300)]
    ablauf.steuerung.pause_beenden(LANGE_PAUSE, UEBERSPRUNGEN)
    assert ablauf.pausen[1:] == [(AUGENPAUSE, 20)]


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
    assert anwendung.pausen[AUGENPAUSE].isVisible()
    getattr(anwendung.pausen[AUGENPAUSE], knopf).click()
    assert not anwendung.pausen[AUGENPAUSE].isVisible()
    assert s.werte_heute().pausen == {AUGENPAUSE: {ergebnis: 1}}


def test_countdown_laeuft_ab(anwendung):
    s = anwendung.steuerung
    s.augenpause.erscheint()
    anwendung.pausen[AUGENPAUSE].starten(1)
    assert anwendung.pausen[AUGENPAUSE].isVisible()
    QTest.qWait(1300)
    assert not anwendung.pausen[AUGENPAUSE].isVisible()
    assert s.werte_heute().pausen == {AUGENPAUSE: {GEMACHT: 1}}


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


def test_lange_pause_nach_60_minuten_ersetzt_augenpause(ablauf):
    for _ in range(2):
        ablauf.vorspulen(20 * 60)
        ablauf.steuerung.pause_beenden(AUGENPAUSE, GEMACHT)
    ablauf.vorspulen(20 * 60)
    assert [art for art, _ in ablauf.pausen] == [AUGENPAUSE, AUGENPAUSE, LANGE_PAUSE]
    ablauf.steuerung.pause_beenden(LANGE_PAUSE, GEMACHT)
    assert len(ablauf.pausen) == 3
    assert ablauf.steuerung.augenpause.rest_s == 20 * 60


def test_lange_pause_zaehlt_nur_bei_weiterarbeit(ablauf):
    ablauf.steuerung.lange_pause.erscheint()
    ablauf.vorspulen(60)
    assert ablauf.steuerung.pc_zeit_heute_s == 60
    ablauf.system.leerlauf = 10
    ablauf.vorspulen(60)
    assert ablauf.steuerung.pc_zeit_heute_s == 60


def test_hinweis_auf_tageslimit(ablauf):
    s = ablauf.steuerung
    gemeldet = []
    s.hinweis_geaendert.connect(gemeldet.append)
    s.schlafplan["erinnern"] = False
    s.tagesplan_setzen(0, Tagesplan(limit=True, limit_min=15))
    ablauf.vorspulen(5 * 60 - 1)
    assert s.hinweis is None
    ablauf.vorspulen(1)
    assert s.hinweis.rest_min == 10
    ablauf.vorspulen(120)
    assert s.hinweis.rest_min == 8
    s.hinweis_verschieben()
    ablauf.vorspulen(299)
    assert s.hinweis is None
    ablauf.vorspulen(1)
    assert s.hinweis.rest_min == 3
    s.hinweis_erledigen()
    ablauf.vorspulen(600)
    assert s.hinweis is None
    assert gemeldet[-1] is None


def test_hinweis_auf_ende_wartet_auf_vollbild(app):
    ablauf = Ablauf(beginn=datetime(2026, 1, 5, 19, 49))
    s = ablauf.steuerung
    s.tagesplan_setzen(0, Tagesplan(fenster=True, von="14:00", bis="20:00"))
    ablauf.system.ist_vollbild = True
    ablauf.vorspulen(5 * 60)
    assert s.hinweis is None
    ablauf.system.ist_vollbild = False
    ablauf.vorspulen(1)
    assert s.hinweis.rest_min == 6


def test_offener_hinweis_verschwindet_wenn_plan_geaendert_wird(app):
    ablauf = Ablauf(beginn=datetime(2026, 1, 5, 19, 55))
    s = ablauf.steuerung
    s.tagesplan_setzen(0, Tagesplan(fenster=True, bis="20:00"))
    ablauf.vorspulen(1)
    assert s.hinweis
    s.tagesplan_setzen(0, Tagesplan(fenster=True, bis="21:00"))
    ablauf.vorspulen(1)
    assert s.hinweis is None


def test_hinweisfenster(app):
    a = Anwendung(app, ErsatzSystem(), Speicher(":memory:", STANDARD), NORMAL)
    s = a.steuerung
    s.schlafplan["erinnern"] = False
    s.zeitplan = [Tagesplan(limit=True, limit_min=5)] * 7
    s.tick()
    assert a.hinweis.isVisible()
    assert a.hinweis.titel.text() == "Tageslimit fast erreicht"
    # Schon beim ersten Anzeigen ist Platz für Text und Knöpfe.
    app.processEvents()
    text, knopf = a.hinweis.text, a.hinweis.spaeter
    assert text.height() >= text.heightForWidth(text.width())
    assert knopf.height() >= knopf.sizeHint().height()
    a.hinweis.ueberspringen.click()
    assert not a.hinweis.isVisible()
    a._aufraeumen()


def test_zeitplan_seite_speichert(anwendung):
    an, von, _bis, limit, menge = anwendung.fenster.zeitplan.zeilen[2]
    an.click()
    von.setTime(time(15, 30))
    limit.click()
    menge.setTime(time(1, 45))
    gespeichert = Tagesplan(**anwendung.speicher.einstellung("zeitplan")[2])
    assert gespeichert == Tagesplan(True, "15:30", "20:00", True, 105)


def test_schlaf_eintragen(anwendung):
    seite = anwendung.fenster.heute
    seite.bett.setTime(time(23, 30))
    seite.auf.setTime(time(7, 0))
    assert seite.schlafdauer.text() == "7 Std. 30 Min."
    seite.schlaf_speichern.click()
    eintrag = anwendung.steuerung.werte_heute().schlaf
    assert (eintrag.bett, eintrag.auf) == ("23:30", "07:00")


def test_augen_check_eintragen_und_wieder_laden(anwendung):
    seite = anwendung.fenster.augen_check
    seite.tageszeit.knoepfe[MORGENS].click()
    seite.muedigkeit[1].setValue(7)
    seite.trockenheit[1].setValue(3)
    seite.lid.setzen("schwer")
    seite.seite.setzen("links")
    seite.notiz.setText("wenig geschlafen")
    seite.speichern.click()
    seite.tageszeit.knoepfe[ABENDS].click()
    assert seite.muedigkeit[1].value() == 0
    seite.tageszeit.knoepfe[MORGENS].click()
    assert seite.muedigkeit[1].value() == 7
    tag = seite._tag
    checks = anwendung.speicher.tageswerte(tag, tag)[0].checks
    assert checks == {MORGENS: AugenCheck(7, 3, "schwer", "links", "wenig geschlafen")}


def test_statistik_und_csv(anwendung, tmp_path):
    speicher, seite = anwendung.speicher, anwendung.fenster.statistik
    tag = date(2026, 1, 7)
    speicher.pc_zeit_addieren(tag, 5400)
    speicher.pause_eintragen(datetime(2026, 1, 7, 12), AUGENPAUSE, GEMACHT)
    speicher.pause_eintragen(datetime(2026, 1, 7, 13), LANGE_PAUSE, VERSCHOBEN)
    speicher.schlaf_setzen(tag, Schlaf("23:00", "07:00", 480))
    speicher.check_setzen(tag, ABENDS, AugenCheck(5, 2, "normal", "beide", "müde; später"))

    seite._tag = tag
    seite.aktualisieren()
    assert seite.tagesfelder["PC-Zeit"].text() == "1 Std. 30 Min."
    seite.umschalter.button(1).click()
    assert seite.zeitraum.text() == "05.01. bis 11.01.2026"
    assert [seite.tabelle.item(2, s).text() for s in range(8)] == [
        "Mi 07.01.", "1:30", "1", "0", "8:00", "– / 5", "– / 2", "– / normal",
    ]  # fmt: skip

    pfad = tmp_path / "export.csv"
    seite.export_schreiben(str(pfad))
    with open(pfad, encoding="utf-8-sig", newline="") as datei:
        zeilen = list(csv.DictReader(datei, delimiter=";"))
    assert len(zeilen) == 1
    assert zeilen[0]["Datum"] == "07.01.2026"
    assert zeilen[0]["PC-Zeit (Min.)"] == "90"
    assert zeilen[0]["Lange Pausen verschoben"] == "1"
    assert zeilen[0]["Schlaf (Min.)"] == "480"
    assert zeilen[0]["Abends: Notiz"] == "müde; später"
    assert zeilen[0]["Morgens: Müdigkeit"] == ""


def test_datenbank_aus_etappe_1_wird_weiter_genutzt(tmp_path):
    import sqlite3

    pfad = tmp_path / "alt.db"
    alt = sqlite3.connect(pfad)
    alt.execute("CREATE TABLE pc_zeit (tag TEXT PRIMARY KEY, sekunden REAL NOT NULL)")
    alt.execute("INSERT INTO pc_zeit VALUES ('2026-01-05', 60)")
    alt.commit()
    alt.close()
    speicher = Speicher(pfad, STANDARD)
    assert [t.pc_zeit_s for t in speicher.alle_tage()] == [60]
    speicher.schliessen()
