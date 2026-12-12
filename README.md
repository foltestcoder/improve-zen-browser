# Improve Zen Browser

Improve Zen Browser is a Linux script that disables Mozilla accounts and Sync, telemetry uploads, Firefox Studies, Nimbus rollouts, Firefox Suggest, sponsored content, and Mozilla recommendations. It also disables Firefox Relay, VPN promotions, and Pocket where the build supports those preferences.

The changes apply to **all users and profiles of the selected Zen installation** after a restart. The script leaves account data intact and does not edit profile files directly.

## Installation

Download and extract the entire repository. Keep the three XPI files next to the script. Close Zen, then run these commands from the project directory with Python 3.9 or later.

```bash
python3 improve-zen-browser.py preview
sudo /usr/bin/python3 -I improve-zen-browser.py install
```

The first command shows the proposed policies without writing any files. The second installs them and copies the bundled extensions into Zen’s installation directory.

The default location is `/opt/zen-browser-bin` on Arch Linux. For another unpacked build, append `--zen-dir /path/to/zen` to each command. Choose the directory containing both `zen` and `application.ini`. Omit `sudo` if you own the installation directory. Read-only Flatpak and AppImage installations are unsupported.

Restart Zen and check `about:policies` and `about:addons`. Zen installs the extensions from local files at startup. You can disable them individually. Offline installation was tested with a fresh profile on Zen 1.26b.

## Remaining Mozilla connections

Zen uses Gecko. These policies do not remove Mozilla code or block domains. Signature checks, security lists, Remote Settings, and extension updates may still contact Mozilla. The script preserves your browser update settings. After updating the Zen package, check that the policies are still active.

## Restore previous policies

Close Zen and run the following command from the project directory.

```bash
sudo /usr/bin/python3 -I improve-zen-browser.py restore
```

The script backs up `distribution/policies.json` to `distribution/improve-zen-browser/original.json`. Reinstalling preserves the first backup. If no policy file existed before installation, the restore command removes the one the script created. If another program or user edits the policies, the script stops so you can compare the current file with the backup.

Restoring policies leaves extensions and their data in existing profiles. Remove unwanted extensions through `about:addons`.

## License

The script and documentation are licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). The bundled extensions retain their own licenses.

## Bundled extensions

Before writing any files, the script checks each signed XPI package against its expected SHA-256 checksum.

| Extension | Version | License | Source code |
| --- | --- | --- | --- |
| [uBlock Origin](https://addons.mozilla.org/firefox/addon/ublock-origin/) | 1.77.4 | GPL-3.0-only | [gorhill/uBlock](https://github.com/gorhill/uBlock) |
| [Decentraleyes](https://addons.mozilla.org/firefox/addon/decentraleyes/) | 3.0.3 | MPL-2.0 | [Decentraleyes](https://git.synz.io/Synzvato/decentraleyes) |
| [I still don't care about cookies](https://addons.mozilla.org/firefox/addon/istilldontcareaboutcookies/) | 1.1.9 | GPL-3.0-only | [OhMyGuus](https://github.com/OhMyGuus/I-Still-Dont-Care-About-Cookies) |
