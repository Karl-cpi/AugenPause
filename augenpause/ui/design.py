"""Farben, Hell-/Dunkelmodus und das App-Symbol."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Farben:
    grund: str
    flaeche: str
    linie: str
    text: str
    gedaempft: str
    akzent: str
    auf_akzent: str
    spur: str
    reihe1: str  # Diagrammfarben, auf Farbfehlsichtigkeit geprüft
    reihe2: str
    warnung: str


HELL = Farben(
    "#F3F6F5", "#FFFFFF", "#D9E1DE", "#1B2624", "#56645F", "#1F7466", "#FFFFFF", "#DCE7E3",
    "#0B8A73", "#C9772B", "#B3541E",
)
DUNKEL = Farben(
    "#141A19", "#1D2524", "#33403D", "#E6ECEA", "#A0AFAA", "#63C4B0", "#0E1A17", "#2C3A37",
    "#3FA893", "#CC8436", "#E39A5C",
)

_SCHEMATA = {
    "system": Qt.ColorScheme.Unknown,
    "hell": Qt.ColorScheme.Light,
    "dunkel": Qt.ColorScheme.Dark,
}


_gewaehlt = "system"


def farben() -> Farben:
    if _gewaehlt == "system":
        dunkel = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    else:
        dunkel = _gewaehlt == "dunkel"
    return DUNKEL if dunkel else HELL


def darstellung_waehlen(wert: str) -> None:
    """Der Wert "system" folgt der Windows-Einstellung."""
    global _gewaehlt
    _gewaehlt = wert if wert in _SCHEMATA else "system"
    # Färbt auch die Titelleiste passend ein.
    QApplication.styleHints().setColorScheme(_SCHEMATA[_gewaehlt])
    anwenden()


def anwenden() -> None:
    f = farben()
    palette = QPalette()
    rollen = {
        QPalette.ColorRole.Window: f.grund,
        QPalette.ColorRole.WindowText: f.text,
        QPalette.ColorRole.Base: f.flaeche,
        QPalette.ColorRole.AlternateBase: f.grund,
        QPalette.ColorRole.Text: f.text,
        QPalette.ColorRole.Button: f.flaeche,
        QPalette.ColorRole.ButtonText: f.text,
        QPalette.ColorRole.ToolTipBase: f.flaeche,
        QPalette.ColorRole.ToolTipText: f.text,
        QPalette.ColorRole.PlaceholderText: f.gedaempft,
        QPalette.ColorRole.Highlight: f.akzent,
        QPalette.ColorRole.HighlightedText: f.auf_akzent,
        QPalette.ColorRole.Accent: f.akzent,
    }
    for rolle, farbe in rollen.items():
        palette.setColor(rolle, QColor(farbe))
    for rolle in (
        QPalette.ColorRole.Text,
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, rolle, QColor(f.gedaempft))
    app = QApplication.instance()
    app.setPalette(palette)
    app.setStyleSheet(_stil(f))


def _stil(f: Farben) -> str:
    return f"""
    QWidget {{ font-size: 14px; }}
    QLabel {{ background: transparent; }}
    #Seitenleiste {{ background: {f.flaeche}; border-right: 1px solid {f.linie}; }}
    #Marke {{ font-size: 17px; font-weight: 600; }}
    #Titel {{ font-size: 26px; font-weight: 600; }}
    #Karte {{ background: {f.flaeche}; border: 1px solid {f.linie}; border-radius: 10px; }}
    #KartenTitel {{ font-weight: 600; }}
    #Gross {{ font-size: 40px; font-weight: 600; }}
    #Mittel {{ font-size: 20px; font-weight: 600; }}
    #Gedaempft {{ color: {f.gedaempft}; }}
    #Warnkarte {{
        background: {f.flaeche}; border: 1px solid {f.linie};
        border-left: 4px solid {f.warnung}; border-radius: 6px;
    }}
    QScrollArea, #Seite {{ background: {f.grund}; border: none; }}
    #Tabelle {{
        background: {f.flaeche}; border: none; gridline-color: {f.linie};
    }}
    #Tabelle QHeaderView::section {{
        background: {f.flaeche}; color: {f.gedaempft}; border: none;
        border-bottom: 1px solid {f.linie}; padding: 6px 4px;
    }}
    #Testhinweis {{ background: {f.spur}; border-radius: 6px; padding: 8px 12px; }}
    QPushButton {{
        background: {f.flaeche}; color: {f.text}; border: 1px solid {f.linie};
        border-radius: 6px; padding: 8px 16px;
    }}
    QPushButton:hover {{ border-color: {f.akzent}; }}
    QPushButton:focus {{ border: 2px solid {f.akzent}; padding: 7px 15px; }}
    QPushButton:pressed {{ background: {f.spur}; }}
    #Navigation {{ border: 2px solid transparent; text-align: left; padding: 8px 12px; }}
    #Navigation:hover {{ background: {f.grund}; }}
    #Navigation:checked {{ background: {f.spur}; font-weight: 600; }}
    #Navigation:focus {{ border-color: {f.akzent}; }}
    QPushButton#Haupt {{
        background: {f.akzent}; color: {f.auf_akzent}; border-color: {f.akzent};
    }}
    QPushButton#Haupt:focus {{ border-color: {f.text}; }}
    QPushButton#Umschalter:checked {{ background: {f.spur}; font-weight: 600; }}
    QRadioButton::indicator:unchecked {{
        width: 12px; height: 12px; background: {f.grund};
        border: 1px solid {f.gedaempft}; border-radius: 7px;
    }}
    QRadioButton::indicator:checked {{
        width: 6px; height: 6px; background: {f.grund};
        border: 4px solid {f.akzent}; border-radius: 7px;
    }}
    QCheckBox::indicator {{
        width: 14px; height: 14px; background: {f.grund};
        border: 1px solid {f.gedaempft}; border-radius: 3px;
    }}
    QCheckBox::indicator:checked {{ background: {f.akzent}; border-color: {f.akzent}; }}
    QCheckBox:focus, QRadioButton:focus {{ color: {f.akzent}; }}
    QSlider::groove:horizontal {{ height: 6px; background: {f.spur}; border-radius: 3px; }}
    QSlider::sub-page:horizontal {{ background: {f.akzent}; border-radius: 3px; }}
    QSlider::handle:horizontal {{
        width: 16px; height: 16px; margin: -6px 0; border-radius: 9px;
        background: {f.flaeche}; border: 2px solid {f.akzent};
    }}
    QSlider::handle:horizontal:focus {{ background: {f.akzent}; }}
    QProgressBar {{ background: {f.spur}; border: none; border-radius: 4px; max-height: 8px; }}
    QProgressBar::chunk {{ background: {f.akzent}; border-radius: 4px; }}
    """


def app_symbol(aktiv: bool = True) -> QIcon:
    """Ein Auge auf rundem Grund, in Grau, solange die Messung pausiert."""
    symbol = QIcon()
    for groesse in (16, 20, 24, 32, 48, 64, 256):
        bild = QPixmap(groesse, groesse)
        bild.fill(Qt.GlobalColor.transparent)
        maler = QPainter(bild)
        maler.setRenderHint(QPainter.RenderHint.Antialiasing)
        maler.scale(groesse / 32, groesse / 32)
        maler.setPen(Qt.PenStyle.NoPen)
        grund = QColor("#1F7466" if aktiv else "#75807D")
        maler.setBrush(grund)
        maler.drawEllipse(QRectF(0.5, 0.5, 31, 31))
        auge = QPainterPath(QPointF(5, 16))
        auge.quadTo(16, 4, 27, 16)
        auge.quadTo(16, 28, 5, 16)
        maler.setBrush(QColor("#FFFFFF"))
        maler.drawPath(auge)
        maler.setBrush(grund)
        maler.drawEllipse(QPointF(16, 16), 4.5, 4.5)
        maler.end()
        symbol.addPixmap(bild)
    return symbol


def stift(farbe: str, breite: float) -> QPen:
    return QPen(QColor(farbe), breite, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
