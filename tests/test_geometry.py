"""Geometry: shapes, lid types, mounts, cutouts, vents, accessories, auto placement."""
import math

import pytest
from build123d import Box, Pos

from enclosure_gen.accessories import RAIL_HALF, din_clip
from enclosure_gen.enclosure import BuildError, build
from enclosure_gen.examples import EXAMPLES
from enclosure_gen.fasteners import make_dome
from enclosure_gen.features import apply_template, vent_sketch
from enclosure_gen.layout import auto_place, bbox2d, footprint, local_point, module_location, to_world
from enclosure_gen.model import (Attach, Cutout, EnclosureSettings, LidType, Mounting, MountType, PlacedModule,
                                 Project, ShapeType, Vent)
from helpers import errors, mod, watertight

COMBOS = [(s, l) for s in ShapeType for l in LidType if not (l == LidType.SLIDE and s != ShapeType.RECT)]


@pytest.mark.parametrize("shape,lid", COMBOS, ids=[f"{s.value}-{l.value}" for s, l in COMBOS])
def test_every_shape_and_lid_is_watertight_without_errors(shape, lid):
    p = Project(enclosure=EnclosureSettings(shape=shape, lid_type=lid),
                modules=[PlacedModule(module=mod("Raspberry Pi Zero 2 W"))])
    res = build(p)
    for name, part in res.parts.items():
        assert watertight(part), name
    assert errors(res) == []


def test_tray_lid_is_one_solid():
    p = Project(enclosure=EnclosureSettings(lid_height=8), modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])
    res = build(p)
    assert watertight(res.parts["Deckel"])
    assert res.geo.lid_inner_z - res.geo.z_split == pytest.approx(8)


def test_slide_lid_only_for_rectangles():
    p = Project(enclosure=EnclosureSettings(shape=ShapeType.CIRCLE, lid_type=LidType.SLIDE),
                modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])
    with pytest.raises(BuildError) as ex:
        build(p)
    assert ex.value.key == "err_slide_rect"


@pytest.mark.parametrize("mount", list(MountType))
def test_every_module_mount_builds_without_collision(mount):
    p = Project(modules=[PlacedModule(module=mod("Raspberry Pi 4B"), mount=mount)])
    res = build(p)
    assert watertight(res.parts["Unterteil"])
    assert errors(res) == []


@pytest.mark.parametrize("mount", [MountType.HEAT_INSERT, MountType.SELF_TAPPING, MountType.HEX_NUT])
def test_every_lid_mount_builds(mount):
    p = Project(enclosure=EnclosureSettings(lid_mount=mount), modules=[PlacedModule(module=mod("Raspberry Pi 4B"))])
    res = build(p)
    assert all(watertight(part) for part in res.parts.values())


def test_heat_insert_bore_from_preset_and_free_space():
    d = make_dome(0, 0, 0, 10, MountType.HEAT_INSERT, "M3", 1.6, "CORGI")
    assert d.bore_d == pytest.approx(3.9)
    assert (d.add - d.cut & Pos(0, 0, 9) * Box(1, 1, 1)).volume == pytest.approx(0, abs=1e-6)
    assert (d.outer_d - d.bore_d) / 2 >= 1.2


def test_glue_pin_sticks_out_above_dome():
    d = make_dome(0, 0, 0, 5, MountType.GLUE_PIN, "M2.5", 1.6, pcb_hole_d=2.7, pcb_thickness=1.6)
    assert d.add.bounding_box().max.Z == pytest.approx(5 + 1.6 + 1.0, abs=0.02)


def test_module_rotation_moves_holes():
    pm = PlacedModule(module=mod("Raspberry Pi 4B"), rotation=90)
    loc = module_location(pm, None, 2.0, 30.0)
    p = to_world(loc, local_point(pm, 3.5, 3.5))
    assert (p.X, p.Y, p.Z) == pytest.approx((28 - 3.5, -42.5 + 3.5, 7.0))


def test_lid_screw_columns_are_clear_of_modules():
    res = build(Project(modules=[PlacedModule(module=mod("Raspberry Pi 4B"))]))
    for x, y, _ in res.geo.columns:
        for name, solid in res.modules.items():
            bb = solid.bounding_box()
            dx = max(bb.min.X - x, 0, x - bb.max.X)
            dy = max(bb.min.Y - y, 0, y - bb.max.Y)
            assert math.hypot(dx, dy) >= res.geo.r_dome


def test_connector_cutouts_follow_the_module():
    pm = PlacedModule(module=mod("Raspberry Pi 4B"), port_sides=["-y"])
    res = build(Project(modules=[pm]))
    auto = [c for c in res.cutouts if c.label]
    assert len(auto) == 4 and all(c.face == "front" for c in auto)
    usb = next(c for c in auto if "USB-C" in c.label)
    # x along the front wall: module centre (0) - L/2 + 11.2 relative to the wall centre
    assert usb.x == pytest.approx(-85 / 2 + 11.2 - res.geo.outline.cx, abs=0.01)
    assert usb.y == pytest.approx(2.0 + 5.0 + 1.4 + 1.6, abs=0.01)
    # turned by 90 degrees the same side faces the right wall
    pm.rotation = 90
    res = build(Project(modules=[pm]))
    assert {c.face for c in res.cutouts if c.label} == {"right"}


