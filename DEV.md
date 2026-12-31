# Developing Varanis

Commands for working on Varanis. What the project is, see `README.md`.
Rules the code follows, see `AGENTS.md`.

## All commands

### First build, once

| command | what it does |
|---|---|
| `./scripts/fetch-esr.sh` | download the ESR tarball and verify it |
| `./scripts/customize.sh` | unpack, brand, theme, configs, icons. Creates `build/firefox` |

### Daily loop

| command | what it does |
|---|---|
| `./dev` | run the browser on a fresh profile |
| `./dev --build` | rebuild first, then run on a fresh profile |
| `./dev /tmp/fg-testclear` | run on a fresh profile at that path |
| `./dev --keep` | run again on the same profile, keeps cookies and history |
| `./dev --keep /tmp/fg-testclear` | same, at that path |
| `./dev about:preferences` | run and open a page |
| `./dev --help` | list the flags |

`./dev` is the one you want. It deletes the profile before launching, so every
run starts the same. Anything after the flags goes to the browser.

`--build` exists because you almost always rebuild before testing, and
`customize.sh` takes a while.

| variable | default | what it is |
|---|---|---|
| `VARANIS_PROFILE` | `/tmp/varanis-dev` | profile directory when you do not name one |

### Packaging and installing

| command | what it does |
|---|---|
| `./scripts/package.sh` | build every format into `dist/` |
| `./scripts/package.sh deb rpm` | build only the named formats |
| `./scripts/install.sh dist/varanis-<version>-linux-x86_64.tar.xz` | install the tarball to a prefix |
| `./scripts/check-commit.sh` | git hygiene before a commit |
| `./scripts/check-fast.sh` | quick checks for a change, about 20 seconds |
| `./scripts/check-ui.py` | full headless UI suite on the built browser |
| `./scripts/check-ui.py --quick` | fast subset, same as `check-fast.sh` |
| `./scripts/check-ui.py --list` | list the test names |
| `./scripts/check-ui.py shortcuts` | run one named test |
| `./scripts/check-ui.py link_preview link_preview_overlay` | run several tests |

Formats: `tarball`, `deb`, `rpm`, `arch`, `appimage`.

Package metadata comes from `scripts/packages/common.sh`: maintainer,
vendor, homepage, summary and license. Format scripts use the shared values.

`package.sh` requires a clean committed tree and a `CHANGELOG.md` entry for the
current version. It replaces `dist/` only when the previous version is already
archived in `TTP-pkgs/pkgs/varanis/<version>/`.

`check-ui.py` starts one browser profile per test. The full suite is about
three minutes. Use `check-fast.sh` during a change, then run the full suite
before a commit. `--list` shows the test names, and names after the command
run only those tests. The script prints the slowest tests at the end.

## Requirements

| need | used by |
|---|---|
| `python3` | the two patch scripts |
| Python `Pillow` | icon generation and patch scripts |
| `curl`, `sha256sum` | `fetch-esr.sh`, AppImage tool download |
| `tar` with xz | unpack, tarball and rpm source |
| `unzip` | reading the omni jars |
| `dpkg-deb` | deb package |
| `rpmbuild` | rpm package |
| `makepkg`, `fakeroot` | Arch package |
| `bsdtar`, `zstd` | Arch package tools |
| `desktop-file-validate`, `appstreamcli` | package metadata checks |
| `ruff` | Python lint in `check-fast.sh`, skipped with a warning when absent |
| `sh` | every shell script |

```sh
python3 -m pip install --user Pillow
```


`update-desktop-database` and `gtk-update-icon-cache` are optional, used by
the deb and rpm scripts and by `install.sh`, and skipped when missing.

## Logo

One high-resolution PNG source covers the build:

- `varanis-logo-circle.png`: 1024 px circle badge for window, desktop, package, about, favicon and `document.ico` renders. Sizes are resized directly from this source. One render serves every theme because the badge carries its own background.

