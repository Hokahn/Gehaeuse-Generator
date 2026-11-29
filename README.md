# Gehäuse-Generator

Erzeugt druckbare Gehäuse für Elektronikmodule – Unterteil und Deckel als **STL** (für den Slicer)
und **STEP** (für CAD-Programme). Du gibst die Module ein, das Programm baut das Gehäuse darum.

- Module aus der Bibliothek (Raspberry Pi 3B/4B/5/Zero 2 W/Pico, Arduino Uno/Nano, ESP32 DevKitC),
  eigene Module, STEP/STL-Import und eine Online-Bibliothek
- Gehäuseform Rechteck, Kreis oder Vieleck, Grösse automatisch oder fest
- Deckel verschraubt, mit Schnapphaken oder als Schiebedeckel, flach oder als Wanne
- Befestigung **pro Teil wählbar**: Einschmelzmutter, selbstschneidende Schraube,
  Sechskantmutter (eingeklebt), Noppen (mit Sekundenkleber) oder Klemmen
- Ausschnitte (rund, rechteckig, Langloch) mit Vorlagen für USB-C, HDMI, Taster, Kabelverschraubung …,
  auf Wunsch automatisch an den Anschlüssen der Module
- Lüftungsschlitze: Fläche setzen, Schlitzbreite und Winkel wählen – die Schlitze füllen die Fläche
- Automatisches Platzieren der Module, danach mit der Maus verschiebbar
- Wandlaschen und Halter für Hutschiene TS35 (angeformt oder als separates Teil)
- Prüfung vor dem Export: wasserdicht, passt in den Drucker, keine zu dünnen Wände, keine Kollisionen
- Oberfläche auf Deutsch und Englisch, hell und dunkel

---

## Installation unter Windows

### Variante A: fertige Version (am einfachsten)

1. Auf der GitHub-Seite rechts auf **Releases** klicken.
2. **`Gehaeuse-Generator.exe`** herunterladen.
3. Doppelt auf die Datei klicken. Windows zeigt beim ersten Mal eventuell
   „Der Computer wurde durch Windows geschützt“: **Weitere Informationen → Trotzdem ausführen**.
4. Der Start dauert etwa 15 Sekunden (das Programm entpackt sich jedes Mal kurz).
   Dann öffnet sich der Browser. Zum Beenden das schwarze Fenster schliessen.
5. Deine Dateien landen in `Dokumente\Gehaeuse-Generator`.

### Variante B: aus dem Quellcode

1. Auf der GitHub-Seite auf den grünen Knopf **Code → Download ZIP** klicken und entpacken
   (oder mit Git klonen).
2. Im Ordner doppelt auf **`Start.bat`** klicken.
3. Beim ersten Start wird automatisch das Werkzeug *uv* installiert und damit Python und alle
   Pakete heruntergeladen. Das dauert einige Minuten und braucht Internet. Danach geht der Start
   in wenigen Sekunden.
4. Der Browser öffnet sich. Zum Beenden das schwarze Fenster schliessen.

> Das Programm läuft nur auf deinem PC (Adresse `127.0.0.1`). Es ist aus dem Netzwerk nicht
> erreichbar und schickt keine Daten weg. Nur der Knopf „Online-Bibliothek laden“ lädt
> Moduldaten von GitHub herunter.

---

## Bedienung

Links sind die Einstellungen in Registern, rechts die 3D-Vorschau. Jede Änderung wird nach etwa
einer Sekunde neu berechnet (abschaltbar mit „Automatisch aktualisieren“).

**3D-Vorschau:** linke Maustaste drehen, rechte Maustaste verschieben, Mausrad zoomen.
Module am Boden oder am Deckel kannst du mit der Maus an eine neue Stelle ziehen.
Blau = Gehäuse, hellblau durchsichtig = Deckel, grün = Module.

### 1. Register „Module“

1. Oben ein Modul aus der Bibliothek wählen und auf **+** klicken.
   Ein Haken-Symbol bedeutet: Masse mit der offiziellen Zeichnung geprüft.
   Ein Fragezeichen bedeutet: bitte am echten Board nachmessen.
2. Pro Modul einstellen:
   - **Montagefläche:** Boden, Deckel (hängend) oder eine Wand
   - **X / Y:** Position der Modulmitte (auf Wänden: entlang der Wand und Höhe)
   - **Drehung** in Grad, **Höhe über Fläche** (Abstand Boden → Platinen-Unterseite)
   - **Befestigung** und **Gewinde**
   - **Seiten mit Anschlüssen nach aussen:** Hake an, welche Seiten aus dem Gehäuse schauen
     sollen (vorne, hinten, links, rechts, oben – bezogen auf das Modul). Das Programm macht dort
     automatisch passende Ausschnitte und die automatische Platzierung schiebt diese Seite an die Wand.
