"""Schlichtes Balkendiagramm mit Werten beim Darüberfahren."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QToolTip, QWidget

from .design import farben

_LINKS, _OBEN, _UNTEN, _LEGENDE = 34, 10, 22, 24


def obergrenze(groesster: float) -> int:
    """Kleinste gerade Zahl ab 2, unter der alle Werte Platz haben."""
    return max(2, 2 * math.ceil(groesster / 2))


class Balkendiagramm(QWidget):
    """Eine oder zwei Reihen je Tag. None heißt: keine Daten."""

    def __init__(
        self, name: str, reihen: Sequence[str], text: Callable[[float], str], maximum: int = 0
    ) -> None:
        super().__init__()
        self._name = name
        self._reihen = reihen
        self._text = text
        self._maximum = maximum
        self._tage: list[str] = []
        self._werte: list[Sequence[float | None]] = []
        self.setMinimumSize(220, 170 + (_LEGENDE if len(reihen) > 1 else 0))

    def setzen(self, tage: list[str], werte: list[Sequence[float | None]]) -> None:
        """`werte` enthält je Reihe eine Liste mit einem Wert pro Tag."""
        self._tage, self._werte = tage, werte
        self.setAccessibleName(self._name)
        self.setAccessibleDescription(
            "; ".join(self._tagestext(i).replace("\n", ", ") for i in range(len(tage)))
        )
        self.update()

    def _tagestext(self, i: int) -> str:
        zeilen = [self._tage[i]]
        for reihe, werte in zip(self._reihen, self._werte):
            wert = "keine Daten" if werte[i] is None else self._text(werte[i])
            zeilen.append(f"{reihe}: {wert}")
        return "\n".join(zeilen)

    def _flaeche(self) -> QRectF:
        oben = _OBEN + (_LEGENDE if len(self._reihen) > 1 else 0)
        return QRectF(_LINKS, oben, self.width() - _LINKS - 4, self.height() - oben - _UNTEN)

    def event(self, ereignis) -> bool:
        if ereignis.type() == QEvent.Type.ToolTip and self._tage:
            f = self._flaeche()
            i = int((ereignis.pos().x() - f.left()) // (f.width() / len(self._tage)))
            if 0 <= i < len(self._tage):
                QToolTip.showText(ereignis.globalPos(), self._tagestext(i), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(ereignis)

    def paintEvent(self, _ereignis) -> None:
        if not self._tage:
            return
        f = farben()
        maler = QPainter(self)
        maler.setRenderHint(QPainter.RenderHint.Antialiasing)
        schrift = self.font()
        schrift.setPixelSize(12)
        maler.setFont(schrift)
        flaeche = self._flaeche()
        reihenfarben = (QColor(f.reihe1), QColor(f.reihe2))

        if len(self._reihen) > 1:
            x = flaeche.left()
            for name, farbe in zip(self._reihen, reihenfarben):
                maler.setPen(Qt.PenStyle.NoPen)
                maler.setBrush(farbe)
                maler.drawRoundedRect(QRectF(x, 6, 10, 10), 2, 2)
                maler.setPen(QColor(f.gedaempft))
                maler.drawText(QPointF(x + 15, 15), name)
                x += 15 + maler.fontMetrics().horizontalAdvance(name) + 16

        vorhanden = [w for reihe in self._werte for w in reihe if w is not None]
        maximum = self._maximum or obergrenze(max(vorhanden, default=0))
        for stufe in (0, maximum // 2, maximum):
            y = flaeche.bottom() - flaeche.height() * stufe / maximum
            maler.setPen(QColor(f.linie))
            maler.drawLine(QPointF(flaeche.left(), y), QPointF(flaeche.right(), y))
            maler.setPen(QColor(f.gedaempft))
            maler.drawText(
                QRectF(0, y - 8, _LINKS - 6, 16),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                str(stufe),
            )

        spalte = flaeche.width() / len(self._tage)
        anzahl = len(self._reihen)
        breite = min(24.0, (spalte * 0.7 - 2 * (anzahl - 1)) / anzahl)
        gruppe = anzahl * breite + 2 * (anzahl - 1)
        for i, tag in enumerate(self._tage):
            mitte = flaeche.left() + spalte * (i + 0.5)
            maler.setPen(QColor(f.gedaempft))
            maler.drawText(
                QRectF(mitte - spalte / 2, flaeche.bottom() + 4, spalte, 16),
                Qt.AlignmentFlag.AlignCenter,
                tag[:2],
            )
            maler.setPen(Qt.PenStyle.NoPen)
            for nr, reihe in enumerate(self._werte):
                if reihe[i] is None:
                    continue
                # Auch eine 0 bleibt als dünner Strich sichtbar, anders als fehlende Daten.
                hoehe = max(2.0, flaeche.height() * reihe[i] / maximum)
                x = mitte - gruppe / 2 + nr * (breite + 2)
                maler.setBrush(reihenfarben[nr])
                maler.drawPath(_balken(x, flaeche.bottom(), breite, hoehe))


def _balken(x: float, unten: float, breite: float, hoehe: float) -> QPainterPath:
    """Oben gerundet, unten gerade auf der Grundlinie."""
    r = min(4.0, hoehe, breite / 2)
    oben = unten - hoehe
    pfad = QPainterPath(QPointF(x, unten))
    pfad.lineTo(x, oben + r)
    pfad.quadTo(x, oben, x + r, oben)
    pfad.lineTo(x + breite - r, oben)
    pfad.quadTo(x + breite, oben, x + breite, oben + r)
    pfad.lineTo(x + breite, unten)
    pfad.closeSubpath()
    return pfad
