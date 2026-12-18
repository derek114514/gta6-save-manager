"""Save library: as many story saves as you like, each with a note and the time the game saved it, swapped back
into the game with one click.

The game has 15 manual slots and one autosave (SARC0000 ... SARC0015). A library entry is one story slot (one
SARCnnnn~hash container at its current version) kept in a zip with its header facts. Putting it back writes it as that
slot's next version, the way the game itself saves, so the other slots are not touched. Nothing is decrypted or
re-signed: the save files go back exactly as the game wrote them, which is also why the entry keeps its own slot.

Zip layout (also readable by "Import saves"):
    saves/<user>/<scid>/SARCnnnn~<hash>/v<N>/{0,1,manifest[,blobs]}
    gta6sm.json   {"kind": "library", "note", "label", "slot", "container", "save_time", "completion", ...}
"""
from __future__ import annotations

import json
import re
import shutil
import struct
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path

import core

META = "gta6sm.json"
STORY = 1  # header kind: 1 story, 2 settings, 3 player


# --------------------------------------------------------------------------- reading the game's own header

def read_header(vdir: Path) -> dict | None:
    """Plain header of blob 0 (the first 0x170 bytes are not encrypted): kind, save time, load-menu label, slot, completion."""
    try:
        with open(vdir / "0", "rb") as f:
            b = f.read(0x170)
    except OSError:
        return None
    if len(b) < 0x170 or b[:4] != b"ASAV":
        return None
    label = b[0x28:0x128].decode("utf-16-le", "replace").split("\0")[0]
    slot = b[0x128:0x150].split(b"\0")[0].decode("ascii", "replace")
    pct = struct.unpack_from("<f", b, 0x158)[0]
    return {"kind": struct.unpack_from("<I", b, 8)[0], "save_time": struct.unpack_from("<I", b, 0x20)[0],
            "label": label, "slot": slot, "completion": round(pct, 2) if pct == pct else 0.0}


def _versions(slot_dir: Path) -> list[int]:
    try:
        return sorted(int(m.group(1)) for d in slot_dir.iterdir() if d.is_dir() and (m := re.fullmatch(r"v(\d+)", d.name)))
    except OSError:
        return []


def current_version(slot_dir: Path) -> Path | None:
    """The version the game loads: the highest complete v<N>."""
    for n in reversed(_versions(slot_dir)):
        v = slot_dir / f"v{n}"
        if all((v / f).is_file() for f in ("0", "1", "manifest")):
            return v
    return None


def story_slots(saves_dir: Path) -> list[dict]:
    """Every story slot under a saves folder, newest save first."""
    out = []
    for s in core.list_slots(saves_dir):
        v = current_version(s.path)
        h = read_header(v) if v else None
        if h and h["kind"] == STORY:
            out.append({**h, "container": s.name, "dir": s.path, "version": v})
    return sorted(out, key=lambda x: x["save_time"], reverse=True)


def is_autosave(entry: dict) -> bool:
    lab = entry.get("label") or ""
    return entry.get("slot") == "SARC0015" or lab.startswith(("(Autosave)", "(自动保存)"))


# --------------------------------------------------------------------------- the library

def library_dir(root: Path) -> Path:
    return root / "library"


