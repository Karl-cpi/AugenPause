"""Windows-Abfragen über ctypes.

Es wird nur gefragt, *wie lange* die letzte Eingabe her ist, ob die Sitzung
gesperrt ist und ob das vordere Fenster den Bildschirm füllt. Tasten,
Fenstertitel und Bildschirminhalte werden nicht gelesen.
"""

from __future__ import annotations

import ctypes
import os
import struct
import subprocess
import sys
import winreg
from ctypes import wintypes
from pathlib import Path

from ..konfig import APP_NAME

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_shell32 = ctypes.WinDLL("shell32", use_last_error=True)
_wtsapi32 = ctypes.WinDLL("wtsapi32", use_last_error=True)


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


_user32.GetLastInputInfo.argtypes = [ctypes.POINTER(_LASTINPUTINFO)]
_user32.GetLastInputInfo.restype = wintypes.BOOL
_user32.GetForegroundWindow.argtypes = []
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowThreadProcessId.restype = wintypes.DWORD
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetClassNameW.restype = ctypes.c_int
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetWindowRect.restype = wintypes.BOOL
_user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.GetWindowLongW.restype = wintypes.LONG
_user32.IsZoomed.argtypes = [wintypes.HWND]
_user32.IsZoomed.restype = wintypes.BOOL
_user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
_user32.MonitorFromWindow.restype = wintypes.HMONITOR
_user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MONITORINFO)]
_user32.GetMonitorInfoW.restype = wintypes.BOOL
_kernel32.GetTickCount.argtypes = []
_kernel32.GetTickCount.restype = wintypes.DWORD
_shell32.SHQueryUserNotificationState.argtypes = [ctypes.POINTER(ctypes.c_int)]
_shell32.SHQueryUserNotificationState.restype = ctypes.c_long
_wtsapi32.WTSQuerySessionInformationW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    ctypes.c_int,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(wintypes.DWORD),
]
_wtsapi32.WTSQuerySessionInformationW.restype = wintypes.BOOL
_wtsapi32.WTSFreeMemory.argtypes = [ctypes.c_void_p]
_wtsapi32.WTSFreeMemory.restype = None

_WTS_CURRENT_SESSION = 0xFFFFFFFF
_WTS_SESSION_INFO_EX = 25
_WTS_SESSIONSTATE_LOCK = 0
_QUNS_D3D_VOLLBILD = 3
_QUNS_PRAESENTATION = 4
_GWL_STYLE = -16
_WS_CAPTION = 0x00C00000
_MONITOR_DEFAULTTONEAREST = 2
# Desktop und Taskleiste füllen den Bildschirm, sind aber kein Vollbildprogramm.
_SHELL_KLASSEN = {"Progman", "WorkerW", "Shell_TrayWnd", "XamlExplorerHostIslandWindow"}

_RUN_SCHLUESSEL = r"Software\Microsoft\Windows\CurrentVersion\Run"


def startbefehl() -> str:
    """Befehl für den Autostart, als .exe und aus dem Quellcode."""
    if getattr(sys, "frozen", False):
        teile = [sys.executable]
    else:
        ohne_konsole = Path(sys.executable).with_name("pythonw.exe")
        python = ohne_konsole if ohne_konsole.exists() else Path(sys.executable)
        teile = [str(python), str(Path(__file__).resolve().parents[2] / "main.py")]
    return subprocess.list2cmdline([*teile, "--minimiert"])


def sitzung_lesen() -> tuple[int, int, int] | None:
    """Liefert (Sitzungs-ID, Verbindungsstatus, Sperrstatus) aus WTSINFOEXW."""
    puffer = ctypes.c_void_p()
    laenge = wintypes.DWORD()
    if not _wtsapi32.WTSQuerySessionInformationW(
        None, _WTS_CURRENT_SESSION, _WTS_SESSION_INFO_EX, ctypes.byref(puffer), ctypes.byref(laenge)
    ):
        return None
    try:
        if laenge.value < 20:
            return None
        # DWORD Level, 4 Byte Ausrichtung, dann ULONG SessionId, int State, LONG Flags
        return struct.unpack_from("<Iil", ctypes.string_at(puffer, 20), 8)
    finally:
        _wtsapi32.WTSFreeMemory(puffer)


class WindowsSystem:
    def leerlauf_s(self) -> float:
        info = _LASTINPUTINFO(cbSize=ctypes.sizeof(_LASTINPUTINFO))
        if not _user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        # Beide Zähler laufen nach 49,7 Tagen über, die Maske gleicht das aus.
        return ((_kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000.0

    def gesperrt(self) -> bool:
        sitzung = sitzung_lesen()
        return sitzung is not None and sitzung[2] == _WTS_SESSIONSTATE_LOCK

    def vollbild(self) -> bool:
        status = ctypes.c_int()
        if _shell32.SHQueryUserNotificationState(ctypes.byref(status)) == 0:
            if status.value in (_QUNS_D3D_VOLLBILD, _QUNS_PRAESENTATION):
                return True
        return self._vorderes_fenster_fuellt_bildschirm()

    def _vorderes_fenster_fuellt_bildschirm(self) -> bool:
        fenster = _user32.GetForegroundWindow()
        if not fenster:
            return False
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(fenster, ctypes.byref(pid))
        if pid.value == os.getpid():
            return False
        klasse = ctypes.create_unicode_buffer(256)
        _user32.GetClassNameW(fenster, klasse, len(klasse))
        if klasse.value in _SHELL_KLASSEN:
            return False
        # Maximierte Fenster mit Rahmen sind kein Vollbild, auch wenn die
        # Taskleiste automatisch ausgeblendet wird.
        stil = _user32.GetWindowLongW(fenster, _GWL_STYLE)
        if _user32.IsZoomed(fenster) and stil & _WS_CAPTION == _WS_CAPTION:
            return False
        rahmen = wintypes.RECT()
        monitor = _MONITORINFO(cbSize=ctypes.sizeof(_MONITORINFO))
        if not _user32.GetWindowRect(fenster, ctypes.byref(rahmen)):
            return False
        griff = _user32.MonitorFromWindow(fenster, _MONITOR_DEFAULTTONEAREST)
        if not _user32.GetMonitorInfoW(griff, ctypes.byref(monitor)):
            return False
        schirm = monitor.rcMonitor
        return (
            rahmen.left <= schirm.left
            and rahmen.top <= schirm.top
            and rahmen.right >= schirm.right
            and rahmen.bottom >= schirm.bottom
        )

    def autostart_aktiv(self) -> bool:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_SCHLUESSEL) as schluessel:
                winreg.QueryValueEx(schluessel, APP_NAME)
            return True
        except FileNotFoundError:
            return False

    def autostart_setzen(self, an: bool) -> None:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, _RUN_SCHLUESSEL, 0, winreg.KEY_SET_VALUE
        ) as schluessel:
            if an:
                winreg.SetValueEx(schluessel, APP_NAME, 0, winreg.REG_SZ, startbefehl())
            else:
                try:
                    winreg.DeleteValue(schluessel, APP_NAME)
                except FileNotFoundError:
                    pass
