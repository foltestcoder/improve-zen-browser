#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Improve Zen Browser installs policies and bundled extensions on Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

ADDONS = {
    "ublock-origin": ("uBlock0@raymondhill.net",
                      "5ffd52b863d5a02a639423e90252f7a7f8866c5599e360970f4d1f69dfc4b74a"),
    "decentraleyes": ("jid1-BoFifL9Vbdl2zQ@jetpack",
                      "08e61692f6efa3cbaa786c87f47e3c0633ccc68b8bc36999ae2dc77545bacca0"),
    "istilldontcareaboutcookies": ("idcac-pub@guus.ninja",
                                   "42922f61cfc53e2103e492ddbe5736caf503d9dad4a88690efc4c64dac10d5c7"),
}

PREFS = {
    "browser.discovery.enabled": False,
    "browser.ping-centre.telemetry": False,
    "browser.newtabpage.activity-stream.telemetry": False,
    "browser.newtabpage.activity-stream.feeds.telemetry": False,
    "browser.newtabpage.activity-stream.feeds.section.topstories": False,
    "browser.urlbar.quicksuggest.enabled": False,
    "browser.urlbar.suggest.remotetab": False,
    "browser.urlbar.suggest.mdn": False,
    "browser.urlbar.suggest.addons": False,
    "browser.urlbar.suggest.weather": False,
    "browser.vpn_promo.enabled": False,
    "browser.ipProtection.enabled": False,
    "browser.tabs.firefox-view": False,
    "browser.contentblocking.report.hide_vpn_banner": True,
    "browser.crashReports.unsubmittedCheck.autoSubmit2": False,
    "extensions.getAddons.showPane": False,
    "extensions.getAddons.cache.enabled": False,
    "extensions.htmlaboutaddons.recommendations.enabled": False,
    "extensions.pocket.enabled": False,
    "signon.firefoxRelay.feature": "disabled",
}

def write(path, data, mode=0o644):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.fchmod(f.fileno(), mode)
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)

def configure(root, action):
    root = root.resolve()
    if not (root / "zen").is_file() or "Name=Zen" not in (root / "application.ini").read_text().splitlines():
        raise ValueError(f"No Zen installation found in {root}")
    folder = root / "distribution"
    target = folder / "policies.json"
    assets = folder / "improve-zen-browser"
    backup = assets / "original.json"
    stamp = assets / "installed.sha256"
    if any(p.is_symlink() for p in (folder, target, assets, backup, stamp)):
        raise ValueError("The policy path contains a symbolic link")
    original = target.read_bytes() if target.exists() else None
    mode = target.stat().st_mode & 0o777 if target.exists() else 0o644
    if assets.exists():
        if not stamp.exists() or original is None or hashlib.sha256(original).hexdigest() != stamp.read_text():
            raise ValueError(f"Policies changed or installation was interrupted. Check {assets}")
        if action == "restore":
            if backup.exists():
                write(target, backup.read_bytes(), mode)
                backup.unlink()
            elif (assets / "no-original").is_file():
                target.unlink()
                (assets / "no-original").unlink()
            else:
                raise ValueError("Policy backup missing")
            for slug in ADDONS:
                (assets / (slug + ".xpi")).unlink(missing_ok=True)
            stamp.unlink()
            assets.rmdir()
            print("Policies restored. Restart Zen to apply the changes.")
            return
    elif action == "restore":
        raise ValueError("No previous installation of Improve Zen Browser to restore")

    config = json.loads(original if original is not None else b"{}")
    policies = config.setdefault("policies", {})
    policies.update(DisableAccounts=True, DisableTelemetry=True, DisableFirefoxStudies=True,
                    DisableRemoteImprovements=True, DisableFeedbackCommands=True)
    policies.setdefault("FirefoxSuggest", {}).update(
        WebSuggestions=False, SponsoredSuggestions=False, OnlineEnabled=False, Locked=True)
    policies.setdefault("UserMessaging", {}).update(
        ExtensionRecommendations=False, FeatureRecommendations=False, UrlbarInterventions=False,
        SkipOnboarding=True, MoreFromMozilla=False, FirefoxLabs=False, Locked=True)
    policies.setdefault("FirefoxHome", {}).update(
        Weather=False, SponsoredTopSites=False, Stories=False, SponsoredStories=False, Locked=True)
    prefs = policies.setdefault("Preferences", {})
    for key, value in PREFS.items():
        prefs[key] = {"Value": value, "Status": "locked"}
    files = {}
    extensions = policies.setdefault("ExtensionSettings", {})
    for slug, (guid, digest) in ADDONS.items():
        path = assets / (slug + ".xpi")
        data = Path(__file__).resolve().with_name(path.name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"SHA-256 checksum mismatch for {path.name}")
        files[path] = data
        extensions.setdefault(guid, {}).update(installation_mode="normal_installed",
                                                install_url=path.as_uri())
    output = (json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode()
    if action == "preview":
        print(target)
        print(output.decode())
        return
    if not assets.exists():
        folder.mkdir(exist_ok=True, mode=0o755)
        assets.mkdir(mode=0o755)
        if original is None:
            write(assets / "no-original", b"", 0o600)
        else:
            write(backup, original, 0o600)
    for path, data in files.items():
        write(path, data)
    write(stamp, hashlib.sha256(output).hexdigest().encode())
    write(target, output, mode)
    print(f"Policies installed at {target}.\nRestart Zen and check about:policies and about:addons.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["preview", "install", "restore"], nargs="?", default="preview",
                        help="Preview changes (default), install policies and extensions, or restore previous policies")
    parser.add_argument("--zen-dir", type=Path, default=Path("/opt/zen-browser-bin"),
                        help="Directory containing zen and application.ini (default: %(default)s)")
    args = parser.parse_args()
    try:
        configure(args.zen_dir, args.action)
    except (OSError, ValueError, AttributeError, TypeError) as error:
        parser.error(str(error))