`scripts/gen-icons.py` resizes the PNG source into `build/icons/` with
Pillow using Lanczos resampling. It also writes `varanis.svg` as a scalable
desktop icon wrapper with the PNG embedded. `patch-omni-branding.py` writes
the window icons, about logos (including the private variants, same artwork),
the favicon and `document.ico` into `omni.ja`. Package hooks refresh desktop and icon
caches on install and upgrade, including menu caches when a supported tool
is present. The launcher sets the PulseAudio and PipeWire stream name and
icon to Varanis for desktop volume controls.
It sets `MOZ_DESKTOP_FILE_NAME=varanis` for notification identity. It
launches with lowercase `--class` and `--name` values, so the Wayland app
id matches `varanis.desktop`. `patch-appdata.py` rebrands the compiled
vendor and remoting name in `firefox-bin`, and `patch-mpris.py` renames
the media player D-Bus service in `libxul.so`, so the media player
identity sent to the desktop also reads Varanis. The Fluent vendor term stays
Mozilla, because vendor strings name the service operator. Titlebar buttons, borders and
shadows stay with the system theme. Stock Firefox draws them from GTK symbolic icons and CSD
placement media queries. Varanis adds no titlebar color overrides.

## Running the browser

`./dev` wraps `build/firefox/varanis`, which is the launcher that ships. The
launcher never deletes anything. It creates the profile directory you name,
and defaults to `$HOME/.varanis` when you name none. On the first default
launch it moves `$HOME/.firegila` to `$HOME/.varanis` when the new path does
not exist. The wiping is done by `./dev`, not by the launcher, so no profile
is ever destroyed by accident.

For a run outside `./dev`:

```sh
./build/firefox/varanis --no-remote --profile /tmp/fg-test   # keeps data
./build/firefox/varanis -P                                    # profile manager
```

The real binary, with no wrapper at all. No profile defaulting, no window
class handling:

```sh
./build/firefox/firefox --no-remote --profile /tmp/probe
./build/firefox/firefox --version                              # the ESR in ESR_VERSION
```

Headless, for probing and screenshots:

```sh
MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=1280 MOZ_HEADLESS_HEIGHT=800 \
  ./build/firefox/firefox --no-remote --profile /tmp/headless about:newtab
```

Headless follows the system scheme. To measure the dark branch of
`light-dark()`, set `ui.systemUsesDarkTheme=1` and
`layout.css.prefers-color-scheme.content-override=0` in the probe profile.

## Building

`customize.sh` deletes `build/firefox` and rebuilds it from the pristine ESR
every run. No incremental mode. That is deliberate, so a build can never
inherit something a previous one left behind.

Two consequences:

- Never edit files inside `build/firefox` expecting them to stick.
- Any change under `configs/` or `scripts/` needs a rebuild, `./dev --build`.

There is no source build. Both `omni.ja` archives are unpacked, edited as text,
and repacked: `build/firefox/omni.ja` for the platform, `build/firefox/browser/omni.ja`
for the browser. An edit that is not found fails the build loudly with the file
and the string.

## Packaging and installing

`VERSION` is the Varanis release, `ESR_VERSION` is the Firefox base. The
package version is `VERSION`, the release revision is 1.

`package.sh` refuses to run until `customize.sh` has. It stages one `/usr`
tree from `build/firefox` and passes that same tree to every format, so
`/usr/lib/varanis`, the launcher, desktop file, icons, metainfo and docs are
identical everywhere. Output goes to `dist/` with `SHA256SUMS`. The whole
`dist/` tree is gitignored.

`install.sh` removes and recreates `$PREFIX/lib/varanis`, then writes the
symlink, desktop entry and icon. Your real profile in `$HOME/.varanis` is not
touched. Pass a tarball path to install something other than the current
release:

```sh
./scripts/install.sh dist/varanis-<version>-linux-x86_64.tar.xz
```

The deb uses `dpkg-deb`, the rpm uses `rpmbuild`, Arch uses `makepkg`, and the
AppImage downloads the pinned `appimagetool` 1.9.1, checks its SHA256, and
falls back to an extracted tool when FUSE is unavailable. The AppImage tool
cache lives in `build/tools/`, also gitignored.

