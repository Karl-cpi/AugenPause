from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QProgressBar, QPushButton

from ...daten.speicher import GEMACHT, UEBERSPRUNGEN, VERSCHOBEN
from ...steuerung import Steuerung
from .. import texte
from ..bausteine import Karte, Seite, beschriftung


class HeuteSeite(Seite):
    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__("Heute")
        self._steuerung = steuerung

        zeit = Karte("PC-Zeit")
        self.zeit = beschriftung(name="Gross")
        self.status = beschriftung(name="Gedaempft")
        self.anhalten = QPushButton()
        self.anhalten.clicked.connect(lambda: steuerung.anhalten(not steuerung.angehalten))
        reihe = QHBoxLayout()
        reihe.addWidget(self.status, 1)
        reihe.addWidget(self.anhalten)
        zeit.inhalt.addWidget(self.zeit)
        zeit.inhalt.addLayout(reihe)

        pause = Karte("Nächste Augenpause")
        self.naechste = beschriftung(name="Mittel")
        self.balken = QProgressBar()
        self.balken.setRange(0, 1000)
        self.balken.setTextVisible(False)
        self.balken.setAccessibleName("Fortschritt bis zur nächsten Augenpause")
        self.zaehler = beschriftung(name="Gedaempft")
        pause.inhalt.addWidget(self.naechste)
        pause.inhalt.addWidget(self.balken)
        pause.inhalt.addWidget(self.zaehler)

        self.aufbau.addWidget(zeit)
        self.aufbau.addWidget(pause)
        self.aufbau.addStretch()

        steuerung.aktualisiert.connect(self.aktualisieren)
        self.aktualisieren()

    def aktualisieren(self) -> None:
        s = self._steuerung
        self.zeit.setText(texte.dauer(s.pc_zeit_heute_s))
        self.status.setText(texte.status(s))
        self.anhalten.setText("Fortsetzen" if s.angehalten else "Messung anhalten")
        self.naechste.setText(texte.naechste_pause(s))
        self.balken.setValue(round(s.augenpause.fortschritt * 1000))
        anzahl = s.augenpausen_heute()
        self.zaehler.setText(
            f"Heute: {anzahl.get(GEMACHT, 0)} gemacht, "
            f"{anzahl.get(VERSCHOBEN, 0)} verschoben, "
            f"{anzahl.get(UEBERSPRUNGEN, 0)} übersprungen"
        )
