"""GTA VI Save Manager - core logic (no UI, testable on its own).

Every VIctory / larp based PC runner uses the same layout:
    <data>\\7952987A\\saves\\<user>\\<container>\\SARCnnnn~<hash>\\vN\\{0,1,manifest}
    <data>\\7952987A\\storage\\...      (game settings; left alone unless asked)
This tool only copies files. It never decrypts or edits save contents.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

TITLE_ID = "7952987A"
APP_DIR = "GTA6SaveManager"
LANG = "zh"  # set by the UI: "zh" or "en"

_MSG = {
    "no_saves_dir": {"zh": "找不到存档目录：{p}", "en": "Save folder not found: {p}"},
    "no_saves_in_archive": {"zh": "这里面没有 GTA6 存档（找不到 saves 目录或 SARC 存档槽位）。",
                            "en": "No GTA VI saves found here (no saves folder or SARC slots)."},
    "zip_only": {"zh": "只支持 .zip 文件或文件夹。", "en": "Only .zip files or folders are supported."},
    "unsafe_path": {"zh": "压缩包里有不安全的路径：{p}", "en": "Archive contains an unsafe path: {p}"},
    "empty_slots": {"zh": "压缩包里的存档槽位是空的。", "en": "The save slots in this archive are empty."},
    "close_first": {"zh": "请先关闭游戏或模拟器：{p}", "en": "Close the game / emulator first: {p}"},
    "custom": {"zh": "自定义", "en": "Custom"},
}


def msg(key: str, **kw) -> str:
    return _MSG[key][LANG].format(**kw)


def display_path(p) -> str:
    """A path as shown to people: %LOCALAPPDATA% / %APPDATA% / %USERPROFILE% instead of the account folder,
    so a screenshot shared for help does not show the Windows user name."""
    s = str(p)
    for var in ("LOCALAPPDATA", "APPDATA", "USERPROFILE"):
        v = os.environ.get(var)
        if v and (s.lower() == v.lower() or s.lower().startswith(v.lower().rstrip("\\/") + "\\")):
            return f"%{var}%" + s[len(v.rstrip("\\/")):]
    return s


from catalog import (APPDATA_SKIP, HOMES, LAUNCHER_CONFIGS, LAUNCHER_EXES, PACKAGE_MARKERS,  # noqa: E402
                     RUNNER_EXES, XSEMU_RUNNERS, XSEMU_RUNNERS_DIRS)

EMULATOR_PROCESSES = [exe for exe, _ in RUNNER_EXES]

KINDS = ("manual", "auto", "preimport", "preskip")


def default_backup_root() -> Path:
    return Path.home() / "Documents" / APP_DIR


# ---------------------------------------------------------------- config

def config_path() -> Path:
    base = Path(os.environ.get("APPDATA", Path.home())) / APP_DIR
    base.mkdir(parents=True, exist_ok=True)
    return base / "config.json"


def load_config() -> dict:
    try:
        return json.loads(config_path().read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg: dict) -> None:
    config_path().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- runners

@dataclass
class Runner:
    key: str
    name_src: dict | str
    data_dir: Path
    custom: bool = False
    aliases: list = field(default_factory=list)

    @property
    def name(self) -> str:
        if isinstance(self.name_src, dict):
            return self.name_src[LANG]
        if self.custom:
            return f"{msg('custom')}: {display_path(self.data_dir)}"
        return self.name_src

    @property
    def short_name(self) -> str:
        return self.name.split(" / ")[0] if not self.custom else f"{msg('custom')}: {self.data_dir.parent.name}"

    @property
    def alias_names(self) -> list[str]:
        return [a[LANG] if isinstance(a, dict) else a for a in self.aliases]

    @property
    def title_dir(self) -> Path:
        return self.data_dir / TITLE_ID

    @property
    def saves_dir(self) -> Path:
        return self.title_dir / "saves"

    @property
    def storage_dir(self) -> Path:
        return self.title_dir / "storage"


def _norm(p: Path) -> str:
    try:
        return str(p.resolve()).lower()
    except OSError:
        return str(p).lower()


def normalize_data_dir(p: Path) -> Path:
    """Accept data, 7952987A or saves folders and return the data folder."""
    if p.name.lower() == "saves" and p.parent.name.upper() == TITLE_ID:
        return p.parent.parent
    if p.name.upper() == TITLE_ID:
        return p.parent
    return p


_SKIP_DIRS = {"windows", "$recycle.bin", "system volume information", "programdata", "recovery",
              "node_modules", ".git", "msocache", "perflogs", "$windows.~bt", "$winreagent", "appdata",
              "shader-replace", "cache", "windowsapps", "program files", "program files (x86)"}


def _expand(template: str) -> list[Path]:
    """Expand %VARS% and a "*" glob; nothing when a variable is not set."""
    p = os.path.expandvars(template)
    if "%" in p:
        return []
    if "*" in p:
        return [Path(x) for x in sorted(glob.glob(p))]
    return [Path(p)]


def home_candidates() -> list[tuple[str, dict | str, Path]]:
    """Every fixed data folder from the catalog (including environment overrides)."""
    out = []
    for key, name, paths, envs in HOMES:
        for var, sub in envs:
            val = os.environ.get(var)
            if val:
                for p in _expand(os.path.join(val, sub) if sub else val):
                    out.append((key, f"{name} [{var}]" if isinstance(name, str) else name, p))
        for t in paths:
            for p in _expand(t):
                if "*" in t:  # one folder per runner inside a launcher (XSEmu, AmericasLauncher)
                    rid = p.parent.name
                    label = XSEMU_RUNNERS.get(rid.lower(), rid) if key == "xsemu" else rid
                    out.append((f"{key}-{rid}".lower(), f"{name} · {label}", p))
                else:
                    out.append((key, name, p))
    return out


def guess_portable_name(data_dir: Path) -> str:
    """Name a data folder by the runner package around it (e.g. D:\\Vodka\\data -> "VODKA (D:\\Vodka)")."""
    pkg = data_dir.parent
    for base in (pkg, pkg / "bin", pkg.parent):
        try:
            names = {p.name.lower() for p in base.iterdir() if p.is_file()}
        except OSError:
            continue
        for marker, label in PACKAGE_MARKERS:
            if marker.lower() in names:
                return f"{label} ({display_path(pkg)})"
        for exe, label in RUNNER_EXES:
            if exe in names and exe != "game_scarlett_master.exe":
                return f"{label} ({display_path(pkg)})"
    return f"{pkg.name} ({display_path(pkg)})"


def _candidates_near(folder: Path) -> list[Path]:
    """data folders that might belong to a runner whose program lives in `folder`."""
    out = []
    for c in (folder, folder / "data", folder.parent / "data", folder / "game" / "data", folder / "app" / "data"):
        try:
            if (c / TITLE_ID).is_dir():
                out.append(c)
        except OSError:
            pass
    return out


def _processes() -> list[tuple[str, Path]]:
    """(lower-case name, program path) of every process this user can see. Windows only."""
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes
    psapi, k32 = ctypes.windll.psapi, ctypes.windll.kernel32
    arr = (wintypes.DWORD * 4096)()
    needed = wintypes.DWORD()
    if not psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(needed)):
        return []
    out = []
    buf = ctypes.create_unicode_buffer(1024)
    for pid in arr[: needed.value // ctypes.sizeof(wintypes.DWORD)]:
        if not pid:
            continue
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        try:
            size = wintypes.DWORD(1024)
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                p = Path(buf.value)
                out.append((p.name.lower(), p))
        finally:
            k32.CloseHandle(h)
    return out


_WINDIR = os.environ.get("WINDIR", r"C:\Windows").lower()


def _runner_processes(procs=None) -> list[tuple[str, Path, list[Path]]]:
    """Running processes that are a runner: a known program name, or any program with data\\7952987A beside it."""
    known = {exe for exe, _ in RUNNER_EXES}
    out = []
    for name, path in procs if procs is not None else _processes():
        if str(path).lower().startswith(_WINDIR) or name in LAUNCHER_EXES:
            continue
        near = _candidates_near(path.parent)
        if name in known or near:
            out.append((name, path, near))
    return out


def running_emulator_dirs(procs=None) -> list[Path]:
    """data folders next to running runners (catches portable installs of any fork)."""
    return [d for _, _, near in _runner_processes(procs) for d in near]


_PATH_RE = re.compile(r"[A-Za-z]:(?:\\\\|\\|/)[^\"\r\n<>|*?]*")


def _paths_in_file(f: Path) -> list[Path]:
    try:
        text = f.read_bytes()[: 4 << 20].decode("utf-8-sig", errors="ignore")
    except OSError:
        return []
    out = []
    for m in _PATH_RE.findall(text):
        s = m.replace("\\\\", "\\").strip().rstrip("\\/,;")
        if s:
            out.append(Path(s))
    return out


def launcher_dirs(procs=None) -> list[Path]:
    """data folders that launchers (AmericasLauncher, XSEmu, VILauncher, ViceLauncher, VODKA's) point to."""
    files: list[Path] = []
    for t in LAUNCHER_CONFIGS:
        files += [p for p in _expand(t) if p.is_file()]
    for name, path in procs if procs is not None else _processes():
        for rel in LAUNCHER_EXES.get(name, []):
            files += [p for p in _expand(str(path.parent / rel)) if p.is_file()]
    roots: dict[str, Path] = {}
    for f in files:
        for p in _paths_in_file(f):
            try:
                d = p if p.is_dir() else p.parent if p.parent.is_dir() and p.suffix else None
            except OSError:
                d = None
            if d is not None:
                roots.setdefault(_norm(d), d)
    found: list[Path] = []
    for r in roots.values():
        found += _candidates_near(r)
        try:  # a launcher's "runners" / "ports" folder: one package per child folder
            children = [c for c in r.iterdir() if c.is_dir()][:200]
        except OSError:
            children = []
        for c in children:
            found += _candidates_near(c) + _candidates_near(c / "bin")
    return found


def scan_disks(budget: float = 10.0) -> list[Path]:
    """Find every <folder>\\7952987A that holds saves: AppData homes of unknown forks, launcher folders,
    portable installs on any drive (a few levels deep, never a whole disk)."""
    import string
    home = Path.home()
    drives = [Path(f"{d}:\\") for d in string.ascii_uppercase if os.path.isdir(f"{d}:\\")]
    # (root, depth, skip-set)
    roots: list[tuple[Path, int, set]] = []
    for env in ("LOCALAPPDATA", "APPDATA"):
        if os.environ.get(env):
            roots.append((Path(os.environ[env]), 4, APPDATA_SKIP | _SKIP_DIRS))
    for sub in ("Desktop", "Downloads", "Documents", "Games"):
        roots.append((home / sub, 4, _SKIP_DIRS))
    for d in drives:
        for sub in ("Games", "XboxGames", "GTA6", "GTA VI"):
            roots.append((d / sub, 4, _SKIP_DIRS))
        roots.append((d, 3, _SKIP_DIRS))
    deadline = time.monotonic() + budget
    found: list[Path] = []
    visited: set[str] = set()

    def walk(p: Path, depth: int, skip: set):
        if time.monotonic() > deadline:
            return
        key = str(p).lower()
        if key in visited:
            return
        visited.add(key)
        try:
            entries = [e for e in os.scandir(p) if e.is_dir(follow_symlinks=False)]
        except OSError:
            return
        for e in entries:
            low = e.name.lower()
            if low == TITLE_ID.lower():
                found.append(p)
                continue
            if depth > 0 and low not in skip and not low.startswith((".", "$")):
                walk(Path(e.path), depth - 1, skip)

    try:
        found += launcher_dirs()
    except Exception:
        pass
    for r, depth, skip in roots:
        if r.is_dir():
            walk(r, depth, skip)
    out, seen = [], set()
    for p in found:
        k = _norm(p)
        has_data = (p / TITLE_ID / "saves").is_dir() or (p / TITLE_ID / "storage").is_dir()
        if has_data and k not in seen:
            seen.add(k)
            out.append(p)
    return out


def xsemu_runner_folders() -> list[Path]:
    """Runner folders XSEmu Launcher has installed (each keeps its saves in <folder>\\data)."""
    roots = [p for t in XSEMU_RUNNERS_DIRS for p in _expand(t)]
    if os.environ.get("XSEMU_RUNNERS_DIR"):
        roots.append(Path(os.environ["XSEMU_RUNNERS_DIR"]))
    out = []
    for root in roots:
        try:
            subs = sorted(d for d in root.iterdir() if d.is_dir())
        except OSError:
            continue
        for d in subs:
            if d.name.startswith("_") or d.name.lower() in ("xsemu", "xsemu-core"):
                continue
            if (d / "runner.json").is_file() or any(d.glob("*.exe")) or any(d.glob("*/*.exe")) or any(d.glob("*/*/*.exe")):
                out.append(d)
    return out


def empty_targets(existing: list[Runner]) -> list[Runner]:
    """Installed runners that have no saves yet, so a save can be carried into them:
    every runner XSEmu has installed, and each catalog home whose folder already exists."""
    have = {_norm(r.data_dir) for r in existing}
    out: list[Runner] = []

    def add(key, name, data: Path):
        k = _norm(data)
        if k not in have:
            have.add(k)
            out.append(Runner(key, name, data))

    for d in xsemu_runner_folders():
        add(f"xsemu-{d.name}".lower(), f"XSEmu · {XSEMU_RUNNERS.get(d.name.lower(), d.name)}", d / "data")
    for key, name, paths, _ in HOMES:
        for t in paths:
            if "*" in t:
                continue
            for p in _expand(t):
                if p.parent.is_dir():
                    add(key, name, p)
    return out


def target_from_folder(folder: Path) -> Path:
    """The data folder to write into when the player picks a folder by hand: accepts the data,
    7952987A or saves folder itself, or a runner's package folder (its data\\ is used)."""
    p = normalize_data_dir(folder)
    if (p / TITLE_ID).is_dir() or p.name.lower() == "data":
        return p
    if p.name.lower() == "bin":  # larp packages keep data\ beside bin\
        p = p.parent
    return p / "data"  # every runner keeps its saves in <its folder>\data


def detect_runners(custom_dirs: list[str] | None = None, found_dirs: list[str] | None = None,
                   check_processes: bool = True) -> list[Runner]:
    found: dict[str, Runner] = {}

    def add(key, name, path: Path, custom=False):
        try:
            if not (path / TITLE_ID).is_dir():
                return
        except OSError:
            return
        k = _norm(path)
        if k in found:
            if name != found[k].name_src and name not in found[k].aliases:
                found[k].aliases.append(name)
            return
        found[k] = Runner(key, name, path, custom)

    for key, name, path in home_candidates():
        add(key, name, path)
    portable = [Path(d) for d in found_dirs or []]
    if check_processes:
        portable = running_emulator_dirs() + portable
    for p in portable:
        add("portable-" + hashlib.sha1(_norm(p).encode()).hexdigest()[:8], guess_portable_name(p), p)
    for d in custom_dirs or []:
        p = normalize_data_dir(Path(d))
        add("custom-" + hashlib.sha1(_norm(p).encode()).hexdigest()[:8], "", p, custom=True)
    return list(found.values())


# ---------------------------------------------------------------- slots

@dataclass
class SaveSlot:
    name: str
    path: Path
    mtime: float
    size: int


def list_slots(saves_dir: Path) -> list[SaveSlot]:
    if not saves_dir.is_dir():
        return []
    slots = []
    for d in saves_dir.rglob("*"):
        if not d.is_dir():
            continue
        rel = d.relative_to(saves_dir).parts
        # containers are named with "~" (SARC0001~xxxx, Player~xxxx); take the outermost one
        if ("~" in rel[-1] and not any("~" in part for part in rel[:-1])
                and not rel[-1].lower().endswith((".new", ".gone"))):
            files = [f for f in d.rglob("*") if f.is_file()]
            if files:
                slots.append(SaveSlot(d.name, d, max(f.stat().st_mtime for f in files),
                                      sum(f.stat().st_size for f in files)))
    slots.sort(key=lambda s: s.mtime, reverse=True)
    return slots


def saves_fingerprint(saves_dir: Path) -> str:
    if not saves_dir.is_dir():
        return ""
    h = hashlib.sha1()
    for f in sorted(saves_dir.rglob("*")):
        if f.is_file():
            st = f.stat()
            h.update(f"{f.relative_to(saves_dir)}|{st.st_size}|{int(st.st_mtime)}\n".encode())
    return h.hexdigest()


def running_emulators() -> list[str]:
    """Programs that may be writing saves right now (known runners, or any program with data\\7952987A beside it)."""
    try:
        seen, names = set(), []
        for name, path, _ in _runner_processes():
            if name not in seen:
                seen.add(name)
                names.append(path.name)
        return names
    except Exception:
        return []


# ---------------------------------------------------------------- export

def _safe(s: str) -> str:
    return "".join(c if c.isalnum() or c in "-_. " else "_" for c in s).strip()[:60]


def export_saves(runner: Runner, dest_dir: Path, note: str = "", include_storage: bool = False,
                 kind: str = "manual") -> Path:
    """Zip saves (and optionally storage). Layout: saves/..., storage/..., gta6sm.json"""
    if not runner.saves_dir.is_dir():
        raise FileNotFoundError(msg("no_saves_dir", p=runner.saves_dir))
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = f"_{_safe(note)}" if _safe(note) else ""
    out = dest_dir / f"GTA6Save_{stamp}_{kind}{tag}.zip"
    i = 2
    while out.exists():
        out = dest_dir / f"GTA6Save_{stamp}_{kind}{tag}_{i}.zip"
        i += 1
    meta = {"tool": APP_DIR, "version": 2, "runner": runner.key, "runner_name": runner.name,
            "data_dir": str(runner.data_dir), "created": stamp, "kind": kind, "note": note,
            "slots": [s.name for s in list_slots(runner.saves_dir)], "include_storage": include_storage}
    tmp = out.with_suffix(".part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        roots = [("saves", runner.saves_dir)]
        if include_storage and runner.storage_dir.is_dir():
            roots.append(("storage", runner.storage_dir))
        for arc_root, src in roots:
            z.write(src, arc_root + "/")
            for f in sorted(src.rglob("*")):
                arc = f"{arc_root}/{f.relative_to(src).as_posix()}"
                z.write(f, arc + "/" if f.is_dir() else arc)
        z.writestr("gta6sm.json", json.dumps(meta, ensure_ascii=False, indent=2))
    tmp.replace(out)
    return out


def read_backup_meta(zip_path: Path) -> dict:
    try:
        with zipfile.ZipFile(zip_path) as z:
            if "gta6sm.json" in z.namelist():
                return json.loads(z.read("gta6sm.json").decode("utf-8"))
    except Exception:
        pass
    return {}


# ---------------------------------------------------------------- import

class ImportError_(Exception):
    pass


def _find_saves_root(extracted: Path) -> tuple[Path, Path | None]:
    """Find the saves folder (and optional storage) inside an extracted archive or folder.

    Handles this tool's zips, VIctory F1 EXPORT SAVE zips, zipped data / 7952987A folders,
    and archives that only contain SARC slot folders.
    """
    cands = sorted((p for p in extracted.rglob("*") if p.is_dir() and p.name.lower() == "saves"),
                   key=lambda p: len(p.parts))
    for c in cands:
        if any("~" in d.name for d in c.rglob("*") if d.is_dir()):
            storage = c.parent / "storage"
            return c, (storage if storage.is_dir() else None)
    sarcs = [p for p in extracted.rglob("*") if p.is_dir() and p.name.upper().startswith("SARC") and "~" in p.name]
    if sarcs:
        return min(sarcs, key=lambda p: len(p.parts)).parent, None
    raise ImportError_(msg("no_saves_in_archive"))


def _stage(src: Path, td: Path) -> Path:
    if src.is_dir():
        return src
    if not zipfile.is_zipfile(src):
        raise ImportError_(msg("zip_only"))
    root = td.resolve()
    with zipfile.ZipFile(src) as z:
        for m in z.infolist():
            target = (td / m.filename).resolve()
            if target != root and root not in target.parents:
                raise ImportError_(msg("unsafe_path", p=m.filename))
        z.extractall(td)
    return td


def inspect_archive(src: Path) -> dict:
    with tempfile.TemporaryDirectory() as td:
        saves, storage = _find_saves_root(_stage(src, Path(td)))
        return {"slots": [s.name for s in list_slots(saves)], "has_storage": storage is not None,
                "meta": read_backup_meta(src) if src.is_file() else {}}


DEFAULT_CONTAINER = Path("0009000000000001") / "00000000-0000-0000-0000-00007952987a"


def _target_container(saves_dir: Path) -> Path:
    slots = list_slots(saves_dir)
    sarc = [s for s in slots if s.name.upper().startswith("SARC")] or slots
    return sarc[0].path.parent if sarc else saves_dir / DEFAULT_CONTAINER


def import_saves(src: Path, runner: Runner, backup_dir: Path, mode: str = "replace",
                 include_storage: bool = False) -> tuple[Path | None, int]:
    """mode "replace": swap the whole saves folder (same as VIctory F1 IMPORT SAVE)
       mode "merge":   replace the slots the source has, keep the target's other slots
       Returns (automatic pre-import backup, number of slots imported).

    Every runner (larp, VODKA, Darner, VIctory...) loads the highest complete v<N> of a slot and
    deletes the older ones, so a slot is always replaced as a whole folder: copying an older v<N>
    next to a newer one would be thrown away by the game."""
    running = running_emulators()
    if running:
        raise ImportError_(msg("close_first", p=", ".join(running)))
    with tempfile.TemporaryDirectory() as td:
        saves_src, storage_src = _find_saves_root(_stage(src, Path(td)))
        n = len(list_slots(saves_src))
        if n == 0:
            raise ImportError_(msg("empty_slots"))
        pre = None
        if runner.saves_dir.is_dir() and any(runner.saves_dir.iterdir()):
            pre = export_saves(runner, backup_dir, include_storage=include_storage, kind="preimport")
        runner.title_dir.mkdir(parents=True, exist_ok=True)
        loose = [d for d in saves_src.iterdir() if d.is_dir() and "~" in d.name]
        if loose:
            # slot folders without the <user>\<container> levels: put them in the target's container
            container = _target_container(runner.saves_dir)
            container.mkdir(parents=True, exist_ok=True)
            if mode == "replace":  # drop old story slots only, keep Player~ / Settings~
                for old in container.iterdir():
                    if old.is_dir() and old.name.upper().startswith("SARC"):
                        shutil.rmtree(old)
            for d in loose:
                _replace_slot(d, container / d.name)
        elif mode == "replace":
            _copy_into(saves_src, runner.saves_dir, replace=True)
        else:
            for slot in list_slots(saves_src):
                _replace_slot(slot.path, runner.saves_dir / slot.path.relative_to(saves_src))
        if include_storage and storage_src is not None:
            _copy_into(storage_src, runner.storage_dir, replace=(mode == "replace"))
        return pre, n


# v<N>.new is a version still being written and X.gone one being thrown away: never carried over
_SKIP_SAVE_TEMP = shutil.ignore_patterns("*.new", "*.gone")


def _replace_slot(src: Path, dst: Path) -> None:
    """Put one slot (container folder) in place of the target's slot of the same name."""
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=_SKIP_SAVE_TEMP)


def _copy_into(src: Path, dst: Path, replace: bool) -> None:
    if replace and dst.exists():
        trash = dst.with_name(dst.name + f".old-{int(time.time())}")
        dst.rename(trash)
        try:
            shutil.copytree(src, dst, ignore=_SKIP_SAVE_TEMP)
        except Exception:
            shutil.rmtree(dst, ignore_errors=True)
            trash.rename(dst)
            raise
        shutil.rmtree(trash, ignore_errors=True)
    else:
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=_SKIP_SAVE_TEMP)


# ---------------------------------------------------------------- backups

_NAME_RE = re.compile(r"^GTA6Save_(\d{8}-\d{6})_(manual|auto|preimport|preskip)")


def backup_kind(p: Path, meta: dict | None = None) -> str:
    m = _NAME_RE.match(p.name)
    if m:
        return m.group(2)
    return (meta or {}).get("kind", "external") if (meta or {}).get("kind") in KINDS else "external"


def list_backups(backup_dir: Path) -> list[Path]:
    if not backup_dir.is_dir():
        return []
    return sorted(backup_dir.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)


def prune_auto_backups(backup_dir: Path, keep: int) -> int:
    autos = [p for p in list_backups(backup_dir) if backup_kind(p) == "auto"]
    removed = 0
    for p in autos[keep:]:
        try:
            p.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def runner_backup_dir(root: Path, runner: Runner) -> Path:
    return root / runner.key