## Versions and releases

- Versions use the 2.x line. Do not create new 0.x versions. The 1.x line is
  the Firegila history.
- The first number is the major line and changes only when the owner decides.
- The second number increases by one for every commit.
- `VERSION` is the single source for the current version.
- `ESR_VERSION` is the Firefox base.
- `CHANGELOG.md` gets an entry for every version.
- Commit subjects use `Varanis <version>: <summary>`.
- Only the current release stays in `dist/`. Before bumping the version, commit
  the old release and archive its deb, rpm and Arch package in
  `TTP-pkgs/pkgs/varanis/<version>/`.
- Every release gets an entry in
  `packaging/common/org.varanis.Varanis.metainfo.xml`.
- Tag releases as `v<version>`. Do not create or push 0.x tags.
- Existing 0.x releases are kept in `TTP-pkgs`. Do not rebuild or delete them there.
- Existing 1.x Firegila tags, releases and packages stay as they are. Do not
  rename or rebuild them.
- Do not add a remote, commit, tag, push or publish until the owner explicitly
  states.
- Do not rewrite history without owner approval.
- `scripts/check-commit.sh` runs before a commit. It fails on tracked ignored
  files, staged files under `build/`, `dist/`, `sources/` or
  `scripts/__pycache__`, large staged files, and whitespace errors.

## Changing the theme

Theme blocks live in `scripts/patch-omni-theme.py` as string constants, each
appended to the file that wins the cascade for the thing being styled.

| constant | appended to |
|---|---|
| `GLOBAL_OVERRIDE_CSS` | `tokens-shared.css`, `global-shared.css` |
| `WIDGET_CSS` | toolkit text and select element styles |
| `NEWTAB_CSS` | both newtab stylesheets, one target list |
| `TAB_CSS` | `tab.tokens.css` |
| `TAB_GROUP_CSS` | `tabs.css` |
| `CONTENT_AREA_CSS` | `content-area.css` |
| `PRIVATE_CHROME_CSS` | `browser-shared.css` |
| `PRIVATE_PAGE_CSS` | `aboutPrivateBrowsing.css` |
| `PRIVATE_SIDEBAR_CSS` | `sidebar/sidebar.css` |
| `PRIVATE_LOGO_CSS` | `aboutPrivateBrowsing.css` |
| `SB_CHROME_CSS` | `sidebar.css` |
| `SB_MAIN_CSS` | `sidebar-main.css` |
| `SB_BOOTSTRAP_JS` | `browser-sidebar.js` |
| `SB_ANIM_JS` | `browser-sidebar.js` |
| `SB_WEBPANELS_JS` | `browser-sidebar.js` |
| `SB_WORKSPACES_JS` | `browser-sidebar.js` |
| `SB_BOOKMARKS_JS` | `browser-sidebar.js` |
| `SIDEBAR_PAGE_CSS` | `sidebar/sidebar.css` |
| `MEGALIST_CSS` | `megalist/megalist.css` |
| `LINK_PREVIEW_CSS` | `browser-shared.css` |
| `FINDBAR_CSS` | `browser-shared.css` |
| `URLBAR_CSS` | `browser-shared.css` |
| `CLEAN_UI_CSS` | `browser-shared.css`, `preferences.css` |
| `COMPACT_APP_CSS` | `browser-shared.css` |
| `BOOKMARK_*_CSS` | `browser-shared.css`, places stylesheets |
| `VARANIS_SHORTCUTS_CSS` | `preferences.css` |
| `VARANIS_APP_JS` | `browser.js` |
| `VARANIS_TABDRAG_JS` | `browser.js` |
| `PAGE_NAV_LOGO_CSS` | `moz-page-nav.css` in the root jar |

The append lists in the two `patch_jar()` calls at the end of
`patch-omni-theme.py` are the full source. This table groups the main blocks.

