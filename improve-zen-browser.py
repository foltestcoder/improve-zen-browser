#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Improve Zen Browser installs policies and bundled extensions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import shutil
import sys

HERE = Path(__file__).resolve().parent
ADDONS = json.loads((HERE / "addons.json").read_text())
DEFAULT_ADDONS = {"ublock-origin", "decentraleyes", "istilldontcareaboutcookies", "privacy-badger17"}
if set(ADDONS) != DEFAULT_ADDONS | {"fluid-for-youtube"}:
    raise ValueError("Unexpected extension list in addons.json")
VERSION = "1.1.0"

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

FEATURES = {
    "mozilla": "Disable accounts, Sync, telemetry, studies and promotions",
    "ai": "Block built-in AI features except page translation",
    "translations": "Block page translation too",
    "prefetch": "Disable DNS prefetch, speculative connections and link prefetch",
    "tracking": "Use strict tracking protection (may break sites)",
    "search": "Disable remote search suggestions",
    "webrtc": "Disable WebRTC (breaks browser calls and some screen sharing)",
    "ublock-origin": "Install uBlock Origin",
    "decentraleyes": "Install Decentraleyes",
    "istilldontcareaboutcookies": "Install I still don't care about cookies",
    "privacy-badger17": "Install Privacy Badger (EFF)",
    "youtube-speedup": "YouTube speedup via Fluid (H.264 may limit resolution)",
}
PRESETS = {
    "minimal": {"mozilla"},
    "balanced": {"mozilla", "ai", "prefetch", *DEFAULT_ADDONS},
    "strict": set(FEATURES) - {"youtube-speedup"},
}
NETWORK = {
    "prefetch": {"network.dns.disablePrefetch": True,
                 "network.dns.disablePrefetchFromHTTPS": True,
                 "network.prefetch-next": False,
                 "network.predictor.enabled": False,
                 "network.http.speculative-parallel-limit": 0,
                 "browser.urlbar.speculativeConnect.enabled": False},
    "search": {"browser.search.suggest.enabled": False,
               "browser.urlbar.suggest.searches": False},
    "webrtc": {"media.peerconnection.enabled": False},
}


def valid(root):
    ini = root / "application.ini"
    binaries = (root / "zen", root / "zen-bin", root / "zen.exe",
                root.parent / "MacOS" / "zen")
    return (any(p.is_file() for p in binaries) and ini.is_file()
            and "Name=Zen" in ini.read_text(encoding="utf-8").splitlines())


def detect(explicit=None):
    if explicit:
        root = explicit.expanduser().resolve()
        if root.suffix.lower() == ".app":
            root = root / "Contents" / "Resources"
        if valid(root):
            return root
        raise ValueError(f"No Zen installation found in {root}")
    home = Path.home()
    if sys.platform == "win32":
        candidates = [Path(os.environ[key]) / sub for key in
                      ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if key in os.environ
                      for sub in ("Zen Browser", "Zen", "Programs/Zen Browser", "Programs/Zen")]
    elif sys.platform == "darwin":
        candidates = [parent / app / "Contents/Resources" for parent in
                      (Path("/Applications"), home / "Applications")
                      for app in ("Zen.app", "Zen Browser.app")]
    else:
        candidates = [Path(p) for p in ("/opt/zen-browser-bin", "/opt/zen-browser",
                      "/opt/zen", "/usr/lib/zen-browser", "/usr/lib/zen", "/usr/local/lib/zen")]
        if not elevated():
            candidates.extend([home / ".local/opt/zen", home / "zen"])
            for name in ("zen", "zen-browser"):
                exe = shutil.which(name)
                if exe:
                    candidates.append(Path(exe).resolve().parent)
    matches = sorted({p.resolve() for p in candidates if valid(p)})
    if len(matches) != 1:
        raise ValueError("Specify --zen-dir. Installations found: " +
                         (", ".join(map(str, matches)) or "none"))
    return matches[0]


