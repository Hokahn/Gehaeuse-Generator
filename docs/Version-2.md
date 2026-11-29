# Version 2 – umgesetzt in Release 1.1

Alle drei Teile sind seit Release 1.1 eingebaut. Diese Seite beschreibt, wie sie funktionieren.

## 1. Masse aus einem Foto

**Ablauf:** Modul auf Millimeterpapier legen, von oben fotografieren, Foto im Programm öffnen.

1. Blatt finden (grösstes helles Viereck) und Perspektive korrigieren (`cv2.getPerspectiveTransform`).
2. Raster erkennen: Rasterlinien hervorheben, Autokorrelation liefert den Grundabstand,
   ein Fourier-Peak verfeinert ihn auf Bruchteile eines Pixels – getrennt in X und Y.
   Die Rasterweite (1/2/5/10 mm) wird aus der plausiblen Blattgrösse bestimmt oder von Hand gewählt.
3. Umriss des Moduls finden (Hintergrund = Raster entfernen, grösste Kontur, minimales Rechteck).
4. Löcher finden (Kreiserkennung innerhalb des Umrisses).
5. **Kontrolle:** Die erkannten Werte werden über dem Foto eingezeichnet. Du korrigierst sie in der
   Oberfläche, bevor sie übernommen werden.

**Umsetzung:** `photo.py`, Ergebnis ist ein normales `ModuleDef` mit `origin: photo`.
Die Höhe muss von Hand eingegeben werden (ein Foto von oben zeigt sie nicht).
Getestet mit künstlichen Fotos (Perspektive, Drehung): Genauigkeit etwa ±1 mm.

## 2. SVG für den Lasercutter

Front- und Deckelplatten aus Acryl oder Holz statt gedruckt.

* Jede Wand und der Deckel sind schon eine flache Fläche mit Ausschnitten (`features.face_plane`).
* Export: Fläche als 2D-Skizze (Umriss + Ausschnitte + Bohrungen) → `build123d.ExportSVG`.
* Einstellung pro Fläche im Register „Laser“: Material, Dicke, Schnittbreite, Rahmenbreite.
  Die gedruckte Wand wird zum Rahmen; die Platte sitzt innen dahinter und wird von Rippen
  (Boden, Seiten) und vom Deckel gehalten. Ein Deckel aus Platte ersetzt den gedruckten Deckel.
* Laser-Spaltbreite (Kerf) als Einstellung, damit Masse stimmen.

## 3. Anbauteile

Griffe, Füsse, Halterungen.

* Gleiches System wie Wandlaschen und Hutschienenhalter (`accessories.py`): jedes Anbauteil ist
  entweder „angeformt“ oder „separates Teil, angeschraubt“.
* Umgesetzt (`addons.py`): gedruckte Füsse, Mulden für Gummifüsse, Magnettaschen,
  Stativgewinde 1/4" (Mutter einkleben), Bügelgriff (separates Teil, M3 in Einschmelzmuttern).
* Später denkbar: Kabelhalter, Zugentlastung, Wandhaken.
