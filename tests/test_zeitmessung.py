import pytest

from augenpause.kern.zeitmessung import Zeitmesser, Zustand


def laufen(messer, sekunden, start=0, leerlauf=lambda s: 0.0, **zustand):
    """Ruft den Zeitmesser jede Sekunde auf und liefert die Summe der aktiven Zeit."""
    return sum(
        messer.tick(s, leerlauf(s), **zustand).aktive_sekunden
        for s in range(start, start + sekunden + 1)
    )


def test_zaehlt_aktive_zeit():
    assert laufen(Zeitmesser(), 600) == 600


def test_erster_aufruf_zaehlt_nichts():
    assert Zeitmesser().tick(12345, 0).aktive_sekunden == 0


def test_pausiert_nach_drei_minuten_ohne_eingabe():
    messer = Zeitmesser(leerlauf_grenze_s=180)
    # Letzte Eingabe bei Sekunde 0, danach zehn Minuten nichts.
    assert laufen(messer, 600, leerlauf=lambda s: s) == 179


@pytest.mark.parametrize(
    ("leerlauf", "zustand"), [(179.9, Zustand.AKTIV), (180, Zustand.LEERLAUF)]
)
def test_leerlaufgrenze(leerlauf, zustand):
    assert Zeitmesser(180).tick(0, leerlauf).zustand is zustand


def test_zaehlt_nach_leerlauf_weiter():
    messer = Zeitmesser(180)
    laufen(messer, 600, leerlauf=lambda s: s)
    assert laufen(messer, 60, start=601) == 61


def test_sperre_pausiert_sofort():
    messer = Zeitmesser()
    messer.tick(0, 0)
    messung = messer.tick(1, 0, gesperrt=True)
    assert messung.zustand is Zustand.GESPERRT
    assert messung.aktive_sekunden == 0


def test_standby_zaehlt_nicht():
    messer = Zeitmesser()
    assert laufen(messer, 60) == 60
    # Acht Stunden Standby, danach sofort wieder Eingaben.
    aufwachen = 60 + 8 * 3600
    assert messer.tick(aufwachen, 0).aktive_sekunden == 0
    assert messer.tick(aufwachen + 1, 0).aktive_sekunden == 1


def test_kurze_verzoegerung_geht_nicht_verloren():
    messer = Zeitmesser()
    messer.tick(0, 0)
    assert messer.tick(3.5, 0).aktive_sekunden == 3.5


@pytest.mark.parametrize(
    ("argument", "zustand"),
    [("augenpause", Zustand.AUGENPAUSE), ("angehalten", Zustand.ANGEHALTEN)],
)
def test_pause_und_anhalten_zaehlen_nicht(argument, zustand):
    messer = Zeitmesser()
    assert laufen(messer, 30, **{argument: True}) == 0
    assert messer.tick(31, 0, **{argument: True}).zustand is zustand


def test_testmodus_macht_aus_20_sekunden_20_minuten():
    assert laufen(Zeitmesser(faktor=60), 20) == 20 * 60
