"""Browser user interface (NiceGUI). Started by Start.bat or the .exe."""
from __future__ import annotations

import os
import shutil
import socket
import tempfile
import time
from pathlib import Path

from nicegui import app, events, run, ui

from . import i18n, library
from .checks import ERROR, OK, WARN, has_errors, run_checks
from .enclosure import LID_MOUNTS, BuildError, build
from .examples import EXAMPLES
from .export import export_preview, export_result
from .fasteners import insert_presets, threads
from .features import apply_template
from .i18n import t
from .layout import auto_place
from .model import (Addon, Attach, Cutout, Hole, LaserPanel, LidType, ModuleDef, MountType, PlacedModule, Port,
                    Project, ShapeType, Vent)
from .settings import (AppSettings, copy_tables, cutout_templates, materials, output_dir, printers,
                       projects_dir, reload_tables, user_library_dir)

PREVIEW_DIR = Path(tempfile.gettempdir()) / "enclosure_gen_preview"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
app.add_static_files("/preview", str(PREVIEW_DIR))

PART_COLORS = {"Unterteil": "#5b8fd6", "Deckel": "#9fb8e0", "Wandhalter": "#d6a35b", "Hutschienenhalter": "#d6a35b"}
MODULE_COLOR = "#3aa655"
ANDROID = os.environ.get("ENCLOSURE_ANDROID") == "1"  # set by android/start.py
SIDES = ["-y", "+y", "-x", "+x", "top"]
RECT_FACES = ["front", "back", "left", "right", "lid", "floor"]
ROUND_FACES = ["wall", "lid", "floor"]


class State:
    def __init__(self) -> None:
        self.settings = AppSettings.load()
        i18n.set_language(self.settings.language)
        self.project: Project = EXAMPLES["Beispiel Pi 4"]()
        self.result = None
        self.files: dict[str, Path] = {}
        self.checks = []
        self.dirty = True
        self.built_json = ""        # project state of the last calculation
        self.busy = False
        self.auto_update = True
        self.show_lid = True
        self.show_modules = True
        self.error = ""


S = State()


def opts(prefix: str, values) -> dict[str, str]:
    return {v: t(f"{prefix}_{v}") for v in values}


def changed(*_) -> None:
    """Fields call this on change. Recalculation is triggered by comparing the project data
    (see ``is_outdated``), because fields also fire when they are redrawn."""


# phones: preview on top, settings below, one column
PHONE_CSS = """
@media (max-width: 700px) {
  .q-splitter { display: flex !important; flex-direction: column-reverse !important; height: auto !important; }
  .q-splitter__panel { width: 100% !important; height: auto !important; }
  .q-splitter__separator { display: none; }
  .nicegui-scene { height: 55vh !important; }
  .q-dialog .q-card { max-width: 95vw; }
  .q-header .w-56 { width: 100%; }
}
"""


@ui.page("/")
def index() -> None:  # noqa: C901 – one page, many small parts
    dark = S.settings.theme == "dark"
    ui.dark_mode(dark)
    ui.query("body").style(f"background-color: {'#121212' if dark else 'white'}")
    ui.page_title(t("app_title"))
    ui.add_css(PHONE_CSS)
    p = S.project

    # ================================================================== header
    with ui.header().classes("items-center justify-between px-4 py-1"):
        with ui.row().classes("items-center gap-2"):
            ui.label(t("app_title")).classes("text-h6")
            ui.input(t("project_name")).bind_value(p, "name").props("dense dark filled").classes("w-56")
        with ui.row().classes("items-center gap-1"):
            with ui.button(t("new"), icon="add").props("flat color=white"):
                with ui.menu():
                    ui.menu_item(t("new_empty"), on_click=lambda: load_project(Project(name=t("new_project"))))
                    ui.separator()
                    for name, fn in EXAMPLES.items():
                        ui.menu_item(name, on_click=lambda fn=fn: load_project(fn())).mark(f"example:{name}")
            ui.button(t("open"), icon="folder_open", on_click=lambda: open_dialog.open()).props("flat color=white")
            ui.button(t("save"), icon="save", on_click=save_project).props("flat color=white")
            ui.toggle({"light": t("theme_light"), "dark": t("theme_dark")}, value=S.settings.theme,
                      on_change=lambda ev: set_setting("theme", ev.value)).props("dense")
            ui.select(i18n.available_languages(), value=i18n.get_language(),
                      on_change=lambda ev: set_setting("language", ev.value)).props("dense dark filled").classes("w-32")

    with ui.dialog() as open_dialog, ui.card():
        ui.label(t("open_hint"))
        ui.upload(label=t("open_upload"), auto_upload=True, on_upload=lambda ev: on_open(ev, open_dialog)) \
            .props('accept=".yaml,.yml"')
        files = sorted(projects_dir().glob("*.yaml")) if projects_dir().exists() else []
        if files:
            ui.label(t("open_recent")).classes("text-bold mt-2")
            for f in files[-12:]:
                ui.button(f.stem, on_click=lambda f=f: (open_dialog.close(), load_project(Project.load(f)))) \
                    .props("flat no-caps dense")

    # ================================================================== layout
    with ui.splitter(value=34, limits=(22, 60)).classes("w-full").style("height: calc(100vh - 64px)") as split:
        with split.before:
            with ui.tabs().props("dense align=left outside-arrows mobile-arrows").classes("w-full") as tabs:
                tab_enc = ui.tab(t("tab_enclosure"), icon="inventory_2")
                tab_mod = ui.tab(t("tab_modules"), icon="memory")
                tab_cut = ui.tab(t("tab_cutouts"), icon="crop_free")
                tab_vent = ui.tab(t("tab_vents"), icon="air")
                tab_mount = ui.tab(t("tab_mounting"), icon="hardware")
                tab_laser = ui.tab(t("tab_laser"), icon="flare")
                tab_chk = ui.tab(t("tab_checks"), icon="fact_check")
                tab_set = ui.tab(t("tab_settings"), icon="settings")
            with ui.tab_panels(tabs, value=tab_enc).classes("w-full"):
                with ui.tab_panel(tab_enc):
                    enclosure_panel()
                with ui.tab_panel(tab_mod):
                    modules_panel()
                with ui.tab_panel(tab_cut):
                    cutouts_panel()
                with ui.tab_panel(tab_vent):
                    vents_panel()
                with ui.tab_panel(tab_mount):
                    mounting_panel()
                with ui.tab_panel(tab_laser):
                    laser_panel()
                with ui.tab_panel(tab_chk):
                    checks_panel()
                with ui.tab_panel(tab_set):
                    settings_panel()
        with split.after:
            with ui.column().classes("w-full h-full p-2 gap-1"):
                with ui.row().classes("items-center gap-2 w-full"):
                    ui.button(t("generate"), icon="view_in_ar", on_click=generate)
                    ui.button(t("auto_place"), icon="auto_fix_high", on_click=do_auto_place)
                    ui.button(t("export"), icon="download", on_click=export).props("color=positive")
                    ui.checkbox(t("auto_update")).bind_value(S, "auto_update")
                    ui.checkbox(t("show_lid"), on_change=lambda: draw()).bind_value(S, "show_lid")
                    ui.checkbox(t("show_modules"), on_change=lambda: draw()).bind_value(S, "show_modules")
                status_row()
                global scene
                scene = ui.scene(height=640, grid=(600, 60), on_drag_end=on_drag,
                                 drag_constraints="z = 0",
                                 background_color="#2b2b2b" if dark else "#eeeeee").classes("w-full grow")
                ui.label(t("drag_hint")).classes("text-xs text-grey")
    ui.timer(0.8, tick)
    S.dirty = True
    if S.files:
        ui.timer(0.2, draw, once=True)


