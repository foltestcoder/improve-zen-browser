# SPDX-License-Identifier: GPL-3.0-only
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("zen", Path(__file__).with_name("improve-zen-browser.py"))
zen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zen)


class Installation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "Zen Browser"
        self.root.mkdir()
        (self.root / "zen").touch()
        (self.root / "application.ini").write_text("[App]\nName=Zen\n")
        self.target = self.root / "distribution/policies.json"
        self.assets = self.target.parent / "improve-zen-browser"

    def run_action(self, action, preset="balanced"):
        with contextlib.redirect_stdout(io.StringIO()):
            zen.configure(self.root, action, zen.PRESETS[preset])

    def policies(self):
        return json.loads(self.target.read_bytes())["policies"]

    def test_preview(self):
        self.run_action("preview")
        self.assertFalse(self.target.parent.exists())

    def test_switch_and_restore(self):
        self.target.parent.mkdir()
        old = b'{"policies":{"DisableAppUpdate":true,"Preferences":{"browser.test":true}}}\n'
        self.target.write_bytes(old)
        self.run_action("install", "strict")
        self.assertFalse(self.policies()["Preferences"]["media.peerconnection.enabled"]["Value"])
        self.assertEqual(self.policies()["EnableTrackingProtection"]["Category"], "strict")
        self.run_action("install")
        self.assertNotIn("media.peerconnection.enabled", self.policies()["Preferences"])
        self.assertEqual(self.policies()["AIControls"]["Translations"]["Value"], "available")
        self.run_action("check")
        self.assertEqual(len(self.policies()["ExtensionSettings"]), 4)
        self.run_action("install", "minimal")
        self.assertNotIn("AIControls", self.policies())
        self.assertNotIn("ExtensionSettings", self.policies())
        self.assertTrue(self.policies()["DisableAppUpdate"])
        self.assertTrue(self.policies()["Preferences"]["browser.test"])
        self.assertFalse(list(self.assets.glob("*.xpi")))
        self.run_action("restore")
        self.assertEqual(self.target.read_bytes(), old)

    def test_no_original(self):
        self.run_action("install")
        self.run_action("install")
        self.run_action("restore")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.assets.exists())

    def test_custom(self):
        output, files = zen.build(None, self.assets, {"ublock-origin", "search"})
        policies = json.loads(output)["policies"]
        self.assertEqual(len(files), 1)
        self.assertNotIn("DisableAccounts", policies)
        self.assertFalse(policies["Preferences"]["browser.search.suggest.enabled"]["Value"])

    def test_external_change(self):
        self.run_action("install")
        self.target.write_bytes(b"{}")
        for action in ("install", "restore", "check"):
            with self.assertRaises(ValueError):
                self.run_action(action)
        self.assertEqual(self.target.read_bytes(), b"{}")

    def test_damaged_xpi(self):
        self.run_action("install")
        (self.assets / "ublock-origin.xpi").write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            self.run_action("check")
        self.run_action("install")
        self.run_action("check")

    def test_invalid_bundle(self):
        with patch.dict(zen.ADDONS["ublock-origin"], sha256="bad"):
            with self.assertRaises(ValueError):
                self.run_action("install")
        self.assertFalse(self.assets.exists())

    def test_rollback(self):
        self.run_action("install", "minimal")
        original_write = zen.write

        def fail_target(path, data, mode):
            if path == self.target:
                raise OSError("test failure")
            original_write(path, data, mode)

        with patch.object(zen, "write", fail_target), self.assertRaises(OSError):
            self.run_action("install")
        self.run_action("check", "minimal")
        self.assertFalse(list(self.assets.glob("*.xpi")))

    def test_profiles(self):
        (self.root / "prefs.js").touch()
        css = self.root / "chrome/userChrome.css"
        css.parent.mkdir()
        css.write_bytes(b"/* personal CSS */\r\n")
        with patch.object(zen, "elevated", return_value=False):
            zen.style(self.root)
            zen.style(self.root)
            self.assertEqual(css.read_bytes().count(b"Improve Zen Browser begin"), 1)
            zen.style(self.root, True)
        self.assertEqual(css.read_bytes(), b"/* personal CSS */\r\n")

    def test_legacy_style_upgrade(self):
        (self.root / "prefs.js").touch()
        css = self.root / "chrome/userContent.css"
        with patch.object(zen, "elevated", return_value=False):
            zen.style(self.root)
            current = css.read_bytes()
            self.assertIn(b'groupid="accountDisabled"', current)
            legacy = current.replace(zen.ACCOUNT_RULE.encode(), zen.LEGACY_ACCOUNT_RULE.encode())
            css.write_bytes(b"/* personal CSS */" + legacy)
            zen.style(self.root)
            self.assertEqual(css.read_bytes(), b"/* personal CSS */" + current)
            zen.style(self.root, True)
            self.assertEqual(css.read_bytes(), b"/* personal CSS */")

    def test_platform_layouts(self):
        self.assertEqual(zen.detect(self.root), self.root.resolve())
        (self.root / "zen").rename(self.root / "zen.exe")
        self.assertEqual(zen.detect(self.root), self.root.resolve())
        app = self.root / "Zen.app"
        resources = app / "Contents/Resources"
        resources.mkdir(parents=True)
        (app / "Contents/MacOS").mkdir()
        (app / "Contents/MacOS/zen").touch()
        (resources / "application.ini").write_text("Name=Zen\n")
        self.assertEqual(zen.detect(app), resources.resolve())

    def test_menu(self):
        with patch("builtins.input", side_effect=["s", "7", "i", "y"]), contextlib.redirect_stdout(io.StringIO()):
            zen.menu(self.root)
        self.assertNotIn("media.peerconnection.enabled", self.policies()["Preferences"])
        self.assertIn("EnableTrackingProtection", self.policies())

    def test_badger(self):
        slug = "privacy-badger17"
        for preset in ("balanced", "strict"):
            self.assertIn(slug, zen.PRESETS[preset])
        self.assertNotIn(slug, zen.PRESETS["minimal"])
        config, files = zen.build(None, self.assets, {slug})
        self.assertEqual(list(files), [self.assets / "privacy-badger17.xpi"])
        self.assertEqual(list(json.loads(config)["policies"]["ExtensionSettings"]),
                         ["jid1-MnnxcxisBPnSXQ@jetpack"])

    def test_youtube_independent(self):
        (self.root / "prefs.js").touch()
        css = self.root / "chrome/userContent.css"
        css.parent.mkdir()
        original = b"/* existing */\r\n"
        css.write_bytes(original)
        with patch.object(zen, "elevated", return_value=False), contextlib.redirect_stdout(io.StringIO()):
            zen.style(self.root, youtube=True)
            zen.style(self.root, youtube=True)
            self.assertFalse((css.parent / "userChrome.css").exists())
            self.assertEqual(css.read_bytes().count(b'domain("youtube.com")'), 1)
            zen.style(self.root)
            zen.style(self.root, True, youtube=True)
            self.assertIn(zen.CONTENT.encode(), css.read_bytes())
            self.assertNotIn(zen.YOUTUBE.encode(), css.read_bytes())
            zen.style(self.root, True)
            self.assertEqual(css.read_bytes(), original)

    def test_youtube_menu_and_edited_block(self):
        (self.root / "prefs.js").touch()
        css = self.root / "chrome/userContent.css"
        with patch.object(zen, "elevated", return_value=False), contextlib.redirect_stdout(io.StringIO()):
            with patch("builtins.input", side_effect=["y", "1", "", "q"]):
                zen.menu(self.root, self.root)
            self.assertFalse(self.target.exists())
            self.assertIn(zen.YOUTUBE.encode(), css.read_bytes())
            changed = css.read_bytes().replace(b"120px", b"95px")
            css.write_bytes(changed)
            with self.assertRaises(ValueError):
                zen.style(self.root, True, youtube=True)
            self.assertEqual(css.read_bytes(), changed)

    def test_speedup_opt_in(self):
        for preset in zen.PRESETS.values():
            self.assertNotIn("youtube-speedup", preset)
        with patch("builtins.input", side_effect=["12", "i", "y"]), contextlib.redirect_stdout(io.StringIO()):
            zen.menu(self.root)
        ident = zen.ADDONS["fluid-for-youtube"]["id"]
        self.assertIn(ident, self.policies()["ExtensionSettings"])
        self.assertTrue((self.assets / "fluid-for-youtube.xpi").is_file())
        self.run_action("install", "strict")
        self.assertNotIn(ident, self.policies()["ExtensionSettings"])
        self.assertFalse((self.assets / "fluid-for-youtube.xpi").exists())

    def test_speedup_standalone(self):
        result, packages = zen.build(None, self.assets, {"youtube-speedup"})
        self.assertEqual(list(packages), [self.assets / "fluid-for-youtube.xpi"])
        self.assertEqual(list(json.loads(result)["policies"]), ["ExtensionSettings"])
