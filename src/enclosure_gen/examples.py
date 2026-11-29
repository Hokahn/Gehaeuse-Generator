"""Built-in example projects (also saved as YAML in the folder 'Beispiele')."""
from .library import all_modules
from .model import (Attach, Cutout, EnclosureSettings, LidType, Mounting, MountType, PlacedModule, Project,
                    ShapeType, Vent)


def _m(name: str):
    return all_modules()[name].model_copy(deep=True)


PI4 = None  # filled lazily for backwards compatibility of the tests


def simple_box() -> Project:
    """Step 1: one Raspberry Pi 4, screwed lid."""
    return Project(name="Beispiel Pi 4", modules=[PlacedModule(module=_m("Raspberry Pi 4B"))])


def pi5_pico_snap() -> Project:
    """Pi 5 + Pico, connectors outside, snap lid, vents, auto-placed."""
    from .layout import auto_place

    p = Project(
        name="Beispiel Pi 5 und Pico",
        enclosure=EnclosureSettings(lid_type=LidType.SNAP, material="PETG"),
        modules=[
            PlacedModule(module=_m("Raspberry Pi 5"), port_sides=["-y", "+x"]),
            PlacedModule(module=_m("Raspberry Pi Pico"), port_sides=["-x"], mount=MountType.SELF_TAPPING),
        ],
        vents=[Vent(face="lid", x=0, y=0, area="circle", d=40, slot_width=2, slot_angle=45)],
    )
    auto_place(p)
    return p


def esp32_hexagon() -> Project:
    """ESP32 in a hexagonal box with cable gland, button and LED, wall tabs."""
    from .features import apply_template

    p = Project(
        name="Beispiel ESP32 Sechseck",
        enclosure=EnclosureSettings(shape=ShapeType.POLYGON, sides=6, lid_mount=MountType.SELF_TAPPING,
                                    auto_size=False, diameter=100),
        mounting=Mounting(wall_tabs=Attach.INTEGRATED),
        modules=[PlacedModule(module=_m("ESP32 DevKitC V4"), mount=MountType.CLIP, rotation=90, x=0, y=-19.3,
                              port_sides=["-x"], standoff=6.0)],
    )
    p.cutouts = [apply_template(Cutout(face="wall", angle=180, x=0, y=11), "Kabelverschraubung PG7"),
                 apply_template(Cutout(face="wall", angle=120, x=0, y=11), "Taster 6 mm"),
                 apply_template(Cutout(face="lid", x=0, y=0), "LED 5 mm")]
    return p


def zero_din_slide() -> Project:
    """Pi Zero 2 W on a DIN rail holder, sliding lid, side vents."""
    return Project(
        name="Beispiel Zero Hutschiene",
        enclosure=EnclosureSettings(lid_type=LidType.SLIDE, auto_size=False, length=80, width=46),
        mounting=Mounting(din_rail=Attach.SEPARATE),
        modules=[PlacedModule(module=_m("Raspberry Pi Zero 2 W"), x=0, y=-4.5, port_sides=["-y"],
                              mount=MountType.HEX_NUT)],
        vents=[Vent(face="left", x=0, y=10, w=20, h=8, slot_width=1.6, bar_width=1.6),
               Vent(face="right", x=0, y=10, w=20, h=8, slot_width=1.6, bar_width=1.6)],
    )


def uno_round() -> Project:
    """Arduino Uno in a round box, glue pins, DC jack and toggle switch."""
    from .features import apply_template

    p = Project(
        name="Beispiel Uno rund",
        enclosure=EnclosureSettings(shape=ShapeType.CIRCLE, lid_height=8.0, auto_size=False, diameter=130),
        modules=[PlacedModule(module=_m("Arduino Uno R3"), mount=MountType.GLUE_PIN, x=-8, y=0)],
    )
    p.cutouts = [apply_template(Cutout(face="wall", angle=90, x=0, y=14), "DC-Buchse Einbau"),
                 apply_template(Cutout(face="wall", angle=0, x=0, y=14), "Kippschalter 6 mm")]
    return p


def laser_front() -> Project:
    """Pi 4 with an acrylic front panel and lid (SVG for the laser cutter), feet and a handle."""
    from .features import apply_template
    from .model import Addon, LaserPanel

    p = Project(
        name="Beispiel Laser-Front",
        enclosure=EnclosureSettings(auto_height=False, height=45),
        modules=[PlacedModule(module=_m("Raspberry Pi 4B"), standoff=8)],
        panels=[LaserPanel(face="front", thickness=3, material="Acryl"),
                LaserPanel(face="lid", thickness=3, material="Acryl")],
        addons=[Addon(kind="feet", d=10, h=3), Addon(kind="handle", length=80)],
    )
    p.cutouts = [apply_template(Cutout(face="front", x=-25, y=33), "LED 5 mm"),
                 apply_template(Cutout(face="front", x=25, y=33), "Taster 6 mm")]
    return p


EXAMPLES = {
    "Beispiel Pi 4": simple_box,
    "Beispiel Pi 5 und Pico": pi5_pico_snap,
    "Beispiel ESP32 Sechseck": esp32_hexagon,
    "Beispiel Zero Hutschiene": zero_din_slide,
    "Beispiel Uno rund": uno_round,
    "Beispiel Laser-Front": laser_front,
}
