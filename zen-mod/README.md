# Improve Zen Browser

Hide selected account prompts, Sync shortcuts and Send to Device menu items in Zen.

This CSS changes only the interface. It leaves accounts, Sync, telemetry and installed extensions untouched.

For optional policies, extension installation and YouTube settings, see the separate [Improve Zen Browser project](https://github.com/foltestcoder/improve-zen-browser).

## Manual installation

This standalone mod is distributed here while the [Zen theme store repository](https://github.com/zen-browser/theme-store) is archived. If you already use the installer's `style` command, it includes these menu rules.

1. In Zen, open `about:profiles` and open the **Root Directory** of the profile you use. Close Zen.
2. Inside that directory, open or create the `chrome` folder. Save [chrome.css](https://raw.githubusercontent.com/foltestcoder/improve-zen-browser/main/zen-mod/chrome.css) there as `improve-zen.css`.
3. Open or create `userChrome.css` in the same folder. Keep your existing rules and add this line before other style rules, after any `@charset` declaration.

   ```css
   @import url("improve-zen.css");
   ```

4. Restart Zen. If your styles do not load, review your profile stylesheets, then check that `toolkit.legacyUserProfileCustomizations.stylesheets` is enabled in `about:config` and restart again.

To uninstall, remove the import line and `improve-zen.css`, then restart Zen.

## Preview

![Link menu example before and after applying the mod](https://raw.githubusercontent.com/foltestcoder/improve-zen-browser/main/zen-mod/preview.png)

The preview uses a sample menu rendered in Zen. Available items vary with your Zen version and account state.

## License

The standalone CSS mod, this guide and its preview are available under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) by [foltestcoder](https://github.com/foltestcoder). The main installer retains its GPL-3.0-only license.
