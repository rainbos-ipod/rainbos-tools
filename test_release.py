#!/usr/bin/env python3
"""Checks release.py without building anything: the guard on extension versions, the tag, the manifest, the
check of the folder a GitHub Release gets, and fetch_stock.py, the workflows' step that fetches Apple's firmware.

    python3 test_release.py
"""

import hashlib
import json
import shutil
import sys
import unittest
from dataclasses import replace
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from fetch_stock import fetch, source  # noqa: E402
from models import model  # noqa: E402
from release import check, check_assets, extension_folders, manifest, parse_tag, unbumped, write_assets  # noqa: E402

# Scratch space inside the repository's build folder, which git ignores.
SCRATCH = TOOLS / "build" / "test-release"
MANIFEST = "rainbos-4g-manifest.json"

LAST = {"custom-eq": {"version": "1.0", "sha256": "aa"}, "gapless": {"version": "1.2", "sha256": "bb"}}


class Guard(unittest.TestCase):
    def test_a_changed_rbx_with_the_same_version_is_refused_by_name(self):
        built = {**LAST, "custom-eq": {"version": "1.0", "sha256": "cc"}}
        (problem,) = unbumped(LAST, built)
        self.assertTrue(problem.startswith("custom-eq: its .rbx changed"), problem)

    def test_a_bumped_version_or_an_unchanged_rbx_is_allowed(self):
        self.assertEqual(unbumped(LAST, LAST), [])
        self.assertEqual(unbumped(LAST, {**LAST, "custom-eq": {"version": "1.1", "sha256": "cc"}}), [])
        self.assertEqual(unbumped(LAST, {**LAST, "gapless": {"version": "1.10", "sha256": "bb"}}), [])

    def test_a_version_that_goes_down_is_refused(self):
        (problem,) = unbumped(LAST, {**LAST, "gapless": {"version": "1.1", "sha256": "dd"}})
        self.assertIn("gapless: version 1.1 is older than 1.2", problem)

    def test_an_extension_new_since_the_last_release_or_no_record_at_all_is_allowed(self):
        self.assertEqual(unbumped(LAST, {**LAST, "quick-scroll": {"version": "1.0", "sha256": "ee"}}), [])
        self.assertEqual(unbumped({}, LAST), [])


class ExtensionJson(unittest.TestCase):
    FIELDS = {"display_name": "Custom EQ", "description": "Five bands.", "where": "Settings › Custom EQ"}

    def test_a_release_needs_a_major_minor_version(self):
        folder = Path("custom-eq")
        self.assertIsNone(check({**self.FIELDS, "version": "1.0"}, folder))
        for bad in (None, "1", "1.0.2", "v1.0", 1.0):
            with self.subTest(bad):
                manifest = {**self.FIELDS} if bad is None else {**self.FIELDS, "version": bad}
                self.assertIn("needs version", check(manifest, folder))


class Tag(unittest.TestCase):
    def test_a_tag_gives_the_full_version_and_the_one_about_shows(self):
        self.assertEqual(parse_tag("v0.2.0"), ("0.2.0", "0.2"))
        self.assertEqual(parse_tag("v1.10.3"), ("1.10.3", "1.10"))
        self.assertEqual(parse_tag("v10.0.1"), ("10.0.1", "10.0"))

    def test_a_tag_that_is_not_vX_Y_Z_or_too_wide_for_about_is_refused(self):
        for bad in ("0.2.0", "v0.2", "v0.2.0.1", "v0.2.0-rc1", "v01.2.0", "v1.02.0", "vx.y.z", "v1.100.0", "v10.10.0"):
            with self.subTest(bad), self.assertRaises(ValueError):
                parse_tag(bad)


CORE_PATCH = b'{"format": 1, "name": "RainbOS core", "stock_sha256": "5b5c", "writes": []}\n'
CARD = {"name": "RainbOS", "description": "Fixes."}