def elevated():
    return hasattr(os, "geteuid") and os.geteuid() == 0


def build(original, assets, selected):
    config = json.loads(original if original is not None else b"{}")
    policies = config.setdefault("policies", {})
    prefs = {}
    if "mozilla" in selected:
        policies.update(DisableAccounts=True, DisableTelemetry=True, DisableFirefoxStudies=True,
                        DisableRemoteImprovements=True, DisableFeedbackCommands=True)
        policies.setdefault("FirefoxSuggest", {}).update(
            WebSuggestions=False, SponsoredSuggestions=False, OnlineEnabled=False, Locked=True)
        policies.setdefault("UserMessaging", {}).update(
            ExtensionRecommendations=False, FeatureRecommendations=False, UrlbarInterventions=False,
            SkipOnboarding=True, MoreFromMozilla=False, FirefoxLabs=False, Locked=True)
        policies.setdefault("FirefoxHome", {}).update(
            Weather=False, SponsoredTopSites=False, Stories=False, SponsoredStories=False, Locked=True)
        prefs.update(PREFS)
        prefs["datareporting.policy.dataSubmissionEnabled"] = False
        prefs["browser.newtabpage.activity-stream.showSponsored"] = False
        prefs["browser.newtabpage.activity-stream.showSponsoredTopSites"] = False
    block = {"Value": "blocked", "Locked": True}
    if "ai" in selected:
        ai = policies.setdefault("AIControls", {})
        for item in ["Default", *ai]:
            if item != "Translations":
                ai[item] = block
        if "translations" not in selected:
            ai.setdefault("Translations", {"Value": "available", "Locked": False})
    if "translations" in selected:
        policies.setdefault("AIControls", {})["Translations"] = block
    if "tracking" in selected:
        policies.setdefault("EnableTrackingProtection", {}).update(Category="strict", Locked=True)
    for name in sorted(selected):
        prefs.update(NETWORK.get(name, {}))
    for key, value in prefs.items():
        policies.setdefault("Preferences", {})[key] = {"Value": value, "Status": "locked"}
    files = {}
    for slug, addon in ADDONS.items():
        feature = "youtube-speedup" if slug == "fluid-for-youtube" else slug
        if feature not in selected:
            continue
        path = assets / (slug + ".xpi")
        data = (HERE / path.name).read_bytes()
        if hashlib.sha256(data).hexdigest() != addon["sha256"]:
            raise ValueError(f"SHA-256 checksum mismatch for {path.name}")
        files[path] = data
        policies.setdefault("ExtensionSettings", {}).setdefault(addon["id"], {}).update(
            installation_mode="normal_installed", install_url=path.as_uri())
    return (json.dumps(config, indent=2, sort_keys=True) + "\n").encode(), files


