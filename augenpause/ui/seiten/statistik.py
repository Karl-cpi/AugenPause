from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...daten.csv_export import exportieren
from ...daten.speicher import AUGENPAUSE, GEMACHT, LANGE_PAUSE, UEBERSPRUNGEN, VERSCHOBEN
from ...kern.statistik import ABENDS, MORGENS, AugenCheck, Tageswerte, mittel, wochenbeginn
from ...steuerung import Steuerung
from .. import texte
from ..bausteine import Karte, Seite, beschriftung
from ..diagramm import Balkendiagramm

_SPALTEN = (
    "Tag", "PC-Zeit", "Augen-\npausen", "Lange\nPausen", "Schlaf",
    "Müdigkeit\nmorg. / ab.", "Trockenheit\nmorg. / ab.", "Lid\nmorg. / ab.",
)  # fmt: skip


def _stunden(wert: float) -> str:
    return texte.dauer(wert * 3600)


def _ganz(wert: float) -> str:
    return str(round(wert))


def _check_text(check: AugenCheck | None) -> str:
    if check is None:
        return "Nicht eingetragen"
    text = (
        f"Müdigkeit {check.muedigkeit}, Trockenheit {check.trockenheit}, "
        f"Lid {check.lid}, Seite: {check.seite}"
    )
    return f"{text}\n{check.notiz}" if check.notiz else text