3. **Neues Modul:** eigene Masse eintragen (Länge, Breite, Höhe, Löcher, Anschlüsse).
   Mit „Übernehmen und speichern“ landet es in „Meine Module“ und steht künftig in der Liste.
4. **STEP/STL importieren:** 3D-Modell eines Boards laden (z. B. vom Hersteller).
   Die Platine muss flach liegen. Bei STEP-Dateien erkennt das Programm die Löcher selbst.
   Danach öffnet sich der Editor zum Kontrollieren.
5. **Online-Bibliothek laden:** holt neue Module aus dem GitHub-Projekt.

**Automatisch platzieren** (Knopf über der Vorschau) ordnet alle Module am Boden an:
Module mit Anschluss-Seiten an die Wände, die anderen in die Mitte. Danach kannst du sie verschieben.

### 2. Register „Gehäuse“

- **Form:** Rechteck, Kreis oder Vieleck (Anzahl Ecken wählbar)
- **Grösse automatisch** – oder fest: Länge/Breite bzw. Durchmesser aussen
- **Höhe automatisch** – oder fest
- **Wandstärke, Bodenstärke, Deckelstärke, Eckenradius**
- **Material:** setzt das passende Spiel (PLA 0.2 mm, PETG 0.25 mm, ABS/ASA 0.3 mm) und bestimmt,
  wie stark Schnapphaken federn dürfen
- **Abstände:** zwischen Modul und Wand, an Anschluss-Seiten, über den Modulen
- **Deckelart:** verschraubt, Schnapphaken oder Schiebedeckel (nur Rechteck).
  **Deckelhöhe** 0 = flacher Deckel, mehr = Deckel als flache Wanne.
- **Vorlage Einschmelzmuttern:** „Generisch“ oder „CORGI“ (deine Werte aus dem alten Projekt)

### 3. Register „Ausschnitte“

„Ausschnitt hinzufügen“, dann Fläche (Wand, Deckel, Boden), Position und Form wählen – oder eine
**Vorlage** (USB-C, Micro-USB, USB-A, HDMI, Ethernet, DC-Buchse, Taster, Drehgeber, Kippschalter, LED,
Kabelverschraubung …). Vorlagen mit Bauteil dahinter (z. B. Taster) tragen dessen Platzbedarf ein;
die Prüfung meldet, wenn es mit einem Modul kollidiert.

**Koordinaten auf Wänden:** X = von der Wandmitte nach rechts (von aussen gesehen),
Y = Höhe ab Unterkante des Gehäuses. Auf Deckel und Boden: X/Y wie in der Vorschau.

### 4. Register „Lüftung“

Fläche (Rechteck oder Kreis) auf eine Wand, den Deckel oder den Boden setzen, dann
**Schlitzbreite**, **Schlitzwinkel** (0° = waagrecht) und **Steg** zwischen den Schlitzen wählen.
Die Schlitze füllen die Fläche automatisch.

### 5. Register „Montage“

- **Wandlaschen:** angeformt (zwei Laschen am Boden) oder als separater Wandhalter
- **Hutschiene TS35:** separater Halter (empfohlen, druckt ohne Stützen) oder angeformt
- Bei separaten Teilen wird das Gehäuse von innen mit zwei Senkkopfschrauben auf den Halter
  geschraubt. Im Halter: Sechskantmutter, Einschmelzmutter oder selbstschneidend.

### 6. Register „Prüfung“

Prüft, ob alle Teile geschlossen (wasserdicht) sind, in den Bauraum deines Druckers passen,
keine Wand dünner als 1.2 mm ist und nichts kollidiert. Die Prüfung läuft beim Export automatisch.
Grün = in Ordnung, gelb = Hinweis, rot = Fehler.

### 7. Register „Einstellungen“

- **Drucker:** Bambu Lab A1 ist voreingestellt. Andere Drucker wählen oder „Eigener Drucker“ mit Bauraum.
- **Ordner** für Export, Projekte und eigene Module
- **Tabellen:** Einschmelzmuttern, Materialien, Drucker und Ausschnitt-Vorlagen sind YAML-Textdateien.
  „Tabellen-Ordner öffnen“, Datei mit dem Editor ändern, speichern, „Neu laden“.

### Projekt speichern und öffnen

- **Speichern** (oben) legt eine Projektdatei (`.yaml`) im Ordner „Projekte“ ab.
- **Öffnen** lädt eine Projektdatei wieder – alle Einstellungen sind wieder da.
- **Neu** startet ein leeres Projekt oder eines der Beispiele.

### Exportieren und drucken

