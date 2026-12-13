"""Chapter / mission select, built on 0x000NULL/gta6-save-editor (MIT, https://github.com/0x000NULL/gta6-save-editor).

The editor's save core needs tables taken from the game (the save encryption and signing), which its author publishes
only inside the built page. This tool does not ship them: on first use it downloads that page from the author's site,
takes out the four parts it needs (savecore.js, wbsign.js, storyskip.js, storyflow.json) and keeps them in its data
folder. They run in Node.js under Node's permission sandbox (read access to those files and one save folder only),
through skipper.js, which prints the rebuilt save; this module writes it as the slot's next version.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import core

EDITOR_URL = "https://projects.ethanaldrich.net/gta6-save-editor/editor.html"
EDITOR_REPO = "https://github.com/0x000NULL/gta6-save-editor"
LIB_FILES = ("wbsign.js", "savecore.js", "storyskip.js", "storyflow.json")
MIN_NODE = (22, 0)


class ChapterError(Exception):
    pass


# --------------------------------------------------------------------------- editor parts

def lib_dir() -> Path:
    return core.config_path().parent / "editor"


def editor_ready() -> bool:
    return all((lib_dir() / f).is_file() for f in LIB_FILES)


def editor_info() -> dict:
    try:
        return json.loads((lib_dir() / "source.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


_SUSPICIOUS = re.compile(r"\b(require|process|fetch|XMLHttpRequest|WebSocket|child_process|importScripts)\s*[\(\.\[]")


def install_editor(page: bytes, source: str = EDITOR_URL) -> dict:
    """Take the four parts out of the editor page and keep them. Raises ChapterError if the page is not what we expect."""
    html = page.decode("utf-8")
    blocks = re.findall(r"<script>\n(.*?)\n</script>", html, flags=re.S)
    if len(blocks) < 3:
        raise ChapterError("unexpected editor page (script blocks)")
    wbsign, savecore, storyskip = (b.replace("<\\/script", "</script") for b in blocks[:3])
    if "module.exports = SaveCore" not in savecore or "module.exports = StorySkip" not in storyskip:
        raise ChapterError("unexpected editor page (modules)")
    if _SUSPICIOUS.search(wbsign):
        raise ChapterError("unexpected editor page (signer)")
    m = re.search(r"const STORYFLOW = (.*?);  // storyflow\.json", html, flags=re.S)
    if not m:
        raise ChapterError("unexpected editor page (story data)")
    json.loads(m.group(1))
    d = lib_dir()
    tmp = d.with_name("editor.part")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for name, body in (("wbsign.js", wbsign), ("savecore.js", savecore), ("storyskip.js", storyskip),
                       ("storyflow.json", m.group(1))):
        (tmp / name).write_text(body, encoding="utf-8", newline="\n")
    info = {"source": source, "sha256": hashlib.sha256(page).hexdigest(), "fetched": time.strftime("%Y-%m-%d %H:%M"),
            "bytes": len(page), "repo": EDITOR_REPO, "license": "MIT"}
    (tmp / "source.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    shutil.rmtree(d, ignore_errors=True)
    tmp.rename(d)
    return info


def download_editor(timeout: float = 60) -> dict:
    req = urllib.request.Request(EDITOR_URL, headers={"User-Agent": "GTA6SaveManager"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        page = r.read()
    return install_editor(page)


# --------------------------------------------------------------------------- node

def _node_candidates() -> list[str]:
    out = []
    w = shutil.which("node")
    if w:
        out.append(w)
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            for rel in (r"nodejs\node.exe", r"Programs\nodejs\node.exe"):
                p = Path(base) / rel
                if p.is_file():
                    out.append(str(p))
    nvm = os.environ.get("NVM_SYMLINK")
    if nvm and (Path(nvm) / "node.exe").is_file():
        out.append(str(Path(nvm) / "node.exe"))
    return list(dict.fromkeys(out))


def _no_window() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)


def find_node() -> tuple[str, tuple[int, int, int]] | None:
    """(path, version) of a Node.js new enough for the editor (JSON.rawJSON and the permission sandbox)."""
    for exe in _node_candidates():
        try:
            v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10,
                               creationflags=_no_window()).stdout.strip()
            ver = tuple(int(x) for x in v.lstrip("v").split(".")[:3])
        except Exception:
            continue
        if ver[:2] >= MIN_NODE:
            return exe, ver
    return None


def _sandbox_flag(ver: tuple[int, int, int]) -> str:
    return "--permission" if ver >= (23, 5, 0) or (ver[0] == 22 and ver >= (22, 13, 0)) else "--experimental-permission"


def skipper_path() -> Path:
    """skipper.js beside this module (also inside the PyInstaller bundle)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / "skipper.js"


