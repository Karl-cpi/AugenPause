"""Das Countdown-Fenster der Augenpause."""

from __future__ import annotations

import math
import time

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from ..konfig import APP_NAME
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
        maler.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(math.ceil(self._rest_s)))


class Pausenfenster(QWidget):
    fertig = Signal()
    verschoben = Signal()
    uebersprungen = Signal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setWindowTitle(f"{APP_NAME}: Augenpause")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # Nimmt dem laufenden Programm nicht den Fokus weg, damit beim Tippen
        # nicht versehentlich ein Knopf ausgelöst wird.
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(420)

        karte = QFrame(objectName="Karte")
        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(0, 0, 0, 0)
        aussen.addWidget(karte)
        innen = QVBoxLayout(karte)
        innen.setContentsMargins(28, 28, 28, 24)
        innen.setSpacing(20)

        self.ring = CountdownRing()
        text = beschriftung("Schau in die Ferne und blinzle 10-mal langsam", "Mittel")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spaeter = QPushButton("5 Min. später")
        self.spaeter.clicked.connect(lambda: self._beenden(self.verschoben))
        self.ueberspringen = QPushButton("Überspringen")
        self.ueberspringen.clicked.connect(lambda: self._beenden(self.uebersprungen))
        knoepfe = QHBoxLayout()
        knoepfe.addWidget(self.spaeter)
        knoepfe.addWidget(self.ueberspringen)
        innen.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignHCenter)
        innen.addWidget(text)
        innen.addLayout(knoepfe)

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
        self.adjustSize()
        schirm = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        rahmen = self.frameGeometry()
        rahmen.moveCenter(schirm.availableGeometry().center())
        self.move(rahmen.topLeft())
        self.show()
        self.raise_()
        self._timer.start()

    def _weiter(self) -> None:
        rest = self._ende - time.monotonic()
        if rest <= 0:
            self._beenden(self.fertig)
        else:
            self.ring.setzen(rest, self._dauer_s)

    def _beenden(self, signal) -> None:
        if not self._laeuft:
            return
        self._laeuft = False
        self._timer.stop()
        self.hide()
        signal.emit()

    def closeEvent(self, ereignis) -> None:
        # Alt+F4 zählt als Überspringen, sonst bliebe die Messung stehen.
        self._beenden(self.uebersprungen)
        super().closeEvent(ereignis)
