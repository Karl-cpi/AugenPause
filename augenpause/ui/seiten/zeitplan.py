from __future__ import annotations

from datetime import time

from PySide6.QtWidgets import QGridLayout, QHBoxLayout

from ...kern.schlaf import dauer_min
from ...kern.zeitplan import Tagesplan
from ...steuerung import Steuerung
from .. import texte
from ..bausteine import Kaestchen, Karte, Seite, beschriftung, uhrzeitfeld


class ZeitplanSeite(Seite):
    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__("Zeitplan")
        self._steuerung = steuerung

        woche = Karte("PC-Zeit pro Wochentag")
        raster = QGridLayout()
        raster.setHorizontalSpacing(16)
        raster.setVerticalSpacing(8)
        for spalte, name in enumerate(("Tag", "von", "bis", "Tageslimit", "")):
            raster.addWidget(beschriftung(name, "Gedaempft"), 0, spalte)
        self.zeilen = []
        for nr, name in enumerate(texte.WOCHENTAGE):
            plan = steuerung.zeitplan[nr]
            an = Kaestchen(name)
            an.setChecked(plan.fenster)
            von, bis = uhrzeitfeld(plan.von), uhrzeitfeld(plan.bis)
            limit = Kaestchen("höchstens")
            limit.setChecked(plan.limit)
            limit.setAccessibleName(f"Tageslimit am {name}")
            menge = uhrzeitfeld(
                f"{plan.limit_min // 60:02d}:{plan.limit_min % 60:02d}", "H 'Std.' mm 'Min.'"
            )
            menge.setMinimumTime(time(0, 15))
            for spalte, feld in enumerate((an, von, bis, limit, menge)):
                raster.addWidget(feld, nr + 1, spalte)
            an.toggled.connect(lambda _an, nr=nr: self._speichern(nr))
            limit.toggled.connect(lambda _an, nr=nr: self._speichern(nr))
            for feld in (von, bis, menge):
                feld.timeChanged.connect(lambda _zeit, nr=nr: self._speichern(nr))
            self.zeilen.append((an, von, bis, limit, menge))
            self._freigeben(nr)
        raster.setColumnStretch(5, 1)
        woche.inhalt.addLayout(raster)
        woche.inhalt.addWidget(
            beschriftung(
                "Du bekommst 10 Minuten vor dem Ende und vor dem Tageslimit einen Hinweis. "
                "Endet ein Tag nach Mitternacht, trag einfach die Uhrzeit ein, z. B. 20:00 bis "
                "01:00. Änderungen werden sofort gespeichert.",
                "Gedaempft",
            )
        )
        self.aufbau.addWidget(woche)

        schlaf = Karte("Schlaf")
        self.bett = uhrzeitfeld(steuerung.schlafplan["bett"])
        self.auf = uhrzeitfeld(steuerung.schlafplan["auf"])
        self.dauer = beschriftung()
        reihe = QHBoxLayout()
        reihe.setSpacing(10)
        for text, feld in (("Bettzeit", self.bett), ("Aufstehzeit", self.auf)):
            name = beschriftung(text)
            name.setWordWrap(False)
            name.setBuddy(feld)
            reihe.addWidget(name)
            reihe.addWidget(feld)
        reihe.addWidget(self.dauer, 1)
        self.erinnern = Kaestchen("60 Minuten vor der Bettzeit erinnern")
        self.erinnern.setChecked(steuerung.schlafplan["erinnern"])
        self.bett.timeChanged.connect(self._schlaf_speichern)
        self.auf.timeChanged.connect(self._schlaf_speichern)
        self.erinnern.toggled.connect(self._schlaf_speichern)
        schlaf.inhalt.addLayout(reihe)
        schlaf.inhalt.addWidget(self.erinnern)
        self.aufbau.addWidget(schlaf)
        self.aufbau.addStretch()
        self._dauer_zeigen()

    def _freigeben(self, nr: int) -> None:
        an, von, bis, limit, menge = self.zeilen[nr]
        von.setEnabled(an.isChecked())
        bis.setEnabled(an.isChecked())
        menge.setEnabled(limit.isChecked())

    def _speichern(self, nr: int) -> None:
        self._freigeben(nr)
        an, von, bis, limit, menge = self.zeilen[nr]
        plan = Tagesplan(
            fenster=an.isChecked(),
            von=von.time().toString("HH:mm"),
            bis=bis.time().toString("HH:mm"),
            limit=limit.isChecked(),
            limit_min=menge.time().hour() * 60 + menge.time().minute(),
        )
        self._steuerung.tagesplan_setzen(nr, plan)

    def _dauer_zeigen(self) -> None:
        minuten = dauer_min(self.bett.time().toPython(), self.auf.time().toPython())
        self.dauer.setText(f"ergibt {texte.dauer(minuten * 60)} Schlaf")

    def _schlaf_speichern(self) -> None:
        self._dauer_zeigen()
        self._steuerung.schlafplan_setzen(
            self.erinnern.isChecked(), self.bett.time().toPython(), self.auf.time().toPython()
        )
