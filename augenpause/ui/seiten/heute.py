from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QProgressBar, QPushButton

from ...daten.speicher import AUGENPAUSE, GEMACHT, LANGE_PAUSE, UEBERSPRUNGEN, VERSCHOBEN
from ...kern.schlaf import dauer_min
from ...kern.statistik import ABENDS, MORGENS
from ...steuerung import Steuerung
from .. import texte
from ..bausteine import Karte, Seite, beschriftung, uhrzeitfeld


class HeuteSeite(Seite):
    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__("Heute")
        self._steuerung = steuerung

        zeit = Karte("PC-Zeit")
        self.zeit = beschriftung(name="Gross")
        self.plan = beschriftung()
        self.status = beschriftung(name="Gedaempft")
        self.anhalten = QPushButton()
        self.anhalten.clicked.connect(lambda: steuerung.anhalten(not steuerung.angehalten))
        reihe = QHBoxLayout()
        reihe.addWidget(self.status, 1)
        reihe.addWidget(self.anhalten)
        zeit.inhalt.addWidget(self.zeit)
        zeit.inhalt.addWidget(self.plan)
        zeit.inhalt.addLayout(reihe)
        self.aufbau.addWidget(zeit)

        reihe = QHBoxLayout()
        reihe.setSpacing(16)
        self._pausen = {}
        for art, titel, erinnerung in (
            (AUGENPAUSE, "Nächste Augenpause", steuerung.augenpause),
            (LANGE_PAUSE, "Nächste lange Pause", steuerung.lange_pause),
        ):
            karte = Karte(titel)
            naechste = beschriftung(name="Mittel")
            balken = QProgressBar()
            balken.setRange(0, 1000)
            balken.setTextVisible(False)
            balken.setAccessibleName(titel)
            zaehler = beschriftung(name="Gedaempft")
            for feld in (naechste, balken, zaehler):
                karte.inhalt.addWidget(feld)
            self._pausen[art] = erinnerung, naechste, balken, zaehler
            reihe.addWidget(karte, 1)
        self.aufbau.addLayout(reihe)

        schlaf = Karte("Schlaf letzte Nacht")
        eintrag = steuerung.werte_heute().schlaf
        self.bett = uhrzeitfeld(eintrag.bett if eintrag else steuerung.schlafplan["bett"])
        self.auf = uhrzeitfeld(eintrag.auf if eintrag else steuerung.schlafplan["auf"])
        self.schlafdauer = beschriftung()
        self.schlaf_speichern = QPushButton("Speichern")
        self.schlaf_speichern.clicked.connect(self._schlaf_speichern)
        for feld in (self.bett, self.auf):
            feld.setKeyboardTracking(True)
            feld.timeChanged.connect(self._schlafdauer_zeigen)
        reihe = QHBoxLayout()
        reihe.setSpacing(10)
        for text, feld in (("Ins Bett", self.bett), ("Aufgestanden", self.auf)):
            name = beschriftung(text)
            name.setWordWrap(False)
            name.setBuddy(feld)
            reihe.addWidget(name)
            reihe.addWidget(feld)
        reihe.addWidget(self.schlafdauer, 1)
        reihe.addWidget(self.schlaf_speichern)
        schlaf.inhalt.addLayout(reihe)
        self.schlafstand = beschriftung(name="Gedaempft")
        schlaf.inhalt.addWidget(self.schlafstand)
        self.aufbau.addWidget(schlaf)

        check = Karte("Augen-Check")
        self.checkstand = beschriftung(name="Gedaempft")
        check.inhalt.addWidget(self.checkstand)
        self.aufbau.addWidget(check)
        self.aufbau.addStretch()

        steuerung.aktualisiert.connect(self.aktualisieren)
        self._schlafdauer_zeigen()
        self.aktualisieren()

    def _schlafdauer_zeigen(self) -> None:
        minuten = dauer_min(self.bett.time().toPython(), self.auf.time().toPython())
        self.schlafdauer.setText(texte.dauer(minuten * 60))
        self.schlaf_speichern.setEnabled(minuten > 0)

    def _schlaf_speichern(self) -> None:
        self._steuerung.schlaf_eintragen(self.bett.time().toPython(), self.auf.time().toPython())

    def aktualisieren(self) -> None:
        s = self._steuerung
        werte = s.werte_heute()
        self.zeit.setText(texte.dauer(werte.pc_zeit_s))
        self.plan.setText(texte.plan_heute(s))
        self.status.setText(texte.status(s))
        self.anhalten.setText("Fortsetzen" if s.angehalten else "Messung anhalten")
        for art, (erinnerung, naechste, balken, zaehler) in self._pausen.items():
            naechste.setText(texte.naechste_pause(erinnerung, s.vollbild))
            balken.setValue(round(erinnerung.fortschritt * 1000))
            zaehler.setText(
                f"Heute: {werte.pausen_anzahl(art, GEMACHT)} gemacht, "
                f"{werte.pausen_anzahl(art, VERSCHOBEN)} verschoben, "
                f"{werte.pausen_anzahl(art, UEBERSPRUNGEN)} übersprungen"
            )
        if werte.schlaf:
            self.schlafstand.setText(
                f"Gespeichert: {werte.schlaf.bett} bis {werte.schlaf.auf} Uhr, "
                f"{texte.dauer(werte.schlaf.minuten * 60)}"
            )
        else:
            self.schlafstand.setText("Für heute noch nicht eingetragen.")
        self.checkstand.setText(
            ", ".join(
                f"{zeit}: {'erledigt' if zeit in werte.checks else 'offen'}"
                for zeit in (MORGENS, ABENDS)
            ).capitalize()
        )