def write(path, data, mode=0o644):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_bytes(data)
        temp.chmod(mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read(path):
    if path.is_symlink():
        raise ValueError(f"Refusing symbolic link: {path}")
    return path.read_bytes() if path.exists() else None


def commit(changes):
    # Snapshot all affected paths before making any change.
    before = {p: (read(p), p.stat().st_mode & 0o777 if p.exists() else mode)
              for p, (_, mode) in changes.items()}
    done = []
    try:
        for path, (data, mode) in changes.items():
            if before[path][0] == data:
                continue
            if data is None:
                path.unlink()
            else:
                write(path, data, mode)
            done.append(path)
    except BaseException:
        for path in reversed(done):
            data, mode = before[path]
            if data is None:
                path.unlink(missing_ok=True)
            else:
                write(path, data, mode)
        raise


def configure(root, action, selected):
    folder = root / "distribution"
    target = folder / "policies.json"
    assets = folder / "improve-zen-browser"
    backup = assets / "original.json"
    marker = assets / "no-original"
    stamp = assets / "installed.sha256"
    if folder.is_symlink() or assets.is_symlink():
        raise ValueError("The policy path contains a symbolic link")
    current = read(target)
    mode = target.stat().st_mode & 0o777 if current is not None else 0o644
    original = current
    installed = assets.exists()
    changes = {}
    if installed:
        if current is None or hashlib.sha256(current).hexdigest().encode() != read(stamp):
            raise ValueError(f"Policies changed or installation was interrupted. Check {assets}")
        original = read(backup)
        if (original is None) == (read(marker) is None):
            raise ValueError("Missing or ambiguous policy backup")
    if not selected and action != "restore":
        raise ValueError("Select at least one feature or use restore")
    if action == "restore":
        if not installed:
            raise ValueError("No previous installation to restore")
        changes[target] = (original, mode)
        for path in [backup, marker, stamp, *(assets / (s + ".xpi") for s in ADDONS)]:
            changes[path] = (None, 0o600)
        commit(changes)
        if not any(assets.iterdir()):
            assets.rmdir()
        print("Policies restored. Restart Zen to apply the changes.")
        return

    output, files = build(original, assets, selected)
    if action == "preview":
        print(target)
        print(output.decode())
        return
    if action == "check":
        if not installed or json.loads(current) != json.loads(output):
            raise ValueError("Installed policies do not match the requested configuration")
        for path, data in files.items():
            if read(path) != data:
                raise ValueError(f"Missing or modified extension: {path.name}")
        print(f"Policies and {len(files)} extension packages verified at {root}")
        return
    if not installed:
        changes[backup if original is not None else marker] = (original or b"", 0o600)
    for slug in ADDONS:
        path = assets / (slug + ".xpi")
        changes[path] = (files.get(path), 0o644)
    changes[stamp] = (hashlib.sha256(output).hexdigest().encode(), 0o644)
    changes[target] = (output, mode)
    folder.mkdir(exist_ok=True, mode=0o755)
    try:
        if not installed:
            assets.mkdir(mode=0o755)
        commit(changes)
    except BaseException:
        if not installed and assets.is_dir() and not any(assets.iterdir()):
            assets.rmdir()
        raise
    if "youtube-speedup" in selected:
        print("Fluid for YouTube prefers H.264. Disable codec filtering in its popup if needed.")
    print(f"Policies installed at {target}.\nRestart Zen and check about:policies and about:addons.")


CHROME = """#appMenu-fxa-sign-in-promo, #appMenu-fxa-signed-out-row,
#PanelUI-fxa-menu-sync-status-off-card, #PanelUI-fxa-menu-get-firefox-mobile,
#PanelUI-fxa-menu-monitor-button, #context-sendlinktodevice, #context-sendpagetodevice,
#context-sep-sendlinktodevice, #context-sep-sendpagetodevice,
[data-l10n-id="sidebar-menu-synced-tabs"] { display: none !important; }"""
LEGACY_ACCOUNT_RULE = "  #category-sync, #category-more-from-mozilla { display: none !important; }"
ACCOUNT_RULE = """  #category-more-from-mozilla, setting-group[groupid="accountDisabled"],
  moz-page-header:has(~ setting-group[groupid="accountDisabled"]) { display: none !important; }"""
CONTENT = """@-moz-document url-prefix("about:preferences"), url-prefix("about:settings") {
%s
}
@-moz-document url("about:newtab"), url("about:home") {
  .logo-and-wordmark, .body-wrapper .top-stories, .weather, .ds-outer-wrapper,
  .sponsored, .personalizeButtonWrapper { display: none !important; }
  body { background: light-dark(#f4f6f7, #171a20) !important; }
}""" % ACCOUNT_RULE


YOUTUBE = """@-moz-document domain("youtube.com") {
  #cinematics, #cinematics-container, ytd-watch-flexy #ambient-light {
    display: none !important;
  }
  ytd-thumbnail, ytd-thumbnail img, yt-thumbnail-view-model img,
  ytd-rich-grid-media #thumbnail, ytd-moving-thumbnail-renderer {
    transition: none !important;
    animation: none !important;
  }
  ytd-comments ytd-comment-thread-renderer {
    content-visibility: auto !important;
    contain-intrinsic-block-size: auto 120px !important;
  }
}"""


def style(profile, remove=False, *, youtube=False):
    if elevated():
        raise ValueError("Run profile styling as the profile owner without sudo")
    if not profile or not (profile / "prefs.js").is_file():
        raise ValueError("Use --profile with an existing Zen profile directory")
    chrome = profile / "chrome"
    if chrome.is_symlink():
        raise ValueError("Refusing a linked chrome directory")
    changes = {}
    label = "Improve Zen YouTube" if youtube else "Improve Zen Browser"
    styles = [("userContent.css", YOUTUBE)] if youtube else [
        ("userChrome.css", CHROME), ("userContent.css", CONTENT)]
    for name, rules in styles:
        path = chrome / name
        old = read(path)
        data = old or b""
        begin = f"/* {label} begin */".encode()
        end = f"/* {label} end */".encode()
        block = b"\n" + begin + b"\n" + rules.encode() + b"\n" + end + b"\n"
        if not youtube and name == "userContent.css":
            legacy = block.replace(ACCOUNT_RULE.encode(), LEGACY_ACCOUNT_RULE.encode())
            data = data.replace(legacy, block)
        if begin in data or end in data:
            if data.count(begin) != 1 or data.count(end) != 1 or block not in data:
                raise ValueError(f"Edited style block in {path}. Review it manually.")
            if remove:
                data = data.replace(block, b"")
        elif remove:
            continue
        else:
            data += block
        changes[path] = (data or None, path.stat().st_mode & 0o777 if old is not None else 0o600)
    if not remove:
        chrome.mkdir(exist_ok=True)
    commit(changes)
    print("Style blocks removed." if remove else
          "Styles added. Restart Zen. If needed, enable toolkit.legacyUserProfileCustomizations.stylesheets in about:config.")


def refresh():
    import io
    import urllib.request
    import zipfile
    if elevated():
        raise ValueError("Update the bundle without sudo")
    changes = {}
    updated = {}
    for slug, addon in ADDONS.items():
        url = f"https://addons.mozilla.org/api/v5/addons/addon/{slug}/"
        with urllib.request.urlopen(url, timeout=30) as response:
            meta = json.load(response)
        version = meta["current_version"]
        file = version["file"]
        if meta["guid"] != addon["id"] or not file["url"].startswith(
                "https://addons.mozilla.org/firefox/downloads/file/"):
            raise ValueError(f"Unexpected source for {slug}")
        path = HERE / (slug + ".xpi")
        data = read(path) or b""
        if "sha256:" + hashlib.sha256(data).hexdigest() != file["hash"]:
            with urllib.request.urlopen(file["url"], timeout=60) as response:
                data = response.read()
        digest = hashlib.sha256(data).hexdigest()
        if "sha256:" + digest != file["hash"]:
            raise ValueError(f"SHA-256 checksum mismatch for {slug}")
        if not zipfile.is_zipfile(io.BytesIO(data)):
            raise ValueError(f"Invalid extension archive: {slug}")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            gecko = manifest.get("browser_specific_settings", manifest.get("applications", {}))
            if gecko["gecko"]["id"] != addon["id"] or manifest["version"] != version["version"]:
                raise ValueError(f"Unexpected package identity for {slug}")
        changes[path] = (data, 0o644)
        updated[slug] = dict(id=addon["id"], version=version["version"], sha256=digest)
        print(f"{slug}  {version['version']}  SHA-256 verified")
    changes[HERE / "addons.json"] = ((json.dumps(updated, indent=2) + "\n").encode(), 0o644)
    commit(changes)
    print("Bundle verified. Run install to deploy it.")


def youtube_menu(profile):
    if elevated():
        print("Run the menu without sudo to change profile settings.")
        return
    print("YouTube only: hide ambient glow, reduce thumbnail effects and defer offscreen comments.")
    print("Close Zen first. Find the profile root in about:profiles.")
    if not profile:
        value = input("Profile directory (blank to cancel): ").strip()
        if not value:
            return
        profile = Path(value).expanduser()
    choice = input(f"{profile}  [1] Enable  [2] Disable  [Enter] Cancel: ").strip()
    if choice in ("1", "2"):
        style(profile, choice == "2", youtube=True)


def menu(root, profile=None):
    selected = PRESETS["balanced"].copy()
    preset = "balanced"
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    accent, muted, reset = ("\033[1;36m", "\033[90m", "\033[0m") if color else ("", "", "")
    while True:
        if sys.stdout.isatty():
            print("\033[2J\033[H", end="")
        print(f"  {accent}IMPROVE ZEN BROWSER{reset}   /   {VERSION}\n  {root}\n")
        print(f"  [m] Minimal    [b] Balanced    [s] Strict    [1-{len(FEATURES)}] Custom")
        print(f"  Current: {preset.title()}    |    All profiles on this installation\n")
        for i, (key, label) in enumerate(FEATURES.items(), 1):
            print(f"  {i:2}  {accent if key in selected else muted}[{'x' if key in selected else ' '}]{reset}  {label}")
        print("\n  [y] YouTube visual effects (one profile, without sudo)")
        print("  [p] Preview    [c] Check    [i] Install    [r] Restore    [q] Quit")
        choice = input("  > ").strip().lower()
        if choice == "q":
            return
        if choice == "y":
            try:
                youtube_menu(profile)
            except (OSError, ValueError) as error:
                print(error)
            input("  Press Enter to continue ")
        elif choice in ("m", "b", "s"):
            preset = {"m": "minimal", "b": "balanced", "s": "strict"}[choice]
            selected = PRESETS[preset].copy()
        elif choice.isdigit() and 1 <= int(choice) <= len(FEATURES):
            selected ^= {list(FEATURES)[int(choice) - 1]}
            preset = "custom"
        elif choice in ("p", "c", "i", "r"):
            action = {"p": "preview", "c": "check", "i": "install", "r": "restore"}[choice]
            if not selected and action != "restore":
                input("  Select a feature or use Restore. Press Enter to continue ")
                continue
            if action in ("install", "restore"):
                if input(f"  {action.title()} for all profiles? [y/N] ").lower() != "y":
                    continue
                configure(root, action, selected)
                return
            try:
                configure(root, action, selected)
            except ValueError as error:
                print(error)
            input("  Press Enter to continue ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("action", nargs="?", default="preview",
                        choices=["preview", "menu", "install", "check", "restore", "style",
                                 "unstyle", "youtube-on", "youtube-off", "update-addons"],
                        help="Default: preview. Only update-addons needs network access.")
    parser.add_argument("--zen-dir", type=Path, help="Override automatic Zen detection")
    parser.add_argument("--profile", type=Path, help="Profile directory for CSS or YouTube settings")
    parser.add_argument("--preset", choices=[*PRESETS, "custom"], default="balanced")
    parser.add_argument("--enable", nargs="+", choices=FEATURES, default=[])
    parser.add_argument("--disable", nargs="+", choices=FEATURES, default=[])
    args = parser.parse_args()
    selected = PRESETS.get(args.preset, set()).union(args.enable).difference(args.disable)
    try:
        if args.action == "update-addons":
            refresh()
        elif args.action in ("style", "unstyle"):
            style(args.profile, args.action == "unstyle")
        elif args.action in ("youtube-on", "youtube-off"):
            style(args.profile, args.action == "youtube-off", youtube=True)
        elif args.action == "menu":
            menu(detect(args.zen_dir), args.profile)
        else:
            if not selected and args.action != "restore":
                parser.error("Select features with --enable or use restore")
            configure(detect(args.zen_dir), args.action, selected)
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as error:
        parser.error(str(error))
    except (KeyboardInterrupt, EOFError):
        sys.exit(130)


if __name__ == "__main__":
    main()