scene = None


@app.get("/api/status")
def api_status() -> dict:
    """Small status endpoint (used for diagnosis and tests)."""
    return {"busy": S.busy, "dirty": S.dirty, "error": S.error, "has_result": S.result is not None,
            "files": len(S.files), "checks": len(S.checks)}


# ====================================================================== panels
def num(label, obj, attr, lo=None, hi=None, step=0.1, fmt="%.1f", **kw):
    n = ui.number(label, min=lo, max=hi, step=step, format=fmt, on_change=changed, **kw).bind_value(obj, attr)
    return n.props("dense").classes("w-full")


def sel(label, options, obj, attr, conv=None, on_change=None):
    val = getattr(obj, attr)
    val = val.value if hasattr(val, "value") else val

    def apply(ev):
        new = conv(ev.value) if conv else ev.value
        if new == getattr(obj, attr):
            return                      # fired by a redraw, not by the user
        setattr(obj, attr, new)
        changed()
        if on_change:
            on_change()
    return ui.select(options, label=label, value=val, on_change=apply).props("dense").classes("w-full")


def switch(label, obj, attr, refresh):
    def apply(ev):
        if ev.value != getattr(obj, attr):
            setattr(obj, attr, ev.value)
            refresh()
    return ui.switch(label, value=getattr(obj, attr), on_change=apply)


@ui.refreshable
def enclosure_panel() -> None:
    e = S.project.enclosure
    with ui.column().classes("w-full gap-1"):
        ui.label(t("sec_shape")).classes("text-bold")
        sel(t("shape"), opts("shape", [s.value for s in ShapeType]), e, "shape", ShapeType, enclosure_panel.refresh)
        if e.shape == ShapeType.POLYGON:
            num(t("sides"), e, "sides", 3, 12, 1, "%.0f")
        switch(t("auto_size"), e, "auto_size", enclosure_panel.refresh)
        if not e.auto_size:
            if e.shape == ShapeType.RECT:
                num(t("length"), e, "length", 20, 500)
                num(t("width"), e, "width", 20, 500)
            else:
                num(t("diameter") if e.shape == ShapeType.CIRCLE else t("across_flats"), e, "diameter", 20, 500)
        switch(t("auto_height"), e, "auto_height", enclosure_panel.refresh)
        if not e.auto_height:
            num(t("height"), e, "height", 10, 500)
        ui.label(t("sec_walls")).classes("text-bold mt-2")
        num(t("wall"), e, "wall", 0.8, 10)
        num(t("floor"), e, "floor", 0.8, 10)
        num(t("lid"), e, "lid", 0.8, 10)
        num(t("corner_radius"), e, "corner_radius", 0, 30)
        ui.label(t("sec_material")).classes("text-bold mt-2")

        def mat_changed():
            e.clearance = materials()[e.material]["clearance"]
            enclosure_panel.refresh()
        sel(t("material"), list(materials()), e, "material", on_change=mat_changed)
        num(t("clearance"), e, "clearance", 0, 2, 0.05, "%.2f")
        num(t("wall_gap"), e, "wall_gap", 0, 30)
        num(t("port_gap"), e, "port_gap", 0, 10)
        num(t("top_gap"), e, "top_gap", 0, 50)
        num(t("dome_wall"), e, "dome_wall", 0.8, 5)
        ui.label(t("sec_lid")).classes("text-bold mt-2")
        sel(t("lid_type"), opts("lid", [x.value for x in LidType]), e, "lid_type", LidType, enclosure_panel.refresh)
        if e.lid_type != LidType.SLIDE:
            num(t("lid_height"), e, "lid_height", 0, 100)
            num(t("lid_lip"), e, "lid_lip", 1, 15)
        if e.lid_type == LidType.SCREW:
            sel(t("lid_mount"), opts("mount", [m.value for m in LID_MOUNTS]), e, "lid_mount", MountType)
            sel(t("lid_thread"), threads(), e, "lid_thread")
        sel(t("insert_preset"), insert_presets(), e, "insert_preset")


