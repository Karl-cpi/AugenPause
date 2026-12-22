from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QFormLayout, QSpinBox

from ...daten.speicher import AUGENPAUSE, LANGE_PAUSE
from ...steuerung import Steuerung
from ..bausteine import Kaestchen, Karte, Seite, beschriftung, ohne_mausrad


class EinstellungenSeite(Seite):
    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__("Einstellungen")
        self._steuerung = steuerung
        einstellung = steuerung.speicher.einstellung

        pause = Karte("Augenpause")
        self.intervall = self._zahl(1, 120, " Min.", einstellung("augenpause_intervall_min"))
        self.intervall.valueChanged.connect(
            lambda wert: steuerung.intervall_setzen(AUGENPAUSE, wert)
        )
        self.dauer = self._zahl(5, 300, " Sek.", einstellung("augenpause_dauer_s"))
        self.dauer.valueChanged.connect(
            lambda wert: steuerung.einstellung_setzen("augenpause_dauer_s", wert)
        )
        formular = QFormLayout()
        formular.setHorizontalSpacing(24)
        formular.setVerticalSpacing(10)
        formular.addRow("Erinnern alle (aktive Zeit)", self.intervall)
        formular.addRow("Dauer der Pause", self.dauer)
        pause.inhalt.addLayout(formular)

        lang = Karte("Lange Pause")
        self.lang_intervall = self._zahl(
            15, 240, " Min.", einstellung("lange_pause_intervall_min")
        )
        self.lang_intervall.valueChanged.connect(
            lambda wert: steuerung.intervall_setzen(LANGE_PAUSE, wert)
        )
        self.lang_dauer = self._zahl(1, 60, " Min.", einstellung("lange_pause_dauer_min"))
        self.lang_dauer.valueChanged.connect(
            lambda wert: steuerung.einstellung_setzen("lange_pause_dauer_min", wert)
        )
        formular = QFormLayout()
        formular.setHorizontalSpacing(24)
        formular.setVerticalSpacing(10)
        formular.addRow("Erinnern alle (aktive Zeit)", self.lang_intervall)
        formular.addRow("Dauer der Pause", self.lang_dauer)
        lang.inhalt.addLayout(formular)

        allgemein = Karte("Allgemein")
        self.darstellung = QComboBox()
        for text, wert in (("Wie Windows", "system"), ("Hell", "hell"), ("Dunkel", "dunkel")):
            self.darstellung.addItem(text, wert)
        self.darstellung.setCurrentIndex(self.darstellung.findData(einstellung("darstellung")))
        self.darstellung.currentIndexChanged.connect(
            lambda: steuerung.darstellung_setzen(self.darstellung.currentData())
        )
        self.darstellung.setFixedWidth(150)
        ohne_mausrad(self.darstellung)
        self.autostart = Kaestchen("Mit Windows starten")
        self.autostart.setChecked(steuerung.system.autostart_aktiv())
        self.autostart.clicked.connect(steuerung.autostart_setzen)
        steuerung.autostart_geaendert.connect(self.autostart.setChecked)
        formular = QFormLayout()
        formular.setHorizontalSpacing(24)
        formular.setVerticalSpacing(10)
        formular.addRow("Darstellung", self.darstellung)
        formular.addRow(self.autostart)
        allgemein.inhalt.addLayout(formular)

        self.aufbau.addWidget(pause)
        self.aufbau.addWidget(lang)
        self.aufbau.addWidget(allgemein)
        self.aufbau.addWidget(
            beschriftung(
                "Alle Daten bleiben auf diesem PC. Gespeichert werden nur Zeiten, Pausen, "
                "deine eigenen Einträge und Einstellungen, keine Tasten, Fenstertitel oder Bildschirminhalte.",
                "Gedaempft",
            )
        )
        self.aufbau.addStretch()

    @staticmethod
    def _zahl(von: int, bis: int, einheit: str, wert: int) -> QSpinBox:
        feld = QSpinBox()
        feld.setRange(von, bis)
        feld.setSuffix(einheit)
        feld.setValue(wert)
        feld.setFixedWidth(150)
        ohne_mausrad(feld)
        # Sonst würde beim Tippen von "30" kurz "3" gelten.
        feld.setKeyboardTracking(False)
        return feld
