# Enclosure Generator – 3D-printable enclosures for Raspberry Pi, Arduino and ESP32 (STL + STEP)

**A free, parametric enclosure generator for maker electronics.** Enter your boards, and the program builds a printable case around them: bottom and lid as **STL** for your slicer and as **STEP** for CAD. Choose the board from a library (Raspberry Pi, Arduino, ESP32), shape the case, place cutouts and vents, and check the result before you export. It runs on your own PC in the browser, no account needed.

![Enclosure Generator: a Raspberry Pi 5 and Pico in a snap-fit case, with the settings on the left and the 3D preview on the right](docs/img/enclosure-generator.jpg)

## What you can do

- **Library modules:** Raspberry Pi 3B / 4B / 5 / Zero 2 W / Pico, Arduino Uno / Nano, ESP32 DevKitC. Add your own modules, import STEP/STL files, or load more boards from the online library.
- **Case shapes:** rectangle, circle or polygon, with automatic or fixed size.
- **Lids:** screwed, snap-fit hooks or sliding lid, flat or as a tray.
- **Fastening per part:** heat-set insert, self-tapping screw, hex nut (glued), pegs (with super glue) or clips.
- **Cutouts:** round, rectangular or slot-shaped, with templates for USB-C, HDMI, buttons, cable glands and more. They can be placed automatically at the connectors of your boards.
- **Vents:** pick an area, slot width and angle; the slots fill the area.
- **Placement:** automatic, then move modules with the mouse in the 3D view.
- **Mounting:** wall tabs and DIN rail (TS35) holders, moulded on or as a separate part.
- **Checks before export:** watertight, fits your printer, no walls that are too thin, no collisions.
- **New in 1.1:** walls and lids from acrylic or wood as **SVG files for the laser cutter**, accessories (feet, recesses for rubber feet, magnets, tripod thread, handle), and **measuring a module from a photo** on millimetre paper.
- **Languages and look:** English and German, light and dark mode.

![Four examples: a rectangular case with vents, a hexagonal case with wall tabs, a round case and a laser-cut acrylic case with a handle](docs/img/shapes.jpg)

### Laser-cut panels

Make the walls or the lid from acrylic or plywood. The program exports one SVG per panel (1:1 in millimetres, red cut lines, with a laser-kerf setting), and the printed frame holds the panels in place.

![The Laser tab: a front wall and a lid in 3 mm acrylic, shown in the 3D preview](docs/img/laser-panels.jpg)

## Download and install (Windows)

1. Open **[Releases](../../releases/latest)** and download **`Gehaeuse-Generator.exe`**.
2. Double-click it. If Windows shows "Windows protected your PC", click **More info → Run anyway** (the file is not signed).
3. Wait about 15 seconds; your browser opens with the program. Close the black window to quit.
4. Your files are saved in `Documents\Gehaeuse-Generator`.

**From source:** download the ZIP (or clone the repo) and double-click `Start.bat`. On the first start it installs *uv*, Python and all packages automatically, which takes a few minutes. It needs Python 3.11 or 3.12, which `uv` fetches for you.

The program runs only on your PC (address `127.0.0.1`) and sends no data away. Only the button *Load online library* downloads module data from GitHub.

## Frequently asked questions

**Is there a free enclosure generator for the Raspberry Pi, Arduino and ESP32?**
Yes, this one. It is open source under the MIT license.

**Which file formats does it export?**
STL for slicers and STEP for CAD programs, plus SVG for laser-cut panels.

**Can I use a board that is not in the library?**
Yes. Enter its size, holes and connectors, import a STEP/STL model, or measure it from a photo on millimetre paper.

**Does it work offline?**
Yes. Everything is computed on your PC. Only the optional online library needs the internet.

**What do the checks before export tell me?**
They test that each part is a closed 3D model ("watertight" for the slicer, not a promise that the case is waterproof), that it fits your printer, that no wall is too thin and that modules, domes and cutouts do not collide.

