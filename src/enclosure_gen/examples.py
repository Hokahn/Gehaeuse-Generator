"""Built-in example projects."""
from .model import Hole, ModuleDef, PlacedModule, Project

# Raspberry Pi 4 Model B: 85 x 56 mm, holes 58 x 49 mm, 3.5 mm from the edges, M2.5 (2.7 mm).
# Source: Raspberry Pi 4 Model B mechanical drawing, https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf
PI4 = ModuleDef(
    name="Raspberry Pi 4B",
    length=85.0,
    width=56.0,
    height=17.0,
    pcb_thickness=1.4,
    hole_diameter=2.7,
    thread="M2.5",
    holes=[Hole(x=3.5, y=3.5), Hole(x=61.5, y=3.5), Hole(x=3.5, y=52.5), Hole(x=61.5, y=52.5)],
    source="https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf",
)


def simple_box() -> Project:
    return Project(name="Beispiel Pi 4", modules=[PlacedModule(module=PI4)])
