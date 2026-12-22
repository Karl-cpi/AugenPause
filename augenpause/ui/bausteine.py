"""Kleine, mehrfach genutzte Oberflächenteile."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


def beschriftung(text: str = "", name: str = "") -> QLabel:
    feld = QLabel(text)
    feld.setObjectName(name)
    feld.setWordWrap(True)
    return feld


class Karte(QFrame):
    def __init__(self, titel: str) -> None:
        super().__init__()
        self.setObjectName("Karte")
        self.inhalt = QVBoxLayout(self)
        self.inhalt.setContentsMargins(20, 16, 20, 18)
        self.inhalt.setSpacing(8)
        self.inhalt.addWidget(beschriftung(titel, "KartenTitel"))


class Seite(QWidget):
    def __init__(self, titel: str) -> None:
        super().__init__()
        self.aufbau = QVBoxLayout(self)
        self.aufbau.setContentsMargins(32, 28, 32, 28)
        self.aufbau.setSpacing(16)
        self.aufbau.addWidget(beschriftung(titel, "Titel"))
