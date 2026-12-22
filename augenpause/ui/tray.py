from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from ..kern.zeitmessung import Zustand
from ..konfig import APP_NAME
from ..steuerung import Steuerung
from . import texte
from .design import app_symbol


class Tray(QObject):
    oeffnen = Signal()
    beenden = Signal()

    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__()
        self._steuerung = steuerung
        self._symbole = {True: app_symbol(True), False: app_symbol(False)}
        self._zeigt_aktiv = True

        self.menue = QMenu()
        self.menue.addAction("Öffnen", self.oeffnen.emit)
        self.menue.addSeparator()
        self.anhalten = self.menue.addAction("Messung anhalten")
        self.anhalten.setCheckable(True)
        self.anhalten.triggered.connect(steuerung.anhalten)
        self.autostart = self.menue.addAction("Mit Windows starten")
        self.autostart.setCheckable(True)
        self.autostart.setChecked(steuerung.system.autostart_aktiv())
        self.autostart.triggered.connect(steuerung.autostart_setzen)
        steuerung.autostart_geaendert.connect(self.autostart.setChecked)
        self.menue.addSeparator()
        self.menue.addAction("Beenden", self.beenden.emit)

        self.symbol = QSystemTrayIcon(self._symbole[True])
        self.symbol.setContextMenu(self.menue)
        self.symbol.activated.connect(self._angeklickt)
        steuerung.aktualisiert.connect(self.aktualisieren)
        self.aktualisieren()
        self.symbol.show()

    def _angeklickt(self, grund) -> None:
        if grund == QSystemTrayIcon.ActivationReason.Trigger:
            self.oeffnen.emit()

    def aktualisieren(self) -> None:
        s = self._steuerung
        self.anhalten.setChecked(s.angehalten)
        self.symbol.setToolTip(
            f"{APP_NAME}\n{texte.status(s)}\nHeute: {texte.dauer(s.pc_zeit_heute_s)}"
        )
        aktiv = s.zustand in (Zustand.AKTIV, Zustand.AUGENPAUSE)
        if aktiv != self._zeigt_aktiv:
            self._zeigt_aktiv = aktiv
            self.symbol.setIcon(self._symbole[aktiv])

    def hinweis_laeuft_weiter(self) -> None:
        self.symbol.showMessage(
            APP_NAME,
            "Läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.",
            self._symbole[True],
        )
