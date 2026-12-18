"""Self-contained tests: synthetic saves in a temporary folder, no game files and no real saves needed.

    py -3 -m unittest discover -s tests -v
"""
import json
import os
import shutil
import struct
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TMP = Path(tempfile.mkdtemp(prefix="gta6sm-test-"))
os.environ.update(LOCALAPPDATA=str(TMP / "Local"), APPDATA=str(TMP / "Roaming"), USERPROFILE=str(TMP / "User"))
for v in ("LARP_DATA_DIR", "VICTORY_DATA_DIR", "VICTORY_HOME", "DATA_DIR", "DARNER_DATA_DIR", "DARNER_HOME",
          "CLANCY_DATA_DIR", "JAXE_DATA_DIR", "XSEMU_RUNNERS_DIR", "LEONIDA_DATA_DIR", "KN_DATA_DIR", "LEILA_DATA_DIR",
          "VICTORYX_DATA_DIR"):
    os.environ.pop(v, None)

import core  # noqa: E402
import library  # noqa: E402

core.running_emulators = lambda: []
CONT = "0009000000000001/00000000-0000-0000-0000-00007952987a"


def header(kind=1, t=1_800_000_000, label="(Autosave) Test", slot="SARC0015", pct=12.5, body=b"payload"):
    """A blob 0 with the plain ASAV header fields the tools read (not a loadable save)."""
    b = bytearray(0x170)
    b[:4] = b"ASAV"
    struct.pack_into("<I", b, 8, kind)
    struct.pack_into("<I", b, 0x20, t)
    lab = label.encode("utf-16-le")[:0xfe]
    b[0x28:0x28 + len(lab)] = lab
    b[0x128:0x128 + len(slot)] = slot.encode()
    struct.pack_into("<f", b, 0x158, pct)
    return bytes(b) + body


def make_slot(data: Path, name: str, ver: int, blob0: bytes = None, blobs=False):
    d = data / "7952987A/saves" / CONT / name / f"v{ver}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "0").write_bytes(blob0 if blob0 is not None else header(slot=name.split("~")[0]))
    (d / "1").write_bytes(b"h" * 296)
    (d / "manifest").write_bytes(b"m")
    if blobs:
        (d / "blobs").write_bytes((2).to_bytes(4, "little"))
    return d


def fresh(name: str) -> Path:
    p = TMP / name
    shutil.rmtree(p, ignore_errors=True)
    p.mkdir(parents=True)
    return p


class Detection(unittest.TestCase):
    def test_homes_env_launchers_and_scan(self):
        la, ra = Path(os.environ["LOCALAPPDATA"]), Path(os.environ["APPDATA"])
        make_slot(la / "victory/data", "SARC0001~a", 1)
        make_slot(ra / "app.skuza.vodka/data", "SARC0002~b", 1)
        make_slot(la / "XSEmu/runners/clancy/data", "SARC0003~c", 1)
        make_slot(TMP / "ext/clancyhome/data", "SARC0004~d", 1)
        os.environ["CLANCY_DATA_DIR"] = str(TMP / "ext/clancyhome/data")
        try:
            keys = {r.key for r in core.detect_runners(check_processes=False)}
        finally:
            os.environ.pop("CLANCY_DATA_DIR")
        self.assertTrue({"victory", "vodka", "xsemu-clancy", "clancy"} <= keys, keys)
        # an unknown fork's AppData home and a folder recorded by AmericasLauncher are found by the scan
        make_slot(la / "SomeNewFork/data", "SARC0005~e", 1)
        picked = TMP / "ext/Picked CNF"
        make_slot(picked / "data", "SARC0006~f", 1)
        (la / "AmericasLauncher").mkdir(parents=True, exist_ok=True)
        (la / "AmericasLauncher/config.json").write_text(json.dumps({"CnfFolder": str(picked)}))
        found = {core._norm(p) for p in core.scan_disks(budget=5)}
        self.assertIn(core._norm(la / "SomeNewFork/data"), found)
        self.assertIn(core._norm(picked / "data"), found)

    def test_display_path_hides_the_account_folder(self):
        self.assertEqual(core.display_path(Path(os.environ["LOCALAPPDATA"]) / "victory" / "data"), r"%LOCALAPPDATA%\victory\data")
        self.assertEqual(core.display_path(r"D:\Vodka\data"), r"D:\Vodka\data")
        self.assertFalse(core.display_path(os.environ["LOCALAPPDATA"] + "x\\y").startswith("%LOCALAPPDATA%"))