def surface_options() -> dict[str, str]:
    faces = ["floor", "lid"] + (["front", "back", "left", "right"] if S.project.enclosure.shape == ShapeType.RECT
                                else (["wall"] if S.project.enclosure.shape == ShapeType.POLYGON else []))
    return opts("surface", faces)


@ui.refreshable
def modules_panel() -> None:
    p = S.project
    mods = library.all_modules()
    with ui.column().classes("w-full gap-1"):
        with ui.row().classes("w-full items-end no-wrap gap-1"):
            choice = ui.select({k: f"{k}  ·  {t('origin_' + v.origin)}" for k, v in sorted(mods.items())},
                               label=t("library"), with_input=True).props("dense").classes("grow")
            ui.button(icon="add", on_click=lambda: add_module(choice.value)).props("dense").tooltip(t("add_module"))
        with ui.row().classes("gap-1"):
            ui.button(t("new_module"), icon="edit_note", on_click=lambda: module_editor(None)).props("dense flat")
            ui.button(t("import_cad"), icon="upload_file", on_click=lambda: import_dialog.open()).props("dense flat")
            ui.button(t("photo_btn"), icon="photo_camera", on_click=photo_dialog).props("dense flat")
            ui.button(t("online_update"), icon="cloud_download", on_click=online_update).props("dense flat")
        with ui.dialog() as import_dialog, ui.card():
            ui.label(t("import_hint"))
            ui.upload(label="STEP / STL", auto_upload=True,
                      on_upload=lambda ev: on_import(ev, import_dialog)).props('accept=".step,.stp,.stl"')
        if not p.modules:
            ui.label(t("no_modules")).classes("text-grey")
        for i, pm in enumerate(p.modules):
            module_card(i, pm)


def module_card(i: int, pm: PlacedModule) -> None:
    m = pm.module
    icon = "verified" if m.verified else "help_outline"
    with ui.expansion(f"{i + 1}. {m.name}", icon="memory", value=len(S.project.modules) <= 2).classes("w-full border rounded"):
        with ui.row().classes("items-center gap-1 text-xs"):
            ui.icon(icon, color="positive" if m.verified else "warning").tooltip(
                t("verified") if m.verified else t("not_verified"))
            ui.label(f"{m.length} × {m.width} × {m.height} mm · {t('origin_' + m.origin)}")
            if m.source.startswith("http"):
                ui.link(t("source"), m.source.split(" ")[0], new_tab=True)
            elif m.source:
                ui.label(m.source)
            if m.cad_url:
                ui.link(t("cad_download"), m.cad_url, new_tab=True)
        if m.notes:
            ui.label(m.notes).classes("text-xs text-grey")
        sel(t("surface"), surface_options(), pm, "surface", on_change=modules_panel.refresh)
        wall = pm.surface not in ("floor", "lid")
        if pm.surface == "wall":
            num(t("angle"), pm, "angle", -360, 360, 1, "%.0f")
        with ui.row().classes("w-full no-wrap gap-1"):
            num(t("pos_along") if wall else "X", pm, "x", -500, 500, 0.5)
            num(t("pos_height") if wall else "Y", pm, "y", -500, 500, 0.5)
        with ui.row().classes("w-full no-wrap gap-1"):
            num(t("rotation"), pm, "rotation", -360, 360, 90, "%.0f")
            num(t("standoff"), pm, "standoff", 0.5, 80, 0.5)
        with ui.row().classes("w-full no-wrap gap-1"):
            sel(t("mount"), opts("mount", [x.value for x in MountType]), pm, "mount", MountType)
            ui.select({"": t("thread_default", thread=m.thread), **{x: x for x in threads()}}, label=t("thread"),
                      value=pm.thread or "",
                      on_change=lambda ev, pm=pm: (setattr(pm, "thread", ev.value or None), changed())) \
                .props("dense").classes("w-full")
        ui.label(t("port_sides")).classes("text-xs text-bold mt-1")
        with ui.row().classes("gap-0"):
            for s in SIDES:
                has = any(pt.side == s for pt in m.ports)
                cb = ui.checkbox(t("side_" + s), value=s in pm.port_sides,
                                 on_change=lambda ev, s=s, pm=pm: toggle_side(pm, s, ev.value)).props("dense")
                if has:
                    cb.tooltip(", ".join(pt.name for pt in m.ports if pt.side == s))
                else:
                    cb.classes("text-grey")
        ui.checkbox(t("auto_cutouts"), on_change=changed).bind_value(pm, "auto_cutouts").props("dense")
        with ui.row().classes("gap-1"):
            ui.button(icon="edit", on_click=lambda pm=pm: module_editor(pm)).props("dense flat").tooltip(t("edit"))
            ui.button(icon="bookmark_add", on_click=lambda pm=pm: save_own(pm.module)).props("dense flat") \
                .tooltip(t("save_own"))
            ui.button(icon="content_copy", on_click=lambda pm=pm: duplicate(pm)).props("dense flat").tooltip(t("duplicate"))
            ui.button(icon="delete", on_click=lambda i=i: remove_module(i)).props("dense flat color=negative") \
                .tooltip(t("remove"))


