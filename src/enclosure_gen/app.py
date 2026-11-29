"""Browser user interface (NiceGUI). Started by Start.bat."""
from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

from nicegui import app, run, ui

from . import i18n
from .enclosure import LID_MOUNTS, build
from .examples import simple_box
from .export import export_preview, export_result
from .fasteners import insert_presets, threads
from .i18n import t
from .model import MountType, Project

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = Path(os.environ.get("ENCLOSURE_OUTPUT", PROJECT_DIR / "Ausgabe"))
PREVIEW_DIR = Path(tempfile.gettempdir()) / "enclosure_gen_preview"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
app.add_static_files("/preview", str(PREVIEW_DIR))

COLORS = {"Unterteil": "#5b8fd6", "Deckel": "#9fb8e0"}
MODULE_COLOR = "#3aa655"

state = {"project": simple_box(), "result": None}


def mount_options(allowed=None) -> dict[str, str]:
    return {m.value: t(f"mount_{m.value}") for m in MountType if allowed is None or m in allowed}


@ui.page("/")
def index() -> None:
    project: Project = state["project"]
    e = project.enclosure
    ui.page_title(t("app_title"))
    dark = app.storage.general.get("theme", "light") == "dark"
    ui.dark_mode(dark)
    ui.query("body").style(f"background-color: {'#121212' if dark else 'white'}")

    def set_theme(value: str) -> None:
        app.storage.general["theme"] = value
        ui.navigate.reload()

    with ui.header().classes("items-center justify-between"):
        ui.label(t("app_title")).classes("text-h6")
        with ui.row().classes("items-center"):
            ui.toggle({"light": t("theme_light"), "dark": t("theme_dark")}, value="dark" if dark else "light",
                      on_change=lambda ev: set_theme(ev.value)).props("dense")
            ui.select(i18n.available_languages(), value=i18n.get_language(), label=t("language"),
                      on_change=lambda ev: (i18n.set_language(ev.value), ui.navigate.reload())
                      ).classes("w-40 rounded").props("dense filled" + (" dark" if dark else " bg-color=white"))

    with ui.row().classes("w-full no-wrap"):
        with ui.column().classes("w-96"):
            with ui.expansion(t("enclosure"), value=True).classes("w-full"):
                for key, lo, hi in [("wall", 0.8, 10), ("floor", 0.8, 10), ("lid", 0.8, 10),
                                    ("corner_radius", 0, 30), ("clearance", 0, 2), ("wall_gap", 0, 30),
                                    ("top_gap", 0, 50), ("dome_wall", 0.8, 5)]:
                    ui.number(t(key), min=lo, max=hi, step=0.1, format="%.1f").bind_value(e, key).classes("w-full")
                ui.select(mount_options(LID_MOUNTS), label=t("lid_mount"), value=e.lid_mount.value,
                          on_change=lambda ev: setattr(e, "lid_mount", MountType(ev.value))).classes("w-full")
                ui.select(threads(), label=t("lid_thread")).bind_value(e, "lid_thread").classes("w-full")
                ui.select(insert_presets(), label=t("insert_preset")).bind_value(e, "insert_preset").classes("w-full")
            for pm in project.modules:
                with ui.expansion(f"{t('module')}: {pm.module.name}", value=True).classes("w-full"):
                    ui.number(t("standoff"), min=1, max=50, step=0.5, format="%.1f").bind_value(pm, "standoff").classes("w-full")
                    allowed = [m for m in MountType if m != MountType.CLIP]
                    ui.select(mount_options(allowed), label=t("mount"), value=pm.mount.value,
                              on_change=lambda ev, pm=pm: setattr(pm, "mount", MountType(ev.value))).classes("w-full")
                    if pm.module.source:
                        ui.link("Quelle / Source", pm.module.source, new_tab=True).classes("text-xs")
            with ui.row():
                gen_btn = ui.button(t("generate"), icon="view_in_ar")
                exp_btn = ui.button(t("export"), icon="save")
            info = ui.label()
            show_lid = ui.checkbox(t("show_lid"), value=True)

        with ui.column().classes("grow"):
            scene = ui.scene(height=700, grid=(400, 40),
                             background_color="#2b2b2b" if dark else "#eeeeee").classes("w-full")

    def draw(files: dict[str, Path]) -> None:
        scene.clear()
        stamp = int(time.time() * 1000)
        with scene:
            for name, f in files.items():
                if name == "Deckel" and not show_lid.value:
                    continue
                color = COLORS.get(name, MODULE_COLOR)
                obj = scene.stl(f"/preview/{f.name}?v={stamp}").material(color, opacity=0.55 if name == "Deckel" else 1.0)
                obj.name = name
        lo, wo, ho = state["result"].outer
        size = max(lo, wo, ho)
        scene.move_camera(x=size * 0.6, y=-size * 1.1, z=size * 0.9, look_at_z=ho / 3, duration=0)
        info.text = t("outer_size", l=f"{lo:.1f}", w=f"{wo:.1f}", h=f"{ho:.1f}")

    async def generate() -> None:
        gen_btn.disable(); exp_btn.disable()
        info.text = t("working")
        try:
            result = await run.io_bound(build, project)
            state["result"] = result
            files = await run.io_bound(export_preview, result, PREVIEW_DIR)
            state["files"] = files
            draw(files)
        except Exception as ex:  # shown to the user, not swallowed
            info.text = t("error", msg=ex)
            ui.notify(t("error", msg=ex), type="negative")
        finally:
            gen_btn.enable(); exp_btn.enable()

    async def export() -> None:
        await generate()
        if state["result"] is None:
            return
        stem = project.name.replace(" ", "_")
        await run.io_bound(export_result, state["result"], OUTPUT_DIR, stem)
        project.save(OUTPUT_DIR / f"{stem}.yaml")
        ui.notify(t("exported", path=OUTPUT_DIR), type="positive", close_button=True, timeout=0)

    gen_btn.on_click(generate)
    exp_btn.on_click(export)
    show_lid.on_value_change(lambda: state.get("files") and draw(state["files"]))
    ui.timer(0.1, generate, once=True)


def free_port(start: int = 8770) -> int:
    """First port from ``start`` that nothing else on this PC uses."""
    import socket

    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port")


def main() -> None:
    port = int(os.environ.get("ENCLOSURE_PORT", 0)) or free_port()
    print(f"Gehäuse-Generator: http://127.0.0.1:{port}", flush=True)
    # host 127.0.0.1: only reachable from this PC, not from the network
    ui.run(title="Gehäuse-Generator", reload=False, host="127.0.0.1", port=port,
           show=os.environ.get("ENCLOSURE_NO_BROWSER") != "1")


if __name__ in {"__main__", "__mp_main__"}:
    main()
