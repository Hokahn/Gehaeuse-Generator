# Gehäuse-Generator

Erzeugt druckbare Gehäuse (Unterteil und Deckel) für Elektronikmodule als **STL** und **STEP**.

> Status: in Entwicklung (Schritt 1 von 13). Die vollständige Anleitung folgt.

## Installation und Start unter Windows

1. Den Ordner herunterladen (auf GitHub: grüner Knopf **Code → Download ZIP**) und entpacken.
2. Im Ordner doppelt auf **`Start.bat`** klicken.
3. Beim ersten Start lädt das Programm Python und alle Pakete herunter. Das dauert einige Minuten.
   Danach öffnet sich der Browser mit der Oberfläche.
4. Zum Beenden das schwarze Fenster schliessen.

## Bedienung (Stand Schritt 1)

- Links stellst du das Gehäuse ein (Wandstärke, Boden, Deckel, Eckenradius, Spiel …) und wie
  Deckel und Modul befestigt werden: **Einschmelzmutter**, **selbstschneidende Schraube**,
  **Sechskantmutter (eingeklebt)** oder **Noppen (mit Sekundenkleber)**.
- **Vorschau erzeugen** zeigt rechts das Gehäuse in 3D. Mit der Maus drehen (linke Taste),
  verschieben (rechte Taste) und zoomen (Rad).
- **STL + STEP exportieren** speichert Unterteil und Deckel im Ordner `Ausgabe`.
  Der Deckel ist für den Druck schon umgedreht. Zusätzlich wird die Projektdatei (`.yaml`) gespeichert.
- Die Masse für Einschmelzmuttern, Sechskantmuttern und Kernlöcher stehen in
  `src/enclosure_gen/data/fasteners.yaml` und dürfen angepasst werden.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