def toggle_side(pm: PlacedModule, s: str, on: bool) -> None:
    sides = [x for x in pm.port_sides if x != s] + ([s] if on else [])
    pm.port_sides = sides
    changed()


def add_module(name: str | None) -> None:
    if not name:
        ui.notify(t("choose_module"), type="warning")
        return
    md = library.all_modules()[name].model_copy(deep=True)
    pm = PlacedModule(module=md)
    if md.default_mount:
        pm.mount = md.default_mount
    if S.project.modules:
        pm.x = max(m.x for m in S.project.modules) + md.length / 2 + 40
    S.project.modules.append(pm)
    changed()
    modules_panel.refresh()


def duplicate(pm: PlacedModule) -> None:
    c = pm.model_copy(deep=True)
    c.x += pm.module.length + 5
    S.project.modules.append(c)
    changed()
    modules_panel.refresh()


def remove_module(i: int) -> None:
    S.project.modules.pop(i)
    changed()
    modules_panel.refresh()


def save_own(md: ModuleDef) -> None:
    md2 = md.model_copy(deep=True)
    if md2.origin in ("library", "online"):
        md2.origin = "custom"
    f = library.save_user_module(md2)
    ui.notify(t("saved_to", path=f), type="positive")
    modules_panel.refresh()


def module_editor(pm: PlacedModule | None, md_init: ModuleDef | None = None, image: str | None = None) -> None:
    md = pm.module.model_copy(deep=True) if pm else (
        md_init or ModuleDef(name=t("new_module"), length=50, width=30, height=10))
    with ui.dialog() as dlg, ui.card().classes("w-[760px]" if image else "w-[560px]"):
        ui.label(t("module_editor")).classes("text-h6")
        if image:
            ui.label(t("photo_check")).classes("text-sm text-bold")
            ui.image(image).classes("w-full").style("max-height: 380px; object-fit: contain")
        ui.input(t("name")).bind_value(md, "name").classes("w-full")
        with ui.row().classes("w-full no-wrap"):
            for attr in ("length", "width", "height"):
                ui.number(t("m_" + attr), min=0.1, step=0.1).bind_value(md, attr).classes("w-full")
        with ui.row().classes("w-full no-wrap"):
            ui.number(t("m_pcb"), min=0.1, step=0.1).bind_value(md, "pcb_thickness").classes("w-full")
            ui.number(t("m_hole_d"), min=0, step=0.1).bind_value(md, "hole_diameter").classes("w-full")
            ui.select(threads(), label=t("thread")).bind_value(md, "thread").classes("w-full")
            ui.number(t("m_edge_free"), min=0, step=0.1).bind_value(md, "edge_free").classes("w-full")
        holes = ui.textarea(t("m_holes"), value="\n".join(f"{h.x}, {h.y}" for h in md.holes)).classes("w-full") \
            .props("autogrow")
        ports = ui.textarea(t("m_ports"), value="\n".join(
            f"{pt.name}; {pt.side}; {pt.a}; {pt.b}; {pt.template}; {pt.overhang}" for pt in md.ports)) \
            .classes("w-full").props("autogrow")
        ui.label(t("m_ports_help", templates=", ".join(cutout_templates()))).classes("text-xs text-grey")
        ui.input(t("source")).bind_value(md, "source").classes("w-full")
        ui.checkbox(t("verified")).bind_value(md, "verified")

        def apply(save_lib: bool):
            try:
                md.holes = [Hole(x=float(a), y=float(b)) for a, b in
                            (ln.replace(";", ",").split(",")[:2] for ln in holes.value.splitlines() if ln.strip())]
                pl = []
                for ln in ports.value.splitlines():
                    if not ln.strip():
                        continue
                    f = [x.strip() for x in ln.split(";")]
                    pl.append(Port(name=f[0], side=f[1], a=float(f[2]), b=float(f[3]) if len(f) > 3 and f[3] else 1.5,
                                   template=f[4] if len(f) > 4 else "",
                                   overhang=float(f[5]) if len(f) > 5 and f[5] else 1.0))
                md.ports = pl
                md2 = ModuleDef.model_validate(md.model_dump())
            except Exception as ex:
                ui.notify(t("error", msg=ex), type="negative")
                return
            if pm:
                pm.module = md2
            else:
                S.project.modules.append(PlacedModule(module=md2))
            if save_lib:
                save_own(md2)
            changed()
            modules_panel.refresh()
            dlg.close()
        with ui.row():
            ui.button(t("apply"), on_click=lambda: apply(False))
            ui.button(t("apply_save"), on_click=lambda: apply(True))
            ui.button(t("cancel"), on_click=dlg.close).props("flat")
    dlg.open()


