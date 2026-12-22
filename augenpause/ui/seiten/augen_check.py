from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QSlider,
)

from ...kern.statistik import ABENDS, MORGENS, AugenCheck, check_vorgabe
from ...steuerung import Steuerung
from .. import texte
from ..bausteine import Karte, Seite, beschriftung, ohne_mausrad


class _Auswahl(QHBoxLayout):
    """Mehrere Optionen, von denen genau eine gewählt ist."""

    def __init__(self, optionen: dict[str, str]) -> None:
        super().__init__()
        self.setSpacing(18)
        self.gruppe = QButtonGroup(self)
        self.knoepfe = {}
        for wert, text in optionen.items():
            knopf = QRadioButton(text)
            self.gruppe.addButton(knopf)
            self.addWidget(knopf)
            self.knoepfe[wert] = knopf
        self.addStretch()

    def wert(self) -> str:
        return next(wert for wert, knopf in self.knoepfe.items() if knopf.isChecked())

    def setzen(self, wert: str) -> None:
        self.knoepfe[wert].setChecked(True)


class AugenCheckSeite(Seite):
    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__("Augen-Check")
        self._steuerung = steuerung
        self._tag, tageszeit = check_vorgabe(steuerung.jetzt())

        self.formular = Karte("")
        self._titel = self.formular.inhalt.itemAt(0).widget()
        raster = QGridLayout()
        raster.setHorizontalSpacing(20)
        raster.setVerticalSpacing(14)
        raster.setColumnStretch(1, 1)
        self.tageszeit = _Auswahl({MORGENS: "Morgens", ABENDS: "Abends"})
        self.tageszeit.setzen(tageszeit)
        self.tageszeit.gruppe.buttonClicked.connect(self._laden)
        self.muedigkeit, self.trockenheit = self._regler("Müdigkeit"), self._regler("Trockenheit")
        self.lid = _Auswahl({"normal": "Normal", "schwer": "Schwer"})
        self.seite = _Auswahl({"links": "Links", "rechts": "Rechts", "beide": "Beide"})
        self.notiz = QLineEdit()
        self.notiz.setMaxLength(500)
        self.notiz.setPlaceholderText("Optional")
        self.notiz.setAccessibleName("Notiz")
        zeilen = (
            ("Wann", self.tageszeit),
            ("Müdigkeit (0 bis 10)", self.muedigkeit),
            ("Trockenheit (0 bis 10)", self.trockenheit),
            ("Lidgefühl", self.lid),
            ("Seite", self.seite),
            ("Notiz", self.notiz),
        )
        for nr, (name, feld) in enumerate(zeilen):
            raster.addWidget(beschriftung(name), nr, 0)
            if feld is self.notiz:
                raster.addWidget(feld, nr, 1)
            else:
                raster.addLayout(feld[0] if isinstance(feld, tuple) else feld, nr, 1)
        self.formular.inhalt.addLayout(raster)
        self.speichern = QPushButton("Speichern", objectName="Haupt")
        self.speichern.clicked.connect(self._speichern)
        self.stand = beschriftung(name="Gedaempft")
        reihe = QHBoxLayout()
        reihe.addWidget(self.stand, 1)
        reihe.addWidget(self.speichern)
        self.formular.inhalt.addLayout(reihe)
        self.aufbau.addWidget(self.formular)

        sicherheit = Karte("Wann zum Arzt?", "Warnkarte")
        for text in (
            "Hängt ein Lid sichtbar, ist nur eine Seite betroffen oder wird es nicht besser: "
            "Geh zum Augenarzt.",
            "Bei Doppelbildern, ungleichen Pupillen, starken Kopfschmerzen oder Schwäche: "
            "Sofort in die Notaufnahme oder 112 anrufen.",
        ):
            sicherheit.inhalt.addWidget(beschriftung(text))
        sicherheit.inhalt.addWidget(
            beschriftung("AugenPause stellt keine Diagnosen.", "Gedaempft")
        )
        self.aufbau.addWidget(sicherheit)
        self.aufbau.addStretch()
        self._laden()

    @staticmethod
    def _regler(name: str) -> tuple[QHBoxLayout, QSlider]:
        regler = QSlider(Qt.Orientation.Horizontal)
        regler.setRange(0, 10)
        regler.setPageStep(1)
        regler.setMinimumHeight(26)
        regler.setAccessibleName(name)
        ohne_mausrad(regler)
        zahl = beschriftung("0", "Mittel")
        zahl.setFixedWidth(30)
        regler.valueChanged.connect(lambda wert: zahl.setText(str(wert)))
        reihe = QHBoxLayout()
        reihe.addWidget(regler, 1)
        reihe.addWidget(zahl)
        return reihe, regler

    def showEvent(self, ereignis) -> None:
        super().showEvent(ereignis)
        # Das Fenster kann tagelang offen sein: Tag und Tageszeit neu bestimmen,
        # aber nur bei einem Wechsel, damit nichts Angefangenes verloren geht.
        tag, tageszeit = check_vorgabe(self._steuerung.jetzt())
        if tag != self._tag:
            self._tag = tag
            self.tageszeit.setzen(tageszeit)
            self._laden()

    def _laden(self) -> None:
        self._titel.setText(texte.datum(self._tag))
        werte = self._steuerung.speicher.tageswerte(self._tag, self._tag)[0]
        vorhanden = werte.checks.get(self.tageszeit.wert())
        check = vorhanden or AugenCheck(0, 0, "normal", "beide")
        self.muedigkeit[1].setValue(check.muedigkeit)
        self.trockenheit[1].setValue(check.trockenheit)
        self.lid.setzen(check.lid)
        self.seite.setzen(check.seite)
        self.notiz.setText(check.notiz)
        self.stand.setText("Gespeichert" if vorhanden else "Noch nicht eingetragen")

    def _speichern(self) -> None:
        check = AugenCheck(
            self.muedigkeit[1].value(),
            self.trockenheit[1].value(),
            self.lid.wert(),
            self.seite.wert(),
            self.notiz.text().strip(),
        )
        self._steuerung.check_eintragen(self._tag, self.tageszeit.wert(), check)
        self.stand.setText(f"Gespeichert um {self._steuerung.jetzt():%H:%M} Uhr")
