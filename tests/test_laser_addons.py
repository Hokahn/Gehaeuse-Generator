"""Version 1.1: laser panels (SVG) and add-on parts."""
import re

import pytest

from enclosure_gen.addons import corner_points
from enclosure_gen.enclosure import BuildError, build
from enclosure_gen.examples import EXAMPLES
from enclosure_gen.export import export_result, print_orientation
from enclosure_gen.laser import export_svg
from enclosure_gen.model import Addon, Cutout, EnclosureSettings, LaserPanel, LidType, PlacedModule, Project, ShapeType
from helpers import errors, mod, watertight


def pi4(**kw):
    return Project(enclosure=EnclosureSettings(auto_height=False, height=40, **kw),
                   modules=[PlacedModule(module=mod("Raspberry Pi 4B"), standoff=6)])


def test_front_panel_frame_ribs_and_svg(tmp_path):
    p = pi4()
    p.panels = [LaserPanel(face="front", thickness=3, kerf=0.2)]
    p.cutouts = [Cutout(face="front", x=-20, y=20, shape="round", d=8)]
    res = build(p)
    assert watertight(res.parts["Unterteil"]) and watertight(res.parts["Deckel"])
    assert errors(res) == []
    pr = res.panels["Platte_vorne"]
    w, h = pr.size
    assert pr.solid.bounding_box().size.Y == pytest.approx(3.0, abs=0.01)     # sheet thickness
    assert pr.solid.is_valid and len(pr.solid.solids()) == 1
    # panel and printed parts do not overlap
    for part in res.parts.values():
        assert (part & pr.solid).volume < 0.01
    svg = export_svg(pr, tmp_path / "front.svg").read_text()
    nums = [float(v) for v in re.findall(r'width="([\d.]+)mm"', svg)]
    assert nums[0] == pytest.approx(w + 0.2, abs=0.02)                       # kerf added outside
    radii = [float(v) for v in re.findall(r"A ([\d.]+),", svg)]
    assert any(r == pytest.approx(4.0 - 0.1, abs=0.01) for r in radii)       # hole shrunk by kerf/2


def test_lid_panel_replaces_printed_lid(tmp_path):
    p = pi4()
    p.panels = [LaserPanel(face="lid", thickness=4)]
    p.cutouts = [Cutout(face="lid", x=0, y=0, shape="rect", w=20, h=10)]
    res = build(p)
    assert "Deckel" not in res.parts
    pr = res.panels["Platte_Deckel"]
    assert pr.solid.bounding_box().size.Z == pytest.approx(4.0, abs=0.01)
    assert res.geo.z_top - res.geo.lid_inner_z == pytest.approx(4.0)
    files = export_result(res, tmp_path, "x")
    assert any(f.name == "x_Platte_Deckel.svg" for f in files)
    svg = (tmp_path / "x_Platte_Deckel.svg").read_text()
    assert svg.count("A ") >= 4                                             # screw holes are in the panel


def test_invalid_panel_combinations():
    p = pi4(lid_type=LidType.SNAP)
    p.panels = [LaserPanel(face="lid")]
    with pytest.raises(BuildError):
        build(p)
    p = pi4(shape=ShapeType.CIRCLE)
    p.panels = [LaserPanel(face="front")]
    with pytest.raises(BuildError):
        build(p)


@pytest.mark.parametrize("addon", [Addon(kind="feet"), Addon(kind="magnets", d=10, h=2),
                                   Addon(kind="tripod"), Addon(kind="handle", length=70)],
                         ids=lambda a: a.kind)
def test_addons_are_watertight_and_collision_free(addon):
    p = pi4()
    p.modules[0].standoff = 9
    p.addons = [addon]
    res = build(p)
    assert all(watertight(part) for part in res.parts.values())
    assert errors(res) == []


def test_feet_stand_below_and_handle_lies_on_its_side():
    p = pi4()
    p.addons = [Addon(kind="feet", h=4), Addon(kind="handle", length=70)]
    res = build(p)
    assert res.parts["Unterteil"].bounding_box().min.Z == pytest.approx(-4.0, abs=0.01)
    g = print_orientation("Griff", res.parts["Griff"]).bounding_box()
    assert g.size.Z == pytest.approx(12.0, abs=0.05)                         # handle width = print height


def test_foot_recess_keeps_minimum_floor():
    p = pi4(floor=2.0)
    p.addons = [Addon(kind="foot_recess", h=3.0)]
    res = build(p)
    # depth limited to floor - 1.2 = 0.8 mm: above 0.8 mm the floor is solid, below it is open
    from build123d import Box, Pos
    x, y = corner_points(res.geo, 8.0)[0]
    solid = Pos(x, y, 1.2) * Box(0.5, 0.5, 0.5)          # z 0.95 .. 1.45
    open_ = Pos(x, y, 0.4) * Box(0.5, 0.5, 0.5)          # z 0.15 .. 0.65
    assert (res.parts["Unterteil"] & solid).volume == pytest.approx(0.125, abs=1e-3)
    assert (res.parts["Unterteil"] & open_).volume == pytest.approx(0.0, abs=1e-6)


def test_laser_example_builds_without_errors():
    res = build(EXAMPLES["Beispiel Laser-Front"]())
    assert errors(res) == []
    assert res.panels