async def on_import(ev: events.UploadEventArguments, dlg) -> None:
    dest = Path(tempfile.gettempdir()) / "enclosure_import"
    dest.mkdir(exist_ok=True)
    f = dest / Path(ev.file.name).name
    await ev.file.save(f)
    try:
        md = await run.io_bound(library.import_cad, f, Path(ev.file.name).stem)
    except Exception as ex:
        ui.notify(t("error", msg=ex), type="negative")
        return
    dlg.close()
    library.save_user_module(md)
    pm = PlacedModule(module=md)
    S.project.modules.append(pm)
    ui.notify(t("imported", n=len(md.holes)), type="positive", timeout=8000)
    changed()
    modules_panel.refresh()
    module_editor(pm)


async def online_update() -> None:
    ui.notify(t("online_loading"))
    try:
        names = await run.io_bound(library.update_online_library, S.settings.library_url)
        ui.notify(t("online_done", n=len(names)), type="positive")
    except Exception as ex:
        ui.notify(t("online_fail", msg=ex), type="negative", timeout=10000)
    modules_panel.refresh()


def face_select(obj, refresh) -> None:
    faces = RECT_FACES if S.project.enclosure.shape == ShapeType.RECT else ROUND_FACES
    if obj.face not in faces:
        obj.face = faces[0]
    sel(t("face"), opts("face", faces), obj, "face", on_change=refresh)
    if obj.face == "wall":
        num(t("angle"), obj, "angle", -360, 360, 1, "%.0f")


def set_template(c: Cutout, name: str) -> None:
    if not name or name == c.template:
        return
    apply_template(c, name)
    cutouts_panel.refresh()


@ui.refreshable
def cutouts_panel() -> None:
    p = S.project
    tmpl = list(cutout_templates())
    with ui.column().classes("w-full gap-1"):
        ui.label(t("cutouts_hint")).classes("text-xs text-grey")
        ui.button(t("add_cutout"), icon="add", on_click=lambda: (p.cutouts.append(Cutout()), changed(),
                                                                cutouts_panel.refresh())).props("dense")
        for i, c in enumerate(p.cutouts):
            with ui.expansion(f"{i + 1}. {c.template or t('cshape_' + c.shape)} · {t('face_' + c.face)}",
                              value=True).classes("w-full border rounded"):
                face_select(c, cutouts_panel.refresh)
                ui.select({"": "–", **{x: x for x in tmpl}}, label=t("template"), value=c.template,
                          on_change=lambda ev, c=c: set_template(c, ev.value)).props("dense").classes("w-full")
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("pos_x"), c, "x", -500, 500, 0.5)
                    num(t("pos_y"), c, "y", -500, 500, 0.5)
                sel(t("cut_shape"), opts("cshape", ["round", "rect", "slot"]), c, "shape",
                    on_change=cutouts_panel.refresh)
                with ui.row().classes("w-full no-wrap gap-1"):
                    if c.shape == "round":
                        num(t("diameter_short"), c, "d", 0.5, 200)
                    else:
                        num(t("c_width"), c, "w", 0.5, 300)
                        num(t("c_height"), c, "h", 0.5, 300)
                        if c.shape == "rect":
                            num(t("c_radius"), c, "r", 0, 50)
                    num(t("rotation"), c, "rotation", -360, 360, 15, "%.0f")
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("body_d"), c, "body_d", 0, 100)
                    num(t("body_depth"), c, "body_depth", 0, 100)
                ui.button(icon="delete", on_click=lambda i=i: (p.cutouts.pop(i), changed(), cutouts_panel.refresh())) \
                    .props("dense flat color=negative")
        if S.result is not None:
            auto = [c for c in S.result.cutouts if c.label]
            if auto:
                ui.label(t("auto_cutouts_list")).classes("text-bold mt-2")
                for c in auto:
                    ui.label(f"• {c.label} → {t('face_' + c.face)} (x {c.x:.1f}, y {c.y:.1f})").classes("text-xs")


@ui.refreshable
def vents_panel() -> None:
    p = S.project
    with ui.column().classes("w-full gap-1"):
        ui.label(t("vents_hint")).classes("text-xs text-grey")
        ui.button(t("add_vent"), icon="add", on_click=lambda: (p.vents.append(Vent()), changed(),
                                                              vents_panel.refresh())).props("dense")
        for i, v in enumerate(p.vents):
            with ui.expansion(f"{i + 1}. {t('face_' + v.face)} · {t('area_' + v.area)}", value=True) \
                    .classes("w-full border rounded"):
                face_select(v, vents_panel.refresh)
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("pos_x"), v, "x", -500, 500, 0.5)
                    num(t("pos_y"), v, "y", -500, 500, 0.5)
                sel(t("area"), opts("area", ["rect", "circle"]), v, "area", on_change=vents_panel.refresh)
                with ui.row().classes("w-full no-wrap gap-1"):
                    if v.area == "circle":
                        num(t("diameter_short"), v, "d", 2, 300)
                    else:
                        num(t("c_width"), v, "w", 2, 300)
                        num(t("c_height"), v, "h", 2, 300)
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("slot_width"), v, "slot_width", 0.4, 20)
                    num(t("slot_angle"), v, "slot_angle", -180, 180, 15, "%.0f")
                    num(t("bar_width"), v, "bar_width", 0.4, 20)
                ui.button(icon="delete", on_click=lambda i=i: (p.vents.pop(i), changed(), vents_panel.refresh())) \
                    .props("dense flat color=negative")


