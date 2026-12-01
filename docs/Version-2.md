# Version 2: built into release 1.1

Release 1.1 has all three parts. This page describes how they work.

## 1. Dimensions from a photo

Process: put the module on millimetre paper, take a photo from above, open the photo in the program.

1. Find the sheet (the largest light quadrilateral) and correct the perspective (`cv2.getPerspectiveTransform`).
2. Detect the grid. Grid lines are enhanced, and autocorrelation gives the base spacing. A Fourier peak refines it to fractions of a pixel, separately in X and Y. The grid size (1, 2, 5 or 10 mm) comes from the plausible size of the sheet, or you choose it by hand.
3. Find the outline of the module (remove the grid as background, take the largest contour, fit the minimum rectangle).
4. Find the holes (circle detection inside the outline).
5. Check: the program draws the detected values over the photo. You correct them in the interface before you accept them.

Implementation: `photo.py`. The result is a normal `ModuleDef` with `origin: photo`. You enter the height by hand, because a photo from above doesn't show it. The tests used artificial photos (perspective, rotation). The accuracy is about plus or minus 1 mm.

## 2. SVG for the laser cutter

Front and lid panels from acrylic or wood instead of printed parts.

* Every wall and the lid is already a flat surface with cutouts (`features.face_plane`).
* Export: the surface becomes a 2D sketch (outline, cutouts and holes) and `build123d.ExportSVG` writes it.
* The Laser tab holds the setting for each surface: material, thickness, kerf and frame width. The printed wall becomes a frame. The panel sits inside behind it. Ribs (floor, sides) and the lid hold the panel. A lid panel replaces the printed lid.
* The laser kerf is a setting, so the dimensions are right.

## 3. Accessories

Handles, feet, brackets.

* The system is the same as for wall tabs and the DIN rail bracket (`accessories.py`). Each accessory is either moulded on or a separate part that you screw on.
* Done (`addons.py`): printed feet, recesses for rubber feet, magnet pockets, tripod thread 1/4 inch (glue the nut in) and a bow handle (a separate part, M3 screws into heat-set inserts).
* Possible later: cable holders, strain relief, wall hooks.