def release_folder(name):
    folder = SCRATCH / name
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "extensions").mkdir(parents=True)
    (folder / "rainbos-core.json").write_bytes(CORE_PATCH)
    (folder / "extensions" / "hello.rbx").write_bytes(b"RBX1")
    return folder


class FirmwareManifest(unittest.TestCase):
    def setUp(self):
        self.folder = release_folder("manifest")
        self.m = manifest("v0.2.0", self.folder, minimum_app="0.2.0", api="1.8", card=CARD)

    def test_it_names_the_version_the_oldest_app_the_target_and_the_api(self):
        m = self.m
        self.assertEqual(m["schema"], 1)
        self.assertEqual((m["version"], m["about"]), ("0.2.0", "RainbOS 0.2"))
        self.assertEqual(m["minimum_installer_version"], "0.2.0")
        self.assertEqual(m["api"], "1.8")
        self.assertEqual(m["core"], CARD)
        compat = m["compatibility"]
        self.assertEqual((compat["target"], compat["retailos"]), ("ipod-4g-mono", "3.1.1"))
        self.assertEqual(compat["apple_firmware"], "Firmware-4.3.1.1")
        self.assertEqual(len(compat["apple_firmware_sha256"]), 64)

    def test_the_mini_s_manifest_names_its_model_and_apples_firmware(self):
        m = model("ipod-mini-2g")
        compat = manifest("v0.1.0", self.folder, api="1.8", m=m)["compatibility"]
        self.assertEqual((m.manifest, compat["target"], compat["retailos"], compat["apple_firmware"]),
                         ("rainbos-mini-manifest.json", "ipod-mini-2g", "1.4.1", "Firmware-7.2.6.1"))

    def test_each_file_carries_its_size_and_sha256_and_no_extension_is_bundled(self):
        (core,) = self.m["components"].values()
        self.assertEqual(core["format"], "rainbos-core-patch-v1")
        self.assertEqual(core["files"], {"patch": {"name": "rainbos-core.json", "size": len(CORE_PATCH),
                                                   "sha256": hashlib.sha256(CORE_PATCH).hexdigest()}})
        self.assertNotIn("hello", json.dumps(self.m))

    def test_the_oldest_app_is_a_semver_version(self):
        for bad in ("0.2", "v0.2.0", ""):
            with self.subTest(bad), self.assertRaises(ValueError):
                manifest("v0.2.0", self.folder, minimum_app=bad, api="1.8", card=CARD)


class Assets(unittest.TestCase):
    def setUp(self):
        self.folder = release_folder("assets-from")
        self.assets = SCRATCH / "assets"
        write_assets(manifest("v0.2.0", self.folder, minimum_app="0.2.0", api="1.8", card=CARD),
                     self.folder, self.assets)

    def test_the_assets_are_the_manifest_and_the_files_it_lists_and_they_check(self):
        self.assertEqual(sorted(p.name for p in self.assets.iterdir()), sorted([MANIFEST, "rainbos-core.json"]))
        self.assertEqual(check_assets(self.assets), [])

    def test_a_changed_missing_or_extra_file_is_refused_by_name(self):
        (self.assets / "rainbos-core.json").write_bytes(CORE_PATCH + b" ")
        (self.assets / "Firmware-4.3.1.1").write_bytes(b"apple")
        problems = check_assets(self.assets)
        self.assertTrue(any("rainbos-core.json" in p and "SHA-256" in p for p in problems), problems)
        self.assertTrue(any("Firmware-4.3.1.1" in p and "not in the manifest" in p for p in problems), problems)
        (self.assets / "rainbos-core.json").unlink()
        self.assertTrue(any("rainbos-core.json" in p and "missing" in p for p in check_assets(self.assets)))


