"""Verbindet Messung, Erinnerung, Speicher und Oberfläche im Sekundentakt."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal

from .daten.speicher import GEMACHT, UEBERSPRUNGEN, VERSCHOBEN, Speicher
from .kern.erinnerungen import Erinnerung
from .kern.zeitmessung import Zeitmesser, Zustand
from .konfig import VERSCHIEBEN_S, Betriebsart

AUGENPAUSE = "augenpause"
SPEICHERN_ALLE_S = 30.0


class Steuerung(QObject):
    aktualisiert = Signal()
    augenpause_starten = Signal(int)  # Dauer in echten Sekunden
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
        self._uhr = uhr
        self._jetzt = jetzt

        self._messer = Zeitmesser(betriebsart.leerlauf_grenze_s, betriebsart.faktor)
        self.augenpause = Erinnerung(
            speicher.einstellung("augenpause_intervall_min") * 60, VERSCHIEBEN_S
        )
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
        heute = self._jetzt().date()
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
        )
        self.zustand = messung.zustand
        self.vollbild = self.system.vollbild()
        self._ungespeichert_s += messung.aktive_sekunden
        self.augenpause.aktive_zeit(messung.aktive_sekunden)

        if self._uhr() - self._zuletzt_gespeichert >= SPEICHERN_ALLE_S:
            self.sichern()
        if self.augenpause.soll_erscheinen(self.zustand is Zustand.AKTIV, self.vollbild):
            self.augenpause.erscheint()
            self.augenpause_starten.emit(self.speicher.einstellung("augenpause_dauer_s"))
        self.aktualisiert.emit()

    def sichern(self) -> None:
        self._zuletzt_gespeichert = self._uhr()
        if self._ungespeichert_s > 0:
            self.speicher.pc_zeit_addieren(self._tag, self._ungespeichert_s)
            self._gespeichert_s += self._ungespeichert_s
            self._ungespeichert_s = 0.0

    # Werte für die Oberfläche

    @property
    def pc_zeit_heute_s(self) -> float:
        return self._gespeichert_s + self._ungespeichert_s

    def augenpausen_heute(self) -> dict[str, int]:
        return self.speicher.pausen_zaehlen(self._tag, AUGENPAUSE)

    # Aktionen

    def anhalten(self, an: bool) -> None:
        if an != self.angehalten:
            self.angehalten = an
            self.tick()

    def augenpause_gemacht(self) -> None:
        self.augenpause.abschliessen()
        self._augenpause_beendet(GEMACHT)

    def augenpause_ueberspringen(self) -> None:
        self.augenpause.abschliessen()
        self._augenpause_beendet(UEBERSPRUNGEN)

    def augenpause_verschieben(self) -> None:
        self.augenpause.verschieben()
        self._augenpause_beendet(VERSCHOBEN)

    def _augenpause_beendet(self, ergebnis: str) -> None:
        self._messer.tick(self._uhr(), 0.0, augenpause=True)
        self.speicher.pause_eintragen(self._jetzt(), AUGENPAUSE, ergebnis)
        self.tick()

    def intervall_setzen(self, minuten: int) -> None:
        self.speicher.einstellung_setzen("augenpause_intervall_min", minuten)
        self.augenpause.intervall_setzen(minuten * 60)
        self.aktualisiert.emit()

    def dauer_setzen(self, sekunden: int) -> None:
        self.speicher.einstellung_setzen("augenpause_dauer_s", sekunden)

    def darstellung_setzen(self, wert: str) -> None:
        self.speicher.einstellung_setzen("darstellung", wert)
        self.darstellung_geaendert.emit(wert)

    def autostart_setzen(self, an: bool) -> None:
        try:
            self.system.autostart_setzen(an)
        finally:
            # Meldet den echten Stand, auch wenn Windows die Änderung ablehnt.
            self.autostart_geaendert.emit(self.system.autostart_aktiv())
