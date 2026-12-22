"""Kleine, mehrfach genutzte Oberflächenteile."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTime
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QLabel,
    QScrollArea,
    QStyle,
    QStyleOptionButton,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from .design import farben, stift


def beschriftung(text: str = "", name: str = "") -> QLabel:
    feld = QLabel(text)
    feld.setObjectName(name)
    feld.setTextFormat(Qt.TextFormat.PlainText)
    feld.setWordWrap(True)
    return feld


class _MausradFilter(QObject):
    def eventFilter(self, _feld, ereignis) -> bool:
        if ereignis.type() == QEvent.Type.Wheel:
            ereignis.ignore()  # Qt reicht es an die scrollende Seite weiter
            return True
        return False


def ohne_mausrad(*felder: QWidget) -> None:
    """Verhindert, dass Scrollen über einem Feld dessen Wert verstellt."""
    for feld in felder:
        feld.installEventFilter(_MausradFilter(feld))


def uhrzeitfeld(wert: str, format_: str = "HH:mm") -> QTimeEdit:
    feld = QTimeEdit(QTime.fromString(wert, "HH:mm"))
    feld.setDisplayFormat(format_)
    feld.setWrapping(True)
    feld.setKeyboardTracking(False)
    ohne_mausrad(feld)
    return feld


class Kaestchen(QCheckBox):
    """Kontrollkästchen mit gut sichtbarem Haken in hell und dunkel."""

    def paintEvent(self, ereignis) -> None:
        super().paintEvent(ereignis)
        if not self.isChecked():
            return
        option = QStyleOptionButton()
        self.initStyleOption(option)
        feld = self.style().subElementRect(
            QStyle.SubElement.SE_CheckBoxIndicator, option, self
        )
        m = feld.center()
        maler = QPainter(self)
        maler.setRenderHint(QPainter.RenderHint.Antialiasing)
        maler.setPen(stift(farben().auf_akzent, 2))
        maler.drawPolyline([m + QPoint(-3, 1), m + QPoint(-1, 3), m + QPoint(4, -2)])


class Karte(QFrame):
    def __init__(self, titel: str, name: str = "Karte") -> None:
        super().__init__()
        self.setObjectName(name)
        self.inhalt = QVBoxLayout(self)
        self.inhalt.setContentsMargins(20, 16, 20, 18)
        self.inhalt.setSpacing(8)
        self.inhalt.addWidget(beschriftung(titel, "KartenTitel"))


class Seite(QWidget):
    def __init__(self, titel: str) -> None:
        super().__init__()
        self.setObjectName("Seite")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.aufbau = QVBoxLayout(self)
        self.aufbau.setContentsMargins(32, 28, 32, 28)
        self.aufbau.setSpacing(16)
        self.aufbau.addWidget(beschriftung(titel, "Titel"))


def scrollbar(seite: QWidget) -> QScrollArea:
    rahmen = QScrollArea()
    rahmen.setWidget(seite)
    rahmen.setWidgetResizable(True)
    rahmen.setFrameShape(QFrame.Shape.NoFrame)
    rahmen.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    return rahmen