def test_cutout_removes_material_and_template_fills_values():
    c = apply_template(Cutout(face="front", x=0, y=10), "Taster 12 mm")
    assert c.shape == "round" and c.d == pytest.approx(12.2) and c.body_depth > 0
    p = Project(enclosure=EnclosureSettings(auto_height=False, height=40),
                modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])
    v0 = build(p).parts["Unterteil"].volume
    p.cutouts = [Cutout(face="front", x=0, y=12, shape="round", d=6)]
    v1 = build(p).parts["Unterteil"].volume
    assert v0 - v1 == pytest.approx(math.pi * 9 * 2.0, rel=0.25)


def test_vent_slots_fill_the_area():
    v = Vent(w=30, h=15, slot_width=2, bar_width=2, slot_angle=0)
    faces = vent_sketch(v).faces()
    assert 3 <= len(faces) <= 4
    assert all(f.bounding_box().size.Y == pytest.approx(2, abs=0.01) for f in faces)
    v45 = Vent(area="circle", d=30, slot_angle=45)
    assert len(vent_sketch(v45).faces()) >= 6
    p = Project(enclosure=EnclosureSettings(auto_height=False, height=40),
                modules=[PlacedModule(module=mod("Raspberry Pi Pico"))], vents=[Vent(face="lid", x=0, y=0, w=20, h=10)])
    res = build(p)
    assert watertight(res.parts["Deckel"])


def test_snap_groove_keeps_minimum_wall():
    for material in ("PLA", "PETG", "ABS"):
        p = Project(enclosure=EnclosureSettings(lid_type=LidType.SNAP, material=material),
                    modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])
        res = build(p)
        assert p.enclosure.wall - res.snap_depth >= 1.2 - 1e-9
        assert 0.25 <= res.snap_depth <= 0.8


def test_slide_lid_fits_between_the_walls():
    p = Project(enclosure=EnclosureSettings(lid_type=LidType.SLIDE),
                modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])
    res = build(p)
    lid, base = res.parts["Deckel"], res.parts["Unterteil"]
    assert (lid & base).volume < 0.01
    assert lid.bounding_box().size.X == pytest.approx(2 * res.geo.outline.hx - 2 * p.enclosure.clearance, abs=0.01)


def test_wall_tabs_and_separate_brackets():
    p = Project(modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])
    w0 = build(p).parts["Unterteil"].bounding_box().size.X
    p.mounting = Mounting(wall_tabs=Attach.INTEGRATED)
    assert build(p).parts["Unterteil"].bounding_box().size.X > w0 + 20
    p.mounting = Mounting(wall_tabs=Attach.SEPARATE, din_rail=Attach.SEPARATE)
    res = build(p)
    assert {"Wandhalter", "Hutschienenhalter"} <= set(res.parts)
    assert len(res.floor_screws) == 2
    assert all(watertight(res.parts[n]) for n in ("Wandhalter", "Hutschienenhalter"))


def test_din_clip_grips_a_35mm_rail():
    clip = din_clip(30)
    assert clip.is_valid and len(clip.solids()) == 1
    # the rail (35 x 1 mm flange, pressed against the spacer) must fit between the hooks without overlap
    rail = Pos(0, 0, -2.5) * Box(40, 2 * RAIL_HALF, 1.0)
    assert (clip & rail).volume < 0.01
    # hooks reach behind the flanges
    bb = clip.bounding_box()
    assert bb.min.Y < -RAIL_HALF - 1 and bb.max.Y > RAIL_HALF + 1


def test_auto_place_puts_connectors_at_the_walls_without_overlap():
    p = Project(modules=[PlacedModule(module=mod("Raspberry Pi 4B"), port_sides=["-y"]),
                         PlacedModule(module=mod("Arduino Uno R3"), port_sides=["-x"]),
                         PlacedModule(module=mod("Raspberry Pi Pico"))])
    auto_place(p)
    res = build(p)
    assert errors(res) == []
    ol = res.geo.outline
    # each module whose port side was set touches the matching wall (port_gap + clearance)
    pi = bbox2d(footprint(p.modules[0]))
    assert pi[1] - (ol.cy - ol.hy) == pytest.approx(p.enclosure.port_gap + p.enclosure.clearance, abs=0.6)
    boxes = [bbox2d(footprint(pm)) for pm in p.modules]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


@pytest.mark.parametrize("name", list(EXAMPLES))
def test_examples_build_without_errors(name):
    res = build(EXAMPLES[name]())
    assert all(watertight(p) for p in res.parts.values())
    assert errors(res) == []
