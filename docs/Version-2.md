# Version 2 – geplant, noch nicht gebaut

Diese Funktionen sind im Aufbau von Version 1 schon vorgesehen.

## 1. Masse aus einem Foto

**Ablauf:** Modul auf Millimeterpapier legen, von oben fotografieren, Foto im Programm öffnen.

1. Raster erkennen (OpenCV: Kanten → Hough-Linien → Gitterabstand).
2. Perspektive korrigieren (vier Rasterecken → `cv2.getPerspectiveTransform`), danach entspricht
   ein Pixel einer bekannten Länge.
3. Umriss des Moduls finden (Hintergrund = Raster entfernen, grösste Kontur, minimales Rechteck).
4. Löcher finden (Kreiserkennung innerhalb des Umrisses).
5. **Kontrolle:** Die erkannten Werte werden über dem Foto eingezeichnet. Du korrigierst sie in der
   Oberfläche, bevor sie übernommen werden.

**Einbau:** Neues Modul `photo.py`, Ergebnis ist ein normales `ModuleDef` mit `origin: photo`
(diesen Wert gibt es schon). Die Höhe muss von Hand eingegeben werden (ein Foto von oben zeigt sie nicht).

## 2. SVG für den Lasercutter

Front- und Deckelplatten aus Acryl oder Holz statt gedruckt.

* Jede Wand und der Deckel sind schon eine flache Fläche mit Ausschnitten (`features.face_plane`).
* Export: Fläche als 2D-Skizze (Umriss + Ausschnitte + Bohrungen) → `build123d.ExportSVG`.
* Neue Einstellung pro Fläche: „gedruckt“ oder „gelasert (Material, Dicke)“. Bei „gelasert“ bekommt
  das gedruckte Teil statt der Wand einen Rahmen mit Nut oder Schraubdomes.
* Laser-Spaltbreite (Kerf) als Einstellung, damit Masse stimmen.

## 3. Anbauteile

Griffe, Füsse, Halterungen.

* Gleiches System wie Wandlaschen und Hutschienenhalter (`accessories.py`): jedes Anbauteil ist
  entweder „angeformt“ oder „separates Teil, angeschraubt“.
* Vorlagen: Gummifuss-Mulde, Schraubfuss, Bügelgriff, Stativgewinde 1/4" (Mutter einkleben),
  Kabelhalter, Magnethalter.
* Befestigung über die vorhandene Auswahl (Einschmelzmutter, selbstschneidend, Sechskantmutter, Noppen).