Private windows use a fixed dark violet palette generated from `PRIVATE` in
`patch-omni-theme.py`. `PRIVATE_WINDOW_MANIFEST` writes the private window
theme. `PRIVATE_CHROME_CSS`, `PRIVATE_PAGE_CSS`, `PRIVATE_SIDEBAR_CSS` and
`PRIVATE_LOGO_CSS` cover chrome, private pages, sidebar pages and logos.

Context menu dividers use `--fg-separator`. `nsContextMenu.showHideSeparators`
checks computed styles, so CSS-hidden items collapse separators and menus do
not show stacked dividers. Split view panes clear the stock outer margins,
keep the same 1px page border as a normal tab and use the accent border on the
selected pane.

Tab icons are 18px. `FaviconLoader.sys.mjs` uses `PREFERRED_WIDTH = 18`, and
`tabbrowser.js` requests SVG favicons at 18px times the device pixel ratio.
Tab icon images use `image-rendering: auto`; the loading throbber keeps
`crisp-edges`. In the collapsed strip, tab icons stay centered. A collapsed
split tile shows the selected tab icon, or the first tab when neither is
selected. `OpenTabsController.sys.mjs` unwraps `moz-remote-image` SVG URLs
into data URLs so the split tab picker shows every favicon.

Split view creation and removal set `fg-split-created` and `fg-split-removed`
on the root for the short pane and tab animations. Split wrapper tabs reset
their size rules while closing so the stock `max-height` transition finishes
and the remaining tab returns to a normal tab. The split wrapper keeps the
compact single-icon tile through collapse and returns to the expanded card
directly when revealed. Compact split tab backgrounds keep a transparent
border so opening does not flash a white line. The tab drag ghost matches the
tab icon size, padding and label line height. Split tabs use a two-pane drag
card that matches the split wrapper geometry and selection.
`OPENTABS_PRIVATE_CSS` appends to `opentabs.css`. `opentabs-splitview.mjs`
marks its document with `varanis-private` in private windows so the split tab
picker uses the private palette.

The auto-collapse vertical tab content uses the collapsed tile icon inset
while open, so the icon stays at the same x coordinate during the motion. The
group drag ghost uses `varanis-tab-drag-group` to match the folder icon,
chevron, centered semibold label and label padding. Collapsed compact group
tiles keep the folder-only tile.

`NEWTAB_CSS` is the five newtab blocks concatenated once. `SB_BOOTSTRAP_JS`
runs before `SB_ANIM_JS` in the same file. The bootstrap reads the
real nav bar height and button size off the live toolbar into two custom
properties, and `SB_ANIM_JS` uses them, so the strip width is never hardcoded.
The tabs column width is the fixed `--fg-tabs-width` in
`GLOBAL_OVERRIDE_CSS`, used by the stylesheet and by the auto-hide pointer
handler in `SB_BOOTSTRAP_JS`.

Which side the tabs sit on comes from the `fg-tabs-opposite` root attribute,
set from `varanis.sidebar.tabsOpposite`. Stock writes the sidebar order inline
on every `#browser` child, so the CSS rule that moves the column needs
`!important`. The auto-hide pointer handler reads the same attribute, so it
watches the opposite edge too.

Auto-hide does not animate the column width. The column keeps `--fg-tabs-width`
and slides with `transform: translateX`, so no frame touches layout and the
background and tabs move together. A separate 3px `#varanis-tabs-sensor`
element at the edge sits earlier in the DOM than the column, so it takes the
hover while the column is out and the column takes it once revealed. The
sensor is the only reveal trigger. Chrome sidebar panels report mousemove
with panel relative coordinates, so the window handler only collapses the
column and normalizes the pointer x against the window screen origin. A content
browser never reports mousemove to this window, so that sensor is what makes
the edge work over a page or a scrollbar.

Auto-collapse keeps the tabs column in layout at the strip width and animates
its width on hover. The width, the auto-hide slide and the pinned grid slide
share `--fg-tabs-motion`, 200ms. The pinned grid is four columns of 32px rows.
In the collapsed strip its horizontal offset comes from
`--fg-pinned-column`, so the selected pin stays visible without a reorder.
`--fg-pinned-columns` is the one column count, read by the CSS and by
`SB_BOOTSTRAP_JS`. Restored pins are exempt from the empty tab guard until
`SessionStore.promiseAllWindowsRestored` settles, otherwise pins are lost on
start. Reveal pins are owned by the popup that took them, so a repeated
showing counts once and a stale pin is pruned when its popup is closed.

