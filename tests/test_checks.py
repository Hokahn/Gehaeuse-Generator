"""The checks before export must find real problems."""
from enclosure_gen.checks import ERROR, OK, run_checks
from enclosure_gen.enclosure import build
from enclosure_gen.features import apply_template
from enclosure_gen.model import Cutout, EnclosureSettings, PlacedModule, Project, Vent
from helpers import A1, mod


def keys(res, volume=A1, level=ERROR):
    return [c.key for c in run_checks(res, volume) if c.level == level]


def base_project(**enc):
    return Project(enclosure=EnclosureSettings(**enc), modules=[PlacedModule(module=mod("Raspberry Pi Pico"))])


def test_good_project_passes_and_reports_ok():
    res = build(base_project())
    assert keys(res) == []
    ok = keys(res, level=OK)
    assert "check_watertight_ok" in ok and "check_volume_ok" in ok and "check_thin_ok" in ok
    assert "check_collision_ok" in ok


def test_thin_wall_is_an_error():
    assert "check_thin" in keys(build(base_project(wall=1.0)))


def test_part_too_big_for_the_printer():
    assert "check_volume_fail" in keys(build(base_project()), volume=(40, 40, 40))


def test_two_modules_on_top_of_each_other_collide():
    p = base_project()
    p.modules.append(PlacedModule(module=mod("Raspberry Pi Pico")))
    assert "check_collision" in keys(build(p))


def test_part_behind_a_cutout_collides_with_a_module():
    p = Project(enclosure=EnclosureSettings(auto_height=False, height=45),
                modules=[PlacedModule(module=mod("Raspberry Pi 4B"))])
    p.cutouts = [apply_template(Cutout(face="lid", x=0, y=0), "Taster 16 mm")]
    assert "check_collision" in keys(build(p))


def test_too_thin_vent_bars():
    p = base_project(auto_height=False, height=40)
    p.vents = [Vent(face="lid", x=0, y=0, w=20, h=10, bar_width=0.8)]
    assert "check_thin" in keys(build(p))


def test_cutouts_too_close_together():
    p = base_project(auto_height=False, height=40)
    p.cutouts = [Cutout(face="front", x=0, y=15, shape="round", d=6),
                 Cutout(face="front", x=6.6, y=15, shape="round", d=6)]
    assert "check_thin" in keys(build(p))


def test_module_outside_a_too_small_manual_enclosure():
    p = base_project(auto_size=False, length=30, width=30)
    assert {"check_collision", "check_outside"} & set(keys(build(p)))


def test_hints_for_unverified_and_missing_port_data():
    p = Project(modules=[PlacedModule(module=mod("Raspberry Pi Pico"), port_sides=["+y"])])
    warn = keys(build(p), level="warn")
    assert "check_unverified" in warn and "check_no_port_data" in warn
