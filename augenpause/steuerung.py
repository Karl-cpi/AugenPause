"""Verbindet Messung, Erinnerungen, Speicher und Oberfläche im Sekundentakt."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import date, datetime
from datetime import time as Uhrzeit

from PySide6.QtCore import QObject, QTimer, Signal

from .daten.speicher import (
    AUGENPAUSE,
    GEMACHT,
    LANGE_PAUSE,
    UEBERSPRUNGEN,
    VERSCHOBEN,
    Speicher,
)
from .kern import schlaf, zeitplan
from .kern.erinnerungen import Erinnerung
from .kern.statistik import AugenCheck, Schlaf, Tageswerte
from .kern.zeitmessung import Zeitmesser, Zustand
from .kern.zeitplan import Hinweis, Hinweisliste, Tagesplan
from .konfig import VERSCHIEBEN_S, Betriebsart

SPEICHERN_ALLE_S = 30.0
# Während der langen Pause zählt nur, wer wirklich weiterarbeitet.
LEERLAUF_IN_PAUSE_S = 5.0


class Steuerung(QObject):
    aktualisiert = Signal()
    pause_starten = Signal(str, int)  # Art, Dauer in echten Sekunden
    hinweis_geaendert = Signal(object)  # Hinweis oder None
    autostart_geaendert = Signal(bool)
    darstellung_geaendert = Signal(str)

    def __init__(
        self,
        system,
        speicher: Speicher,
        betriebsart: Betriebsart,
        uhr: Callable[[], float] = time.monotonic,
        jetzt: Callable[[], datetime] = datetime.now,
    ) -> None:
        super().__init__()
        self.system = system
        self.speicher = speicher
        self.betriebsart = betriebsart
        self.jetzt = jetzt
        self._uhr = uhr

        einstellung = speicher.einstellung
        self._messer = Zeitmesser(betriebsart.leerlauf_grenze_s, betriebsart.faktor)
        self.augenpause = Erinnerung(einstellung("augenpause_intervall_min") * 60, VERSCHIEBEN_S)
        self.lange_pause = Erinnerung(einstellung("lange_pause_intervall_min") * 60, VERSCHIEBEN_S)
        self._erinnerungen = {AUGENPAUSE: self.augenpause, LANGE_PAUSE: self.lange_pause}
        self.zeitplan = [Tagesplan(**tag) for tag in einstellung("zeitplan")]
        self.schlafplan = einstellung("schlafplan")
        self._hinweise = Hinweisliste(VERSCHIEBEN_S / betriebsart.faktor)
        self.hinweis: Hinweis | None = None

        self.zustand = Zustand.AKTIV
        self.vollbild = False
        self.angehalten = False

        self._tag = jetzt().date()
        self._gespeichert_s = speicher.pc_zeit(self._tag)
        self._ungespeichert_s = 0.0
        self._zuletzt_gespeichert = uhr()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self.tick)

    def starten(self) -> None:
        self.tick()
        self._timer.start()

    def beenden(self) -> None:
        self._timer.stop()
        self.sichern()

    # Takt

    def tick(self) -> None:
        heute = self.jetzt().date()
        if heute != self._tag:
            self.sichern()
            self._tag = heute
            self._gespeichert_s = self.speicher.pc_zeit(heute)

        messung = self._messer.tick(
            self._uhr(),
            self.system.leerlauf_s(),
            gesperrt=self.system.gesperrt(),
            augenpause=self.augenpause.sichtbar,
            angehalten=self.angehalten,
            leerlauf_grenze_s=LEERLAUF_IN_PAUSE_S if self.lange_pause.sichtbar else None,
        )
        self.zustand = messung.zustand
        self.vollbild = self.system.vollbild()
        self._ungespeichert_s += messung.aktive_sekunden
        if not self.lange_pause.sichtbar:
            for erinnerung in self._erinnerungen.values():
                erinnerung.aktive_zeit(messung.aktive_sekunden)

        if self._uhr() - self._zuletzt_gespeichert >= SPEICHERN_ALLE_S:
            self.sichern()
        self._pause_pruefen()
        self._hinweis_pruefen()
        self.aktualisiert.emit()

    def _pause_pruefen(self) -> None:
        if any(e.sichtbar for e in self._erinnerungen.values()):
            return
        # Sind beide fällig, geht die lange Pause vor.
        for art in (LANGE_PAUSE, AUGENPAUSE):
            erinnerung = self._erinnerungen[art]
            if erinnerung.soll_erscheinen(self.zustand is Zustand.AKTIV, self.vollbild):
                erinnerung.erscheint()
                self.pause_starten.emit(art, self._pausendauer_s(art))
                return

    def _pausendauer_s(self, art: str) -> int:
        if art == AUGENPAUSE:
            return self.speicher.einstellung("augenpause_dauer_s")
        sekunden = self.speicher.einstellung("lange_pause_dauer_min") * 60
        return max(5, round(sekunden / self.betriebsart.faktor))

    def _hinweis_pruefen(self) -> None:
        kandidaten = self._moegliche_hinweise()
        if self.hinweis:
            # Offener Hinweis: Restzeit nachführen oder schließen, wenn überholt.
            passend = [h for h in kandidaten if h and h.schluessel == self.hinweis.schluessel]
            neu = passend[0] if passend else None
        elif self.zustand is Zustand.AKTIV and not self.vollbild:
            neu = self._hinweise.naechster(kandidaten, self._uhr())
        else:
            return
        if neu != self.hinweis:
            self.hinweis = neu
            self.hinweis_geaendert.emit(neu)

    def _moegliche_hinweise(self) -> list[Hinweis | None]:
        jetzt = self.jetzt()
        hinweise = [
            zeitplan.hinweis_ende(self.zeitplan, jetzt),
            zeitplan.hinweis_limit(self.zeitplan, self._tag, self.pc_zeit_heute_s),
        ]
        if self.schlafplan["erinnern"]:
            bett, auf = (Uhrzeit.fromisoformat(self.schlafplan[k]) for k in ("bett", "auf"))
            hinweise.append(zeitplan.hinweis_bettzeit(bett, auf, jetzt))
        return hinweise

    def sichern(self) -> None:
        self._zuletzt_gespeichert = self._uhr()
        if self._ungespeichert_s > 0:
            self.speicher.pc_zeit_addieren(self._tag, self._ungespeichert_s)
            self._gespeichert_s += self._ungespeichert_s
            self._ungespeichert_s = 0.0

    # Werte für die Oberfläche

    @property
    def heute(self) -> date:
        return self._tag

    @property
    def pc_zeit_heute_s(self) -> float:
        return self._gespeichert_s + self._ungespeichert_s

    def werte_heute(self) -> Tageswerte:
        werte = self.speicher.tageswerte(self._tag, self._tag)[0]
        werte.pc_zeit_s = self.pc_zeit_heute_s
        return werte

    # Aktionen

    def anhalten(self, an: bool) -> None:
        if an != self.angehalten:
            self.angehalten = an
            self.tick()

    def pause_beenden(self, art: str, ergebnis: str) -> None:
        if ergebnis == VERSCHOBEN:
            self._erinnerungen[art].verschieben()
        else:
            self._erinnerungen[art].abschliessen()
        if art == LANGE_PAUSE and ergebnis == GEMACHT:
            # Wer sich bewegt hat, hat auch die Augen ausgeruht.
            self.augenpause.abschliessen()
        if art == AUGENPAUSE:
            # Der Rest des Countdowns soll nicht als PC-Zeit zählen.
            self._messer.tick(self._uhr(), 0.0, augenpause=True)
        self.speicher.pause_eintragen(self.jetzt(), art, ergebnis)
        self.tick()

    def hinweis_erledigen(self) -> None:
        if self.hinweis:
            self._hinweise.erledigen(self.hinweis)
            self._hinweis_schliessen()

    def hinweis_verschieben(self) -> None:
        if self.hinweis:
            self._hinweise.verschieben(self.hinweis, self._uhr())
            self._hinweis_schliessen()

    def _hinweis_schliessen(self) -> None:
        self.hinweis = None
        self.hinweis_geaendert.emit(None)

    def schlaf_eintragen(self, bett: Uhrzeit, auf: Uhrzeit) -> None:
        minuten = schlaf.dauer_am_tag_min(self._tag, bett, auf)
        eintrag = Schlaf(bett.strftime("%H:%M"), auf.strftime("%H:%M"), minuten)
        self.speicher.schlaf_setzen(self._tag, eintrag)
        self.aktualisiert.emit()

    def check_eintragen(self, tag: date, tageszeit: str, check: AugenCheck) -> None:
        self.speicher.check_setzen(tag, tageszeit, check)
        self.aktualisiert.emit()

    # Einstellungen

    def intervall_setzen(self, art: str, minuten: int) -> None:
        self.speicher.einstellung_setzen(f"{art}_intervall_min", minuten)
        self._erinnerungen[art].intervall_setzen(minuten * 60)
        self.aktualisiert.emit()

    def einstellung_setzen(self, schluessel: str, wert) -> None:
        self.speicher.einstellung_setzen(schluessel, wert)

    def tagesplan_setzen(self, wochentag: int, plan: Tagesplan) -> None:
        self.zeitplan[wochentag] = plan
        self.speicher.einstellung_setzen("zeitplan", [t.als_dict() for t in self.zeitplan])
        self.aktualisiert.emit()

    def schlafplan_setzen(self, erinnern: bool, bett: Uhrzeit, auf: Uhrzeit) -> None:
        self.schlafplan = {
            "erinnern": erinnern,
            "bett": bett.strftime("%H:%M"),
            "auf": auf.strftime("%H:%M"),
        }
        self.speicher.einstellung_setzen("schlafplan", self.schlafplan)
        self.aktualisiert.emit()

    def darstellung_setzen(self, wert: str) -> None:
        self.speicher.einstellung_setzen("darstellung", wert)
        self.darstellung_geaendert.emit(wert)

    def autostart_setzen(self, an: bool) -> None:
        try:
            self.system.autostart_setzen(an)
        finally:
            # Meldet den echten Stand, auch wenn Windows die Änderung ablehnt.
            self.autostart_geaendert.emit(self.system.autostart_aktiv())
