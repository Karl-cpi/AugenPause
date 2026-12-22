"""Fenster, die von selbst erscheinen: Countdown der Pausen und Hinweise."""

from __future__ import annotations

import math
import time

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLayout, QPushButton, QVBoxLayout, QWidget

from ..daten.speicher import GEMACHT, UEBERSPRUNGEN, VERSCHOBEN
from ..kern.zeitplan import Hinweis
from ..konfig import APP_NAME
from . import texte
from .bausteine import beschriftung
from .design import farben, stift


class CountdownRing(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(150, 150)
        self._rest_s = 0.0
        self._dauer_s = 1.0

    def setzen(self, rest_s: float, dauer_s: float) -> None:
        self._rest_s, self._dauer_s = rest_s, dauer_s
        self.setAccessibleName(f"Noch {math.ceil(rest_s)} Sekunden")
        self.update()

    def paintEvent(self, _ereignis) -> None:
        f = farben()
        maler = QPainter(self)
        maler.setRenderHint(QPainter.RenderHint.Antialiasing)
        kreis = QRectF(self.rect()).adjusted(6, 6, -6, -6)
        maler.setPen(stift(f.spur, 8))
        maler.drawEllipse(kreis)
        maler.setPen(stift(f.akzent, 8))
        maler.drawArc(kreis, 90 * 16, round(360 * 16 * self._rest_s / self._dauer_s))
        schrift = self.font()
        schrift.setPixelSize(46)
        schrift.setWeight(schrift.Weight.DemiBold)
        maler.setFont(schrift)
        maler.setPen(QColor(f.text))
        maler.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, texte.countdown(self._rest_s))


class _Meldung(QWidget):
    """Rahmenloses Fenster über allen anderen, ohne ihnen den Fokus zu nehmen."""

    def __init__(self, breite: int) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setWindowTitle(APP_NAME)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # Ohne Fokus löst Tippen nicht versehentlich einen Knopf aus.
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(breite)
        karte = QFrame(objectName="Karte")
        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(0, 0, 0, 0)
        aussen.addWidget(karte)
        self.innen = QVBoxLayout(karte)

    def _knoepfe(self, zweiter: str) -> tuple[QPushButton, QPushButton]:
        knoepfe = QPushButton("5 Min. später"), QPushButton(zweiter)
        reihe = QHBoxLayout()
        for knopf in knoepfe:
            reihe.addWidget(knopf)
        self.innen.addLayout(reihe)
        return knoepfe

    def _hoehe_anpassen(self) -> None:
        # Umgebrochener Text braucht je nach Länge mehr Höhe. Vor dem ersten
        # Anzeigen kennen die Felder ihre Schriftgröße sonst noch nicht.
        for feld in self.findChildren(QWidget):
            feld.ensurePolished()
            feld.updateGeometry()
        for aufbau in self.findChildren(QLayout):
            aufbau.invalidate()
        self.setFixedHeight(self.layout().totalHeightForWidth(self.width()))

    def _einblenden(self, mittig: bool) -> None:
        self._hoehe_anpassen()
        schirm = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        platz = schirm.availableGeometry()
        rahmen = self.frameGeometry()
        if mittig:
            rahmen.moveCenter(platz.center())
        else:
            rahmen.moveBottomRight(platz.bottomRight() - QPoint(16, 16))
        self.move(rahmen.topLeft())
        self.show()
        self.raise_()


class Pausenfenster(_Meldung):
    beendet = Signal(str, str)  # Art, Ergebnis

    def __init__(self, art: str, text: str) -> None:
        super().__init__(420)
        self._art = art
        self.innen.setContentsMargins(28, 28, 28, 24)
        self.innen.setSpacing(20)
        self.ring = CountdownRing()
        feld = beschriftung(text, "Mittel")
        feld.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.innen.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignHCenter)
        self.innen.addWidget(feld)
        self.spaeter, self.ueberspringen = self._knoepfe("Überspringen")
        self.spaeter.clicked.connect(lambda: self._beenden(VERSCHOBEN))
        self.ueberspringen.clicked.connect(lambda: self._beenden(UEBERSPRUNGEN))

        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._weiter)
        self._laeuft = False
        self._ende = 0.0
        self._dauer_s = 1

    def starten(self, dauer_s: int) -> None:
        self._dauer_s = dauer_s
        self._ende = time.monotonic() + dauer_s
        self._laeuft = True
        self.ring.setzen(dauer_s, dauer_s)
        self._einblenden(mittig=True)
        self._timer.start()

    def _weiter(self) -> None:
        rest = self._ende - time.monotonic()
        if rest <= 0:
            self._beenden(GEMACHT)
        else:
            self.ring.setzen(rest, self._dauer_s)

    def _beenden(self, ergebnis: str) -> None:
        if not self._laeuft:
            return
        self._laeuft = False
        self._timer.stop()
        self.hide()
        self.beendet.emit(self._art, ergebnis)

    def closeEvent(self, ereignis) -> None:
        # Alt+F4 zählt als Überspringen, sonst bliebe die Messung stehen.
        self._beenden(UEBERSPRUNGEN)
        super().closeEvent(ereignis)


class Hinweisfenster(_Meldung):
    """Hinweise zu Zeitplan, Tageslimit und Bettzeit, unten rechts."""

    erledigt = Signal()
    verschoben = Signal()

    def __init__(self) -> None:
        super().__init__(360)
        self.innen.setContentsMargins(20, 18, 20, 18)
        self.innen.setSpacing(10)
        self.titel = beschriftung(name="KartenTitel")
        self.text = beschriftung()
        self.innen.addWidget(self.titel)
        self.innen.addWidget(self.text)
        self.spaeter, self.ueberspringen = self._knoepfe("Überspringen")
        self.spaeter.clicked.connect(self.verschoben)
        self.ueberspringen.clicked.connect(self.erledigt)

    def setzen(self, hinweis: Hinweis | None) -> None:
        if hinweis is None:
            self.hide()
            return
        titel, text = texte.hinweis(hinweis)
        self.titel.setText(titel)
        self.text.setText(text)
        if self.isVisible():
            self._hoehe_anpassen()
        else:
            self._einblenden(mittig=False)

    def closeEvent(self, ereignis) -> None:
        self.erledigt.emit()
        super().closeEvent(ereignis)
