"""Entscheidet, wann eine Erinnerung nach aktiver Zeit fällig ist."""

from __future__ import annotations


class Erinnerung:
    """Zählt aktive Zeit bis zur nächsten Erinnerung.

    Wird sie fällig, während Vollbild läuft, bleibt sie offen und erscheint
    danach genau einmal, egal wie lange das Vollbild gedauert hat.
    """

    def __init__(self, intervall_s: float, verschieben_s: float) -> None:
        self._intervall_s = intervall_s
        self._verschieben_s = verschieben_s
        self._ziel_s = intervall_s
        self._vergangen_s = 0.0
        self._verschoben = False
        self.sichtbar = False

    @property
    def rest_s(self) -> float:
        return max(0.0, self._ziel_s - self._vergangen_s)

    @property
    def fortschritt(self) -> float:
        return min(1.0, self._vergangen_s / self._ziel_s)

    @property
    def faellig(self) -> bool:
        return self._vergangen_s >= self._ziel_s

    def aktive_zeit(self, sekunden: float) -> None:
        if not self.sichtbar:
            self._vergangen_s += sekunden

    def soll_erscheinen(self, aktiv: bool, vollbild: bool) -> bool:
        return self.faellig and not self.sichtbar and aktiv and not vollbild

    def erscheint(self) -> None:
        self.sichtbar = True

    def abschliessen(self) -> None:
        """Pause gemacht oder übersprungen: Das volle Intervall beginnt neu."""
        self._neu_starten(self._intervall_s, verschoben=False)

    def verschieben(self) -> None:
        self._neu_starten(self._verschieben_s, verschoben=True)

    def intervall_setzen(self, intervall_s: float) -> None:
        self._intervall_s = intervall_s
        if not self._verschoben:
            self._ziel_s = intervall_s

    def _neu_starten(self, ziel_s: float, verschoben: bool) -> None:
        self._ziel_s = ziel_s
        self._vergangen_s = 0.0
        self._verschoben = verschoben
        self.sichtbar = False
