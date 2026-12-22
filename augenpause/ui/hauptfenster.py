from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..konfig import APP_NAME
from ..steuerung import Steuerung
from .bausteine import beschriftung, scrollbar
from .seiten.augen_check import AugenCheckSeite
from .seiten.einstellungen import EinstellungenSeite
from .seiten.heute import HeuteSeite
from .seiten.statistik import StatistikSeite
from .seiten.zeitplan import ZeitplanSeite


class Hauptfenster(QMainWindow):
    geschlossen = Signal()

    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(940, 700)
        self.setMinimumSize(760, 500)

        leiste = QWidget(objectName="Seitenleiste")
        leiste.setFixedWidth(190)
        navigation = QVBoxLayout(leiste)
        navigation.setContentsMargins(12, 24, 12, 16)
        navigation.setSpacing(4)
        marke = beschriftung(APP_NAME, "Marke")
        marke.setContentsMargins(14, 0, 0, 12)
        navigation.addWidget(marke)

        self.stapel = QStackedWidget()
        gruppe = QButtonGroup(self)
        self.heute = HeuteSeite(steuerung)
        self.einstellungen = EinstellungenSeite(steuerung)
        self.zeitplan = ZeitplanSeite(steuerung)
        self.augen_check = AugenCheckSeite(steuerung)
        self.statistik = StatistikSeite(steuerung)
        for name, seite in (
            ("Heute", self.heute),
            ("Zeitplan", self.zeitplan),
            ("Augen-Check", self.augen_check),
            ("Statistik", self.statistik),
            ("Einstellungen", self.einstellungen),
        ):
            nummer = self.stapel.addWidget(scrollbar(seite))
            knopf = QPushButton(name, objectName="Navigation", checkable=True)
            knopf.setChecked(nummer == 0)
            gruppe.addButton(knopf, nummer)
            navigation.addWidget(knopf)
        gruppe.idClicked.connect(self.stapel.setCurrentIndex)
        navigation.addStretch()
        if steuerung.betriebsart.testmodus:
            navigation.addWidget(
                beschriftung("Testmodus: 1 Sekunde zählt als 1 Minute", "Testhinweis")
            )

        mitte = QWidget()
        aufbau = QHBoxLayout(mitte)
        aufbau.setContentsMargins(0, 0, 0, 0)
        aufbau.setSpacing(0)
        aufbau.addWidget(leiste)
        aufbau.addWidget(self.stapel, 1)
        self.setCentralWidget(mitte)

    def zeigen(self) -> None:
        self.setWindowState(self.windowState() & ~self.windowState().WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, ereignis) -> None:
        super().closeEvent(ereignis)
        self.geschlossen.emit()
