# Vermögens-Tracker

**[Demo öffnen](https://bennetkohrmann.github.io/vermoegens-tracker/)** (erfundene Zahlen, auch am Handy)

![Übersicht, Analyse, Kontenverteilung und Tabelle am Handy](docs/bilder/handy.png)

Lokale App, die Bankkonten, Depots und Krypto erfasst und dein Vermögen über die Zeit auswertet: Verlauf mit Trendlinie, Cashquote, Aufteilung nach ETF/Aktie/Krypto, Regionen, Sektoren und Ländern (mit Aufschlüsselung der ETFs in ihre Bestandteile).

![Analyse am PC](docs/bilder/pc.png)

## Was sie kann

- **Tabelle wie in Excel:** eine Zeile je Stand, eine Spalte je Konto, Depots und Krypto aufklappbar
- **Verlauf** auf echter Zeitachse mit Trendlinie, auch mit nachgetragenen alten Ständen
- **Elf Analysen**, unter anderem Sektoren, Länder mit Weltkarte, Industrie- und Schwellenländer, Gewinner und Verlierer
- **ETF-Durchschau:** rechnet ETFs auf ihre Länder und Sektoren herunter
- **Kurse automatisch** für Aktien, ETFs und Krypto
- **Privat:** Die Daten bleiben in einer Datei auf deinem PC
- **Am Handy nutzbar** im eigenen WLAN, geschützt durch einen Zugangscode

Technik: Python mit FastAPI und SQLite, React mit TypeScript und Recharts. Farben aus [Radix Colors](https://github.com/radix-ui/colors) (MIT).

## Starten

Doppelklick auf `start.bat`. Beim ersten Start werden Python-Pakete und die Oberfläche eingerichtet (einige Minuten). Danach öffnet sich `http://localhost:8000` im Browser. Das schwarze Fenster offen lassen; zum Beenden schließen.

Voraussetzung: Python 3.12 und Node.js.

## Als App installieren

**PC:** `start.bat` öffnen, dann in Chrome oder Edge rechts in der Adressleiste auf das Installieren-Symbol klicken. Die App bekommt ein eigenes Fenster und Symbol. `start.bat` muss trotzdem laufen.

**Handy** (im selben WLAN):

1. Am PC `handy.bat` statt `start.bat` starten. Fragt Windows nach der Firewall, nur „Private Netzwerke“ erlauben.
2. Die Adresse aus dem Fenster am Handy öffnen.
3. iPhone (Safari): Teilen, dann „Zum Home-Bildschirm“. Android (Chrome): Menü, dann „Zum Startbildschirm hinzufügen“.
4. Die App vom Homebildschirm öffnen und einmal den Zugangscode aus dem Fenster eingeben.

Grenzen: Der PC muss laufen und im selben WLAN sein. Die Verbindung ist unverschlüsselt (http), also nur im eigenen WLAN nutzen. Android legt über http nur eine Verknüpfung an, die im Browser öffnet. Bekommt der PC eine neue Adresse, muss das Symbol neu angelegt werden. Neuer Code: `data/zugangscode.txt` löschen und `handy.bat` neu starten; alle Handys müssen ihn dann neu eingeben.

## So benutzt du sie

1. **Konten**: Bankkonten, Depots und Krypto anlegen. Im Depot Positionen per ISIN hinzufügen. Die App schlägt dabei den Ticker vor.
2. **Tabelle**: Jede Zeile ist ein Stand, jede Spalte ein Konto, wie in Excel. „+ Neue Zeile“ legt den heutigen Stand an, übernimmt die Werte der Zeile darüber und holt die Kurse. Zelle anklicken, tippen, beim Verlassen wird gespeichert (Enter springt eine Zeile runter). Depots und Krypto mit ▸ aufklappen, um Stück und Kurs je Position zu sehen. Für ältere Stände eine Zeile anlegen und ihr Datum anklicken, um es zu ändern.
3. **Analyse**: Jedes Thema hat eine eigene Seite. „Heute“ zeigt die Aufteilung nach Konto, Art, Region, Sektor und Land sowie die größten Positionen. „Verlauf“ zeigt, woher der Zuwachs kommt, Gewinner und Verlierer, die Mischung über die Zeit und den Jahresvergleich. Unter „ETF-Anteile pflegen“: für iShares-ETFs den Link zur Produktseite einfügen; bei anderen Anbietern die Positionsliste (CSV) hochladen oder die Anteile eintragen.

Zum Ausprobieren füllt `tools/demo_daten.py` eine leere Test-App mit erfundenen Daten.

## Daten

Alle Daten liegen in `data/vermoegen.db`, einer einzigen Datei. Für eine Sicherung reicht es, diese Datei zu kopieren. Ins Internet gehen nur Kurs- und ETF-Abfragen (Ticker, ISIN, Coin-Name), keine Beträge.

## Entwicklung

```powershell
cd backend; .venv\Scripts\python -m pytest
```

```powershell
cd frontend; npx vitest --run
```

Die Online-Demo ist eine reine Ansicht ohne Server. `tools/demo_export.py` speichert dafür die Antworten der Test-App, `npm run build:demo` baut die Seite.