def _run(cmd: str, vdir: Path, action: dict | None = None, timeout: float = 180) -> dict:
    node = find_node()
    if not node:
        raise ChapterError("node")
    if not editor_ready():
        raise ChapterError("editor")
    exe, ver = node
    lib, script = lib_dir(), skipper_path()
    args = [exe, _sandbox_flag(ver), f"--allow-fs-read={lib}", f"--allow-fs-read={vdir}", f"--allow-fs-read={script}",
            str(script), cmd, str(lib), str(vdir)]
    if action is not None:
        args.append(json.dumps(action))
    p = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=_no_window())
    try:
        res = json.loads(p.stdout.decode("utf-8"))
    except Exception:
        raise ChapterError((p.stderr.decode("utf-8", "replace") or "no output").strip()[-400:])
    if not res.get("ok"):
        raise ChapterError(res.get("error") or "failed")
    return res


# --------------------------------------------------------------------------- the story save

def _versions(slot: Path) -> list[int]:
    out = []
    for d in slot.iterdir():
        m = re.fullmatch(r"v(\d+)", d.name)
        if m and d.is_dir():
            out.append(int(m.group(1)))
    return sorted(out)


def current_version(slot: Path) -> Path | None:
    """The version the game loads: the highest complete v<N>."""
    for n in reversed(_versions(slot)):
        v = slot / f"v{n}"
        if all((v / f).is_file() for f in ("0", "1", "manifest")):
            return v
    return None


def header_time(vdir: Path) -> int:
    with open(vdir / "0", "rb") as f:
        f.seek(0x20)
        return struct.unpack("<I", f.read(4))[0]


def story_slot(runner: core.Runner) -> tuple[Path, Path] | None:
    """(slot folder, version folder) of the story save the game opens: the newest header time."""
    best = None
    for s in core.list_slots(runner.saves_dir):
        if not s.name.upper().startswith("SARC"):
            continue
        v = current_version(s.path)
        if not v:
            continue
        try:
            t = header_time(v)
        except OSError:
            continue
        if best is None or t > best[0]:
            best = (t, s.path, v)
    return (best[1], best[2]) if best else None


def info(runner: core.Runner) -> dict:
    found = story_slot(runner)
    if not found:
        raise ChapterError("nosave")
    slot, vdir = found
    res = _run("info", vdir)
    res["slot_dir"], res["version_dir"] = str(slot), str(vdir)
    return res


def plan(runner: core.Runner, action: dict) -> dict:
    found = story_slot(runner)
    if not found:
        raise ChapterError("nosave")
    return _run("plan", found[1], action)


def apply(runner: core.Runner, action: dict, backup_dir: Path, include_storage: bool = False) -> dict:
    """Back up, rebuild the story save, and write it as the slot's next version (the way the game saves)."""
    running = core.running_emulators()
    if running:
        raise core.ImportError_(core.msg("close_first", p=", ".join(running)))
    found = story_slot(runner)
    if not found:
        raise ChapterError("nosave")
    slot, vdir = found
    res = _run("build", vdir, action)
    if not res.get("changed"):
        return {**res, "written": None, "backup": None}
    pre = core.export_saves(runner, backup_dir, note="", include_storage=include_storage, kind="preskip")
    n = max(_versions(slot)) + 1
    stage, final = slot / f"v{n}.new", slot / f"v{n}"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir()
    (stage / "0").write_bytes(base64.b64decode(res["b0"]))
    (stage / "1").write_bytes(base64.b64decode(res["b1"]))
    shutil.copy2(vdir / "manifest", stage / "manifest")
    if (vdir / "blobs").is_file():  # newer larp builds (VODKA, LarpCity) keep the blob count; it does not change
        shutil.copy2(vdir / "blobs", stage / "blobs")
    stage.rename(final)
    res.pop("b0"), res.pop("b1")
    return {**res, "written": str(final), "backup": str(pre)}
