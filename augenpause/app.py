"""Startet die Anwendung und verbindet ihre Teile."""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import QLibraryInfo, QLocale, QObject, QTranslator
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from .daten.speicher import AUGENPAUSE, LANGE_PAUSE, Speicher
from .konfig import APP_NAME, NORMAL, STANDARD, TEST, Betriebsart, datenordner
from .steuerung import Steuerung
from .system import system_erstellen
from .ui import design
from .ui.hauptfenster import Hauptfenster
from .ui.meldungen import Hinweisfenster, Pausenfenster
from .ui.tray import Tray


class Anwendung(QObject):
    def __init__(self, app: QApplication, system, speicher: Speicher, art: Betriebsart) -> None:
        super().__init__()
        self._app = app
        self.speicher = speicher
        app.setWindowIcon(design.app_symbol())
        design.darstellung_waehlen(speicher.einstellung("darstellung"))
        app.styleHints().colorSchemeChanged.connect(lambda _schema: design.anwenden())

        self.steuerung = Steuerung(system, speicher, art)
        self.steuerung.darstellung_geaendert.connect(design.darstellung_waehlen)
        self.fenster = Hauptfenster(self.steuerung)
        self.fenster.geschlossen.connect(self._fenster_geschlossen)
        self.pausen = {
            AUGENPAUSE: Pausenfenster(
                AUGENPAUSE, "Schau in die Ferne und blinzle 10-mal langsam"
            ),
            LANGE_PAUSE: Pausenfenster(LANGE_PAUSE, "Steh auf und beweg dich ein wenig"),
        }
        for pause in self.pausen.values():
            pause.beendet.connect(self.steuerung.pause_beenden)
        self.steuerung.pause_starten.connect(
            lambda art, dauer_s: self.pausen[art].starten(dauer_s)
        )
        self.hinweis = Hinweisfenster()
        self.steuerung.hinweis_geaendert.connect(self.hinweis.setzen)
        self.hinweis.erledigt.connect(self.steuerung.hinweis_erledigen)
        self.hinweis.verschoben.connect(self.steuerung.hinweis_verschieben)
        self.tray = Tray(self.steuerung)
        self.tray.oeffnen.connect(self.fenster.zeigen)
        self.tray.beenden.connect(app.quit)
        self._hinweis_gezeigt = False
        self._endet = False

        app.commitDataRequest.connect(self._windows_faehrt_herunter)
        app.aboutToQuit.connect(self._aufraeumen)

    def _windows_faehrt_herunter(self, _sitzung) -> None:
        self._endet = True
        self.steuerung.sichern()

    def _aufraeumen(self) -> None:
        self._endet = True
        self.steuerung.beenden()
        self.tray.symbol.hide()

    def _fenster_geschlossen(self) -> None:
        if self._endet:
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            # Ohne Tray gäbe es keinen Weg zurück zur App.
            self._app.quit()
        elif not self._hinweis_gezeigt:
            self._hinweis_gezeigt = True
            self.tray.hinweis_laeuft_weiter()


def _laeuft_schon(name: str) -> bool:
    """Bittet eine bereits laufende App, ihr Fenster zu zeigen."""
    verbindung = QLocalSocket()
    verbindung.connectToServer(name)
    if not verbindung.waitForConnected(500):
        return False
    verbindung.disconnectFromServer()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(prog=APP_NAME)
    parser.add_argument("--testmodus", action="store_true", help="20 Minuten dauern 20 Sekunden")
    parser.add_argument("--minimiert", action="store_true", help="nur im Infobereich starten")
    argumente = parser.parse_args()
    art = TEST if argumente.testmodus else NORMAL

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_NAME)

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    QLocale.setDefault(QLocale(QLocale.Language.German, QLocale.Country.Germany))
    uebersetzung = QTranslator()
    ordner = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if uebersetzung.load("qtbase_de", ordner):
        app.installTranslator(uebersetzung)

    ordner = datenordner()
    kanal = f"{APP_NAME}-{ordner.parent.as_posix()}-{art.datenbank}".translate(
        str.maketrans("/:\\ ", "____")
    )
    if _laeuft_schon(kanal):
        return 0
    QLocalServer.removeServer(kanal)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    server.listen(kanal)

    speicher = Speicher(ordner / art.datenbank, STANDARD)
    system = system_erstellen()
    if getattr(sys, "frozen", False) and not art.testmodus and system.autostart_aktiv():
        # Falls die .exe verschoben wurde, zeigt der Autostart sonst ins Leere.
        system.autostart_setzen(True)
    anwendung = Anwendung(app, system, speicher, art)

    def anfrage() -> None:
        server.nextPendingConnection().deleteLater()
        anwendung.fenster.zeigen()

    server.newConnection.connect(anfrage)
    if not argumente.minimiert:
        anwendung.fenster.zeigen()
    anwendung.steuerung.starten()
    ergebnis = app.exec()
    speicher.schliessen()
    return ergebnis