1. **Exportieren** klicken. Die Dateien landen in `Ausgabe\<Projektname>`:
   - `…_Unterteil.stl/.step`, `…_Deckel.stl/.step`, evtl. `…_Wandhalter`, `…_Hutschienenhalter`
   - `…_Baugruppe.step` – alles zusammengebaut mit Modulen, zum Kontrollieren im CAD
   - die Projektdatei
2. STL-Dateien in **Bambu Studio** öffnen. Sie liegen schon richtig auf dem Druckbett
   (Deckel umgedreht). Stützen sind normalerweise nicht nötig.
3. Einschmelzmuttern nach dem Druck mit dem Lötkolben (ca. 220 °C bei PLA) gerade eindrücken.

---

## Beispielprojekte

Über **Neu** oder im Ordner `Beispiele`:

| Beispiel | Zeigt |
|---|---|
| Beispiel Pi 4 | einfache Box, verschraubter Deckel, Einschmelzmuttern |
| Beispiel Pi 5 und Pico | Anschlüsse nach aussen, automatisch platziert, Schnapphaken, runde Lüftung im Deckel |
| Beispiel ESP32 Sechseck | Vieleck, Klemmen statt Schrauben, Kabelverschraubung, Taster, LED, Wandlaschen |
| Beispiel Zero Hutschiene | Schiebedeckel, separater Hutschienenhalter, Sechskantmuttern, seitliche Lüftung |
| Beispiel Uno rund | rundes Gehäuse, Deckel als Wanne, Noppen, DC-Buchse und Kippschalter |

---

## Herkunft der Modulmasse

| Modul | Quelle | Geprüft |
|---|---|---|
| Raspberry Pi 5 | [offizielle Zeichnung](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf) | ja |
| Raspberry Pi Zero 2 W | [offizielle Zeichnung](https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf) | ja |
| Raspberry Pi 4B | [offizielle Zeichnung](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf) | nein (Lochbild gleich wie Pi 5, Anschlüsse bitte nachmessen) |
| Raspberry Pi 3B | [offizielle Zeichnung](https://datasheets.raspberrypi.com/rpi3/raspberry-pi-3-b-mechanical-drawing.pdf) | nein (Lochbild gleich wie Pi 5, Anschlüsse bitte nachmessen) |
| Raspberry Pi Pico | [Datenblatt](https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf) | nein |
| Arduino Uno R3 | [docs.arduino.cc](https://docs.arduino.cc/hardware/uno-rev3) | nein |
| Arduino Nano | [docs.arduino.cc](https://docs.arduino.cc/hardware/nano) | nein |
| ESP32 DevKitC V4 | [Espressif](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) | nein |

„Geprüft“ heisst: Die Werte wurden mit dem Text der offiziellen Zeichnung verglichen.
Bei den anderen bitte vor dem ersten Druck am echten Board nachmessen (das Programm zeigt dazu
einen Hinweis). Korrekturen und neue Module sind als Beitrag auf GitHub willkommen
(Ordner `src/enclosure_gen/data/library`, Eintrag in `index.yaml`).

---

## Für Entwickler

```
uv sync                 # Umgebung einrichten
uv run pytest           # alle Tests (Geometrie, Prüfungen, Bibliothek, Oberfläche)
uv run enclosure-generator
powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1   # Windows-Version bauen
```

Technik: Python 3.12, [build123d](https://github.com/gumyr/build123d) (OpenCascade) für die
Volumenkörper und STEP, [NiceGUI](https://nicegui.io) für die Oberfläche, trimesh für die Prüfungen.
Neue Version veröffentlichen: `.exe` mit dem Build-Skript bauen, dann auf GitHub ein Release
`vX.Y` mit `Gehaeuse-Generator.exe` anlegen. Die Tests laufen bei jedem Hochladen automatisch.

| Datei | Inhalt |
|---|---|
| `model.py` | Projektdaten (wird als YAML gespeichert) |
| `shapes.py`, `layout.py` | Gehäuseform, Grösse, Lage der Module, automatische Platzierung |
| `enclosure.py` | Unterteil, Deckelarten, Domes, Klemmen |
| `features.py` | Ausschnitte, Anschluss-Ausschnitte, Lüftung |
| `accessories.py` | Wandlaschen, Hutschienenhalter |
| `checks.py` | Prüfungen vor dem Export |
| `library.py` | Modulbibliothek, Import, Online-Bibliothek |
| `app.py` | Oberfläche |
| `locales/*.yaml` | Texte; neue Sprache = Datei kopieren und übersetzen |

Geplante Funktionen für Version 2 (Masse aus Foto, SVG für den Lasercutter, Anbauteile):
siehe [docs/Version-2.md](docs/Version-2.md).

## Lizenz

MIT, siehe [LICENSE](LICENSE).