@ui.refreshable
def mounting_panel() -> None:
    mo = S.project.mounting
    with ui.column().classes("w-full gap-1"):
        sel(t("wall_tabs"), opts("attach", [a.value for a in Attach]), mo, "wall_tabs", Attach)
        sel(t("din_rail"), opts("attach", [a.value for a in Attach]), mo, "din_rail", Attach)
        ui.label(t("mounting_hint")).classes("text-xs text-grey")
        num(t("tab_screw_d"), mo, "tab_screw_d", 2, 10)
        sel(t("bracket_mount"), opts("mount", [m.value for m in LID_MOUNTS]), mo, "bracket_mount", MountType)
        sel(t("bracket_thread"), threads(), mo, "bracket_thread")
        addons_section()


ADDON_KINDS = ["feet", "foot_recess", "magnets", "tripod", "handle"]
ADDON_DEFAULTS = {"feet": dict(d=10.0, h=3.0), "foot_recess": dict(d=10.5, h=1.0),
                  "magnets": dict(d=10.2, h=2.0), "tripod": dict(), "handle": dict(length=80.0)}


def set_addon_kind(a: Addon, kind: str) -> None:
    if kind == a.kind:
        return
    a.kind = kind
    for k, v in ADDON_DEFAULTS[kind].items():
        setattr(a, k, v)
    mounting_panel.refresh()


def addons_section() -> None:
    p = S.project
    ui.label(t("addons")).classes("text-bold mt-3")
    ui.button(t("add_addon"), icon="add", on_click=lambda: (p.addons.append(Addon()), mounting_panel.refresh())) \
        .props("dense")
    for i, a in enumerate(p.addons):
        with ui.expansion(f"{i + 1}. {t('addon_' + a.kind)}", value=True).classes("w-full border rounded"):
            ui.select(opts("addon", ADDON_KINDS), label=t("addon_kind"), value=a.kind,
                      on_change=lambda ev, a=a: set_addon_kind(a, ev.value)).props("dense").classes("w-full")
            if a.kind in ("feet", "foot_recess", "magnets"):
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("addon_d"), a, "d", 2, 60)
                    num(t("addon_h_" + a.kind), a, "h", 0.3, 30)
                    num(t("addon_inset"), a, "inset", 2, 60)
            else:
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("pos_x"), a, "x", -500, 500, 0.5)
                    num(t("pos_y"), a, "y", -500, 500, 0.5)
                    if a.kind == "handle":
                        num(t("addon_length"), a, "length", 40, 300)
            ui.label(t("addon_hint_" + a.kind)).classes("text-xs text-grey")
            ui.button(icon="delete", on_click=lambda i=i: (p.addons.pop(i), mounting_panel.refresh())) \
                .props("dense flat color=negative")


@ui.refreshable
def laser_panel() -> None:
    p = S.project
    faces = ["front", "back", "left", "right", "lid"] if p.enclosure.shape == ShapeType.RECT else ["lid"]
    with ui.column().classes("w-full gap-1"):
        ui.label(t("laser_hint")).classes("text-xs text-grey")

        def add():
            free = [f for f in faces if f not in {lp.face for lp in p.panels}]
            if free:
                p.panels.append(LaserPanel(face=free[0]))
                laser_panel.refresh()
        ui.button(t("add_panel"), icon="add", on_click=add).props("dense")
        for i, lp in enumerate(p.panels):
            with ui.expansion(f"{i + 1}. {t('face_' + lp.face)} · {lp.material} {lp.thickness:g} mm", value=True) \
                    .classes("w-full border rounded"):
                sel(t("face"), opts("face", faces), lp, "face", on_change=laser_panel.refresh)
                ui.input(t("panel_material")).bind_value(lp, "material").props("dense").classes("w-full")
                with ui.row().classes("w-full no-wrap gap-1"):
                    num(t("panel_thickness"), lp, "thickness", 0.5, 15)
                    num(t("panel_kerf"), lp, "kerf", 0, 0.6, 0.01, "%.2f")
                    if lp.face != "lid":
                        num(t("panel_border"), lp, "border", 1, 30)
                ui.button(icon="delete", on_click=lambda i=i: (p.panels.pop(i), laser_panel.refresh())) \
                    .props("dense flat color=negative")


def photo_dialog() -> None:
    from .photo import PhotoError, measure_file
    with ui.dialog() as dlg, ui.card().classes("w-[560px]"):
        ui.label(t("photo_title")).classes("text-h6")
        ui.label(t("photo_hint")).classes("text-sm")
        grid = ui.select({"auto": t("photo_grid_auto"), "1": "1 mm", "2": "2 mm", "5": "5 mm", "10": "10 mm"},
                         value="auto", label=t("photo_grid")).props("dense").classes("w-full")
        busy = ui.label("")

        async def on_up(ev: events.UploadEventArguments):
            import base64
            dest = Path(tempfile.gettempdir()) / "enclosure_photo"
            dest.mkdir(exist_ok=True)
            f = dest / Path(ev.file.name).name
            await ev.file.save(f)
            busy.text = t("working")
            try:
                res = await run.io_bound(measure_file, str(f), None if grid.value == "auto" else float(grid.value))
            except PhotoError as ex:
                busy.text = ""
                ui.notify(t(ex.key), type="negative", timeout=10000)
                return
            for w in res.warnings:
                ui.notify(t(w), type="warning", timeout=10000)
            md = ModuleDef(name=t("photo_module"), length=res.length, width=res.width, height=10.0,
                           holes=[Hole(x=x, y=y) for x, y in res.holes], hole_diameter=res.hole_d or 2.7,
                           origin="photo", verified=False, source=t("photo_source", grid=res.grid_mm),
                           notes=t("photo_height_note"))
            dlg.close()
            module_editor(None, md, "data:image/png;base64," + base64.b64encode(res.overlay_png).decode())
        if ANDROID:  # capture opens the camera; on a PC it would only be a second file dialog
            ui.upload(label=t("photo_camera"), auto_upload=True, on_upload=on_up) \
                .props('accept="image/*" capture=environment')
        ui.upload(label=t("photo_upload"), auto_upload=True, on_upload=on_up).props('accept="image/*"')
    dlg.open()