class ImportExport(unittest.TestCase):
    def test_export_replace_merge(self):
        base = fresh("ie")
        src = core.Runner("larp", "LarpCity", base / "larp/data")
        dst = core.Runner("vodka", "VODKA", base / "vodka/data")
        make_slot(src.data_dir, "SARC0015~x", 36, header(label="old"))
        (src.saves_dir / CONT / "SARC0015~x/v37.new").mkdir()          # half-written: never carried over
        make_slot(dst.data_dir, "SARC0015~x", 347, header(label="new"), blobs=True)
        make_slot(dst.data_dir, "SARC0002~k", 5)
        z = core.export_saves(src, base / "bk", note="ch1")
        self.assertEqual(core.read_backup_meta(z)["note"], "ch1")
        # merge: the slot is replaced whole, so the game cannot keep the newer v347 and throw ours away
        core.import_saves(z, dst, base / "bk", mode="merge")
        s15 = dst.saves_dir / CONT / "SARC0015~x"
        self.assertEqual(sorted(p.name for p in s15.iterdir()), ["v36"])
        self.assertTrue((dst.saves_dir / CONT / "SARC0002~k/v5/0").is_file())
        # replace: the whole saves folder becomes the archive's
        core.import_saves(z, dst, base / "bk", mode="replace")
        self.assertEqual([s.name for s in core.list_slots(dst.saves_dir)], ["SARC0015~x"])

    def test_loose_slots_and_bad_archives(self):
        base = fresh("loose")
        dst = core.Runner("vodka", "VODKA", base / "vodka/data")
        (dst.title_dir).mkdir(parents=True)
        z = base / "loose.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("MySave/SARC0009~f/v3/0", header())
            f.writestr("MySave/SARC0009~f/v3/1", b"y")
        core.import_saves(z, dst, base / "bk")
        self.assertTrue((dst.saves_dir / CONT / "SARC0009~f/v3/0").is_file())
        bad = base / "bad.zip"
        with zipfile.ZipFile(bad, "w") as f:
            f.writestr("readme.txt", "hi")
        with self.assertRaises(core.ImportError_):
            core.import_saves(bad, dst, base / "bk")
        slip = base / "slip.zip"
        with zipfile.ZipFile(slip, "w") as f:
            f.writestr("../../evil/SARC1~x/0", "x")
        with self.assertRaises(core.ImportError_):
            core.inspect_archive(slip)

    def test_transfer_into_an_installed_runner_without_saves(self):
        base = fresh("tr")
        la = Path(os.environ["LOCALAPPDATA"])
        rd = la / "XSEmu/runners/vodka-tr"
        (rd / "app").mkdir(parents=True)
        (rd / "runner.json").write_text("{}")
        src = core.Runner("vodka", "VODKA", base / "Vodka/data")
        make_slot(src.data_dir, "SARC0015~x", 846, blobs=True)
        targets = {t.key: t for t in core.empty_targets([src])}
        self.assertIn("xsemu-vodka-tr", targets)
        core.import_saves(src.title_dir, targets["xsemu-vodka-tr"], base / "bk")
        self.assertTrue((rd / "data/7952987A/saves" / CONT / "SARC0015~x/v846/blobs").is_file())
        self.assertEqual(core.target_from_folder(rd), rd / "data")


class Library(unittest.TestCase):
    def test_add_note_replace_archive(self):
        base = fresh("lib")
        store = base / "store"
        vod = core.Runner("vodka", "VODKA (D:\\Vodka)", base / "vodka/data")
        larp = core.Runner("larp", "LarpCity", base / "larp/data")
        make_slot(vod.data_dir, "SARC0015~x", 846, header(t=1_800_000_900, label="(Autosave) Late", pct=53.4), blobs=True)
        make_slot(vod.data_dir, "Player~p", 18, header(kind=3, slot="Player"))
        make_slot(larp.data_dir, "SARC0015~x", 36, header(t=1_800_000_100, label="(Autosave) Early", pct=6.9))
        h = library.read_header(vod.saves_dir / CONT / "SARC0015~x/v846")
        self.assertEqual((h["kind"], h["label"], h["slot"], round(h["completion"], 1)), (1, "(Autosave) Late", "SARC0015", 53.4))
        self.assertEqual([s["container"] for s in library.story_slots(vod.saves_dir)], ["SARC0015~x"])  # Player is not a story save
        library.add_from_runner(store, vod, ["SARC0015~x"], "late")
        early = library.add_from_runner(store, larp, ["SARC0015~x"], "")[0]
        library.set_note(early, "chapter 1")
        lib = library.list_library(store)
        self.assertEqual([e["note"] for e in lib], ["late", "chapter 1"])     # newest save first
        self.assertTrue(library.is_autosave(lib[0]))
        # put the early save into VODKA: written as the slot's next version, other containers untouched
        res = library.replace_into(early, vod, base / "bk")
        self.assertEqual(Path(res["written"][0]).name, "v847")
        self.assertEqual((Path(res["written"][0]) / "0").read_bytes(), (larp.saves_dir / CONT / "SARC0015~x/v36/0").read_bytes())
        self.assertEqual(library.story_slots(vod.saves_dir)[0]["label"], "(Autosave) Early")
        self.assertTrue((vod.saves_dir / CONT / "Player~p/v18/0").is_file())
        self.assertIsNotNone(res["backup"])
        # any backup / downloaded zip can be added
        got = library.add_from_archive(store, core.export_saves(larp, base / "bk2"), "downloaded")
        self.assertEqual(len(got), 1)
        self.assertEqual(len(library.list_library(store)), 3)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