class FetchStock(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self.source = SCRATCH / "stock-source"
        self.source.write_bytes(b"not apple's firmware")
        self.sha = hashlib.sha256(b"not apple's firmware").hexdigest()
        self.out = SCRATCH / "stock" / "Firmware-4.3.1.1"
        if self.out.exists():
            self.out.unlink()

    def test_it_fetches_from_a_url_and_checks_the_sha256(self):
        fetch(self.source.as_uri(), self.out, self.sha)
        self.assertEqual(self.out.read_bytes(), b"not apple's firmware")

    def test_a_file_with_another_sha256_is_refused_and_not_kept(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            fetch(self.source.as_uri(), self.out, "0" * 64)
        self.assertFalse(self.out.exists())

    def test_without_a_url_it_copies_the_local_file_and_a_url_comes_first(self):
        self.assertIsNone(source())
        fetch(source(local=self.source), self.out, self.sha)
        self.assertEqual(self.out.read_bytes(), b"not apple's firmware")
        self.assertEqual(source("https://example.com/f", self.source), "https://example.com/f")


class Models(unittest.TestCase):
    def test_the_4g_mono_keeps_its_manifest_name_and_firmware(self):
        m = model("ipod-4g-mono")
        self.assertEqual((m.manifest, m.firmware, m.stock), (MANIFEST, "rainbos-4g", "Firmware-4.3.1.1"))
        self.assertEqual(model(), m)

    def test_another_model_s_release_has_its_own_manifest_name_and_target(self):
        # What the installer reads (ticket 0183): <firmware repository>-manifest.json, compatibility.target its id.
        made_up = replace(model(), id="made-up-ipod", firmware="rainbos-made-up", variable="RAINBOS_MADE_UP_FIRMWARE")
        self.assertEqual(made_up.manifest, "rainbos-made-up-manifest.json")
        folder = release_folder("made-up")
        m = manifest("v0.1.0", folder, minimum_app="0.2.0", api="1.8", card=CARD, m=made_up)
        self.assertEqual(m["compatibility"]["target"], "made-up-ipod")
        assets = SCRATCH / "made-up-assets"
        write_assets(m, folder, assets, made_up.manifest)
        self.assertEqual(sorted(p.name for p in assets.iterdir()), ["rainbos-core.json", made_up.manifest])
        self.assertEqual(check_assets(assets, made_up.manifest), [])
        self.assertEqual(check_assets(assets), [f"{MANIFEST} is missing"])

    def test_the_4g_colors_manifest_names_its_model_and_about_reads_rainbos(self):
        m = manifest("v0.1.0", release_folder("color"), api="1.8", m=model("ipod-4g-color"))
        self.assertEqual((m["version"], m["about"]), ("0.1.0", "RainbOS 0.1"))
        compat = m["compatibility"]
        self.assertEqual((compat["target"], compat["retailos"], compat["apple_firmware"]),
                         ("ipod-4g-color", "1.2.1", "Firmware-11.4.2.1"))
        self.assertEqual(model("ipod-4g-color").manifest, "rainbos-color-manifest.json")

    def test_a_release_builds_only_the_extensions_that_list_its_model(self):
        repo, extensions = SCRATCH / "models-firmware", SCRATCH / "models-extensions"
        for folder, models in ((repo / "extensions/hello", None), (extensions / "mono", ["ipod-4g-mono"]),
                               (extensions / "both", ["ipod-4g-mono", "ipod-4g-color"])):
            folder.mkdir(parents=True, exist_ok=True)
            listing = {"models": models} if models else {}
            (folder / "extension.json").write_text(json.dumps({"name": folder.name, **listing}))
        names = lambda model_id: [f.name for f in extension_folders(repo, extensions, model_id)]
        self.assertEqual(names("ipod-4g-mono"), ["both", "hello", "mono"])
        self.assertEqual(names("ipod-4g-color"), ["both", "hello"])

    def test_an_unknown_model_is_refused_by_name(self):
        with self.assertRaisesRegex(SystemExit, "ipod-4g-mono"):
            model("ipod-nano")


if __name__ == "__main__":
    unittest.main(verbosity=2)