@ui.refreshable
def checks_panel() -> None:
    with ui.column().classes("w-full gap-1"):
        ui.button(t("run_checks"), icon="fact_check", on_click=do_checks).props("dense")
        if not S.checks:
            ui.label(t("checks_none")).classes("text-grey")
        for c in S.checks:
            icon, color = {OK: ("check_circle", "positive"), WARN: ("warning", "warning"),
                           ERROR: ("error", "negative")}[c.level]
            with ui.row().classes("items-start no-wrap gap-1"):
                ui.icon(icon, color=color)
                ui.label(t(c.key, **c.params)).classes("text-sm")


def set_printer(name: str) -> None:
    if name == S.settings.printer:
        return
    S.settings.printer = name
    S.settings.save()
    settings_panel.refresh()


@ui.refreshable
def settings_panel() -> None:
    st = S.settings
    with ui.column().classes("w-full gap-1"):
        ui.label(t("printer")).classes("text-bold")
        ui.select(list(printers()) + [t("custom_printer")], value=st.printer if st.printer in printers()
                  else t("custom_printer"), on_change=lambda ev: set_printer(ev.value)).props("dense").classes("w-full")
        if st.printer not in printers():
            with ui.row().classes("w-full no-wrap gap-1"):
                for k, lab in enumerate(("X", "Y", "Z")):
                    ui.number(lab, value=st.custom_printer[k], min=50, max=1000,
                              on_change=lambda ev, k=k: (st.custom_printer.__setitem__(k, float(ev.value or 0)),
                                                         st.save())).props("dense").classes("w-full")
        bx, by, bz = st.build_volume()
        ui.label(t("build_volume", v=f"{bx:.0f} × {by:.0f} × {bz:.0f} mm")).classes("text-xs")
        ui.label(t("folders")).classes("text-bold mt-2")
        for lab, path in ((t("out_dir"), output_dir()), (t("proj_dir"), projects_dir()),
                          (t("lib_dir"), user_library_dir())):
            with ui.row().classes("items-center no-wrap gap-1 w-full"):
                ui.button(icon="folder", on_click=lambda path=path: open_folder(path)).props("dense flat")
                ui.label(f"{lab}: {path}").classes("text-xs")
        ui.label(t("tables")).classes("text-bold mt-2")
        ui.label(t("tables_hint")).classes("text-xs text-grey")
        with ui.row():
            ui.button(t("tables_open"), icon="table_view", on_click=lambda: open_folder(copy_tables())).props("dense")
            ui.button(t("tables_reload"), icon="refresh", on_click=lambda: (reload_tables(), changed(),
                                                                         ui.navigate.reload())).props("dense flat")
        ui.label(t("online_library")).classes("text-bold mt-2")
        ui.input(t("library_url"), value=st.library_url,
                 on_change=lambda ev: (setattr(st, "library_url", ev.value), st.save())).classes("w-full")
        ui.link(t("support"), "https://ko-fi.com/hokahn", new_tab=True).classes("text-xs mt-3")
        ui.link(t("licences"), "https://github.com/Hokahn/Gehaeuse-Generator/blob/main/docs/licences.md", new_tab=True).classes("text-xs")


def open_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if ANDROID:  # app files are private on Android: hand the folder over as a download
        ui.download.file(shutil.make_archive(str(Path(tempfile.gettempdir()) / path.name), "zip", path))
        return
    try:
        os.startfile(str(path))      # Windows
    except Exception:
        ui.notify(str(path))


@ui.refreshable
def status_row() -> None:
    if S.busy:
        ui.label(t("working")).classes("text-sm")
    elif S.error:
        ui.label(S.error).classes("text-sm text-negative")
    elif S.result is not None:
        lo, wo, ho = S.result.outer
        n_err = sum(c.level == ERROR for c in S.checks)
        txt = t("outer_size", l=f"{lo:.1f}", w=f"{wo:.1f}", h=f"{ho:.1f}")
        if S.checks:
            txt += " · " + (t("checks_errors", n=n_err) if n_err else t("checks_ok"))
        ui.label(txt).classes("text-sm")


# ====================================================================== actions
def set_setting(key: str, value) -> None:
    setattr(S.settings, key, value)
    S.settings.save()
    if key == "language":
        i18n.set_language(value)
    ui.navigate.reload()


def load_project(p: Project) -> None:
    S.project = p
    S.result, S.files, S.checks, S.error = None, {}, [], ""
    S.dirty = True
    ui.navigate.reload()


def on_open(ev: events.UploadEventArguments, dlg) -> None:
    async def _read():
        try:
            text = await ev.file.text()
            p = Project.from_yaml(text)
        except Exception as ex:
            ui.notify(t("error", msg=ex), type="negative")
            return
        dlg.close()
        load_project(p)
    return _read()


def save_project() -> None:
    f = projects_dir() / f"{library.slug(S.project.name)}.yaml"
    S.project.save(f)
    ui.notify(t("saved_to", path=f), type="positive")