def _write_entry(lib: Path, slot: dict, rel: Path, note: str, source: str) -> Path:
    lib.mkdir(parents=True, exist_ok=True)
    added = datetime.now()
    t = datetime.fromtimestamp(slot["save_time"]).strftime("%Y%m%d-%H%M%S")
    out = lib / f"GTA6Lib_{t}_{slot['slot'] or 'slot'}_{uuid.uuid4().hex[:6]}.zip"
    meta = {"tool": core.APP_DIR, "version": 3, "kind": "library", "note": note, "label": slot["label"],
            "slot": slot["slot"], "container": slot["container"], "save_time": slot["save_time"],
            "completion": slot["completion"], "added": added.strftime("%Y-%m-%d %H:%M:%S"), "source": source,
            "game_version_dir": slot["version"].name}
    tmp = out.with_suffix(".part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        base = f"saves/{rel.as_posix()}/{slot['version'].name}"
        for f in sorted(slot["version"].iterdir()):
            if f.is_file():
                z.write(f, f"{base}/{f.name}")
        z.writestr(META, json.dumps(meta, ensure_ascii=False, indent=1))
    tmp.replace(out)
    return out


def add_from_runner(root: Path, runner: core.Runner, containers: list[str], note: str = "") -> list[Path]:
    """Copy the chosen story slots of a runner into the library (one entry each)."""
    out = []
    for slot in story_slots(runner.saves_dir):
        if slot["container"] in containers:
            out.append(_write_entry(library_dir(root), slot, slot["dir"].relative_to(runner.saves_dir), note, runner.name))
    return out


def add_from_archive(root: Path, src: Path, note: str | None = None) -> list[Path]:
    """Put the story saves of a zip or folder (this tool's backups, VIctory F1 exports, downloaded saves) into the library."""
    with tempfile.TemporaryDirectory() as td:
        saves, _ = core._find_saves_root(core._stage(src, Path(td)))
        slots = story_slots(saves)
        if not slots:
            raise core.ImportError_(core.msg("no_saves_in_archive"))
        return [_write_entry(library_dir(root), s, s["dir"].relative_to(saves), src.stem if note is None else note, src.name)
                for s in slots]


def read_meta(path: Path) -> dict:
    try:
        with zipfile.ZipFile(path) as z:
            return json.loads(z.read(META).decode("utf-8"))
    except Exception:
        return {}


def list_library(root: Path) -> list[dict]:
    lib = library_dir(root)
    if not lib.is_dir():
        return []
    out = []
    for p in lib.glob("*.zip"):
        m = read_meta(p)
        if m.get("kind") == "library":
            out.append({**m, "path": p, "size": p.stat().st_size})
    return sorted(out, key=lambda e: e.get("save_time", 0), reverse=True)


def set_note(path: Path, note: str) -> None:
    """Rewrite the entry's note (the zip is rebuilt; the save files are copied unchanged)."""
    tmp = path.with_suffix(".part")
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        meta = json.loads(src.read(META).decode("utf-8"))
        meta["note"] = note
        for info in src.infolist():
            if info.filename != META:
                dst.writestr(info, src.read(info.filename))
        dst.writestr(META, json.dumps(meta, ensure_ascii=False, indent=1))
    tmp.replace(path)


def delete(path: Path) -> None:
    path.unlink()


def replace_into(path: Path, runner: core.Runner, backup_dir: Path, include_storage: bool = False) -> dict:
    """Put a library entry back into the game: back up, then write the slot as its next version."""
    running = core.running_emulators()
    if running:
        raise core.ImportError_(core.msg("close_first", p=", ".join(running)))
    meta = read_meta(path)
    with tempfile.TemporaryDirectory() as td:
        saves, _ = core._find_saves_root(core._stage(path, Path(td)))
        slots = story_slots(saves)
        if not slots:
            raise core.ImportError_(core.msg("empty_slots"))
        pre = None
        if runner.saves_dir.is_dir() and any(runner.saves_dir.iterdir()):
            pre = core.export_saves(runner, backup_dir, include_storage=include_storage, kind="preimport")
        written = []
        for s in slots:
            rel = s["dir"].relative_to(saves)
            dst = runner.saves_dir / rel
            if not dst.parent.is_dir():  # another user / title folder: use the target's own container folder
                dst = core._target_container(runner.saves_dir) / s["container"]
            dst.mkdir(parents=True, exist_ok=True)
            n = (max(_versions(dst)) if _versions(dst) else 0) + 1
            stage, final = dst / f"v{n}.new", dst / f"v{n}"
            shutil.rmtree(stage, ignore_errors=True)
            shutil.copytree(s["version"], stage)
            stage.rename(final)
            written.append(final)
    return {"meta": meta, "written": written, "backup": pre}


def fmt_time(t: int | float) -> str:
    return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M") if t else "–"