The strip matches the nav bar surface when vertical tabs are off, and the tab
bar surface when they are on, so it joins the tabs column. The tabs column
carries the tab bar surface. The panel box and the stock sidebar browser use
`--fg-bg`. The only section divider is a 1px `--fg-divider` line on the strip
side of the panel. Light mode mirrors the dark contrast steps: chrome and page
about 1.07, card and page about 1.1, dim text about 8:1 in both. There is no
separate dark sidebar tone anymore, so a panel never matches the strip.

Bookmarks wraps its list in a `moz-card` like history and synced tabs.
`sidebar-page.mjs` imports the `moz-card` element once, so every page that
extends `SidebarPage` has it. The synced tabs page no longer carries its own
copy of that import. `SIDEBAR_PAGE_CSS`, appended to the content `sidebar.css`,
pins `--card-background-color`, `--card-border-color`,
`--sidebar-box-background` and `--sidebar-box-border-color` to the palette, so
every sidebar tool uses the same card fill, border, radius and padding.
`MEGALIST_CSS` gives the password panel the same panel padding and search
field. `sidebar.updatedBookmarks.enabled` is on by default in `varanis.js`, so
the sidebar loads `sidebar-bookmarks.html`. With the pref off, stock falls back
to the old `places/bookmarksSidebar.xhtml` tree, which none of this styling
touches.

The customize button is rendered in `.bottom-actions` in both tab modes, and
`.buttons-wrapper` fills the strip, so the button stays at the bottom under the
saved websites.

Button press feedback is CSS only. `SB_CHROME_CSS` scales the tab close
button, HTML button icons and nav bar icons on `:active`. A nav bar button
scales only its icon, not its box, so the face keeps its size. Menu buttons
are left out because their panels need a fixed anchor.
`MOZ_BUTTON_PRESS_CSS`, appended to
`chrome/toolkit/content/global/elements/moz-button.css`, scales the icon inside
the moz-button shadow root. The release is 220ms, the press is 90ms, and both
respect reduced motion.

`TAB_CSS` sets one tab shape for both strips: 32px tall, an 8px inline
inset, an 8px icon gap and a 16px close button box on the icon margin. The
list all tabs button is hidden there too. It stays in the markup after its
placement is dropped, so the rule is what keeps it out of the strip.

Website panels live in `SB_WEBPANELS_JS`, appended to `browser-sidebar.js` as
the third Varanis block. The strip block is rendered by `sidebar-main` from
`window.VaranisWebPanels`, so the component only gained a template method.
The sites are stored in `varanis.sidebar.webPanels` as JSON, ids are
`fg-panel-` plus a uuid, eight entries at most, http and https only. Each site
is a plain entry in `SidebarController.sidebars`, opened in its own content
browser under `#sidebar-box`; the stock `#sidebar` browser keeps the chrome
panels. `about:blank` is the entry URL, the real site is loaded by the module
on `sidebar-show`. One browser is created per panel on first open and kept
loaded after that, so closing and reopening a panel keeps its page, history
and scroll. Removing a site or turning the feature off removes its browser,
its icon cache and its audio mark. The hide patch no longer unloads the stock
`#sidebar` either, so a chrome panel keeps its page when the sidebar closes.
The page favicon never reaches Places for a non tab browser, so
`discoverIcon()` reads the page head and probes the declared icons, then
`/favicon.ico`, and keeps the first one that loads. The add popup prefills
`gBrowser.currentURI` when it is http or https, and selects the text, so the
open page can be saved in one step. The add popup and the per site menu are in
`browser.xhtml`, styled from `SB_CHROME_CSS`, labels in `sidebar.ftl`.

