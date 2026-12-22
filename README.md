# AugenPause

Misst deine aktive PC-Zeit und erinnert dich an Augenpausen. Für Windows 11, auf Deutsch.

## Funktionen

- **PC-Zeit** automatisch messen, mit Zeitplan und Tageslimit pro Wochentag
- **Augenpause** alle 20 Minuten, **lange Pause** alle 60 Minuten (beides einstellbar)
- **Nicht stören:** Bei Vollbild werden Erinnerungen gesammelt und danach gezeigt
- **Schlaf** eintragen und 60 Minuten vor der Bettzeit erinnert werden
- **Augen-Check** morgens und abends
- **Statistik** für Tag und Woche, CSV-Export für Excel
- Hell- und Dunkelmodus, Autostart, läuft im Infobereich

## Installieren

1. Öffne [Actions](../../actions/workflows/tests.yml) und dort den obersten Lauf mit grünem Haken.
   Du musst bei GitHub angemeldet sein.
2. Lade unten unter „Artifacts“ **AugenPause-Windows** herunter und entpacke die ZIP-Datei in einen
   festen Ordner, z. B. `Dokumente\AugenPause`.
3. Starte `AugenPause.exe`. Python brauchst du dafür nicht.

Die Datei ist nicht signiert. Windows zeigt deshalb beim ersten Start eventuell „Der Computer wurde
durch Windows geschützt“. Mit „Weitere Informationen“ und „Trotzdem ausführen“ geht es weiter.

Das Symbol liegt im Infobereich neben der Uhr, bei Windows 11 oft hinter dem Pfeil `^`.
Schließt du das Fenster, läuft die App dort weiter. Beenden geht per Rechtsklick auf das Symbol.

Zum Entfernen schaltest du „Mit Windows starten“ aus, beendest die App und löschst die `.exe` und den
Ordner `%LOCALAPPDATA%\AugenPause`.

## Was zählt als PC-Zeit?

- Gezählt wird, solange du Maus oder Tastatur benutzt. Nach 3 Minuten ohne Eingabe pausiert die
  Messung. Diese 3 Minuten zählen noch mit.
- Sperre, Standby und der Countdown der Augenpause zählen nicht.
- Auch bei Videos pausiert die Messung nach 3 Minuten ohne Eingabe. Eingaben über einen
  Gamecontroller erkennt Windows dabei nicht unbedingt.
- In der langen Pause zählt nur Zeit, in der du trotzdem weiterarbeitest.
- Nach einer gemachten langen Pause beginnt auch das Intervall der Augenpause neu.

## Testmodus

Starte `AugenPause Testmodus.bat` (liegt neben der `.exe`) oder die App mit `--testmodus`.

| | Normal | Testmodus |
|---|---|---|
| Augenpause nach | 20 Minuten | 20 Sekunden |
| Lange Pause nach | 60 Minuten | 60 Sekunden |
| „5 Min. später“ | 5 Minuten | 5 Sekunden |
| Pausiert ohne Eingabe nach | 3 Minuten | 30 Sekunden |
| Countdown der Augenpause | 20 Sekunden | 20 Sekunden |
| Countdown der langen Pause | 5 Minuten | 5 Sekunden |

Uhrzeiten (Zeitplan-Ende und Bettzeit) laufen auch im Testmodus normal. Stell sie zum Ausprobieren auf
ein paar Minuten in der Zukunft.

Der Testmodus hat eine eigene Datenbank und verändert deine echten Zeiten nicht.
Nur der Autostart-Schalter wirkt auch im Testmodus wirklich auf Windows.

## Checkliste

Im Testmodus:

1. Nach etwa 20 Sekunden erscheint der Countdown und schließt sich nach 20 Sekunden selbst.
2. „5 Min. später“ bringt ihn nach etwa 5 Sekunden zurück, „Überspringen“ nach etwa 20 Sekunden.
3. Mit `Win+L` sperren, 20 Sekunden warten, entsperren: Die Zeit ist kaum gestiegen.
4. Standby und wieder aufwecken: Die Zeit ist nicht gesprungen.
5. Video im Vollbild starten und 30 Sekunden ab und zu die Maus bewegen: Der Countdown kommt erst
   nach dem Verlassen des Vollbilds.
6. Im Zeitplan für heute ein Ende in 5 Minuten eintragen: Unten rechts erscheint ein Hinweis.
7. Fenster schließen und über das Symbol im Infobereich wieder öffnen.

Ohne Testmodus: Autostart einschalten und Windows neu starten. Das Symbol erscheint ohne Fenster.

## Datenschutz

Kein Konto, keine Cloud, kein Tracking. Alles liegt lokal in
`%LOCALAPPDATA%\AugenPause\augenpause.db`. Gespeichert werden die aktive Zeit pro Tag, Zeitpunkt und
Ergebnis der Pausen, deine Einträge zu Schlaf und Augen-Check und deine Einstellungen. Tasten, Fenstertitel und Bildschirminhalte werden
weder gelesen noch gespeichert.

## Hinweis

AugenPause stellt keine Diagnosen. Hängt ein Lid sichtbar, ist nur eine Seite betroffen oder wird es
nicht besser, geh zum Augenarzt. Bei Doppelbildern, ungleichen Pupillen, starken Kopfschmerzen oder
Schwäche sofort in die Notaufnahme oder 112 anrufen.

## Entwickeln

Python 3.11 oder neuer, in PowerShell im Projektordner:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python main.py --testmodus          # starten
.venv\Scripts\python -m pytest                    # testen
.venv\Scripts\pyinstaller augenpause.spec         # dist\AugenPause.exe bauen
```

GitHub testet und baut die `.exe` bei jedem Push unter Windows.
