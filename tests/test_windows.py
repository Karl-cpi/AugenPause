"""Prüft die echten Windows-Aufrufe. Läuft nur unter Windows."""

import os
import sys

import pytest

if sys.platform != "win32":
    pytest.skip("nur unter Windows", allow_module_level=True)

import ctypes
from ctypes import wintypes

from augenpause.system import windows


def test_leerlauf_ist_plausibel():
    assert 0 <= windows.WindowsSystem().leerlauf_s() < 50 * 24 * 3600


def test_sitzung_wird_richtig_gelesen():
    kennung = wintypes.DWORD()
    assert ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(kennung))
    sitzung = windows.sitzung_lesen()
    assert sitzung is not None
    assert sitzung[0] == kennung.value


def test_sperre_und_vollbild_liefern_wahrheitswerte():
    system = windows.WindowsSystem()
    assert isinstance(system.gesperrt(), bool)
    assert isinstance(system.vollbild(), bool)


def test_autostart_an_und_aus(monkeypatch):
    monkeypatch.setattr(windows, "APP_NAME", "AugenPause-Test")
    system = windows.WindowsSystem()
    assert not system.autostart_aktiv()
    try:
        system.autostart_setzen(True)
        assert system.autostart_aktiv()
    finally:
        system.autostart_setzen(False)
    assert not system.autostart_aktiv()
    assert "main.py" in windows.startbefehl()