Workspaces live in `SB_WORKSPACES_JS`, the fourth block in
`browser-sidebar.js`. The inactive sets are hidden with `gBrowser.hideTab`
under the `varanis-workspace` source, membership is the `varanis.workspace`
custom tab value, read back by SessionStore on restore. Hidden tabs are
discarded after `varanis.workspaces.discardDelaySec` seconds. The discard
skips audible and pinned tabs. `varanis.workspaces.discardHidden` turns it
off. The list is `varanis.workspaces.list`, JSON, `ws-` plus a uuid, 12 at
most. The switcher is static markup in `browser.xhtml` and is moved between
`.toolbar-items` and `#vertical-tabs-container` when the pref changes. The
menu width is the live button width, set from `popupshowing`. The current row
is marked with a check, not accent text, so the label keeps normal contrast
on the menu surface.

## Tab drag

`VARANIS_TABDRAG_JS` in `browser-sidebar.js` owns the drag image, placeholder,
target slot and window drop. Local moves reuse the source tab slot. A tab from
another window and an external link or text drop both use `startTarget` with
one target state machine: `ensureTargetSpacer`, `buildGeometry`,
`applyLayout` and `showPlaceholderAt`. External drags set `external = true`
only to choose the drop handler and skip the source drag image and page shield.
Page drops use three zones over the shield. Left and right split a single
dragged tab with the selected tab. Center keeps the detach or adopt
behavior.

The spacer is an invisible flex child at the end of the arrow scrollbox. It
reserves the destination slot, so the existing tabs shrink. Its size is set in
the same pass as the geometry, so the placeholder and the gap use one width.
The in layout stays instant so the three-pass measurement converges. On leave
or cancel, `cancelDrag` adds `fg-spacer-out`, sets the spacer to zero and
fades the placeholder over 80ms before cleanup. The tab transforms use the
same 80ms token.

## Link previews

`ClickHandlerParent` checks Shift+Click before the stock new-window path and
calls `window.VaranisPreviewLink.open()`. The API lives in `SB_BOOTSTRAP_JS`.
A plain click still navigates the current tab, and Ctrl+Click still opens a
new tab.

The preview is a single overlay `vbox` appended to `gBrowser.tabbox`, with one
card, a header and one content `browser`. The card is fixed, centered and 80%
of the content area, at most 1100x800. The header has the page title, an
open-in-new-tab button and a close button. The card scales from 0.97 to 1 on
open and back on close over 140ms. Reduced motion skips the scale.

The context menu item `varanis-context-open-preview` uses
`gContextMenu.linkURL || gContextMenu.mediaURL` and stays hidden when neither
is present, so it covers links, linked images and media without appearing on
plain text. The open button uses the current preview URI and opens a new tab.

The browser is transparent and the card, wrapper and browser paint `--fg-bg`,
so the loading surface is Varanis in normal and private windows. The browser is
not a tab, so the current tab keeps its page, history and scroll. Esc is
handled by a chrome keydown listener and by a content frame script with a
per-preview token. The frame script is loaded on the current message manager
and refreshed while the overlay is open, so it survives navigation and
reopening. `LinkHandlerParent` ignores favicon messages for browsers with no
tab. The title is polled while the page loads. The overlay CSS is
`LINK_PREVIEW_CSS` in `browser-shared.css`.

## Changing prefs

Most go in `configs/varanis.js`, under a short comment label. `@PRODUCT@`
and `@ESR@` come from `VERSION` and `ESR_VERSION`; `customize.sh` substitutes
them.

That file is **parsed, not evaluated**. Firefox reads `defaults/pref/*.js` with
a strict line parser, so only `pref("name", literal)` lines are accepted. No
variables, no `JSON.stringify`, no template literals, no helper functions. The
browser logs `prefs parse error: unknown keyword` and silently drops the rest
of the file when you get this wrong. Only `pref()` calls, comments and blank
lines. `node -c` it and you will still ship a broken build, so check the
browser log after any change here.