def is_outdated() -> bool:
    return S.dirty or S.project.model_dump_json() != S.built_json


async def tick() -> None:
    if S.auto_update and not S.busy and is_outdated():
        await generate()


async def generate() -> None:
    if S.busy:
        return
    S.busy, S.dirty, S.error = True, False, ""
    status_row.refresh()
    try:
        S.built_json = S.project.model_dump_json()
        project = Project.model_validate_json(S.built_json)      # snapshot while the user keeps typing
        res = await run.io_bound(build, project)
        S.result = res
        S.files = await run.io_bound(export_preview, res, PREVIEW_DIR)
        S.checks = []
        draw()
        cutouts_panel.refresh()
    except BuildError as ex:
        S.error = t(ex.key, **ex.kw)
    except Exception as ex:  # shown to the user, not swallowed
        S.error = t("error", msg=ex)
    finally:
        S.busy = False
        status_row.refresh()
        checks_panel.refresh()


def draw() -> None:
    if scene is None or not S.files:
        return
    scene.clear()
    stamp = int(time.time() * 1000)
    with scene:
        for name, f in S.files.items():
            is_module = S.result is not None and name in S.result.modules
            if name == "Deckel" and not S.show_lid:
                continue
            if is_module and not S.show_modules:
                continue
            color = MODULE_COLOR if is_module else ("#f0a040" if name.startswith("Platte") else
                                                    PART_COLORS.get(name, "#888888"))
            opacity = 0.5 if name in ("Deckel", "Platte_Deckel") else (0.75 if name.startswith("Platte") else 1.0)
            if name == "Platte_Deckel" and not S.show_lid:
                continue
            obj = scene.stl(f"/preview/{f.name}?v={stamp}").material(color, opacity=opacity)
            obj.with_name(name)
            if is_module:
                pm, _ = S.result.module_locs[name]
                if pm.surface in ("floor", "lid"):
                    obj.draggable()
    if S.result is not None:
        lo, wo, ho = S.result.outer
        size = max(lo, wo, ho)
        scene.move_camera(x=size * 0.5, y=-size * 1.2, z=size * 1.0, look_at_z=ho / 3, duration=0)


def on_drag(ev) -> None:
    if S.result is None or ev.object_name not in S.result.module_locs:
        return
    idx = list(S.result.module_locs).index(ev.object_name)
    pm = S.project.modules[idx]
    pm.x = round(pm.x + ev.x, 1)
    pm.y = round(pm.y + ev.y, 1)
    changed()
    modules_panel.refresh()


async def do_auto_place() -> None:
    auto_place(S.project)
    changed()
    modules_panel.refresh()
    enclosure_panel.refresh()
    await generate()


async def do_checks() -> None:
    if is_outdated() or S.result is None:
        await generate()
    if S.result is None:
        return
    S.busy = True
    status_row.refresh()
    try:
        S.checks = await run.io_bound(run_checks, S.result, S.settings.build_volume())
    finally:
        S.busy = False
    checks_panel.refresh()
    status_row.refresh()


async def export() -> None:
    await do_checks()
    if S.result is None:
        return
    if has_errors(S.checks):
        with ui.dialog() as dlg, ui.card():
            ui.label(t("export_with_errors"))
            with ui.row():
                ui.button(t("export_anyway"), on_click=lambda: dlg.submit(True)).props("color=negative")
                ui.button(t("cancel"), on_click=lambda: dlg.submit(False)).props("flat")
        if not await dlg:
            return
    stem = library.slug(S.project.name)
    out = output_dir() / stem
    await run.io_bound(export_result, S.result, out, stem)
    S.project.save(out / f"{stem}.yaml")
    with ui.dialog() as dlg, ui.card():
        ui.label(t("exported", path=out))
        with ui.row():
            ui.button(t("save_zip" if ANDROID else "open_folder"), icon="folder", on_click=lambda: (open_folder(out), dlg.close()))
            ui.button("OK", on_click=dlg.close).props("flat")
    dlg.open()


# ====================================================================== start
def free_port(start: int = 8770) -> int:
    """First port from ``start`` that nothing else on this PC uses."""
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port")


def selftest() -> int:
    """Checks the bundled libraries (used to test the .exe): photo measurement + one enclosure."""
    from .photo import measure, synthetic_photo
    r = measure(synthetic_photo())
    print(f"photo: {r.length} x {r.width} mm, {len(r.holes)} holes", flush=True)
    res = build(EXAMPLES["Beispiel Laser-Front"]())
    print(f"enclosure: parts={list(res.parts)} panels={list(res.panels)}", flush=True)
    ok = abs(r.length - 65) < 1.5 and len(r.holes) == 4 and res.panels
    print("SELFTEST OK" if ok else "SELFTEST FAILED", flush=True)
    return 0 if ok else 1


def main() -> None:
    if os.environ.get("ENCLOSURE_SELFTEST") == "1":
        raise SystemExit(selftest())
    port =int(os.environ.get("ENCLOSURE_PORT", 0)) or free_port()
    print(f"Gehäuse-Generator: http://127.0.0.1:{port}", flush=True)
    # host 127.0.0.1: only reachable from this PC, not from the network
    ui.run(title="Gehäuse-Generator", reload=False, host="127.0.0.1", port=port, favicon="📦",
           show=os.environ.get("ENCLOSURE_NO_BROWSER") != "1", reconnect_timeout=30)


if __name__ in {"__main__", "__mp_main__"}:
    main()