**What is it built with?**
Python with [build123d](https://github.com/gumyr/build123d) for the 3D models and [NiceGUI](https://nicegui.io) for the browser interface.

---

## Deutsche Anleitung

### Gehäuse-Generator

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
- **Neu in 1.1:** Wände und Deckel aus Acryl oder Holz – SVG-Dateien für den Lasercutter
- **Neu in 1.1:** Anbauteile: Füsse, Mulden für Gummifüsse, Magnete, Stativgewinde, Griff
- **Neu in 1.1:** Masse eines Moduls aus einem Foto auf Millimeterpapier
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

**Anbauteile** (unten im Register „Montage“):
- **Füsse:** vier gedruckte Füsse unter dem Boden
- **Mulden für Gummifüsse:** flache Vertiefungen für selbstklebende Gummifüsse
- **Magnete:** Taschen von unten für Scheibenmagnete (einkleben), z. B. für Metallschränke
- **Stativgewinde 1/4":** Sechskantmutter 1/4"-20 von innen einkleben, das Gehäuse passt auf jedes Fotostativ
- **Griff:** separates Teil, wird von innen mit zwei M3-Schrauben festgeschraubt

### 6. Register „Laser“ (neu in 1.1)

Wände (bei rechteckigen Gehäusen) oder den Deckel aus einer Platte (Acryl, Sperrholz) machen statt drucken.
„Platte hinzufügen“, dann Fläche, Material, **Plattendicke** und **Schnittbreite** des Lasers
(typisch 0.1–0.2 mm) eintragen.

- **Wandplatte:** Die gedruckte Wand wird zum Rahmen (Rahmenbreite einstellbar). Die Platte sitzt innen
  hinter dem Rahmen, Rippen am Boden und an den Seiten halten sie, der Deckel hält sie oben.
  Einbauen: Platte vor dem Schliessen des Deckels von oben einschieben.
- **Deckelplatte:** Der ganze Deckel ist eine Platte mit den Schraubenlöchern.
- Ausschnitte und Lüftung auf dieser Fläche kommen automatisch in die Platte.
- Beim Export entsteht pro Platte eine **SVG-Datei** im Massstab 1:1 in Millimetern mit roten
  Haarlinien. Die Schnittbreite ist schon eingerechnet (Aussenkontur etwas grösser, Löcher etwas kleiner).
  In der Laser-Software (z. B. LightBurn) die SVG öffnen und rote Linien auf „Schneiden“ stellen.

### 7. Messen aus einem Foto (neu in 1.1)

1. Modul flach auf **Millimeterpapier** legen. Das ganze Blatt muss aufs Foto, am besten auf einem
   dunkleren Tisch, mit gutem Licht und wenig Schatten.
2. Möglichst gerade von oben fotografieren.
3. Im Register „Module“ auf **Aus Foto messen** klicken und das Foto wählen.
   Die Rasterweite erkennt das Programm selbst (oder von Hand 1/2/5/10 mm wählen).
4. Das Programm erkennt das Blatt, korrigiert die Perspektive, findet das Raster und misst
   Umriss und Löcher.
5. Es öffnet sich der Modul-Editor mit einem **Kontrollbild**: Rot = erkannter Umriss,
   Blau = erkannte Löcher. Werte prüfen und korrigieren. Die **Höhe** kann ein Foto von oben nicht
   messen – bitte von Hand eintragen. Mit „Übernehmen“ kommt das Modul ins Gehäuse.

Genauigkeit: etwa ±1 mm. Für Löcher, die genau passen müssen, lieber mit der Schieblehre nachmessen.

### 8. Register „Prüfung“

Prüft, ob alle Teile geschlossen (wasserdicht) sind, in den Bauraum deines Druckers passen,
keine Wand dünner als 1.2 mm ist und nichts kollidiert. Die Prüfung läuft beim Export automatisch.
Grün = in Ordnung, gelb = Hinweis, rot = Fehler.

### 9. Register „Einstellungen“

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
| Beispiel Laser-Front | Front und Deckel aus Acryl (SVG), Füsse, Griff |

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
| `laser.py` | Platten für den Lasercutter, SVG-Export |
| `addons.py` | Füsse, Magnete, Stativgewinde, Griff |
| `photo.py` | Masse aus einem Foto (OpenCV) |
| `library.py` | Modulbibliothek, Import, Online-Bibliothek |
| `app.py` | Oberfläche |
| `locales/*.yaml` | Texte; neue Sprache = Datei kopieren und übersetzen |

Wie die Funktionen von Version 1.1 aufgebaut sind (Foto, Laser, Anbauteile):
siehe [docs/Version-2.md](docs/Version-2.md).

## Lizenz

MIT, siehe [LICENSE](LICENSE).
