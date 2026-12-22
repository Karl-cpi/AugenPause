# Bauen mit: pyinstaller augenpause.spec   (Ergebnis: dist/AugenPause.exe)

a = Analysis(["main.py"], excludes=["tkinter", "PySide6.QtQml", "PySide6.QtQuick"])
exe = EXE(
    PYZ(a.pure),
    a.scripts,
    a.binaries,
    a.datas,
    name="AugenPause",
    icon="bau/augenpause.ico",
    console=False,
    upx=False,
)
