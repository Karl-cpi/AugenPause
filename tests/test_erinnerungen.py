from augenpause.kern.erinnerungen import Erinnerung

MIN = 60


def neu():
    return Erinnerung(intervall_s=20 * MIN, verschieben_s=5 * MIN)


def test_faellig_nach_intervall():
    e = neu()
    e.aktive_zeit(20 * MIN - 1)
    assert not e.soll_erscheinen(aktiv=True, vollbild=False)
    e.aktive_zeit(1)
    assert e.soll_erscheinen(aktiv=True, vollbild=False)


def test_vollbild_sammelt_und_zeigt_danach_genau_eine():
    e = neu()
    for _ in range(3):
        e.aktive_zeit(20 * MIN)
        assert not e.soll_erscheinen(aktiv=True, vollbild=True)
    assert e.soll_erscheinen(aktiv=True, vollbild=False)
    e.erscheint()
    e.abschliessen()
    assert not e.soll_erscheinen(aktiv=True, vollbild=False)
    assert e.rest_s == 20 * MIN


def test_wartet_solange_niemand_am_pc_ist():
    e = neu()
    e.aktive_zeit(20 * MIN)
    assert not e.soll_erscheinen(aktiv=False, vollbild=False)


def test_verschieben_gilt_einmalig_fuenf_minuten():
    e = neu()
    e.aktive_zeit(20 * MIN)
    e.erscheint()
    e.verschieben()
    e.aktive_zeit(5 * MIN - 1)
    assert not e.faellig
    e.aktive_zeit(1)
    assert e.soll_erscheinen(aktiv=True, vollbild=False)
    e.erscheint()
    e.abschliessen()
    assert e.rest_s == 20 * MIN


def test_neues_intervall_behaelt_vergangene_zeit():
    e = neu()
    e.aktive_zeit(10 * MIN)
    e.intervall_setzen(30 * MIN)
    assert e.rest_s == 20 * MIN


def test_neues_intervall_aendert_laufende_verschiebung_nicht():
    e = neu()
    e.verschieben()
    e.intervall_setzen(30 * MIN)
    assert e.rest_s == 5 * MIN
    e.abschliessen()
    assert e.rest_s == 30 * MIN