Locked settings belong in `configs/policies.json`, not in prefs. A policy lock
beats anything the user can set by hand. Some prefs cannot be set from a pref
file at all, `browser.newtabpage.activity-stream.topSitesMaxSitesPerRow` is
locked to 8 in the policy and that is what holds the shortcut grid to eight per
row. The visible shortcut count is
`browser.newtabpage.activity-stream.varanisShortcutsMax`, default 24, with a
24 or 48 choice in the New Tab customize panel. The count is rounded down to a
multiple of 24 so the 3, 6 and 8 column layouts always have full rows.

Two default pref files load, in this order:

1. `defaults/pref/varanis.js`, from `configs/`
2. `defaults/preferences/firefox.js`, upstream

The second wins, so a pref both files set ends up at the stock value. The theme
patch appends `configs/varanis.js` to the end of the second file, which makes
the intended value final. Keep prefs in `configs/varanis.js` only, there is no
need for per pref edits in `BROWSER_EDITS`.

The policy `Preferences` list only accepts a fixed set of prefixes. `app.*`,
`toolkit.*` and `crashreporter.*` are rejected, so those cannot be locked and
have to go through the appended defaults.

Sync and Nimbus can rewrite toolbar layout at runtime. A layout that looks
wrong with an account attached may be right in a clean profile.

## Probing a running build

Read values out of a live build by appending a `console.log` probe to a file in
the browser jar, then reading it from a headless run.

`unzip` reads the jar, not Python `zipfile`. The pristine omni archives have a
binary prefix before the zip data, so `zipfile` cannot open them. `unzip`
warns about the central directory, the files still extract, ignore the warning.

Set the two values, then run the block as one paste:

```sh
JAR=build/firefox/browser/omni.ja
TARGET=chrome/browser/content/browser/sidebar/browser-sidebar.js
PROBE='setTimeout(function(){console.log("PROBE "+JSON.stringify({strip:document.getElementById("sidebar-container").getBoundingClientRect().width}))},4000);'

W=/tmp/probe-w; rm -rf "$W"; unzip -o -q "$JAR" -d "$W"
printf '\n%s\n' "$PROBE" >> "$W/$TARGET"
python3 - "$W" "$JAR" <<'PY'
import os, sys, zipfile
work, jar = sys.argv[1], sys.argv[2]
out = jar + ".new"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, dn, fn in os.walk(work):
        dn.sort()
        for f in sorted(fn):
            full = os.path.join(dp, f)
            z.write(full, os.path.relpath(full, work))
os.replace(out, jar)
PY
rm -rf "$W"

P=/tmp/probe-p; rm -rf "$P"; mkdir -p "$P"
printf 'user_pref("devtools.console.stdout.chrome", true);\n' > "$P/user.js"
MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=1280 MOZ_HEADLESS_HEIGHT=800 \
  ./build/firefox/firefox --no-remote --profile "$P" about:newtab \
  > /tmp/probe.log 2>&1

python3 - <<'PY'
import json
key = '"PROBE '
decoder = json.JSONDecoder()
for line in open("/tmp/probe.log", "rb").read().decode("utf8", "replace").splitlines():
    i = line.find(key)
    if i < 0:
        continue
    message = decoder.raw_decode(line[i:])[0]
    print(json.loads(message.split("PROBE ", 1)[1]))
PY
```

Each console line looks like `console.log: "PROBE {...}"`, where the message is a
quoted JSON string with the payload escaped inside it. So decode the quoted
string first, then parse the payload. A regex on quotes will not work.

Two scope traps inside a probe. `Preferences` is not defined there, and
`Services.prefs.getDefaultPref` is gone, so read a default with:

```js
const { Preferences } =
  ChromeUtils.importESModule("resource://gre/modules/Preferences.sys.mjs");
const value = Preferences.get("varanis.build", true);
```

Always run `./dev --build` after probing, before packaging. A build tree with a
probe in it will ship if you forget, and nothing in the pipeline complains.

To sample an animated value, tick on a timer and count distinct results. A
transition that genuinely resizes gives many widths, a slide or snap gives two.

