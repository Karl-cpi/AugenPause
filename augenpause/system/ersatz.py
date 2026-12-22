"""Ersatz für Entwicklung und Tests: Werte lassen sich direkt setzen."""


class ErsatzSystem:
    def __init__(self) -> None:
        self.leerlauf = 0.0
        self.ist_gesperrt = False
        self.ist_vollbild = False
        self.autostart = False

    def leerlauf_s(self) -> float:
        return self.leerlauf

    def gesperrt(self) -> bool:
        return self.ist_gesperrt

    def vollbild(self) -> bool:
        return self.ist_vollbild

    def autostart_aktiv(self) -> bool:
        return self.autostart

    def autostart_setzen(self, an: bool) -> None:
        self.autostart = an
