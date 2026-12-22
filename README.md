# AugenPause

Misst deine aktive PC-Zeit und erinnert dich an Augenpausen. Für Windows 11, auf Deutsch.

**Stand: Etappe 1.** Enthalten sind Zeitmessung, Tray-Symbol, Augenpause, Autostart und Testmodus.
Zeitplan, lange Pause, Schlaf, Augen-Check, Statistik, CSV-Export und die `.exe` folgen.

## Starten

Du brauchst Python 3.11 oder neuer von [python.org](https://www.python.org/downloads/).
Im Projektordner (dort liegt `main.py`) in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py --testmodus
```

Ohne `--testmodus` startet die App normal. Für den Start ohne Konsolenfenster nimm
`.venv\Scripts\pythonw main.py`.

Das Symbol liegt im Infobereich neben der Uhr, bei Windows 11 oft hinter dem Pfeil `^`.
Schließt du das Fenster, läuft die App dort weiter. Beenden geht per Rechtsklick auf das Symbol.

## Was zählt als PC-Zeit?

- Gezählt wird, solange du Maus oder Tastatur benutzt. Nach 3 Minuten ohne Eingabe pausiert die
  Messung. Diese 3 Minuten zählen noch mit.
- Sperre, Standby und der Countdown der Augenpause zählen nicht.
- Auch bei Videos pausiert die Messung nach 3 Minuten ohne Eingabe. Eingaben über einen
  Gamecontroller erkennt Windows dabei nicht unbedingt.
- Bei Vollbild wartet die Erinnerung und erscheint danach einmal.

## Testmodus

| | Normal | Testmodus |
|---|---|---|
| Augenpause nach | 20 Minuten | 20 Sekunden |
| „5 Min. später“ | 5 Minuten | 5 Sekunden |
| Pausiert ohne Eingabe nach | 3 Minuten | 30 Sekunden |
| Countdown | 20 Sekunden | 20 Sekunden |

Der Testmodus hat eine eigene Datenbank und verändert deine echten Zeiten nicht.
Nur der Autostart-Schalter wirkt auch im Testmodus wirklich auf Windows.

## Checkliste für Etappe 1

Im Testmodus:

1. Nach etwa 20 Sekunden erscheint der Countdown und schließt sich nach 20 Sekunden selbst.
2. „5 Min. später“ bringt ihn nach etwa 5 Sekunden zurück, „Überspringen“ nach etwa 20 Sekunden.
3. 30 Sekunden nichts anfassen: Der Status wechselt auf „Pausiert: keine Eingabe“.
4. Mit `Win+L` sperren, etwas warten, entsperren: Die Zeit ist währenddessen nicht gestiegen.
5. Standby und wieder aufwecken: Die Zeit ist nicht gesprungen.
6. Video im Vollbild öffnen (Browser: `F11` oder Vollbildknopf), über 20 Sekunden warten und dabei
   die Maus bewegen: Der Countdown kommt erst nach dem Verlassen des Vollbilds.
7. Fenster schließen, über das Tray-Symbol wieder öffnen, hell und dunkel umschalten.

Ohne Testmodus:

8. Autostart einschalten, Windows neu starten: Das Symbol erscheint ohne Fenster.

## Datenschutz

Kein Konto, keine Cloud, kein Tracking. Alles liegt lokal in
`%LOCALAPPDATA%\AugenPause\augenpause.db`. Gespeichert werden die aktive Zeit pro Tag, Zeitpunkt und
Ergebnis der Pausen und deine Einstellungen. Tasten, Fenstertitel und Bildschirminhalte werden
weder gelesen noch gespeichert.

## Hinweis

AugenPause stellt keine Diagnosen. Hängt ein Lid sichtbar, ist nur eine Seite betroffen oder wird es
nicht besser, geh zum Augenarzt. Bei Doppelbildern, ungleichen Pupillen, starken Kopfschmerzen oder
Schwäche sofort in die Notaufnahme oder 112 anrufen.

## Tests

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```