```js
const out = [];
const t0 = performance.now();
(function tick() {
  const t = Math.round(performance.now() - t0);
  out.push([t, document.getElementById("tabbrowser-tabbox")
    .getBoundingClientRect().width]);
  if (t < 300) {
    setTimeout(tick, 10);
  } else {
    console.log("PROBE " + JSON.stringify({
      samples: out,
      distinct: new Set(out.map((r) => r[1])).size,
    }));
  }
})();
```

## Performance

VA-API video decode is on by default (`media.ffmpeg.vaapi.enabled`). Firefox
falls back to software decode when the driver does not support it. The canvas,
Skia font and image decode caches use larger bounded limits. WebRender, frame
rate, process counts and GPU fallback stay on stock automatic defaults.

Auto-collapse animates the tabs panel width. Collapsed tab, group and
split-view rules use container queries on the panel. Do not change this
mechanism without profiler evidence on a real display. A clip-path reveal
prototype changed the resize behavior and broke opposite-side layout.
It was reverted.

Kept optimizations are behavior-identical: reveal early return, cached
motion duration for positive values, navbar metrics written only on
change, pinned column lookup by sibling walk, the link preview title
timer stopping once a title exists, the pointer handler installed only
in auto-hide mode, shortcut defaults captured only for listed keys with
no-op binding writes skipped, and the preview Esc watch stopping after
install and reinstalling on page show. Workspace scans and the tab
select reconcile stay as they were. Their incremental versions were
reverted with the clip redesign.

Loading progress uses AccentColor. The tab throbber is not inverted in
dark mode. Search mode chips use the fg surface tokens in both schemes.

The tabs width token is re-read on load. The first read can run before
the token stylesheet resolves and leave a NaN width, which broke the
auto-hide pointer collapse path.

Omni jars stay deflated. Stored jars measured neutral to slower under
load and add about 63MB installed. Headless startup to session ready
measured about 1.4s to 1.7s across builds. Stock preference experiments
(process counts, pinned restore on demand, hover previews, urlbar
providers) were not shipped.

The new tab pattern anchors at the top left corner. Center anchoring
resampled the repeating pattern at fractional widths during sidebar
animations and made the background swim while resizing.

Measure frame pacing with the probing block below on a real display.
Headless frame times do not represent paint or vsync cost.

## Upgrading the ESR

```sh
echo '154.0.0esr' > ESR_VERSION
./scripts/fetch-esr.sh
./scripts/customize.sh
./dev --build
./dev about:preferences
./dev about:addons
./scripts/package.sh
```

Expect theme patches to fail. They match exact strings from the ESR they were
written against. When one fails the build names the file and the string it
could not find. Read the fresh string out of the built jar and update the
table.

Things that move between ESR releases: stock default prefs, sidebar and tab
internals, the customization schema version `currentVersion` in
`configs/varanis.js`, and policy names.

`fetch-esr.sh` verifies the download against the SHA256SUMS published beside
the release. Same host, so it catches corruption, not a compromised mirror.

## Troubleshooting

| symptom | cause |
|---|---|
| `ModuleNotFoundError: No module named 'PIL'` | install Pillow into the interpreter running the scripts |
| `dev: run scripts/customize.sh first` | no `build/firefox`, run `./dev --build` |
| `customize: missing sources/firefox-...` | run `./scripts/fetch-esr.sh` |
| `theme: not found in <file>: <string>` | an exact string in a patch table no longer exists, expected on an upgrade |
| `theme: extract failed` | the jar did not unpack, re-run `customize.sh` |
| the theme looks half applied | interrupted run, `./dev --build` rebuilds from scratch |
| a sidebar width looks stuck | a probe is left in the tree, or an animation was not released. `./dev --build`, then check for `console.log` in the jar |
| `prefs parse error: unknown keyword` | `configs/varanis.js` used JavaScript. That file is parsed, not evaluated. Only `pref("name", literal)` lines |
| a change to `configs/` does nothing | rebuild, upstream `firefox.js` loads after it and wins |
| layout differs between a clean and a real profile | sync, Nimbus or an account rewriting the toolbar layout |
