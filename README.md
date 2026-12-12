<p align="center"><img src="docs/logo.svg" width="82" alt=""></p>
<h1 align="center">Improve Zen Browser</h1>
<p align="center">
  <a href="https://github.com/foltestcoder/improve-zen-browser/actions/workflows/test.yml"><img src="https://github.com/foltestcoder/improve-zen-browser/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-76e5d1" alt="GPL-3.0-only"></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-a5baff" alt="Python 3.9 or later">
</p>

Choose which Mozilla services to disable in Zen, install four privacy extensions and an optional YouTube extension offline, and restore your original policies at any time. The installer uses only the Python standard library.

[Download the latest release](https://github.com/foltestcoder/improve-zen-browser/releases/latest) · [Standalone CSS mod](https://github.com/foltestcoder/improve-zen-browser/tree/main/zen-mod) · [Presets](#presets) · [Rollback](#rollback)

## Quick start

Extract the entire archive and open a terminal in that directory. Close Zen before applying changes. Run the menu as your normal user to explore the options.

```bash
python3 improve-zen-browser.py menu
```

![Interactive terminal menu with the Balanced preset selected](docs/menu.svg)

Press a preset key or enter a feature number, then press Enter. Use **p** to preview. **i** and **r** ask for confirmation. System installations require write access. For example, on Arch Linux, run `sudo /usr/bin/python3 -I improve-zen-browser.py menu` from a trusted copy.

**Policies affect every profile and user of the selected installation.** Restart Zen and inspect `about:policies` and `about:addons`. The separate styling commands affect only the specified profile.

## Presets

| Preset | Changes |
| --- | --- |
| Minimal | Disable Mozilla accounts, Sync, telemetry uploads, studies, Nimbus rollouts, Firefox Suggest and promotions. No extensions added. |
| Balanced (default) | Minimal plus the four privacy extensions, reduced speculative networking and blocked built-in AI features. Keeps page translation available. |
| Strict | Balanced plus strict tracking protection. Blocks translation, remote search suggestions and WebRTC. Calls and some websites may stop working. |
| Custom | Start empty on the command line with `--preset custom` or toggle individual features in the menu. |

AI controls require a Zen build supporting the `AIControls` policy. Other preferences depend on the build. Zen still uses Gecko. Signature checks, security lists, Remote Settings and extension updates can contact Mozilla. Browser update policies are preserved.

## Command line

Without arguments the script previews Balanced without writing anything. Here is an example for a writable installation.

```bash
python3 improve-zen-browser.py preview --preset strict --disable webrtc
python3 improve-zen-browser.py install --preset strict --disable webrtc
python3 improve-zen-browser.py check --preset strict --disable webrtc
python3 improve-zen-browser.py preview --preset custom --enable mozilla ai ublock-origin
```

Disabling the `webrtc` option **keeps browser calls available**. Use `--help` for all feature names. Each install starts from the original policies, so you can switch presets or drop individual changes by reinstalling. The check command verifies files and package hashes against the requested options. It cannot inspect a running browser. Use the same permissions for checking and installing if the backup is private.

### Installation paths

The script searches common locations. If it finds several installations or none, pass `--zen-dir` to select one.

| System | Example |
| --- | --- |
| Linux | `python3 improve-zen-browser.py preview --zen-dir /opt/zen-browser-bin` |
| Windows | `py -3 improve-zen-browser.py preview --zen-dir "C:\Program Files\Zen Browser"` |
| macOS | `python3 improve-zen-browser.py preview --zen-dir "/Applications/Zen.app"` |

Use an elevated terminal only if needed. The script checks for Zen's executable and `application.ini`. On macOS, changes inside an application bundle can affect code signing and be overwritten by updates. Read-only Flatpak and AppImage builds are unsupported. Recheck policies after upgrading Zen.

The CLI and file operations are tested with mock installations on Linux, macOS and Windows. Offline extension installation was also tested with Zen 1.26b on Linux.

## YouTube

The two options work independently. Neither is enabled by default, including in Strict.

### 12 · YouTube speedup

Select **12** in the menu before installing, or add `--enable youtube-speedup` to your chosen preset. These commands apply Balanced plus the optional extension to all profiles of the selected installation.

```bash
python3 improve-zen-browser.py preview --enable youtube-speedup
python3 improve-zen-browser.py install --enable youtube-speedup
python3 improve-zen-browser.py check --enable youtube-speedup
```

[Fluid for YouTube](https://addons.mozilla.org/firefox/addon/fluid-for-youtube/) prioritizes visible thumbnails, defers offscreen video cards and filters codecs on YouTube. Its scripts run on www.youtube.com and embedded players on www.youtube-nocookie.com. It needs Gecko 140 or newer on desktop.

By default, Fluid blocks AV1, VP9 and VP8 to favor H.264. This can reduce dropped frames on hardware with better H.264 decoding. **Higher resolutions or some streams may become unavailable.** In that case, disable codec filtering in the extension popup and reload the video. To compare, play the same video at the same resolution for a minute with and without filtering. Right-click the player and compare Codecs and Dropped Frames under Stats for nerds. Performance depends on your hardware and the site.

To stop managing Fluid, reinstall the same preset without `--enable youtube-speedup`. Disable or remove Fluid in `about:addons` for existing profiles. The script leaves browser-wide codecs, networking protocols and the user agent unchanged. [Chrome Mask's author](https://addons.mozilla.org/firefox/addon/chrome-mask/) cautions against user-agent spoofing on YouTube.

### Y · YouTube visual effects

Close Zen and run the menu without sudo. Press **y**, enter the profile root from `about:profiles`, and select **1** to enable or **2** to disable. You can also use these commands.

```bash
python3 improve-zen-browser.py youtube-on --profile "/path/to/profile"
python3 improve-zen-browser.py youtube-off --profile "/path/to/profile"
```

Restart Zen after changing this setting. A separate block in `chrome/userContent.css` applies only to youtube.com and its subdomains. It hides the ambient glow, reduces thumbnail animations and lets Zen defer rendering offscreen comments. This option leaves codecs and video quality alone. Use `youtube-off` to remove only these rules. The policy restore and interface cleanup commands leave them alone.

## Optional interface cleanup

Open `about:profiles` and note the root directory for your profile. Close Zen and run these commands as the profile owner, replacing the example path. The second command removes the changes.

```bash
python3 improve-zen-browser.py style --profile "/path/to/profile"
python3 improve-zen-browser.py unstyle --profile "/path/to/profile"
```

The script adds marked blocks to `chrome/userChrome.css` and `chrome/userContent.css`. They hide selected Sync and Mozilla promotions and simplify the built-in new tab page. Existing styles remain in place. If Zen ignores the files, check `toolkit.legacyUserProfileCustomizations.stylesheets` in `about:config` and restart. Selectors can change between Zen versions. Custom new tab extensions may replace the page entirely.

The Account and sync navigation entry stays visible because Zen also puts the default browser, import and backup controls there. Run `style` again to upgrade the blocks from 1.0.0.

![Zen 1.26b settings after hiding the disabled account card](docs/settings.png)

## Bundled extensions

| Extension | Version | License | Source code |
| --- | --- | --- | --- |
| [uBlock Origin](https://addons.mozilla.org/firefox/addon/ublock-origin/) | 1.77.4 | GPL-3.0-only | [gorhill/uBlock](https://github.com/gorhill/uBlock) |
| [Decentraleyes](https://addons.mozilla.org/firefox/addon/decentraleyes/) | 3.0.3 | MPL-2.0 | [Decentraleyes](https://git.synz.io/Synzvato/decentraleyes) |
| [I still don't care about cookies](https://addons.mozilla.org/firefox/addon/istilldontcareaboutcookies/) | 1.1.9 | GPL-3.0-only | [OhMyGuus](https://github.com/OhMyGuus/I-Still-Dont-Care-About-Cookies) |
| [Privacy Badger](https://addons.mozilla.org/firefox/addon/privacy-badger17/) | 2026.9.15 | GPL-3.0-only | [EFForg/privacybadger](https://github.com/EFForg/privacybadger) |
| [Fluid for YouTube (optional)](https://addons.mozilla.org/firefox/addon/fluid-for-youtube/) | 1.3.1 | MIT | [Source inside XPI](fluid-for-youtube.xpi) |

Privacy Badger is enabled in Balanced and Strict. Use option **11** or `--disable privacy-badger17` to exclude it. If it was already installed, you can disable it in `about:addons`.

Run `python3 improve-zen-browser.py update-addons` without sudo to refresh all five packages from Mozilla Add-ons. This is the only command that needs network access. It checks extension IDs, versions and SHA-256 digests before replacing the local files and [manifest](addons.json). Reinstall your chosen preset to deploy the refreshed bundle. Zen handles signature checks and normal browser updates.

## Rollback

Close Zen and run `python3 improve-zen-browser.py restore` with the same permissions and installation path used for installation.

The first backup lives in `distribution/improve-zen-browser/original.json`. If no policy file existed, restore removes the generated one. External policy edits stop the installer so you can compare files before proceeding. Removing an extension from the preset stops managing it. Installed extensions and their data remain in existing profiles. Remove them through `about:addons`. Undo optional interface changes separately with `unstyle`.

## Development and license

Run `python3 -m unittest -v` for the offline test suite. The script, tests and documentation are licensed under [GNU GPL version 3 only](LICENSE). The standalone files in `zen-mod/` are available under CC BY-NC-SA 4.0. The bundled extensions retain their respective licenses.