class StatistikSeite(Seite):
    def __init__(self, steuerung: Steuerung) -> None:
        super().__init__("Statistik")
        self._steuerung = steuerung
        self._tag = self._letztes_heute = steuerung.heute

        leiste = QHBoxLayout()
        self.umschalter = QButtonGroup(self)
        for nr, name in enumerate(("Tag", "Woche")):
            knopf = QPushButton(name, objectName="Umschalter", checkable=True)
            self.umschalter.addButton(knopf, nr)
            leiste.addWidget(knopf)
        self.umschalter.button(0).setChecked(True)
        self.umschalter.idClicked.connect(lambda _nr: self.aktualisieren())
        self.zurueck = QPushButton("Zurück")
        self.zurueck.clicked.connect(lambda: self._blaettern(-1))
        self.weiter = QPushButton("Weiter")
        self.weiter.clicked.connect(lambda: self._blaettern(1))
        self.export = QPushButton("CSV-Export")
        self.export.clicked.connect(self._exportieren)
        leiste.addSpacing(16)
        leiste.addWidget(self.zurueck)
        leiste.addWidget(self.weiter)
        leiste.addStretch()
        leiste.addWidget(self.export)
        self.aufbau.addLayout(leiste)
        self.zeitraum = beschriftung(name="Mittel")
        self.aufbau.addWidget(self.zeitraum)

        self.tagesansicht = self._tag_aufbauen()
        self.wochenansicht = self._woche_aufbauen()
        self.aufbau.addWidget(self.tagesansicht)
        self.aufbau.addWidget(self.wochenansicht)
        self.aufbau.addStretch()
        self.aktualisieren()

    # Aufbau

    def _tag_aufbauen(self) -> QWidget:
        ansicht = QWidget()
        raster = QGridLayout(ansicht)
        raster.setContentsMargins(0, 0, 0, 0)
        raster.setSpacing(16)
        self.tagesfelder = {}
        for nr, name in enumerate(
            ("PC-Zeit", "Schlaf", "Augenpausen", "Lange Pausen", "Augen-Check morgens",
             "Augen-Check abends")  # fmt: skip
        ):
            karte = Karte(name)
            wert = beschriftung(name="Mittel" if nr < 2 else "")
            karte.inhalt.addWidget(wert)
            karte.inhalt.addStretch()
            self.tagesfelder[name] = wert
            raster.addWidget(karte, nr // 2, nr % 2)
        return ansicht

    def _woche_aufbauen(self) -> QWidget:
        ansicht = QWidget()
        aufbau = QVBoxLayout(ansicht)
        aufbau.setContentsMargins(0, 0, 0, 0)
        aufbau.setSpacing(16)
        self.schnitt = beschriftung(name="Gedaempft")
        aufbau.addWidget(self.schnitt)
        zeiten = ("Morgens", "Abends")
        self.diagramme = {
            "pc": ("PC-Zeit in Stunden", Balkendiagramm("PC-Zeit", ["PC-Zeit"], _stunden)),
            "schlaf": ("Schlaf in Stunden", Balkendiagramm("Schlaf", ["Schlaf"], _stunden)),
            "pausen": (
                "Gemachte Pausen",
                Balkendiagramm("Gemachte Pausen", ["Augenpausen", "Lange Pausen"], _ganz),
            ),
            "muedigkeit": ("Müdigkeit", Balkendiagramm("Müdigkeit", zeiten, _ganz, 10)),
            "trockenheit": ("Trockenheit", Balkendiagramm("Trockenheit", zeiten, _ganz, 10)),
        }
        raster = QGridLayout()
        raster.setSpacing(16)
        for nr, (titel, diagramm) in enumerate(self.diagramme.values()):
            karte = Karte(titel)
            karte.inhalt.addWidget(diagramm, 1)
            breit = 2 if nr == 2 else 1
            zeile, spalte = ((0, 0), (0, 1), (1, 0), (2, 0), (2, 1))[nr]
            raster.addWidget(karte, zeile, spalte, 1, breit)
        aufbau.addLayout(raster)

        karte = Karte("Alle Werte")
        self.tabelle = QTableWidget(7, len(_SPALTEN), objectName="Tabelle")
        self.tabelle.setHorizontalHeaderLabels(_SPALTEN)
        self.tabelle.verticalHeader().hide()
        self.tabelle.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabelle.horizontalHeader().setSectionResizeMode(
            len(_SPALTEN) - 1, QHeaderView.ResizeMode.ResizeToContents
        )
        self.tabelle.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.tabelle.horizontalHeader().setHighlightSections(False)
        self.tabelle.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabelle.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.tabelle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tabelle.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabelle.setShowGrid(False)
        self.tabelle.setWordWrap(False)
        self.tabelle.verticalHeader().setDefaultSectionSize(30)
        self.tabelle.horizontalHeader().setFixedHeight(48)
        self.tabelle.setFixedHeight(48 + 7 * 30 + 2)
        self.tabelle.setStyleSheet("font-size: 12px;")
        karte.inhalt.addWidget(self.tabelle)
        aufbau.addWidget(karte)
        return ansicht

    # Inhalt

    @property
    def _woche(self) -> bool:
        return self.umschalter.checkedId() == 1

    def showEvent(self, ereignis) -> None:
        super().showEvent(ereignis)
        # Wer "heute" ansah, soll auch am nächsten Tag wieder heute sehen.
        if self._tag == self._letztes_heute:
            self._tag = self._steuerung.heute
        self._letztes_heute = self._steuerung.heute
        self.aktualisieren()

    def _blaettern(self, richtung: int) -> None:
        self._tag += timedelta(days=richtung * (7 if self._woche else 1))
        self._tag = min(self._tag, self._steuerung.heute)
        self.aktualisieren()

    def aktualisieren(self) -> None:
        self._steuerung.sichern()
        woche = self._woche
        self.tagesansicht.setVisible(not woche)
        self.wochenansicht.setVisible(woche)
        heute = self._steuerung.heute
        speicher = self._steuerung.speicher
        if woche:
            montag = wochenbeginn(self._tag)
            sonntag = montag + timedelta(days=6)
            self.zeitraum.setText(f"{montag:%d.%m.} bis {sonntag:%d.%m.%Y}")
            self.weiter.setEnabled(sonntag < heute)
            self._woche_zeigen(speicher.tageswerte(montag, sonntag))
        else:
            self.zeitraum.setText(texte.datum(self._tag))
            self.weiter.setEnabled(self._tag < heute)
            self._tag_zeigen(speicher.tageswerte(self._tag, self._tag)[0])

    def _tag_zeigen(self, t: Tageswerte) -> None:
        felder = self.tagesfelder
        felder["PC-Zeit"].setText(texte.dauer(t.pc_zeit_s))
        felder["Schlaf"].setText(
            f"{texte.dauer(t.schlaf.minuten * 60)} ({t.schlaf.bett} bis {t.schlaf.auf})"
            if t.schlaf
            else "Nicht eingetragen"
        )
        for name, art in (("Augenpausen", AUGENPAUSE), ("Lange Pausen", LANGE_PAUSE)):
            felder[name].setText(
                f"{t.pausen_anzahl(art, GEMACHT)} gemacht, "
                f"{t.pausen_anzahl(art, VERSCHOBEN)} verschoben, "
                f"{t.pausen_anzahl(art, UEBERSPRUNGEN)} übersprungen"
            )
        felder["Augen-Check morgens"].setText(_check_text(t.checks.get(MORGENS)))
        felder["Augen-Check abends"].setText(_check_text(t.checks.get(ABENDS)))

    def _woche_zeigen(self, tage: list[Tageswerte]) -> None:
        namen = [texte.datum(t.tag) for t in tage]
        pc = [t.pc_zeit_s / 3600 if t.pc_zeit_s else None for t in tage]
        schlaf = [t.schlaf.minuten / 60 if t.schlaf else None for t in tage]
        pausen = [
            [None if t.leer else t.pausen_anzahl(art, GEMACHT) for t in tage]
            for art in (AUGENPAUSE, LANGE_PAUSE)
        ]

        def checks(feld: str) -> list[list[int | None]]:
            return [
                [getattr(t.checks[zeit], feld) if zeit in t.checks else None for t in tage]
                for zeit in (MORGENS, ABENDS)
            ]

        for name, werte in (
            ("pc", [pc]),
            ("schlaf", [schlaf]),
            ("pausen", pausen),
            ("muedigkeit", checks("muedigkeit")),
            ("trockenheit", checks("trockenheit")),
        ):
            self.diagramme[name][1].setzen(namen, werte)

        teile = [
            f"{name}: {_stunden(wert)}"
            for name, wert in (("PC-Zeit", mittel(pc)), ("Schlaf", mittel(schlaf)))
            if wert is not None
        ]
        self.schnitt.setText(
            "Durchschnitt der Tage mit Daten: " + ", ".join(teile)
            if teile
            else "Für diese Woche gibt es noch keine Daten."
        )

        def paar(t: Tageswerte, feld: str) -> str:
            werte = [getattr(t.checks[z], feld) if z in t.checks else "–" for z in (MORGENS, ABENDS)]
            return "" if werte == ["–", "–"] else f"{werte[0]} / {werte[1]}"

        for zeile, t in enumerate(tage):
            spalten = [f"{namen[zeile][:2]} {t.tag:%d.%m.}"]
            if t.leer:
                spalten += [""] * (len(_SPALTEN) - 1)
            else:
                spalten += [
                    f"{int(t.pc_zeit_s // 3600)}:{int(t.pc_zeit_s % 3600 // 60):02d}",
                    str(t.pausen_anzahl(AUGENPAUSE, GEMACHT)),
                    str(t.pausen_anzahl(LANGE_PAUSE, GEMACHT)),
                    f"{t.schlaf.minuten // 60}:{t.schlaf.minuten % 60:02d}" if t.schlaf else "",
                    paar(t, "muedigkeit"),
                    paar(t, "trockenheit"),
                    paar(t, "lid"),
                ]
            for spalte, text in enumerate(spalten):
                self.tabelle.setItem(zeile, spalte, QTableWidgetItem(text))

    # Export

    def _exportieren(self) -> None:
        ordner = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        vorschlag = Path(ordner) / f"AugenPause_{self._steuerung.heute:%Y-%m-%d}.csv"
        pfad, _filter = QFileDialog.getSaveFileName(
            self, "Daten als CSV speichern", str(vorschlag), "CSV-Datei (*.csv)"
        )
        if pfad:
            self.export_schreiben(pfad)

    def export_schreiben(self, pfad: str) -> None:
        self._steuerung.sichern()
        try:
            exportieren(pfad, self._steuerung.speicher.alle_tage())
        except OSError:
            QMessageBox.warning(
                self,
                "CSV-Export",
                "Die Datei konnte nicht gespeichert werden. Ist sie noch in Excel geöffnet?",
            )
