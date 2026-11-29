"""Geometry tests for step 1: box around one module, domes, screwed lid."""
import math

import pytest
from build123d import Pos, Box

from enclosure_gen.enclosure import build, corner_margin, footprint_bbox, module_to_world
from enclosure_gen.examples import PI4, simple_box
from enclosure_gen.export import export_result, print_orientation
from enclosure_gen.fasteners import make_dome
from enclosure_gen.model import MountType, PlacedModule, Project


@pytest.fixture(scope="module")
def result():
    return build(simple_box())


def test_parts_are_valid_single_solids(result):
    for name, part in result.parts.items():
        assert part.is_valid, name
        assert len(part.solids()) == 1, name
        assert part.volume > 1000, name


def test_outer_size_contains_module(result):
    lo, wo, ho = result.outer
    e = simple_box().enclosure
    assert lo >= PI4.length + 2 * (e.wall + e.wall_gap)
    assert wo >= PI4.width + 2 * (e.wall + e.wall_gap)
    assert ho >= e.floor + 5.0 + PI4.height + e.lid


def test_module_does_not_touch_printed_parts(result):
    for mname, block in result.modules.items():
        for pname, part in result.parts.items():
            overlap = (block & part).volume if (block & part).solids() else 0.0
            assert overlap < 0.01, (mname, pname, overlap)


def test_dome_wall_at_least_1_2mm(result):
    for d in result.domes:
        assert (d.outer_d - d.bore_d) / 2 >= 1.2 - 1e-6


@pytest.mark.parametrize("mount", [MountType.HEAT_INSERT, MountType.SELF_TAPPING,
                                   MountType.HEX_NUT, MountType.GLUE_PIN])
def test_every_module_mount_builds(mount):
    p = simple_box()
    p.modules[0].mount = mount
    r = build(p)
    assert r.parts["Unterteil"].is_valid
    assert len(r.parts["Unterteil"].solids()) == 1


@pytest.mark.parametrize("mount", [MountType.HEAT_INSERT, MountType.SELF_TAPPING, MountType.HEX_NUT])
def test_every_lid_mount_builds(mount):
    p = simple_box()
    p.enclosure.lid_mount = mount
    r = build(p)
    assert all(part.is_valid for part in r.parts.values())


def test_heat_insert_bore_matches_table():
    d = make_dome(0, 0, 0, 10, MountType.HEAT_INSERT, "M3", 1.6, "CORGI")
    assert d.bore_d == pytest.approx(3.9)
    # material is removed exactly where the insert goes
    probe = Pos(0, 0, 9) * Box(1, 1, 1)
    assert (d.add - d.cut & probe).volume == pytest.approx(0, abs=1e-6)


def test_glue_pin_sticks_out_above_dome():
    d = make_dome(0, 0, 0, 5, MountType.GLUE_PIN, "M2.5", 1.6, pcb_hole_d=2.7, pcb_thickness=1.6)
    assert d.add.bounding_box().max.Z == pytest.approx(5 + 1.6 + 1.0, abs=0.02)


def test_rotation_moves_holes():
    pm = PlacedModule(module=PI4, rotation=90)
    x, y = module_to_world(pm, 3.5, 3.5)
    assert (x, y) == pytest.approx((28 - 3.5, -42.5 + 3.5))
    x0, y0, x1, y1 = footprint_bbox(pm)
    assert x1 - x0 == pytest.approx(56) and y1 - y0 == pytest.approx(85)


def test_corner_margin_keeps_module_out_of_corner_dome():
    r, c = 4.0, 0.3
    m = corner_margin(r, c, 0.0)
    # distance from module corner (m, m) to dome centre (r, r) >= r + c
    assert math.dist((m, m), (r, r)) >= r + c - 1e-9


def test_project_roundtrip(tmp_path):
    p = simple_box()
    p.modules[0].mount = MountType.HEX_NUT
    f = tmp_path / "p.yaml"
    p.save(f)
    q = Project.load(f)
    assert q == p


def test_export_writes_files_lid_on_bed(result, tmp_path):
    files = export_result(result, tmp_path, "x")
    assert len(files) == 4 and all(f.stat().st_size > 1000 for f in files)
    lid = print_orientation("Deckel", result.parts["Deckel"])
    assert lid.bounding_box().min.Z == pytest.approx(0, abs=1e-6)
