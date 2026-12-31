#!/usr/bin/env python3
# Headless UI checks for Varanis.
# Runs the built browser, drives chrome state and synthetic drag events, and
# checks drag, groups, pinned tabs, workspaces, session restore, app windows,
# Sync locks and removed UI. Prints PASS or FAIL for each check.
import argparse
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "build" / "firefox" / "firefox"
HOST = "127.0.0.1"
TAB = "application/x-moz-tabbrowser-tab"
UBLOCK_VERSION = "1.77.4"

FAILURES = []


RESIDUAL_IDS = [
    "sidebar-switcher-tabs",
    "sync-tabs-menuitem",
    "allTabsMenu-syncedTabs",
    "menu_openFirefoxView",
    "BMB_viewBookmarksToolbar",
    "BMB_bookmarksToolbar",
    "BMB_unsortedBookmarks",
    "bookmarksToolbarFolderMenu",
    "bookmarksToolbarSeparator",
    "PersonalToolbar",
    "context_reopenInContainer",
    "context-openlinkincontainertab",
    "context-openlinkinusercontext-menu",
    "placesContext_open:newcontainertab",
    "menu_newUserContext",
    "urlbarView-context-menu-open-in-container-tab",
    "PanelUI-fxa-menu-services",
    "PanelUI-fxa-cta-menu",
    "PanelUI-fxa-remotetabs-deck",
    "syncEngineBookmarks",
    "syncEngineTabs",
]


def check(name, ok, detail=""):
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name} {detail}")
        FAILURES.append(name)


def check_static_css():
    jar = ROOT / "build" / "firefox" / "browser" / "omni.ja"
    if not jar.exists():
        return
    with zipfile.ZipFile(jar) as bundle:
        css = bundle.read(
            "chrome/browser/skin/classic/browser/browser-shared.css"
        ).decode()
        tabs = bundle.read(
            "chrome/browser/skin/classic/browser/tabbrowser/tabs.css"
        ).decode()
        tab_tokens = bundle.read(
            "chrome/browser/skin/classic/browser/tabbrowser/tab.tokens.css"
        ).decode()
        sidebar_css = bundle.read(
            "chrome/browser/skin/classic/browser/sidebar.css"
        ).decode()
        panel_css = bundle.read(
            "chrome/browser/skin/classic/browser/customizableui/panelUI-shared.css"
        ).decode()
        newtab = [
            bundle.read(name).decode()
            for name in (
                "chrome/browser/builtin-addons/newtab/data/css/activity-stream.css",
                "chrome/browser/builtin-addons/newtab/data/css/nova/activity-stream.css",
            )
        ]
    for name in RESIDUAL_IDS:
        rule = f"#{name}" in css or f'[id="{name}"]' in css
        check(f"css hides {name}", rule)
    check("css tab drag motion", "transform var(--fg-tab-drag-motion)" in tabs)
    check(
        "css panel separators flat",
        "linear-gradient(var(--fg-separator), var(--fg-separator))" in panel_css
        and "#b3b3b3" not in panel_css,
    )
    check(
        "css tab icon size",
        "--fg-tab-icon-size: 18px" in tab_tokens
        and "width: var(--fg-tab-icon-size) !important" in tab_tokens
        and "height: var(--fg-tab-icon-size) !important" in tab_tokens,
    )
    check(
        "css tab icon no press scale",
        ".tabbrowser-tab:active .tab-icon-image" not in tabs
        and ".tabbrowser-tab .tab-icon-image" not in tabs,
    )
    check(
        "css tab icon smooth",
        "image-rendering: auto" in tab_tokens
        and "object-fit: contain" in tab_tokens
        and "flex: 0 0 var(--fg-tab-icon-size) !important" in tab_tokens
        and "image-rendering: crisp-edges" in tab_tokens,
    )
    check(
        "css tab throbber scaled",
        "--fg-tab-throbber-width: 540px" in tab_tokens
        and "width: var(--fg-tab-throbber-width) !important" in tab_tokens
        and "background-size: 100% 100% !important" in tab_tokens
        and "--fg-tab-throbber-width: 540px" in tabs,
    )
    check(
        "css favicon inverts in dark",
        "filter: invert(1)" not in tabs,
    )
    check(
        "css throbber not inverted",
        'favicon.svg"] .tab-throbber' not in tabs,
    )
    check(
        "css tab loading accent",
        "--tab-loading-fill: var(--fg-accent)" in tab_tokens
        and "#TabsToolbar[brighttext] .tab-throbber[progress]:not([selected])::before" in tabs
        and "fill: var(--fg-accent)" in tabs,
    )
    check(
        "css search chip theme surface",
        "#urlbar-search-mode-indicator" in css
        and "background-color: var(--fg-bg-3)" in css
        and "--button-background-color: var(--fg-bg-3)" in css,
    )
    check(
        "css no tab drop zones",
        "varanis-tab-dropzones" not in sidebar_css,
    )
    with zipfile.ZipFile(jar) as extra:
        sidebar_js = extra.read(
            "chrome/browser/content/browser/sidebar/browser-sidebar.js"
        ).decode()
        sidebar_customize = extra.read(
            "chrome/browser/content/browser/sidebar/sidebar-customize.mjs"
        ).decode()
        browser_ftl = extra.read(
            "localization/en-US/browser/browser.ftl"
        ).decode()
        content_area = extra.read(
            "chrome/browser/skin/classic/browser/tabbrowser/content-area.css"
        ).decode()
        browser_xhtml = extra.read(
            "chrome/browser/content/browser/browser.xhtml"
        ).decode()
        click_parent = extra.read("actors/ClickHandlerParent.sys.mjs").decode()
        link_parent = extra.read("actors/LinkHandlerParent.sys.mjs").decode()
        browser_context_ftl = extra.read(
            "localization/en-US/browser/browserContext.ftl"
        ).decode()
        tabbrowser_js = extra.read(
            "chrome/browser/content/browser/tabbrowser/tabbrowser.js"
        ).decode()
        favicon_loader = extra.read("modules/FaviconLoader.sys.mjs").decode()
        names = extra.namelist()
    split_css = tabs
    check(
        "css autocollapse icon inset fixed",
        "calc(var(--fg-tabs-tab-padding) + (var(--tab-min-height) - var(--fg-tab-icon-size)) / 2)" in split_css
        and ".varanis-tab-drag-group .varanis-tab-drag-label" in split_css
        and "font-weight: var(--font-weight-semibold, 600)" in split_css,
    )
    check(
        "css collapsed split tab border transparent",
        ":root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient=\"vertical\"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack > .tab-background" in split_css
        and "border-color: transparent !important;" in split_css,
    )
    check(
        "favicon svg size matches tab icon",
        "size: Math.ceil(18 * window.devicePixelRatio)" in tabbrowser_js
        and "const PREFERRED_WIDTH = 18;" in favicon_loader,
    )
    check(
        "link preview styled",
        "#statuspanel-label" in content_area
        and "border-radius: var(--border-radius-medium)" in content_area
        and "translateY(4px)" in content_area
        and "prefers-reduced-motion" in content_area,
    )
    check(
        "link preview native panel",
        'id="statuspanel"' in browser_xhtml
        and 'id="statuspanel-label"' in browser_xhtml,
    )
    check(
        "quick sites wired",
        "quickToggle" in sidebar_js
        and "quickUrls" in sidebar_js
        and "https://chatgpt.com/" in sidebar_customize
        and "https://chat.deepseek.com/" in sidebar_customize
        and "https://gemini.google.com/u/" in sidebar_customize
        and "https://claude.ai/" in sidebar_customize
        and "https://grok.com/" in sidebar_customize
        and "https://chat.qwen.ai/" in sidebar_customize
        and "https://www.kimi.com/" in sidebar_customize
        and "https://chat.z.ai/" in sidebar_customize
        and "varanis-gemini-account" in sidebar_customize,
    )
    check(
        "preview overlay wired",
        "VaranisPreviewLink" in click_parent
        and "data.shiftKey" in click_parent
        and "if (!tab)" in link_parent
        and "varanis-link-preview" in sidebar_js
        and "installLinkPreviewEsc" in sidebar_js
        and ".varanis-link-preview-body" in css
        and "scale(0.97)" in css
        and "varanis-link-preview-close" in css
        and "previewContextURL" in sidebar_js
        and "gContextMenu?.linkURL" in sidebar_js
        and "gContextMenu?.mediaURL" in sidebar_js
        and "varanis-context-open-preview" in browser_context_ftl
        and "Open in preview" in browser_context_ftl
        and "chrome/browser/content/browser/varanis-preview.xhtml" not in names,
    )
    check(
        "sidebar no tab drop zones",
        "varanis-tab-dropzones" not in sidebar_js
        and "varanis-tab-drop-split" not in sidebar_js
        and "varanis-tab-drop-split" not in browser_ftl
        and "varanis-tab-drop-window" not in browser_ftl,
    )
    check(
        "css findbar top bar",
        ".browserContainer > findbar" in css
        and "border-bottom: 1px solid var(--chrome-content-separator-color)" in css
        and "margin-top: calc(-1 * (28px + 12px + 1px))" in css
        and 'findbar [anonid="findbar-textbox-wrapper"]' in css
        and "mask-image: url(\"chrome://global/skin/icons/search-glass.svg\")" in css
        and "order: 2" in css,
    )
    check(
        "css urlbar text stable",
        "#urlbar[persistsearchterms]" in css
        and "margin-inline-end: 0 !important" in css
        and "var(--urlbar-input-gap)" in css,
    )
    menu_start = sidebar_css.find("#varanis-workspace-menu {")
    menu_block = (
        sidebar_css[menu_start : sidebar_css.find("}", menu_start)]
        if menu_start >= 0
        else ""
    )
    check(
        "css workspace menu design",
        "--panel-padding: 4px" in menu_block
        and "--panel-background-color: var(--fg-bg)" in menu_block
        and "--panel-border-color: var(--fg-border)" in menu_block
        and "--panel-width" in menu_block
        and "--menuitem-border-radius: 6px" in menu_block
        and "#varanis-workspace-menu > menuitem[_moz-menuactive]:not([disabled])" in sidebar_css,
        menu_block[:120],
    )
    check(
        "css placeholder glides",
        "left var(--fg-tab-drag-motion)" in tabs
        and "top var(--fg-tab-drag-motion)" in tabs,
    )
    for index, text in enumerate(newtab):
        check(f"newtab {index} panel motion", "--fg-motion-panel: 180ms" in text)
        check(
            f"newtab {index} customize motion",
            "transform var(--fg-motion-panel) var(--fg-ease)" in text,
        )

    root = ROOT / "build" / "firefox" / "omni.ja"
    if not root.exists():
        return
    with zipfile.ZipFile(root) as bundle:
        tokens = bundle.read(
            "chrome/toolkit/skin/classic/global/design-system/tokens-shared.css"
        ).decode()
        page_nav = bundle.read(
            "chrome/toolkit/content/global/elements/moz-page-nav.css"
        ).decode()
    check("css panel motion token", "--fg-motion-panel: 180ms" in tokens)
    check(
        "css page nav logo",
        "about-logo-accent.svg" in page_nav
        and "fill: var(--fg-accent)" in page_nav
        and "fill: #000000" not in page_nav
        and "fill: #ffffff" not in page_nav,
    )
    check(
        "css taskbar app hides tabs sensor",
        "[taskbartab]" in css
        and "#varanis-tabs-sensor" in css
        and "#varanis-tabs-slot" in css,
    )
    check(
        "css popup hides tabs",
        '[chromehidden~="toolbar"]' in css
        and "[popupwindow]" in css
        and '[windowtype="popup"]' in css,
    )
    check(
        "css fullscreen tabs settle",
        ":root[fg-tabs-settling] #vertical-tabs-container" in sidebar_css,
    )
    check(
        "css app identity chip",
        "#trust-icon-container" in css
        and "#identity-permission-box" in css
        and "max-width: 32px" in css,
    )
    check(
        "css app and popup content borderless",
        ".browserContainer" in css and "border: 0 !important" in css,
    )
    check(
        "css app trust hover",
        "#trust-icon-container:hover" in css
        and "#trust-icon-container:active" in css
        and "#trust-icon-container:focus-visible" in css,
    )
    check(
        "css app hides extension button",
        "#ublock0_raymondhill_net-browser-action" in css
        and ".unified-extensions-item" in css,
    )
    for index, text in enumerate(newtab):
        check(
            f"newtab {index} logo accent",
            "fill: var(--fg-accent)" in text and "fill: #000000" not in text,
        )
        check(
            f"newtab {index} dark logo",
            ".darkWallpaper .logo-and-wordmark .logo" in text
            and "fill: var(--fg-accent)" in text
            and "fill: #ffffff" not in text
        )
        check(
            f"newtab {index} accent logo",
            "about-logo-accent.svg" in text,
        )
    with zipfile.ZipFile(jar) as bundle:
        about_dialog = bundle.read(
            "chrome/browser/content/browser/aboutDialog.css"
        ).decode()
        profile_selector = bundle.read(
            "chrome/browser/content/browser/profiles/profile-selector.css"
        ).decode()
        private_page = bundle.read(
            "chrome/browser/skin/classic/browser/privatebrowsing/aboutPrivateBrowsing.css"
        ).decode()
        about_logo = bundle.read(
            "chrome/browser/content/branding/about-logo.svg"
        ).decode()
        about_logo_accent = bundle.read(
            "chrome/browser/content/branding/about-logo-accent.svg"
        ).decode()
        favicon = bundle.read(
            "chrome/browser/content/branding/favicon.svg"
        ).decode()
        browser_js = bundle.read(
            "chrome/browser/content/browser/browser.js"
        ).decode()
        newtab_html = bundle.read(
            "chrome/browser/builtin-addons/newtab/prerendered/activity-stream.html"
        ).decode()
        preferences = bundle.read(
            "chrome/browser/content/browser/preferences/preferences.xhtml"
        ).decode()
    check(
        "about dialog accent logo",
        "about-logo-accent.svg" in about_dialog
        and "fill: var(--fg-accent)" in about_dialog
        and "fill: #ffffff" not in about_dialog,
    )
    check(
        "profile selector dark logo",
        ".logo {" in profile_selector
        and "filter: invert(1)" not in profile_selector,
    )
    check(
        "private page accent logo",
        "about-logo-accent.svg" in private_page
        and "fill: var(--fg-accent)" in private_page
        and "fill: #ffffff" not in private_page,
    )
    check(
        "about logo wrapper",
        "<svg" in about_logo
        and "data:image/png;base64," in about_logo,
    )
    check(
        "about logo accent wrapper",
        "<svg" in about_logo_accent
        and "data:image/png;base64," in about_logo_accent,
    )
    check(
        "favicon wrapper",
        "<svg" in favicon
        and "data:image/png;base64," in favicon,
    )
    check(
        "favicon refs",
        "favicon.svg" in browser_js
        and "icon32.png" not in browser_js
        and "favicon.svg" in newtab_html
        and "icon32.png" not in newtab_html
        and "favicon.svg" in preferences,
    )
    version_file = ROOT / "build" / "firefox" / "varanis.version"
    check(
        "installed version marker",
        version_file.exists()
        and version_file.read_text().strip() == (ROOT / "VERSION").read_text().strip(),
        str(version_file),
    )



def check_brand():
    app_ini = ROOT / "build" / "firefox" / "application.ini"
    if app_ini.exists():
        text = app_ini.read_text()
        check("brand name", "Name=Varanis" in text)
        check("brand vendor", "Vendor=Varanis" in text)
        check("brand remote name", "RemotingName=varanis" in text)
    app_bin = ROOT / "build" / "firefox" / "firefox-bin"
    if app_bin.exists():
        data = app_bin.read_bytes()
        check(
            "brand binary vendor",
            data.count(b"Mozilla\x00") == 0 and data.count(b"Varanis\x00") >= 1,
            str(data.count(b"Mozilla\x00")),
        )
        check(
            "brand binary remoting name",
            data.count(b"firefox-esr\x00") == 0 and data.count(b"varanis\x00") >= 1,
            str(data.count(b"firefox-esr\x00")),
        )
        check(
            "brand binary app name kept",
            data.count(b"Firefox\x00") == 1,
            str(data.count(b"Firefox\x00")),
        )
    libxul = ROOT / "build" / "firefox" / "libxul.so"
    if libxul.exists():
        data = libxul.read_bytes()
        check(
            "brand mpris service name",
            data.count(b"org.mpris.MediaPlayer2.firefox") == 0
            and data.count(b"org.mpris.MediaPlayer2.varanis") == 1,
            str(data.count(b"org.mpris.MediaPlayer2.firefox")),
        )
        check(
            "brand mpris track path",
            data.count(b"/org/mpris/MediaPlayer2/firefox") == 0
            and data.count(b"/org/mpris/MediaPlayer2/varanis") == 1,
            str(data.count(b"/org/mpris/MediaPlayer2/firefox")),
        )
    browser_jar = ROOT / "build" / "firefox" / "browser" / "omni.ja"
    if browser_jar.exists():
        with zipfile.ZipFile(browser_jar) as bundle:
            brand_ftl = bundle.read(
                "localization/en-US/branding/brand.ftl"
            ).decode()
            appmenu = bundle.read(
                "localization/en-US/browser/appmenu.ftl"
            ).decode()
            pair = bundle.read(
                "localization/en-US/browser/preferences/fxaPairDevice.ftl"
            ).decode()
            opentabs = bundle.read(
                "chrome/browser/content/browser/tabbrowser/opentabs.css"
            ).decode()
            opentabs_split = bundle.read(
                "chrome/browser/content/browser/tabbrowser/opentabs-splitview.css"
            ).decode()
        check(
            "brand vendor stays Mozilla",
            "-vendor-short-name = Mozilla" in brand_ftl
            and "-brand-short-name = Varanis" in brand_ftl,
        )
        check(
            "account strings name Mozilla account",
            "Sign in to your Mozilla account" in appmenu,
        )
        check(
            "pair device strings name Firefox mobile",
            "Open Firefox on your mobile device." in pair,
        )
        check(
            "split picker flat background",
            "linear-gradient(#f0ebfd" not in opentabs
            and "linear-gradient(to bottom, light-dark(#f0ebfd" not in opentabs_split
            and "var(--fg-bg-2" in opentabs
            and "var(--fg-bg-2" in opentabs_split,
        )
    gre_jar = ROOT / "build" / "firefox" / "omni.ja"
    if gre_jar.exists():
        with zipfile.ZipFile(gre_jar) as bundle:
            troubleshoot = bundle.read("modules/Troubleshoot.sys.mjs").decode()
        check(
            "support snapshot names Varanis",
            'name: "Varanis",' in troubleshoot,
        )
    distribution = ROOT / "build" / "firefox" / "distribution" / "distribution.ini"
    if distribution.exists():
        text = distribution.read_text()
        check("brand distribution id", "id=varanis" in text and "about=Varanis" in text)
    desktop = ROOT / "assets" / "varanis.desktop"
    if desktop.exists():
        text = desktop.read_text()
        check(
            "brand desktop entry",
            "Name=Varanis" in text
            and "Exec=varanis %u" in text
            and "Icon=varanis" in text
            and "StartupWMClass=varanis" in text,
        )
        check(
            "desktop entry fields",
            "Type=Application" in text
            and "StartupNotify=true" in text
            and "Categories=Network;WebBrowser;" in text
            and "MimeType=text/html;" in text
            and "application/xhtml+xml" in text,
            text,
        )
    readme = ROOT / "README.md"
    esr_version = (ROOT / "ESR_VERSION").read_text().strip()
    if readme.exists():
        check(
            "readme esr not hardcoded",
            esr_version not in readme.read_text(),
            esr_version,
        )
    metainfo = ROOT / "packaging" / "common" / "org.varanis.Varanis.metainfo.xml"
    if metainfo.exists():
        text = metainfo.read_text()
        version = (ROOT / "VERSION").read_text().strip()
        check(
            "brand metainfo",
            "<id>org.varanis.Varanis</id>" in text
            and f'<release version="{version}"' in text
            and "varanis.desktop" in text,
        )
    check(
        "brand logo source",
        (ROOT / "assets" / "icons" / "varanis-logo-circle.png").exists(),
    )
    logo_source = ROOT / "assets" / "icons" / "varanis-logo-circle.png"
    check(
        "brand logo png",
        logo_source.exists()
        and logo_source.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n",
    )
    check(
        "brand old icon removed",
        not (ROOT / "assets" / "icons" / "firegila-512.png").exists(),
    )
    check(
        "brand rendered icon",
        (ROOT / "build" / "icons" / "icon512.png").exists(),
    )
    pref_file = ROOT / "build" / "firefox" / "defaults" / "pref" / "varanis.js"
    if pref_file.exists():
        pref_text = pref_file.read_text()
        check(
            "performance defaults",
            'pref("media.ffmpeg.vaapi.enabled", true);' in pref_text
            and 'pref("gfx.canvas.accelerated.cache-size", 512);' in pref_text
            and 'pref("gfx.content.skia-font-cache-size", 20);' in pref_text
            and 'pref("image.mem.decode_bytes_at_a_time", 32768);' in pref_text,
        )
    launcher = ROOT / "assets" / "varanis-launcher.sh"
    if launcher.exists():
        text = launcher.read_text()
        check(
            "brand launcher profiles",
            ".varanis" in text and ".firegila" in text,
        )
        check(
            "launcher desktop identity",
            "MOZ_DESKTOP_FILE_NAME" in text
            and "PULSE_PROP" in text
            and "application.name=Varanis" in text
            and "application.icon_name=varanis" in text
            and "--class varanis --name varanis" in text,
            text,
        )
    hooks = (
        ROOT / "packaging" / "deb" / "postinst",
        ROOT / "packaging" / "deb" / "postrm",
        ROOT / "packaging" / "rpm" / "varanis.spec.in",
        ROOT / "packaging" / "arch" / "varanis.install",
        ROOT / "scripts" / "install.sh",
    )
    for hook in hooks:
        text = hook.read_text()
        check(
            f"desktop cache hooks {hook.relative_to(ROOT)}",
            "command -v update-desktop-database" in text
            and "command -v gtk-update-icon-cache" in text
            and ("kbuildsycoca" not in text or "command -v kbuildsycoca" in text),
            str(hook),
        )
    tarball = (ROOT / "scripts" / "packages" / "tarball.sh").read_text()
    install = (ROOT / "scripts" / "install.sh").read_text()
    check(
        "tarball icon set",
        "for size in 16 32 48 64 128 256" in tarball
        and 'icon${size}.png' in tarball
        and "varanis.svg" in tarball,
    )
    check(
        "user install desktop metadata",
        "for size in 16 32 48 64 128 256" in install
        and "share/metainfo" in install
        and "org.varanis.Varanis.metainfo.xml" in install
        and 'Exec="%s" %%u' in install,
    )



def check_newtab_shortcuts():
    jar = ROOT / "build" / "firefox" / "browser" / "omni.ja"
    if not jar.exists():
        return
    with zipfile.ZipFile(jar) as bundle:
        js = bundle.read(
            "chrome/browser/builtin-addons/newtab/data/content/activity-stream.bundle.js"
        ).decode()
        stream = bundle.read(
            "chrome/browser/builtin-addons/newtab/lib/ActivityStream.sys.mjs"
        ).decode()
        feed = bundle.read(
            "chrome/browser/builtin-addons/newtab/lib/TopSitesFeed.sys.mjs"
        ).decode()
    check("newtab shortcut limit pref", "varanisShortcutsMax" in stream)
    check("newtab shortcut limit helper", "varanisShortcutLimit" in js)
    check(
        "newtab shortcut limit select",
        'id: "shortcut-limit"' in js and "row-selector" not in js,
    )
    check(
        "newtab shortcut limit cap",
        "maxShortcuts" in js
        and "VaranisShortcutsMax" in js
        and "shortcutsMax" in js
        and "topSitesRowsCount" not in js,
    )
    check(
        "newtab shortcut feed limit",
        "SHORTCUTS_MAX_PREF" in feed and "ROWS_PREF" not in feed,
    )


def check_bundled_extension():
    asset = ROOT / "assets" / "uBlock0@raymondhill.net.xpi"
    built = (
        ROOT
        / "build"
        / "firefox"
        / "distribution"
        / "extensions"
        / "uBlock0@raymondhill.net.xpi"
    )
    if not asset.exists() or not built.exists():
        check("uBlock extension present", False, f"{asset} or {built}")
        return
    with zipfile.ZipFile(asset) as bundle:
        asset_manifest = json.loads(bundle.read("manifest.json"))
    with zipfile.ZipFile(built) as bundle:
        built_manifest = json.loads(bundle.read("manifest.json"))
    version = asset_manifest.get("version")
    check("uBlock extension current", version == UBLOCK_VERSION, str(version))
    check(
        "uBlock extension bundled",
        built_manifest.get("version") == version
        and built_manifest.get("name") == asset_manifest.get("name"),
        f"{built_manifest.get('version')} {built_manifest.get('name')}",
    )


def free_port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def wait_port(port, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        try:
            socket.create_connection((HOST, port), 1).close()
            return True
        except OSError:
            time.sleep(0.25)
    return False


class Marionette:
    def __init__(self, port):
        self.sock = socket.create_connection((HOST, port), 20)
        self.sock.settimeout(90)
        self.seq = 0

    def recv(self):
        buf = b""
        while b":" not in buf:
            chunk = self.sock.recv(1)
            if not chunk:
                raise RuntimeError("marionette closed")
            buf += chunk
        size = int(buf.split(b":")[0])
        data = b""
        while len(data) < size:
            data += self.sock.recv(size - len(data))
        return json.loads(data)

    def send(self, msg):
        data = json.dumps(msg).encode()
        self.sock.sendall(str(len(data)).encode() + b":" + data)

    def call(self, name, params):
        self.seq += 1
        self.send([0, self.seq, name, params])
        while True:
            msg = self.recv()
            if msg[1] == self.seq:
                if msg[2]:
                    raise RuntimeError(msg[2])
                return msg[3]

    def init(self):
        self.recv()
        self.call("WebDriver:NewSession", {"capabilities": {}})
        self.call("Marionette:SetContext", {"value": "chrome"})

    def js(self, body, timeout=60000):
        script = (
            "const done=arguments[arguments.length-1];(async()=>{try{"
            + body
            + "}catch(e){done(JSON.stringify({error:String(e),stack:e.stack}));}})();"
        )
        return self.call(
            "WebDriver:ExecuteAsyncScript",
            {
                "script": script,
                "args": [],
                "scriptTimeout": timeout,
                "sandbox": "system",
            },
        )

    def value(self, body, timeout=60000) -> Any:
        result = self.js(body, timeout)
        if isinstance(result, dict):
            value = result.get("value", result)
        else:
            value = result
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return value

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class Browser:
    def __init__(self, prefs, tag):
        self.tag = tag
        self.temp = Path(tempfile.mkdtemp(prefix=f"varanis-{tag}-"))
        self.profile = self.temp / "profile"
        self.home = self.temp / "home"
        self.profile.mkdir()
        self.home.mkdir()
        self.log = self.temp / "browser.log"
        self.port = free_port()
        with open(self.profile / "user.js", "w") as handle:
            for name, value in prefs.items():
                if isinstance(value, bool):
                    handle.write(
                        f"user_pref({json.dumps(name)}, {'true' if value else 'false'});\n"
                    )
                elif isinstance(value, int):
                    handle.write(f"user_pref({json.dumps(name)}, {value});\n")
                else:
                    handle.write(f"user_pref({json.dumps(name)}, {json.dumps(value)});\n")
            handle.write(f'user_pref("marionette.port", {self.port});\n')
        self.proc = None
        self.m = None

    def log_tail(self, count=3):
        if not self.log.exists():
            return ""
        lines = self.log.read_text(errors="replace").splitlines()
        return " | ".join(lines[-count:])

    def start(self):
        env = dict(os.environ)
        env["HOME"] = str(self.home)
        env["MOZ_HEADLESS"] = "1"
        port = self.port
        with open(self.log, "ab") as log:
            self.proc = subprocess.Popen(
                [
                    str(BIN),
                    "--no-remote",
                    "--profile",
                    str(self.profile),
                    "--marionette",
                    "--remote-allow-system-access",
                    "--new-instance",
                ],
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        if not wait_port(port):
            raise RuntimeError(
                f"{self.tag}: marionette did not start: {self.log_tail()}"
            )
        try:
            self.m = Marionette(port)
            self.m.init()
        except Exception as exc:
            raise RuntimeError(
                f"{self.tag}: marionette session failed: {exc}: {self.log_tail()}"
            ) from exc
        return self.m

    def stop(self):
        try:
            if self.m:
                try:
                    self.m.js("Services.startup.quit(Ci.nsIAppStartup.eForceQuit); done('bye');", 10000)
                except Exception:
                    pass
                self.m.close()
            if self.proc:
                try:
                    self.proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    try:
                        self.proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        pass
        finally:
            self.scan_log()

    def scan_log(self):
        if not self.log.exists():
            return
        ignored = (
            "Certificates.sys.mjs",
            "sourceWin is undefined",
            "Couldn't build a valid uri",
            "Node.contains: Argument 1 does not implement interface Node",
            "ConduitsChild",
            "PortDisconnect",
            "Document was unloaded",
            "Passed-in video frame is",
            "Actor 'Conduits' destroyed",
            "workers/require.js",
        )
        errors = []
        for line in self.log.read_text(errors="replace").splitlines():
            if "JavaScript error" not in line and "TypeError" not in line:
                continue
            if any(text in line for text in ignored):
                continue
            errors.append(line)
        check(f"{self.tag} log clean", not errors, " | ".join(errors[:3]))

    def cleanup(self):
        shutil.rmtree(self.temp, ignore_errors=True)


def wait_for(m, predicate, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        result = m.value(
            "done(JSON.stringify({ready: !!(" + predicate + ")}));"
        )
        if isinstance(result, dict) and result.get("ready"):
            return True
        time.sleep(0.15)
    raise RuntimeError(f"wait_for timed out: {predicate[:80]}")


COMMON_PREFS = {
    "browser.startup.page": 1,
    "varanis.workspaces.enabled": False,
}


def drag_body(dragged, target_x, target_y, check_during=""):
    return f"""
    const dragged = {dragged};
    const dr = dragged.getBoundingClientRect();
    const dt = new DataTransfer();
    dt.mozSetDataAt({json.dumps(TAB)}, dragged, 0);
    dt.effectAllowed = "move";
    dragged._dragData = {{
      movingTabs: [dragged],
      movingTabsSet: new Set([dragged]),
      fromTabList: false,
      offsetX: 0,
      offsetY: 0,
      screenX: dr.left + dr.width / 2,
      screenY: dr.top + dr.height / 2,
    }};
    const ev = (type, x, y) => new DragEvent(type, {{
      bubbles: true,
      cancelable: true,
      clientX: x,
      clientY: y,
      screenX: x,
      screenY: y,
      dataTransfer: dt,
    }});
    gBrowser.tabContainer.dispatchEvent(ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2));
    await new Promise(r => setTimeout(r, 80));
    {check_during}
    """


def test_launcher_cache():
    temp = Path(tempfile.mkdtemp(prefix="varanis launcher "))
    try:
        launcher = temp / "varanis"
        shutil.copy(ROOT / "assets" / "varanis-launcher.sh", launcher)
        launcher.chmod(0o755)
        (temp / "varanis.version").write_text("1.4\n")
        fake = temp / "firefox"
        fake.write_text(
            "#!/bin/sh\n"
            'if [ -n "$VARANIS_TEST_CAPTURE" ]; then\n'
            '  printf "%s\\n%s\\n%s\\n" "$MOZ_DESKTOP_FILE_NAME" '
            '"$PULSE_PROP" "$*" > "$VARANIS_TEST_CAPTURE"\n'
            "fi\n"
            "exit 0\n"
        )
        fake.chmod(0o755)

        first = temp / "first"
        (first / "startupCache").mkdir(parents=True)
        (first / ".varanis-version").write_text("1.3\n")
        subprocess.run(
            [str(launcher), "--profile", str(first)],
            check=True,
            timeout=20,
        )
        check(
            "launcher purges cache on update",
            not (first / "startupCache").exists()
            and (first / ".varanis-version").read_text().strip() == "1.4",
            str(first),
        )

        second = temp / "second"
        (second / "startupCache").mkdir(parents=True)
        (second / ".varanis-version").write_text("1.4\n")
        subprocess.run(
            [str(launcher), "--profile", str(second)],
            check=True,
            timeout=20,
        )
        check(
            "launcher keeps cache on same version",
            (second / "startupCache").exists()
            and (second / ".varanis-version").read_text().strip() == "1.4",
            str(second),
        )

        third = temp / "third"
        (third / "startupCache").mkdir(parents=True)
        subprocess.run(
            [str(launcher), "--profile", str(third)],
            check=True,
            timeout=20,
        )
        check(
            "launcher purges cache without marker",
            not (third / "startupCache").exists()
            and (third / ".varanis-version").read_text().strip() == "1.4",
            str(third),
        )

        home = temp / "home"
        default = home / ".varanis"
        (default / "startupCache").mkdir(parents=True)
        env = dict(os.environ)
        env["HOME"] = str(home)
        subprocess.run(
            [str(launcher)],
            check=True,
            timeout=20,
            env=env,
        )
        check(
            "launcher purges default profile cache",
            not (default / "startupCache").exists()
            and (default / ".varanis-version").read_text().strip() == "1.4",
            str(default),
        )

        legacy_home = temp / "legacy-home"
        legacy = legacy_home / ".firegila"
        legacy.mkdir(parents=True)
        (legacy / "keep.txt").write_text("keep\n")
        env = dict(os.environ)
        env["HOME"] = str(legacy_home)
        subprocess.run([str(launcher)], check=True, timeout=20, env=env)
        moved = legacy_home / ".varanis"
        check(
            "launcher moves old profile",
            moved.is_dir()
            and (moved / "keep.txt").read_text() == "keep\n"
            and not legacy.exists(),
            str(legacy_home),
        )

        both_home = temp / "both-home"
        (both_home / ".varanis").mkdir(parents=True)
        old = both_home / ".firegila"
        old.mkdir()
        (old / "keep.txt").write_text("keep\n")
        env = dict(os.environ)
        env["HOME"] = str(both_home)
        subprocess.run([str(launcher)], check=True, timeout=20, env=env)
        check(
            "launcher keeps old profile when new exists",
            old.is_dir() and (old / "keep.txt").exists(),
            str(both_home),
        )

        capture_home = temp / "capture home"
        capture_home.mkdir(parents=True)
        capture_profile = capture_home / "profile"
        capture_file = temp / "captured env.txt"
        env = dict(os.environ)
        env["HOME"] = str(capture_home)
        env["PULSE_PROP"] = "media.role=music"
        env["VARANIS_TEST_CAPTURE"] = str(capture_file)
        subprocess.run(
            [str(launcher), "--profile", str(capture_profile)],
            check=True,
            timeout=20,
            env=env,
        )
        lines = capture_file.read_text().splitlines()
        desktop_name = lines[0] if lines else ""
        pulse_prop = lines[1] if len(lines) > 1 else ""
        args = lines[2] if len(lines) > 2 else ""
        check(
            "launcher desktop app id",
            desktop_name == "varanis",
            desktop_name,
        )
        check(
            "launcher pulse identity merge",
            "media.role=music" in pulse_prop
            and pulse_prop.endswith(
                "application.name=Varanis application.icon_name=varanis"
            ),
            pulse_prop,
        )
        check(
            "launcher x11 class args",
            "--class varanis" in args
            and "--name varanis" in args
            and f"--profile {capture_profile}" in args,
            args,
        )
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def test_install_tarball():
    temp = Path(tempfile.mkdtemp(prefix="varanis install "))
    try:
        src = temp / "src"
        app = src / "varanis"
        (app / "icons").mkdir(parents=True)
        shutil.copy(
            ROOT / "assets" / "varanis.desktop", app / "varanis.desktop"
        )
        shutil.copy(
            ROOT / "packaging" / "common" / "org.varanis.Varanis.metainfo.xml",
            app / "org.varanis.Varanis.metainfo.xml",
        )
        binary = app / "varanis"
        binary.write_text("#!/bin/sh\n")
        binary.chmod(0o755)
        sizes = (16, 32, 48, 64, 128, 256)
        for size in sizes:
            (app / "icons" / f"icon{size}.png").write_bytes(b"png")
        (app / "icons" / "varanis.png").write_bytes(b"png512")
        (app / "icons" / "varanis.svg").write_text("<svg/>\n")
        tarball = temp / "varanis-test.tar.xz"
        subprocess.run(
            ["tar", "-cJf", str(tarball), "-C", str(src), "varanis"],
            check=True,
            timeout=60,
        )
        prefix = temp / "prefix with space"
        fakebin = temp / "fakebin"
        fakebin.mkdir()
        cache_log = temp / "cache.log"
        for name in (
            "update-desktop-database",
            "gtk-update-icon-cache",
            "kbuildsycoca6",
        ):
            tool = fakebin / name
            tool.write_text(
                "#!/bin/sh\n"
                f'echo "{name} $*" >> "$VARANIS_CACHE_LOG"\n'
            )
            tool.chmod(0o755)
        env = dict(os.environ)
        env["PREFIX"] = str(prefix)
        env["VARANIS_CACHE_LOG"] = str(cache_log)
        env["PATH"] = f"{fakebin}{os.pathsep}{env.get('PATH', '')}"
        subprocess.run(
            [str(ROOT / "scripts" / "install.sh"), str(tarball)],
            check=True,
            timeout=120,
            env=env,
        )
        desktop = prefix / "share" / "applications" / "varanis.desktop"
        text = desktop.read_text()
        exec_line = next(
            (line for line in text.splitlines() if line.startswith("Exec=")),
            "",
        )
        check(
            "install desktop exec quoted path",
            exec_line == f'Exec="{prefix}/bin/varanis" %u',
            exec_line,
        )
        icons = [
            prefix
            / "share"
            / "icons"
            / "hicolor"
            / f"{size}x{size}"
            / "apps"
            / "varanis.png"
            for size in (*sizes, 512)
        ]
        icons.append(
            prefix
            / "share"
            / "icons"
            / "hicolor"
            / "scalable"
            / "apps"
            / "varanis.svg"
        )
        check(
            "install icon set",
            all(path.exists() for path in icons),
            str([str(path) for path in icons if not path.exists()]),
        )
        metainfo = (
            prefix
            / "share"
            / "metainfo"
            / "org.varanis.Varanis.metainfo.xml"
        )
        check("install metainfo", metainfo.exists(), str(metainfo))
        caches = cache_log.read_text() if cache_log.exists() else ""
        check(
            "install cache refresh",
            "update-desktop-database" in caches
            and "gtk-update-icon-cache" in caches
            and "kbuildsycoca6" in caches,
            caches,
        )
        validator = shutil.which("desktop-file-validate")
        if validator:
            result = subprocess.run(
                [validator, str(desktop)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            check(
                "install desktop validates",
                result.returncode == 0,
                result.stderr.strip(),
            )
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def test_rename_migration():
    version = (ROOT / "VERSION").read_text().strip()
    b = Browser(
        {
            **COMMON_PREFS,
            "firegila.sidebar.width": 321,
            "firegila.sidebar.autoHideTabs": True,
            "firegila.version": "1.5",
            "browser.newtabpage.activity-stream.firegilaShortcutsMax": 48,
        },
        "rename",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        done(JSON.stringify({
          width: Services.prefs.getIntPref("varanis.sidebar.width", 0),
          autoHide: Services.prefs.getBoolPref("varanis.sidebar.autoHideTabs", false),
          limit: Services.prefs.getIntPref("browser.newtabpage.activity-stream.varanisShortcutsMax", 0),
          version: Services.prefs.getStringPref("varanis.version", ""),
          guard: Services.prefs.getBoolPref("varanis.migration.rename.v1", false),
        }));
        """)
        check("rename imports int pref", result.get("width") == 321, str(result))
        check("rename imports bool pref", result.get("autoHide") is True, str(result))
        check("rename imports shortcut limit", result.get("limit") == 48, str(result))
        check("rename skips version pref", result.get("version") == version, str(result))
        check("rename guard set", result.get("guard") is True, str(result))
    finally:
        b.stop()
        b.cleanup()


def test_weather_removed():
    prefs_file = ROOT / "build" / "firefox" / "defaults" / "pref" / "varanis.js"
    if prefs_file.exists():
        check("weather prefs removed", "weather" not in prefs_file.read_text().lower())

    b = Browser(
        {
            **COMMON_PREFS,
            "browser.newtabpage.activity-stream.widgets.weather.enabled": True,
        },
        "weather-off",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1200)); done('ok');", 30000)
        result = m.value(r"""
        const names = [
          "browser.newtabpage.activity-stream.showWeather",
          "browser.newtabpage.activity-stream.system.showWeather",
          "browser.newtabpage.activity-stream.widgets.system.weather.enabled",
          "browser.newtabpage.activity-stream.widgets.weather.enabled",
        ];
        done(JSON.stringify(names.map(name => ({
          name,
          value: Services.prefs.getBoolPref(name, true),
          locked: Services.prefs.prefIsLocked(name),
        }))));
        """)
        check(
            "weather disabled",
            len(result) == 4 and all(item.get("value") is False for item in result),
            str(result),
        )
        check(
            "weather locked",
            len(result) == 4 and all(item.get("locked") is True for item in result),
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_horizontal():
    b = Browser(COMMON_PREFS, "horizontal")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)

        state = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const tabs = [];
        for (let i = 0; i < 4; i++) tabs.push(mk("about:blank?h" + i));
        await new Promise(r => setTimeout(r, 500));
        window.VaranisTabDrag.testMode = true;
        done(JSON.stringify({ controller: !!window.VaranisTabDrag, bookmarks: !!window.VaranisBookmarks }));
        """)
        check("horizontal controller", state.get("controller") is True)
        check("bookmarks controller", state.get("bookmarks") is True)

        prefs = m.value(r"""
        const names = [
          "services.sync.engine.bookmarks",
          "services.sync.engine.tabs",
          "services.sync.prefs.sync.browser.newtabpage.pinned",
          "services.sync.engine.passwords",
          "browser.toolbars.bookmarks.visibility",
        ];
        const out = {};
        for (const name of names) {
          let value;
          try { value = Services.prefs.getBoolPref(name); }
          catch (e) { try { value = Services.prefs.getStringPref(name); } catch (e2) { value = null; } }
          out[name] = { value, locked: Services.prefs.prefIsLocked(name) };
        }
        done(JSON.stringify(out));
        """)
        check(
            "sync bookmarks locked off",
            prefs["services.sync.engine.bookmarks"] == {"value": False, "locked": True},
            str(prefs.get("services.sync.engine.bookmarks")),
        )
        check(
            "sync tabs locked off",
            prefs["services.sync.engine.tabs"] == {"value": False, "locked": True},
            str(prefs.get("services.sync.engine.tabs")),
        )
        check(
            "pinned pref locked",
            prefs["services.sync.prefs.sync.browser.newtabpage.pinned"]
            == {"value": False, "locked": True},
            str(prefs.get("services.sync.prefs.sync.browser.newtabpage.pinned")),
        )
        check(
            "passwords sync on",
            prefs["services.sync.engine.passwords"] == {"value": True, "locked": False},
            str(prefs.get("services.sync.engine.passwords")),
        )
        check(
            "bookmarks toolbar locked off",
            prefs["browser.toolbars.bookmarks.visibility"]
            == {"value": "never", "locked": True},
            str(prefs.get("browser.toolbars.bookmarks.visibility")),
        )

        residual = m.value(r"""
        const ids = [
          "sync-tabs-menuitem",
          "menu_openFirefoxView",
          "bookmarksToolbarFolderMenu",
          "bookmarksToolbarSeparator",
          "PersonalToolbar",
          "context_reopenInContainer",
          "context-openlinkincontainertab",
          "context-openlinkinusercontext-menu",
          "placesContext_open:newcontainertab",
          "menu_newUserContext",
          "urlbarView-context-menu-open-in-container-tab",
        ];
        const hidden = {};
        for (const id of ids) {
          const el = document.getElementById(id);
          const rect = el?.getBoundingClientRect();
          hidden[id] = !el || getComputedStyle(el).display === "none" ||
            (!rect.width && !rect.height);
        }
        const key = document.getElementById("viewBookmarksToolbarKb");
        done(JSON.stringify({ hidden, key: !!key }));
        """)
        for name, value in residual.get("hidden", {}).items():
            check(f"hidden {name}", value is True)
        check("bookmarks toolbar key removed", residual.get("key") is False)

        dialog = m.value(r"""
        let win = window.openDialog(
          "chrome://browser/content/preferences/dialogs/syncChooseWhatToSync.xhtml",
          "",
          "chrome,centerscreen,resizable",
          {}
        );
        await new Promise(r => setTimeout(r, 500));
        const out = {
          bookmarks: !!win.document.querySelector(".sync-engine-bookmarks"),
          tabs: !!win.document.querySelector(".sync-engine-tabs"),
          passwords: !!win.document.querySelector(".sync-engine-passwords"),
        };
        win.close();
        done(JSON.stringify(out));
        """)
        check("sync dialog no bookmarks row", dialog.get("bookmarks") is False)
        check("sync dialog no tabs row", dialog.get("tabs") is False)
        check("sync dialog keeps passwords", dialog.get("passwords") is True)

        drag = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const tabs = Array.from(gBrowser.tabs).filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?h"));
        const dragged = tabs[1];
        const target = tabs[3];
        const tr = target.getBoundingClientRect();
        const before = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
        dt.effectAllowed = "move";
        const dr = dragged.getBoundingClientRect();
        dragged._dragData = {
          movingTabs: [dragged], movingTabsSet: new Set([dragged]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2));
        await new Promise(r => setTimeout(r, 80));
        const button = document.getElementById("tabs-newtab-button");
        const buttonHidden = getComputedStyle(button).visibility === "hidden";
        const go = { x: tr.left + 6, y: tr.top + tr.height / 2 };
        for (let i = 0; i < 5; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 30));
        }
        const placeholder = document.getElementById("varanis-tab-drop-placeholder");
        const placeholderHidden = !placeholder || placeholder.hidden;
        const ghost = window.VaranisTabDrag.dragImage;
        const ghostRect = ghost?.getBoundingClientRect();
        const toolbarRect = document.getElementById("TabsToolbar").getBoundingClientRect();
        const ghostStuck = !!ghostRect
          && getComputedStyle(ghost).visibility !== "hidden"
          && ghostRect.top >= toolbarRect.top - 1
          && ghostRect.bottom <= toolbarRect.bottom + 1;
        window.dispatchEvent(ev("drop", go.x, go.y));
        await new Promise(r => setTimeout(r, 200));
        const after = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        done(JSON.stringify({
          before, after, buttonHidden, placeholderHidden, ghostStuck,
          active: window.VaranisTabDrag.active,
        }));
        """)
        check("new tab button hidden", drag.get("buttonHidden") is True)
        check("horizontal local placeholder hidden", drag.get("placeholderHidden") is True)
        check("drag ghost sticks to tab bar", drag.get("ghostStuck") is True, str(drag))
        after = drag.get("after", [])
        check(
            "horizontal drag order",
            "about:blank?h1" in str(after)
            and "about:blank?h3" in str(after)
            and after.index("about:blank?h1") < after.index("about:blank?h3"),
            str(after),
        )
        check("horizontal drag cleanup", drag.get("active") is False)

        cue = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tabs = Array.from(gBrowser.tabs).filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?h"));
        const dragged = tabs[0];
        const target = tabs[2];
        const dr = dragged.getBoundingClientRect();
        const tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
        dt.effectAllowed = "move";
        dragged._dragData = {
          movingTabs: [dragged], movingTabsSet: new Set([dragged]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2));
        await new Promise(r => setTimeout(r, 80));
        const go = { x: tr.left + tr.width / 2, y: tr.top + tr.height / 2 };
        for (let i = 0; i < 3; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 25));
        }
        await new Promise(r => setTimeout(r, 600));
        const placeholder = document.getElementById("varanis-tab-drop-placeholder");
        const earlyCandidate = document.querySelector("[fg-group-candidate]");
        const earlyBackground = earlyCandidate?.querySelector(".tab-background");
        const earlyStyle = earlyBackground ? getComputedStyle(earlyBackground) : null;
        const selectedStyle = getComputedStyle(gBrowser.selectedTab.querySelector(".tab-background"));
        const early = {
          candidate: !!earlyCandidate,
          placeholderHidden: placeholder?.hidden,
          groupActive: window.VaranisTabDrag.groupActive,
          shifts: window.VaranisTabDrag.shifts.size,
          borderColor: earlyStyle?.borderTopColor,
          borderStyle: earlyStyle?.borderTopStyle,
          outlineStyle: earlyStyle?.outlineStyle,
          selectedOutline: selectedStyle.outlineStyle,
          shadow: earlyStyle?.boxShadow,
        };
        window.dispatchEvent(ev("dragover", go.x + 8, go.y));
        await new Promise(r => setTimeout(r, 150));
        const moved = {
          candidate: !!document.querySelector("[fg-group-candidate]"),
          placeholderHidden: placeholder?.hidden,
          groupActive: window.VaranisTabDrag.groupActive,
        };
        window.dispatchEvent(ev("drop", go.x, go.y));
        await new Promise(r => setTimeout(r, 200));
        done(JSON.stringify({ early, moved }));
        """)
        check("group pre cue", cue.get("early", {}).get("candidate") is True)
        check("group cue active", cue.get("early", {}).get("groupActive") is True, str(cue.get("early")))
        check("group cue hides placeholder", cue.get("early", {}).get("placeholderHidden") is True)
        check("group cue clears shifts", cue.get("early", {}).get("shifts") == 0, str(cue.get("early")))
        check(
            "group cue removes focus outline",
            cue.get("early", {}).get("selectedOutline") == "none",
            str(cue.get("early")),
        )
        check(
            "group cue cancels on move",
            cue.get("moved", {}).get("candidate") is False
            and cue.get("moved", {}).get("groupActive") is False,
            str(cue.get("moved")),
        )
        check(
            "group cue single border",
            cue.get("early", {}).get("borderStyle") == "solid"
            and cue.get("early", {}).get("outlineStyle") == "none"
            and cue.get("early", {}).get("shadow") in ("none", ""),
            str(cue.get("early")),
        )

        group_drop = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const dragged = mk("about:blank?gdrag");
        const target = mk("about:blank?gtarget");
        await new Promise(r => setTimeout(r, 400));
        gBrowser.selectedTab = dragged;
        await new Promise(r => setTimeout(r, 100));
        const dr = dragged.getBoundingClientRect();
        const tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
        dt.effectAllowed = "move";
        dragged._dragData = {
          movingTabs: [dragged], movingTabsSet: new Set([dragged]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y,
          screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(
          ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2)
        );
        await new Promise(r => setTimeout(r, 80));
        for (let i = 0; i < 4; i++) {
          window.dispatchEvent(ev("dragover", tr.left + tr.width / 2, tr.top + tr.height / 2));
          await new Promise(r => setTimeout(r, 30));
        }
        await new Promise(r => setTimeout(r, 600));
        const candidate = !!document.querySelector("[fg-group-candidate]");
        window.dispatchEvent(ev("drop", tr.left + tr.width / 2, tr.top + tr.height / 2));
        await new Promise(r => setTimeout(r, 350));
        gBrowser.tabContainer.dispatchEvent(
          ev("dragend", tr.left + tr.width / 2, tr.top + tr.height / 2)
        );
        await new Promise(r => setTimeout(r, 150));
        const groups = Array.from(document.querySelectorAll("tab-group")).map(group => ({
          tabs: group.tabs.map(tab => tab.linkedBrowser?.currentURI?.spec),
        }));
        done(JSON.stringify({ candidate, groups, active: window.VaranisTabDrag.active }));
        """)
        check("group drop candidate", group_drop.get("candidate") is True, str(group_drop))
        groups = group_drop.get("groups", [])
        check(
            "group drop creates group",
            any(
                "about:blank?gdrag" in group.get("tabs", [])
                and "about:blank?gtarget" in group.get("tabs", [])
                for group in groups
            ),
            str(groups),
        )
        check("group drop cleanup", group_drop.get("active") is False, str(group_drop))

        group_label = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const before = mk("about:blank?glbefore");
        const target = mk("about:blank?gltarget");
        const g0 = mk("about:blank?gl0");
        const g1 = mk("about:blank?gl1");
        await new Promise(r => setTimeout(r, 400));
        const group = gBrowser.addTabGroup([g0, g1], { label: "LabelCheck", color: "blue" });
        await new Promise(r => setTimeout(r, 400));
        const label = group.labelElement;
        const lr = label.getBoundingClientRect();
        const tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", label, 0);
        dt.effectAllowed = "move";
        label._dragData = {
          movingTabs: [label], movingTabsSet: new Set([label]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: lr.left + lr.width / 2, screenY: lr.top + lr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", lr.left + lr.width / 2, lr.top + lr.height / 2));
        await new Promise(r => setTimeout(r, 80));
        const during = {
          active: window.VaranisTabDrag.active,
          block: window.VaranisTabDrag.block,
          dragging: group.isBeingDragged,
          collapsed: group.collapsed,
          moving: group.hasAttribute("movingtabgroup"),
          tabRects: group.tabs.map(t => {
            const r = t.getBoundingClientRect();
            const c = getComputedStyle(t);
            return { w: r.width, h: r.height, display: c.display, visibility: c.visibility };
          }),
        };
        const go = { x: tr.left + 6, y: tr.top + tr.height / 2 };
        for (let i = 0; i < 5; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 30));
        }
        window.dispatchEvent(ev("drop", go.x, go.y));
        await new Promise(r => setTimeout(r, 200));
        label.dispatchEvent(ev("dragend", go.x, go.y));
        await new Promise(r => setTimeout(r, 120));
        const order = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        done(JSON.stringify({
          during,
          order,
          dragging: group.isBeingDragged,
          active: window.VaranisTabDrag.active,
          collapsed: group.collapsed,
          groupTabs: group.tabs.map(t => t.linkedBrowser?.currentURI?.spec),
          visibleTabs: group.tabs.filter(t => {
            const r = t.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
          }).length,
        }));
        """)
        check("group label drag active", group_label.get("during", {}).get("active") is True)
        check("group label drag block", group_label.get("during", {}).get("block") is True)
        check("group label drag state", group_label.get("during", {}).get("dragging") is True)
        check("expanded group hides tabs", group_label.get("during", {}).get("collapsed") is True)
        check("expanded group moving state", group_label.get("during", {}).get("moving") is True)
        check(
            "expanded group tab rects hidden",
            all(
                item.get("w", 0) == 0 or item.get("h", 0) == 0
                for item in group_label.get("during", {}).get("tabRects", [])
            ),
            str(group_label.get("during", {}).get("tabRects")),
        )
        order = group_label.get("order", [])
        check(
            "group label moved",
            "about:blank?gl0" in str(order)
            and "about:blank?gltarget" in str(order)
            and order.index("about:blank?gl0") < order.index("about:blank?gltarget"),
            str(order),
        )
        check("group label cleanup", group_label.get("dragging") is False)
        check("group label controller cleanup", group_label.get("active") is False)
        check("group label restored expanded", group_label.get("collapsed") is False)
        check("group label tabs restored", group_label.get("visibleTabs") == 2)

        split = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const target = mk("about:blank?sp0");
        const s1 = mk("about:blank?sp1");
        const s2 = mk("about:blank?sp2");
        const s3 = mk("about:blank?sp3");
        await new Promise(r => setTimeout(r, 400));
        const wrapper = gBrowser.addTabSplitView([s1, s2]);
        await new Promise(r => setTimeout(r, 400));
        const wr = wrapper.getBoundingClientRect();
        const tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", wrapper, 0);
        dt.effectAllowed = "move";
        wrapper._dragData = {
          movingTabs: [wrapper], movingTabsSet: new Set([wrapper]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: wr.left + wr.width / 2, screenY: wr.top + wr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", wr.left + wr.width / 2, wr.top + wr.height / 2));
        await new Promise(r => setTimeout(r, 80));
        const during = {
          active: window.VaranisTabDrag.active,
          block: window.VaranisTabDrag.block,
          full: window.VaranisTabDrag.placeholderFull,
        };
        const go = { x: tr.left + 6, y: tr.top + tr.height / 2 };
        for (let i = 0; i < 5; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 30));
        }
        const placeholder = document.getElementById("varanis-tab-drop-placeholder");
        const placeholderHidden = !placeholder || placeholder.hidden;
        window.dispatchEvent(ev("drop", go.x, go.y));
        await new Promise(r => setTimeout(r, 200));
        wrapper.dispatchEvent(ev("dragend", go.x, go.y));
        await new Promise(r => setTimeout(r, 120));
        const order = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        done(JSON.stringify({
          during, order, active: window.VaranisTabDrag.active,
          placeholderHidden,
          wrapperVisible: wrapper.style.visibility,
          split: wrapper.tabs.map(t => t.linkedBrowser?.currentURI?.spec),
        }));
        """)
        check("split drag active", split.get("during", {}).get("active") is True)
        check("split drag block", split.get("during", {}).get("block") is True)
        check("split drag full placeholder", split.get("during", {}).get("full") is True)
        check("split local placeholder hidden", split.get("placeholderHidden") is True)
        order = split.get("order", [])
        check(
            "split moved",
            "about:blank?sp1" in str(order)
            and "about:blank?sp0" in str(order)
            and order.index("about:blank?sp1") < order.index("about:blank?sp0"),
            str(order),
        )
        check("split cleanup", split.get("active") is False)
        check("split visible", split.get("wrapperVisible") == "")

        motion = m.value(r"""
        const root = getComputedStyle(document.documentElement);
        done(JSON.stringify({
          panelMotion: root.getPropertyValue("--fg-motion-panel").trim(),
          tabsMotion: root.getPropertyValue("--fg-tabs-motion").trim(),
          sidebarMotion: window.__fgMotion?.duration,
        }));
        """)
        check("panel motion token", motion.get("panelMotion") == "180ms", str(motion))
        check("tabs motion token", motion.get("tabsMotion") == "180ms", str(motion))
        check("sidebar panel motion", motion.get("sidebarMotion") == 180, str(motion))

    finally:
        b.stop()
        b.cleanup()


def test_horizontal_geometry():
    b = Browser(COMMON_PREFS, "hgeometry")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)

        geometry = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        for (let i = 0; i < 20; i++) mk("about:blank?g" + i);
        await new Promise(r => setTimeout(r, 700));
        const tabs = Array.from(gBrowser.tabs).filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?g"));
        const dragged = tabs[10];
        const target = tabs[2];
        gBrowser.selectedTab = dragged;
        const dr = dragged.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
        dt.effectAllowed = "move";
        dragged._dragData = {
          movingTabs: [dragged], movingTabsSet: new Set([dragged]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2));
        const placeholder = document.getElementById("varanis-tab-drop-placeholder");
        const started = {
          active: window.VaranisTabDrag.active,
          dragSize: window.VaranisTabDrag.dragSize,
          tabWidth: dragged.getBoundingClientRect().width,
          tabTransition: getComputedStyle(dragged).transition,
        };
        for (let i = 0; i < 8; i++) {
          const tr = target.getBoundingClientRect();
          window.dispatchEvent(ev("dragover", tr.left + 2, tr.top + tr.height / 2));
          await new Promise(r => setTimeout(r, 35));
        }
        await new Promise(r => setTimeout(r, 260));
        const ph = placeholder.getBoundingClientRect();
        const visible = tabs
          .filter(t => t !== dragged)
          .map(t => ({ left: t.getBoundingClientRect().left, right: t.getBoundingClientRect().right }))
          .sort((a, b) => a.left - b.left);
        const gaps = [];
        for (let i = 1; i < visible.length; i++) {
          const size = visible[i].left - visible[i - 1].right;
          if (Math.abs(size) > 0.05) {
            gaps.push({ size, start: visible[i - 1].right, end: visible[i].left });
          }
        }
        const over = {
          insert: window.VaranisTabDrag.insertIndex,
          placeholderHidden: placeholder.hidden,
          placeholderLeft: ph.left,
          placeholderRight: ph.right,
          placeholderWidth: ph.width,
          gaps,
        };
        gBrowser.tabContainer.arrowScrollbox.scrollByPixels(60);
        await new Promise(r => setTimeout(r, 700));
        const phScroll = placeholder.getBoundingClientRect();
        const visibleScroll = tabs
          .filter(t => t !== dragged)
          .map(t => ({ left: t.getBoundingClientRect().left, right: t.getBoundingClientRect().right }))
          .sort((a, b) => a.left - b.left);
        const gapsScroll = [];
        for (let i = 1; i < visibleScroll.length; i++) {
          const size = visibleScroll[i].left - visibleScroll[i - 1].right;
          if (Math.abs(size) > 0.05) {
            gapsScroll.push({ size, start: visibleScroll[i - 1].right, end: visibleScroll[i].left });
          }
        }
        const scrolled = {
          placeholderHidden: placeholder.hidden,
          placeholderLeft: phScroll.left,
          placeholderRight: phScroll.right,
          placeholderWidth: phScroll.width,
          gaps: gapsScroll,
        };
        const tr = target.getBoundingClientRect();
        window.dispatchEvent(ev("drop", tr.left + 2, tr.top + tr.height / 2));
        await new Promise(r => setTimeout(r, 220));
        gBrowser.tabContainer.dispatchEvent(ev("dragend", tr.left + 2, tr.top + tr.height / 2));
        await new Promise(r => setTimeout(r, 180));
        done(JSON.stringify({
          started,
          over,
          scrolled,
          after: {
            active: window.VaranisTabDrag.active,
            order: Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec),
            selected: gBrowser.selectedTab?.linkedBrowser?.currentURI?.spec,
          },
        }));
        """)
        started = geometry.get("started", {})
        over = geometry.get("over", {})
        gaps = over.get("gaps", [])
        gap = gaps[0] if len(gaps) == 1 else {}
        check("drag starts active", started.get("active") is True, str(started))
        check(
            "drag width measured",
            abs(started.get("dragSize", 0) - started.get("tabWidth", 0)) < 0.1,
            str(started),
        )
        check(
            "drag motion",
            "0.08s" in started.get("tabTransition", ""),
            str(started),
        )
        check("drag one slot gap", len(gaps) == 1, str(gaps))
        check(
            "drag gap matches width",
            abs(gap.get("size", 0) - started.get("dragSize", 0)) < 0.1,
            str(gap),
        )
        check("drag local placeholder hidden", over.get("placeholderHidden") is True, str(over))
        scrolled = geometry.get("scrolled", {})
        scroll_gaps = scrolled.get("gaps", [])
        scroll_gap = scroll_gaps[0] if len(scroll_gaps) == 1 else {}
        check("drag scroll one slot gap", len(scroll_gaps) == 1, str(scroll_gaps))
        check(
            "drag scroll slot",
            abs(scroll_gap.get("size", 0) - started.get("dragSize", 0)) < 0.1,
            str(scrolled),
        )
        after = geometry.get("after", {})
        order = after.get("order", [])
        check("drag geometry cleanup", after.get("active") is False, str(after))
        check(
            "drag geometry order",
            "about:blank?g10" in order
            and "about:blank?g2" in order
            and order.index("about:blank?g10") < order.index("about:blank?g2"),
            str(order),
        )
        check("drag geometry selection", after.get("selected") == "about:blank?g10", str(after))
    finally:
        b.stop()
        b.cleanup()


def test_pinned():
    b = Browser(
        {
            **COMMON_PREFS,
            "browser.tabs.dragDrop.createGroup.delayMS": 10000,
        },
        "pinned",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const tabs = [];
        for (let i = 0; i < 5; i++) tabs.push(mk("about:blank?pin" + i));
        await new Promise(r => setTimeout(r, 500));
        for (let i = 0; i < 3; i++) {
          gBrowser.pinTab(tabs[i]);
          await new Promise(r => setTimeout(r, 80));
        }
        await new Promise(r => setTimeout(r, 300));
        window.VaranisTabDrag.testMode = true;

        const drag = async (dragged, target, x, y) => {
          gBrowser.selectedTab = dragged;
          await new Promise(r => setTimeout(r, 100));
          const dt = new DataTransfer();
          dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
          dt.effectAllowed = "move";
          const dr = dragged.getBoundingClientRect();
          dragged._dragData = {
            movingTabs: [dragged], movingTabsSet: new Set([dragged]), fromTabList: false,
            offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
          };
          const ev = (type, px, py) => new DragEvent(type, {
            bubbles: true, cancelable: true, clientX: px, clientY: py,
            screenX: px, screenY: py, dataTransfer: dt,
          });
          gBrowser.tabContainer.dispatchEvent(
            ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2)
          );
          await new Promise(r => setTimeout(r, 80));
          for (let i = 0; i < 5; i++) {
            window.dispatchEvent(ev("dragover", x, y));
            await new Promise(r => setTimeout(r, 30));
          }
          const during = {
            insert: window.VaranisTabDrag.insertIndex,
            beyond: window.VaranisTabDrag.pointerBeyondPinned(),
            active: window.VaranisTabDrag.active,
          };
          window.dispatchEvent(ev("drop", x, y));
          await new Promise(r => setTimeout(r, 300));
          gBrowser.tabContainer.dispatchEvent(ev("dragend", x, y));
          await new Promise(r => setTimeout(r, 200));
          return { during, active: window.VaranisTabDrag.active };
        };

        let pinned = Array.from(gBrowser.tabs).filter(t => t.pinned);
        const reorder = await drag(
          pinned[0],
          pinned[2],
          pinned[2].getBoundingClientRect().right - 4,
          pinned[2].getBoundingClientRect().top + pinned[2].getBoundingClientRect().height / 2
        );
        const reorderOrder = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        const reorderPinned = gBrowser.pinnedTabCount;

        pinned = Array.from(gBrowser.tabs).filter(t => t.pinned);
        const unpinned = Array.from(gBrowser.tabs).filter(t => !t.pinned);
        const unpinTarget = unpinned[1];
        const targetRect = unpinTarget.getBoundingClientRect();
        const unpin = await drag(
          pinned[0],
          unpinTarget,
          targetRect.left + targetRect.width / 2,
          targetRect.top + targetRect.height / 2
        );
        const unpinOrder = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        done(JSON.stringify({
          reorder,
          reorderOrder,
          reorderPinned,
          unpin,
          unpinOrder,
          unpinPinned: gBrowser.pinnedTabCount,
        }));
        """)
        check("pinned drag active", result.get("reorder", {}).get("during", {}).get("active") is True, str(result))
        check("pinned drag stays pinned", result.get("reorderPinned") == 3, str(result))
        order = result.get("reorderOrder", [])
        check(
            "pinned drag order",
            "about:blank?pin1" in order
            and "about:blank?pin2" in order
            and "about:blank?pin0" in order
            and order.index("about:blank?pin1") < order.index("about:blank?pin2")
            < order.index("about:blank?pin0"),
            str(order),
        )
        check("pinned reorder cleanup", result.get("reorder", {}).get("active") is False, str(result))
        check(
            "pinned unpin target",
            result.get("unpin", {}).get("during", {}).get("beyond") is True,
            str(result),
        )
        check("pinned unpin count", result.get("unpinPinned") == 2, str(result))
        check(
            "pinned unpin order",
            "about:blank?pin1" in result.get("unpinOrder", [])
            and result.get("unpinOrder").index("about:blank?pin1")
            >= result.get("unpinPinned", 0),
            str(result.get("unpinOrder")),
        )
        check("pinned unpin cleanup", result.get("unpin", {}).get("active") is False, str(result))
    finally:
        b.stop()
        b.cleanup()


def test_cross_window():
    b = Browser(
        {
            **COMMON_PREFS,
            "browser.tabs.dragDrop.createGroup.delayMS": 10000,
        },
        "crosswindow",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)

        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (gb, url) => gb.addTab(url, { triggeringPrincipal: principal, skipAnimation: true });
        for (let i = 0; i < 4; i++) mk(gBrowser, "about:blank?src" + i);
        await new Promise(r => setTimeout(r, 600));
        let srcTabs = Array.from(gBrowser.tabs).filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?src"));
        gBrowser.selectedTab = srcTabs[1];
        await new Promise(r => setTimeout(r, 300));

        const w2 = window.OpenBrowserWindow({ private: false });
        await new Promise(r => setTimeout(r, 1600));
        for (let i = 0; i < 20; i++) mk(w2.gBrowser, "about:blank?dst" + i);
        await new Promise(r => setTimeout(r, 800));
        w2.gBrowser.tabContainer.arrowScrollbox.scrollByPixels(-100000);
        w2.gBrowser.selectedTab = w2.gBrowser.tabs[0];
        await new Promise(r => setTimeout(r, 300));

        const evFor = (win, type, x, y, dt) => new win.DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y,
          screenX: x, screenY: y, dataTransfer: dt,
        });
        const makeDT = tabs => {
          const dt = new DataTransfer();
          dt.mozSetDataAt("application/x-moz-tabbrowser-tab", tabs[0], 0);
          dt.effectAllowed = "move";
          tabs[0]._dragData = {
            movingTabs: tabs, movingTabsSet: new Set(tabs), fromTabList: false,
            offsetX: 0, offsetY: 0, screenX: 0, screenY: 0,
          };
          return dt;
        };
        const run = async (tabs, targetIndex) => {
          const dt = makeDT(tabs);
          const dr = tabs[0].getBoundingClientRect();
          tabs[0]._dragData.screenX = dr.left + dr.width / 2;
          tabs[0]._dragData.screenY = dr.top + dr.height / 2;
          gBrowser.tabContainer.dispatchEvent(
            evFor(window, "dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2, dt)
          );
          await new Promise(r => setTimeout(r, 80));
          const dstTabs = Array.from(w2.gBrowser.tabs)
            .filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?dst"));
          const target = dstTabs[targetIndex];
          const tr0 = target.getBoundingClientRect();
          w2.dispatchEvent(evFor(w2, "dragenter", tr0.left + 2, tr0.top + tr0.height / 2, dt));
          for (let i = 0; i < 6; i++) {
            const tr = target.getBoundingClientRect();
            w2.dispatchEvent(evFor(w2, "dragover", tr.left + 2, tr.top + tr.height / 2, dt));
            await new Promise(r => setTimeout(r, 40));
          }
          await new Promise(r => setTimeout(r, 400));
          const c = w2.VaranisTabDrag;
          const ph = w2.document.getElementById("varanis-tab-drop-placeholder");
          const pr = ph.getBoundingClientRect();
          const visible = Array.from(w2.gBrowser.tabs)
            .map(t => {
              const rect = t.getBoundingClientRect();
              return { left: rect.left, right: rect.right, width: rect.width };
            })
            .filter(t => t.width > 0)
            .sort((a, b) => a.left - b.left);
          const gaps = [];
          for (let i = 1; i < visible.length; i++) {
            const size = visible[i].left - visible[i - 1].right;
            if (Math.abs(size) > 0.05) {
              gaps.push({ size, start: visible[i - 1].right, end: visible[i].left });
            }
          }
          const before = {
            mode: c.mode,
            count: c.movingCount,
            dragSize: c.dragSize,
            sourceWidth: tabs[0].getBoundingClientRect().width,
            dstWidth: dstTabs[0].getBoundingClientRect().width,
            full: c.placeholderFull,
            placeholderHidden: ph.hidden,
            placeholderLeft: pr.left,
            placeholderRight: pr.right,
            placeholderWidth: pr.width,
            placeholderHeight: pr.height,
            gaps,
          };
          const tr = target.getBoundingClientRect();
          w2.dispatchEvent(evFor(w2, "drop", tr.left + 2, tr.top + tr.height / 2, dt));
          await new Promise(r => setTimeout(r, 500));
          gBrowser.tabContainer.dispatchEvent(
            evFor(window, "dragend", tr.left + 2, tr.top + tr.height / 2, dt)
          );
          await new Promise(r => setTimeout(r, 300));
          before.after = {
            srcActive: window.VaranisTabDrag.active,
            dstActive: w2.VaranisTabDrag.active,
            order: Array.from(w2.gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec),
          };
          return before;
        };

        const single = await run([srcTabs[1]], 2);
        srcTabs = Array.from(gBrowser.tabs).filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?src"));
        gBrowser.selectedTab = srcTabs[0];
        gBrowser.addToMultiSelectedTabs(srcTabs[2]);
        await new Promise(r => setTimeout(r, 200));
        const multi = await run([srcTabs[0], srcTabs[2]], 5);
        const split0 = mk(gBrowser, "about:blank?spl0");
        const split1 = mk(gBrowser, "about:blank?spl1");
        await new Promise(r => setTimeout(r, 500));
        const split = gBrowser.addTabSplitView([split0, split1], { trigger: "menu_add" });
        await new Promise(r => setTimeout(r, 500));
        const crossSplit = await run([split], 7);
        done(JSON.stringify({ single, multi, split: crossSplit }));
        """)
        single = result.get("single", {})
        single_before = single
        single_gaps = single_before.get("gaps", [])
        single_gap = single_gaps[0] if len(single_gaps) == 1 else {}
        check("cross window target mode", single_before.get("mode") == "target", str(single_before))
        check(
            "cross window single target width",
            abs(single_before.get("dragSize", 0) - single_before.get("dstWidth", 0)) < 0.1
            and single_before.get("sourceWidth", 0) > single_before.get("dstWidth", 0) + 50,
            str(single_before),
        )
        check("cross window single slot", len(single_gaps) == 1, str(single_gaps))
        check(
            "cross window single placeholder",
            single_before.get("placeholderHidden") is False
            and abs(single_before.get("placeholderWidth", 0) - single_before.get("dragSize", 0) + 4) < 0.75
            and abs(single_before.get("placeholderLeft", 0) - single_gap.get("start", 0) - 2) < 0.75,
            str(single_before),
        )
        single_order = single.get("after", {}).get("order", [])
        check(
            "cross window single order",
            "about:blank?src1" in single_order
            and "about:blank?dst2" in single_order
            and single_order.index("about:blank?src1") < single_order.index("about:blank?dst2"),
            str(single_order),
        )
        check(
            "cross window single cleanup",
            single.get("after", {}).get("srcActive") is False
            and single.get("after", {}).get("dstActive") is False,
            str(single.get("after", {})),
        )

        multi = result.get("multi", {})
        multi_gaps = multi.get("gaps", [])
        multi_gap = multi_gaps[0] if len(multi_gaps) == 1 else {}
        check("cross window multi count", multi.get("count") == 2, str(multi))
        check(
            "cross window multi target width",
            abs(multi.get("dragSize", 0) - multi.get("dstWidth", 0) * 2) < 0.1,
            str(multi),
        )
        check("cross window multi slot", len(multi_gaps) == 1, str(multi_gaps))
        check(
            "cross window multi placeholder",
            multi.get("full") is True
            and multi.get("placeholderHidden") is False
            and abs(multi.get("placeholderWidth", 0) - multi.get("dragSize", 0)) < 0.75
            and abs(multi.get("placeholderLeft", 0) - multi_gap.get("start", 0)) < 0.75,
            str(multi),
        )
        multi_order = multi.get("after", {}).get("order", [])
        check(
            "cross window multi order",
            "about:blank?src0" in multi_order
            and "about:blank?src3" in multi_order
            and "about:blank?dst5" in multi_order
            and max(multi_order.index("about:blank?src0"), multi_order.index("about:blank?src3"))
            < multi_order.index("about:blank?dst5"),
            str(multi_order),
        )
        check(
            "cross window multi cleanup",
            multi.get("after", {}).get("srcActive") is False
            and multi.get("after", {}).get("dstActive") is False,
            str(multi.get("after", {})),
        )

        cross_split = result.get("split", {})
        split_gaps = cross_split.get("gaps", [])
        split_gap = split_gaps[0] if len(split_gaps) == 1 else {}
        check("cross window split count", cross_split.get("count") == 1, str(cross_split))
        check(
            "cross window split target width",
            abs(cross_split.get("dragSize", 0) - cross_split.get("dstWidth", 0) * 2) < 0.1,
            str(cross_split),
        )
        check("cross window split slot", len(split_gaps) == 1, str(split_gaps))
        check(
            "cross window split placeholder",
            cross_split.get("full") is True
            and cross_split.get("placeholderHidden") is False
            and abs(cross_split.get("placeholderWidth", 0) - cross_split.get("dragSize", 0)) < 0.75
            and abs(cross_split.get("placeholderLeft", 0) - split_gap.get("start", 0)) < 0.75,
            str(cross_split),
        )
        split_order = cross_split.get("after", {}).get("order", [])
        check(
            "cross window split order",
            "about:blank?spl0" in split_order
            and "about:blank?spl1" in split_order
            and "about:blank?dst7" in split_order
            and max(split_order.index("about:blank?spl0"), split_order.index("about:blank?spl1"))
            < split_order.index("about:blank?dst7"),
            str(split_order),
        )
    finally:
        b.stop()
        b.cleanup()


def test_cross_window_edge():
    b = Browser(
        {
            **COMMON_PREFS,
            "browser.tabs.dragDrop.createGroup.delayMS": 10000,
        },
        "crossedge",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)

        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (gb, url) => gb.addTab(url, { triggeringPrincipal: principal, skipAnimation: true });
        for (let i = 0; i < 4; i++) mk(gBrowser, "about:blank?src" + i);
        await new Promise(r => setTimeout(r, 600));
        const srcTabs = Array.from(gBrowser.tabs)
          .filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?src"));
        gBrowser.selectedTab = srcTabs[1];
        await new Promise(r => setTimeout(r, 250));

        const w2 = window.OpenBrowserWindow({ private: false });
        await new Promise(r => setTimeout(r, 1600));
        for (let i = 0; i < 10; i++) mk(w2.gBrowser, "about:blank?dst" + i);
        await new Promise(r => setTimeout(r, 800));
        w2.gBrowser.tabContainer.arrowScrollbox.scrollByPixels(-100000);
        w2.gBrowser.selectedTab = w2.gBrowser.tabs[0];
        await new Promise(r => setTimeout(r, 300));

        window.VaranisTabDrag.testMode = true;
        w2.VaranisTabDrag.testMode = true;
        const dstTabs = Array.from(w2.gBrowser.tabs)
          .filter(t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?dst"));
        const originalWidth = dstTabs[0].getBoundingClientRect().width;

        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", srcTabs[1], 0);
        dt.effectAllowed = "move";
        const dr = srcTabs[1].getBoundingClientRect();
        srcTabs[1]._dragData = {
          movingTabs: [srcTabs[1]], movingTabsSet: new Set([srcTabs[1]]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (win, type, x, y) => new win.DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y,
          screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(
          ev(window, "dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2)
        );
        await new Promise(r => setTimeout(r, 80));

        const target = dstTabs[4];
        const tr0 = target.getBoundingClientRect();
        w2.dispatchEvent(ev(w2, "dragenter", tr0.left + 2, tr0.top + tr0.height / 2));
        for (let i = 0; i < 5; i++) {
          const tr = target.getBoundingClientRect();
          w2.dispatchEvent(ev(w2, "dragover", tr.left + 2, tr.top + tr.height / 2));
          await new Promise(r => setTimeout(r, 30));
        }
        const last = dstTabs[dstTabs.length - 1];
        for (let i = 0; i < 6; i++) {
          const lr = last.getBoundingClientRect();
          w2.dispatchEvent(ev(w2, "dragover", lr.right - 2, lr.top + lr.height / 2));
          await new Promise(r => setTimeout(r, 30));
        }
        await new Promise(r => setTimeout(r, 350));

        const ph = w2.document.getElementById("varanis-tab-drop-placeholder");
        const placeholder = ph.getBoundingClientRect();
        const spacer = w2.document.querySelector(".varanis-tab-drag-spacer");
        const spacerRect = spacer ? spacer.getBoundingClientRect() : null;
        const box = w2.gBrowser.tabContainer.arrowScrollbox.getBoundingClientRect();
        const visibleTabs = Array.from(w2.gBrowser.tabs)
          .map(t => {
            const rect = t.getBoundingClientRect();
            return { left: rect.left, right: rect.right, width: rect.width };
          })
          .filter(t => t.width > 0);
        const overlaps = visibleTabs.filter(
          t => placeholder.left < t.right - 0.5 && placeholder.right > t.left + 0.5
        ).length;
        const ghost = w2.VaranisTabDrag.dragImage;
        const ghostRect = ghost?.getBoundingClientRect();
        const dragGhost = ghostRect
          ? {
              visible: getComputedStyle(ghost).visibility !== "hidden",
              width: ghostRect.width,
              height: ghostRect.height,
              centerX: ghostRect.left + ghostRect.width / 2,
              centerY: ghostRect.top + ghostRect.height / 2,
            }
          : null;
        const over = {
          mode: w2.VaranisTabDrag.mode,
          insert: w2.VaranisTabDrag.insertIndex,
          count: visibleTabs.length,
          originalWidth,
          dragSize: w2.VaranisTabDrag.dragSize,
          placeholderHidden: ph.hidden,
          placeholder: {
            left: placeholder.left,
            right: placeholder.right,
            width: placeholder.width,
          },
          spacer: spacerRect
            ? { left: spacerRect.left, right: spacerRect.right, width: spacerRect.width }
            : null,
          box: { left: box.left, right: box.right },
          overlaps,
          dragGhost,
          pointer: { x: w2.VaranisTabDrag.pointerX, y: w2.VaranisTabDrag.pointerY },
          shrunkWidth: visibleTabs[visibleTabs.length - 1].width,
        };

        const hoverTab = dstTabs[2];
        for (let i = 0; i < 4; i++) {
          const hr = hoverTab.getBoundingClientRect();
          w2.dispatchEvent(ev(w2, "dragover", hr.left + hr.width / 2, hr.top + hr.height / 2));
          await new Promise(r => setTimeout(r, 40));
        }
        await new Promise(r => setTimeout(r, 600));
        const stationary = {
          candidate: !!w2.document.querySelector("[fg-group-candidate]"),
          groupActive: w2.VaranisTabDrag.groupActive,
          placeholderHidden: ph.hidden,
        };
        const hr = hoverTab.getBoundingClientRect();
        w2.dispatchEvent(ev(w2, "dragover", hr.left + hr.width / 2 + 8, hr.top + hr.height / 2));
        await new Promise(r => setTimeout(r, 150));
        const moved = {
          candidate: !!w2.document.querySelector("[fg-group-candidate]"),
          groupActive: w2.VaranisTabDrag.groupActive,
          placeholderHidden: ph.hidden,
          spacer: !!w2.document.querySelector(".varanis-tab-drag-spacer"),
        };

        w2.dispatchEvent(ev(w2, "dragover", w2.innerWidth / 2, w2.innerHeight / 2));
        await new Promise(r => setTimeout(r, 200));
        const outside = {
          placeholderHidden: ph.hidden,
          spacer: !!w2.document.querySelector(".varanis-tab-drag-spacer"),
        };

        w2.dispatchEvent(ev(w2, "dragleave", w2.innerWidth / 2, w2.innerHeight / 2));
        await new Promise(r => setTimeout(r, 250));
        gBrowser.tabContainer.dispatchEvent(
          ev(window, "dragend", w2.innerWidth / 2, w2.innerHeight / 2)
        );
        await new Promise(r => setTimeout(r, 250));
        done(JSON.stringify({
          over,
          stationary,
          moved,
          outside,
          cleanup: {
            srcActive: window.VaranisTabDrag.active,
            dstActive: w2.VaranisTabDrag.active,
            spacer: !!w2.document.querySelector(".varanis-tab-drag-spacer"),
            placeholder: !!w2.document.getElementById("varanis-tab-drop-placeholder"),
          },
        }));
        """)
        over = result.get("over", {})
        stationary = result.get("stationary", {})
        moved = result.get("moved", {})
        outside = result.get("outside", {})
        cleanup = result.get("cleanup", {})
        check("cross edge target mode", over.get("mode") == "target", str(over))
        check("cross edge end slot", over.get("insert") == over.get("count"), str(over))
        check(
            "cross edge tabs shrink",
            over.get("shrunkWidth", 0) < over.get("originalWidth", 0) - 4,
            str(over),
        )
        check(
            "cross edge slot width",
            abs(over.get("dragSize", 0) - over.get("shrunkWidth", 0)) < 1,
            str(over),
        )
        check("cross edge placeholder visible", over.get("placeholderHidden") is False, str(over))
        check("cross edge spacer visible", (over.get("spacer") or {}).get("width", 0) > 0, str(over))
        check(
            "cross edge placeholder in strip",
            (over.get("placeholder") or {}).get("right", 0) <= over.get("box", {}).get("right", 0) + 1,
            str(over),
        )
        check(
            "cross edge spacer in strip",
            (over.get("spacer") or {}).get("right", 0) <= over.get("box", {}).get("right", 0) + 1,
            str(over),
        )
        check("cross edge no tab overlap", over.get("overlaps") == 0, str(over))
        ghost = over.get("dragGhost") or {}
        pointer = over.get("pointer") or {}
        check(
            "cross edge drag ghost visible",
            ghost.get("visible") is True
            and ghost.get("width", 0) > 0
            and abs(ghost.get("centerX", 0) - pointer.get("x", 0)) < 2
            and abs(ghost.get("centerY", 0) - pointer.get("y", 0)) < 2,
            str(over.get("dragGhost")) + " " + str(pointer),
        )
        check(
            "cross edge no group cue",
            stationary.get("candidate") is False
            and stationary.get("groupActive") is False
            and stationary.get("placeholderHidden") is False,
            str(stationary),
        )
        check(
            "cross edge placeholder stays",
            moved.get("candidate") is False
            and moved.get("groupActive") is False
            and moved.get("placeholderHidden") is False
            and moved.get("spacer") is True,
            str(moved),
        )
        check(
            "cross edge page hides placeholder",
            outside.get("placeholderHidden") is True and outside.get("spacer") is False,
            str(outside),
        )
        check(
            "cross edge cleanup",
            cleanup.get("srcActive") is False
            and cleanup.get("dstActive") is False
            and cleanup.get("spacer") is False
            and cleanup.get("placeholder") is False,
            str(cleanup),
        )
    finally:
        b.stop()
        b.cleanup()


def test_multi():
    b = Browser(COMMON_PREFS, "multi")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        multi = m.value(r"""
        window.VaranisTabDrag.testMode = true;
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const tabs = [];
        for (let i = 0; i < 5; i++) tabs.push(mk("about:blank?mu" + i));
        await new Promise(r => setTimeout(r, 500));
        const target = tabs[4];
        gBrowser.clearMultiSelectedTabs();
        gBrowser.selectedTab = tabs[1];
        gBrowser.addToMultiSelectedTabs(tabs[2]);
        const dr = tabs[1].getBoundingClientRect();
        const tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", tabs[1], 0);
        dt.effectAllowed = "move";
        tabs[1]._dragData = {
          movingTabs: [tabs[1], tabs[2]],
          movingTabsSet: new Set([tabs[1], tabs[2]]),
          fromTabList: false,
          offsetX: 0, offsetY: 0,
          screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2));
        await new Promise(r => setTimeout(r, 80));
        const during = {
          active: window.VaranisTabDrag.active,
          count: window.VaranisTabDrag.movingCount,
          block: window.VaranisTabDrag.block,
        };
        const go = { x: tr.left + 6, y: tr.top + tr.height / 2 };
        for (let i = 0; i < 5; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 30));
        }
        const placeholder = document.getElementById("varanis-tab-drop-placeholder");
        const placeholderHidden = !placeholder || placeholder.hidden;
        window.dispatchEvent(ev("drop", go.x, go.y));
        await new Promise(r => setTimeout(r, 200));
        gBrowser.tabContainer.dispatchEvent(ev("dragend", go.x, go.y));
        await new Promise(r => setTimeout(r, 120));
        const order = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        const visible = [tabs[1].style.visibility, tabs[2].style.visibility];
        gBrowser.clearMultiSelectedTabs();
        done(JSON.stringify({
          during, order, active: window.VaranisTabDrag.active,
          placeholderHidden,
          visible,
        }));
        """)
        check("multi drag active", multi.get("during", {}).get("active") is True, str(multi))
        check("multi drag count", multi.get("during", {}).get("count") == 2, str(multi))
        check("multi drag block", multi.get("during", {}).get("block") is True, str(multi))
        check("multi local placeholder hidden", multi.get("placeholderHidden") is True, str(multi))
        order = multi.get("order", [])
        check(
            "multi moved",
            "about:blank?mu1" in str(order)
            and "about:blank?mu2" in str(order)
            and "about:blank?mu4" in str(order)
            and order.index("about:blank?mu1") < order.index("about:blank?mu4")
            and order.index("about:blank?mu2") < order.index("about:blank?mu4"),
            str(order),
        )
        check("multi cleanup", multi.get("active") is False, str(multi))
        check("multi visible", multi.get("visible") == ["", ""], str(multi))
    finally:
        b.stop()
        b.cleanup()


def test_vertical():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    prefs["varanis.sidebar.autoCollapseTabs"] = True
    b = Browser(prefs, "vertical")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const tabs = [];
        for (let i = 0; i < 4; i++) tabs.push(mk("about:blank?v" + i));
        await new Promise(r => setTimeout(r, 500));
        window.VaranisTabDrag.testMode = true;
        const dragged = tabs[1], target = tabs[3];
        const dr = dragged.getBoundingClientRect(), tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
        dt.effectAllowed = "move";
        dragged._dragData = {
          movingTabs: [dragged], movingTabsSet: new Set([dragged]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: dr.left + dr.width / 2, screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y, screenX: x, screenY: y, dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2));
        await new Promise(r => setTimeout(r, 80));
        const go = { x: tr.left + tr.width / 2, y: tr.top + 6 };
        for (let i = 0; i < 5; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 30));
        }
        const columnHit = document.elementFromPoint(100, 300);
        const pageHit = document.elementFromPoint(400, 300);
        const button = document.getElementById("vertical-tabs-newtab-button");
        const buttonHidden = getComputedStyle(button).visibility === "hidden";
        window.dispatchEvent(ev("drop", go.x, go.y));
        await new Promise(r => setTimeout(r, 250));
        const order = Array.from(gBrowser.tabs).map(t => t.linkedBrowser?.currentURI?.spec);
        done(JSON.stringify({
          order,
          buttonHidden,
          columnInside: !!columnHit?.closest?.("#vertical-tabs-container"),
          pageShield: pageHit?.id,
        }));
        """)
        order = result.get("order", [])
        check(
            "vertical drag order",
            "about:blank?v1" in str(order)
            and order.index("about:blank?v1") < order.index("about:blank?v3"),
            str(order),
        )
        check("vertical new tab button hidden", result.get("buttonHidden") is True)
        check("tabs column receives pointer", result.get("columnInside") is True)
        check("page shield excludes tabs column", result.get("pageShield") == "varanis-tab-drag-shield")
    finally:
        b.stop()
        b.cleanup()


def test_vertical_group_motion():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    b = Browser(prefs, "vgroup")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const a = gBrowser.addTab("about:blank?ga", {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        const b = gBrowser.addTab("about:blank?gb", {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        const out = gBrowser.addTab("about:blank?out", {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        await new Promise(r => setTimeout(r, 400));
        gBrowser.selectedTab = out;
        const group = gBrowser.addTabGroup([a, b], { isUserTriggered: true });
        await new Promise(r => setTimeout(r, 200));
        const transition = getComputedStyle(a).transition;
        const first = a.getBoundingClientRect().height;
        group.collapsed = true;
        await new Promise(r => setTimeout(r, 60));
        const middle = a.getBoundingClientRect().height;
        await new Promise(r => setTimeout(r, 300));
        const closed = a.getBoundingClientRect().height;
        group.collapsed = false;
        await new Promise(r => setTimeout(r, 300));
        const opened = a.getBoundingClientRect().height;
        done(JSON.stringify({
          transition, first, middle, closed, opened,
        }));
        """)
        check(
            "vertical group transition",
            "flex-basis 0.18s" in str(result.get("transition", ""))
            and "max-height 0.18s" in str(result.get("transition", "")),
            str(result.get("transition")),
        )
        check(
            "vertical group collapses",
            result.get("first", 0) > 0
            and result.get("middle", 0) < result.get("first", 0)
            and result.get("closed") == 0,
            str(result),
        )
        check(
            "vertical group expands",
            result.get("opened") == result.get("first"),
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_vertical_label_fade():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    prefs["varanis.sidebar.autoCollapseTabs"] = True
    prefs["varanis.workspaces.enabled"] = True
    b = Browser(prefs, "vfade")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tab = gBrowser.addTab("about:blank?fade", {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        await new Promise(r => setTimeout(r, 500));
        const root = document.documentElement;
        const container = document.getElementById("vertical-tabs-container");
        const label = tab.querySelector(".tab-label-container");
        const workspaces = document.getElementById("varanis-workspaces");
        const wsText = workspaces?.querySelector(".toolbarbutton-text");
        const wsArrow = workspaces?.querySelector(".varanis-workspace-arrow-box");
        // Slow the motion so mid-state samples never race the end of the
        // transition on a loaded machine.
        root.style.setProperty("--fg-tabs-motion", "500ms");
        const read = () => {
          const cs = getComputedStyle(label);
          const cr = container.getBoundingClientRect();
          const clip = getComputedStyle(container).clipPath || "";
          const nums = (clip.match(/-?[\d.]+px/g) || []).map(parseFloat);
          const barW = nums.length >= 4 ? cr.width - nums[1] - nums[3] : cr.width;
          const wr = workspaces?.getBoundingClientRect();
          const ar = wsArrow?.getBoundingClientRect();
          return {
            labelMax: cs.maxWidth,
            labelOpacity: parseFloat(cs.opacity),
            labelW: label.getBoundingClientRect().width,
            bgW: tab.querySelector(".tab-background")?.getBoundingClientRect().width ?? 0,
            tabW: tab.getBoundingClientRect().width,
            wsTextW: wsText?.getBoundingClientRect().width ?? 0,
            wsArrowStart: wr && ar ? ar.x - wr.x : null,
            barW,
            transition: cs.transition,
          };
        };
        const collapsed = read();
        const tabRect = tab.getBoundingClientRect();
        const hitInside = document.elementFromPoint(
          tabRect.x + tabRect.width / 2, tabRect.y + tabRect.height / 2
        )?.closest?.("#vertical-tabs-container");
        const hitOutside = document.elementFromPoint(
          tabRect.x + 100, tabRect.y + tabRect.height / 2
        )?.closest?.("#vertical-tabs-container");
        root.setAttribute("fg-tabs-revealed", "");
        await new Promise(r => setTimeout(r, 90));
        const midExpand = read();
        root.setAttribute("fg-tabs-open", "");
        await new Promise(r => setTimeout(r, 600));
        const openSettled = read();
        root.removeAttribute("fg-tabs-revealed");
        await new Promise(r => setTimeout(r, 90));
        const midCollapse = read();
        await new Promise(r => setTimeout(r, 550));
        root.removeAttribute("fg-tabs-open");
        await new Promise(r => setTimeout(r, 50));
        const collapsedAgain = read();
        root.setAttribute("fg-tabs-revealed", "");
        root.setAttribute("fg-tabs-open", "");
        await new Promise(r => setTimeout(r, 600));
        container.dispatchEvent(new MouseEvent("mouseleave", { bubbles: false }));
        await new Promise(r => setTimeout(r, 90));
        const leaveMid = {
          ...read(),
          revealed: root.hasAttribute("fg-tabs-revealed"),
          open: root.hasAttribute("fg-tabs-open"),
        };
        await new Promise(r => setTimeout(r, 700));
        const leaveDone = {
          ...read(),
          revealed: root.hasAttribute("fg-tabs-revealed"),
        };
        root.setAttribute("fg-tabs-opposite", "");
        root.setAttribute("fg-tabs-revealed", "");
        await new Promise(r => setTimeout(r, 90));
        const oppMid = read();
        await new Promise(r => setTimeout(r, 550));
        root.setAttribute("fg-tabs-open", "");
        await new Promise(r => setTimeout(r, 50));
        root.removeAttribute("fg-tabs-revealed");
        await new Promise(r => setTimeout(r, 90));
        const oppMidCollapse = {
          ...read(),
          open: root.hasAttribute("fg-tabs-open"),
        };
        await new Promise(r => setTimeout(r, 550));
        root.removeAttribute("fg-tabs-open");
        root.removeAttribute("fg-tabs-opposite");
        await new Promise(r => setTimeout(r, 100));
        const sidebar = document.getElementById("sidebar-container");
        const hadEnd = sidebar?.hasAttribute("sidebar-positionend");
        sidebar?.setAttribute("sidebar-positionend", "");
        await new Promise(r => setTimeout(r, 100));
        root.setAttribute("fg-tabs-revealed", "");
        await new Promise(r => setTimeout(r, 90));
        const endMid = read();
        root.setAttribute("fg-tabs-open", "");
        await new Promise(r => setTimeout(r, 550));
        const endOpen = read();
        root.removeAttribute("fg-tabs-revealed");
        await new Promise(r => setTimeout(r, 90));
        const endMidCollapse = {
          ...read(),
          open: root.hasAttribute("fg-tabs-open"),
        };
        await new Promise(r => setTimeout(r, 50));
        root.removeAttribute("fg-tabs-open");
        if (!hadEnd) {
          sidebar?.removeAttribute("sidebar-positionend");
        }
        await new Promise(r => setTimeout(r, 50));
        done(JSON.stringify({
          collapsed, midExpand, openSettled,
          midCollapse, collapsedAgain, leaveMid, leaveDone,
          oppMid, oppMidCollapse, endMid, endOpen, endMidCollapse,
          hitInside: !!hitInside, hitOutside: !!hitOutside,
        }));
        """)
        check(
            "clip hit test follows visible strip",
            result.get("hitInside") is True and result.get("hitOutside") is False,
            str(result),
        )
        check(
            "label fade collapsed labels hidden",
            result.get("collapsed", {}).get("labelMax") == "0px"
            and result.get("collapsed", {}).get("labelOpacity") == 0,
            str(result.get("collapsed")),
        )
        check(
            "label fade in during expand",
            result.get("midExpand", {}).get("barW", 0) > 60
            and result.get("midExpand", {}).get("labelW", 0) > 0
            and 0 < result.get("midExpand", {}).get("labelOpacity", 0) < 1
            and "opacity" in str(result.get("midExpand", {}).get("transition", "")),
            str(result.get("midExpand")),
        )
        check(
            "label layout frozen during expand",
            abs(
                result.get("midExpand", {}).get("labelW", 0)
                - result.get("openSettled", {}).get("labelW", 999)
            ) < 1
            and result.get("midExpand", {}).get("tabW", 0) > 200,
            str(result.get("midExpand")),
        )
        check(
            "label fade open settled",
            result.get("openSettled", {}).get("labelOpacity") == 1
            and result.get("openSettled", {}).get("labelW", 0) > 10,
            str(result.get("openSettled")),
        )
        check(
            "workspace text and icon fixed during expand",
            result.get("collapsed", {}).get("wsTextW") == 0
            and result.get("midExpand", {}).get("wsTextW", 0) > 100
            and abs(
                result.get("midExpand", {}).get("wsTextW", 0)
                - result.get("openSettled", {}).get("wsTextW", 999)
            ) < 1
            and result.get("openSettled", {}).get("wsArrowStart", 99) < 12
            and abs(
                result.get("midExpand", {}).get("wsArrowStart", 99)
                - result.get("openSettled", {}).get("wsArrowStart", 999)
            ) < 1,
            str(result),
        )
        check(
            "tab background grows with clip",
            30 < result.get("collapsed", {}).get("bgW", 0) < 35
            and 60 < result.get("midExpand", {}).get("bgW", 0) < 219
            and result.get("openSettled", {}).get("bgW", 0) > 200
            and 60 < result.get("midCollapse", {}).get("bgW", 0) < 219,
            str(result),
        )
        check(
            "label fade out during shrink",
            60 < result.get("midCollapse", {}).get("barW", 999) < 219
            and result.get("midCollapse", {}).get("labelW", 0) > 0
            and 0 < result.get("midCollapse", {}).get("labelOpacity", 1) < 1,
            str(result.get("midCollapse")),
        )
        check(
            "label fade collapsed again",
            result.get("collapsedAgain", {}).get("barW", 999) < 60
            and result.get("collapsedAgain", {}).get("labelMax") == "0px"
            and result.get("collapsedAgain", {}).get("labelOpacity") == 0,
            str(result.get("collapsedAgain")),
        )
        check(
            "label fade leave shrinks at once",
            result.get("leaveMid", {}).get("revealed") is False
            and result.get("leaveMid", {}).get("open") is True
            and result.get("leaveMid", {}).get("barW", 999) < 219
            and result.get("leaveMid", {}).get("labelOpacity", 1) < 1,
            str(result.get("leaveMid")),
        )
        check(
            "label layout frozen opposite expand",
            result.get("oppMid", {}).get("barW", 0) > 60
            and abs(
                result.get("oppMid", {}).get("labelW", 0)
                - result.get("openSettled", {}).get("labelW", 999)
            ) < 1,
            str(result.get("oppMid")),
        )
        check(
            "label layout frozen opposite collapse",
            result.get("oppMidCollapse", {}).get("open") is True
            and 60 < result.get("oppMidCollapse", {}).get("barW", 999) < 219
            and abs(
                result.get("oppMidCollapse", {}).get("labelW", 0)
                - result.get("openSettled", {}).get("labelW", 999)
            ) < 1
            and 0 < result.get("oppMidCollapse", {}).get("labelOpacity", 1) < 1,
            str(result.get("oppMidCollapse")),
        )
        check(
            "label fade leave finishes collapsed",
            result.get("leaveDone", {}).get("revealed") is False
            and result.get("leaveDone", {}).get("barW", 999) < 60
            and result.get("leaveDone", {}).get("labelOpacity") == 0,
            str(result.get("leaveDone")),
        )
        check(
            "label layout frozen end anchor expand",
            result.get("endMid", {}).get("barW", 0) > 60
            and result.get("endOpen", {}).get("barW", 0) > 200
            and abs(
                result.get("endMid", {}).get("labelW", 0)
                - result.get("openSettled", {}).get("labelW", 999)
            ) < 1
            and abs(
                result.get("endMid", {}).get("wsTextW", 0)
                - result.get("openSettled", {}).get("wsTextW", 999)
            ) < 1
            and abs(
                result.get("endMid", {}).get("wsArrowStart", 99)
                - result.get("openSettled", {}).get("wsArrowStart", 98)
            ) < 1,
            str(result),
        )
        check(
            "label layout frozen end anchor collapse",
            result.get("endMidCollapse", {}).get("open") is True
            and 60 < result.get("endMidCollapse", {}).get("barW", 999) < 219
            and abs(
                result.get("endMidCollapse", {}).get("labelW", 0)
                - result.get("openSettled", {}).get("labelW", 999)
            ) < 1
            and abs(
                result.get("endMidCollapse", {}).get("wsTextW", 0)
                - result.get("openSettled", {}).get("wsTextW", 999)
            ) < 1
            and 0 < result.get("endMidCollapse", {}).get("labelOpacity", 1) < 1,
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_group_layout_orientation():
    b = Browser(COMMON_PREFS, "grouplayout")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const a = mk("about:blank?ga1"), s1 = mk("about:blank?gs1"), s2 = mk("about:blank?gs2");
        const b = mk("about:blank?gb1"), c = mk("about:blank?gc1"), d = mk("about:blank?gc2");
        const plain = mk("about:blank?gplain");
        await new Promise(r => setTimeout(r, 350));
        const wrapper = gBrowser.addTabSplitView([s1, s2], { trigger: "menu_add" });
        await new Promise(r => setTimeout(r, 350));
        const splitGroup = gBrowser.addTabGroup([a, s1, s2, b], {
          label: "SplitGroup", color: "blue", isUserTriggered: true,
        });
        const otherGroup = gBrowser.addTabGroup([c, d], {
          label: "Other", color: "green", isUserTriggered: true,
        });
        otherGroup.collapsed = true;
        gBrowser.selectedTab = plain;
        await new Promise(r => setTimeout(r, 500));
        const readLayout = () => {
          const tc = gBrowser.tabContainer;
          const orient = tc.getAttribute("orient");
          const box = tc.arrowScrollbox;
          const items = [];
          const add = (el, label) => {
            if (!el) return;
            const cs = getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            if (
              cs.display === "none" ||
              cs.visibility === "hidden" ||
              parseFloat(cs.opacity) === 0 ||
              !rect.width ||
              !rect.height
            ) {
              return;
            }
            items.push({
              label,
              start: orient === "vertical" ? rect.top : rect.left,
              end: orient === "vertical" ? rect.bottom : rect.right,
              width: rect.width,
              height: rect.height,
            });
          };
          for (const child of Array.from(box.children)) {
            if (child.matches?.("tab")) {
              add(child, "tab");
            } else if (child.localName === "tab-group") {
              const labelContainer = child.labelElement.closest(
                ".tab-group-label-container"
              );
              add(labelContainer, "label:" + child.label);
              for (const groupChild of Array.from(child.children)) {
                if (groupChild.matches?.("tab")) {
                  add(groupChild, "group-tab");
                } else if (groupChild.localName === "tab-split-view-wrapper") {
                  add(groupChild, "split");
                }
              }
            } else if (child.localName === "tab-split-view-wrapper") {
              add(child, "split");
            }
          }
          items.sort((x, y) => x.start - y.start);
          let overlaps = 0;
          for (let i = 1; i < items.length; i++) {
            if (items[i].start < items[i - 1].end - 0.6) overlaps++;
          }
          const wcs = getComputedStyle(wrapper);
          const wr = wrapper.getBoundingClientRect();
          return {
            orient,
            overlaps,
            items,
            wrapperDisplay: wcs.display,
            wrapperWidth: wr.width,
            wrapperHeight: wr.height,
            splitCollapsed: splitGroup.collapsed,
            otherCollapsed: otherGroup.collapsed,
            transforms: Array.from(
              box.querySelectorAll(".tabbrowser-tab, .tab-group-label-container, tab-split-view-wrapper")
            ).filter(el => getComputedStyle(el).transform !== "none").length,
          };
        };
        const states = {};
        states.hOpen = readLayout();
        splitGroup.collapsed = true;
        await new Promise(r => setTimeout(r, 550));
        states.hCollapsed = readLayout();
        Services.prefs.setBoolPref("sidebar.verticalTabs", true);
        await new Promise(r => setTimeout(r, 650));
        states.vCollapsed = readLayout();
        splitGroup.collapsed = false;
        await new Promise(r => setTimeout(r, 550));
        states.vOpen = readLayout();
        Services.prefs.setBoolPref("sidebar.verticalTabs", false);
        await new Promise(r => setTimeout(r, 650));
        states.hOpenAgain = readLayout();
        splitGroup.collapsed = true;
        await new Promise(r => setTimeout(r, 550));
        states.hCollapsedAgain = readLayout();
        Services.prefs.setBoolPref("sidebar.verticalTabs", true);
        await new Promise(r => setTimeout(r, 650));
        states.vCollapsedAgain = readLayout();
        done(JSON.stringify(states));
        """)
        expected_orient = {
            "hOpen": "horizontal",
            "hCollapsed": "horizontal",
            "vCollapsed": "vertical",
            "vOpen": "vertical",
            "hOpenAgain": "horizontal",
            "hCollapsedAgain": "horizontal",
            "vCollapsedAgain": "vertical",
        }
        collapsed_states = (
            "hCollapsed",
            "vCollapsed",
            "hCollapsedAgain",
            "vCollapsedAgain",
        )
        open_states = ("hOpen", "vOpen", "hOpenAgain")
        for name, orient in expected_orient.items():
            state = result.get(name, {})
            check(
                f"group layout {name} orient",
                state.get("orient") == orient
                and state.get("otherCollapsed") is True
                and state.get("overlaps") == 0
                and state.get("transforms") == 0,
                str(state),
            )
            labels = [item.get("label") for item in state.get("items", [])]
            check(
                f"group layout {name} labels",
                "label:SplitGroup" in labels and "label:Other" in labels,
                str(labels),
            )
            if name in collapsed_states:
                check(
                    f"group layout {name} collapsed wrapper hidden",
                    state.get("wrapperDisplay") == "none"
                    and state.get("wrapperWidth") == 0
                    and state.get("wrapperHeight") == 0,
                    str(state),
                )
            if name in open_states:
                check(
                    f"group layout {name} split visible",
                    state.get("wrapperDisplay") != "none"
                    and state.get("wrapperWidth", 0) > 100
                    and state.get("wrapperHeight", 0) > 20,
                    str(state),
                )
    finally:
        b.stop()
        b.cleanup()


def test_drag_groups():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    b = Browser(prefs, "draggroups")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        window.VaranisTabDrag.testMode = true;
        window.mk = u =>
          gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        window.dragEl = async (el, x, y, opts = {}) => {
          const { hold = 0, hover = 6, delay = 30 } = opts;
          const r = el.getBoundingClientRect();
          const dt = new DataTransfer();
          dt.mozSetDataAt("application/x-moz-tabbrowser-tab", el, 0);
          dt.effectAllowed = "move";
          el._dragData = {
            movingTabs: [el], movingTabsSet: new Set([el]), fromTabList: false,
            offsetX: 0, offsetY: 0, screenX: r.left + r.width / 2,
            screenY: r.top + r.height / 2,
          };
          const ev = (type, ex, ey) => new DragEvent(type, {
            bubbles: true, cancelable: true, clientX: ex, clientY: ey,
            screenX: ex, screenY: ey, dataTransfer: dt,
          });
          gBrowser.tabContainer.dispatchEvent(
            ev("dragstart", r.left + r.width / 2, r.top + r.height / 2)
          );
          await new Promise(r => setTimeout(r, 80));
          for (let i = 0; i < hover; i++) {
            window.dispatchEvent(ev("dragover", x, y));
            await new Promise(r => setTimeout(r, delay));
          }
          if (hold) await new Promise(r => setTimeout(r, hold));
          const during = {
            active: window.VaranisTabDrag.active,
            groupActive: window.VaranisTabDrag.groupActive,
            insert: window.VaranisTabDrag.insertIndex,
            shifts: window.VaranisTabDrag.shifts.size,
          };
          window.dispatchEvent(ev("drop", x, y));
          await new Promise(r => setTimeout(r, 350));
          el.dispatchEvent(ev("dragend", x, y));
          await new Promise(r => setTimeout(r, 250));
          return during;
        };
        window.snapTabs = () => ({
          order: Array.from(gBrowser.tabs).map(t => ({
            url: t.linkedBrowser?.currentURI?.spec || "",
            group: t.group?.label || "",
          })),
          groups: Array.from(document.querySelectorAll("tab-group")).map(g => ({
            label: g.label,
            collapsed: g.collapsed,
            tabs: g.tabs.map(t => t.linkedBrowser?.currentURI?.spec || ""),
          })),
          transforms: Array.from(
            document.querySelectorAll(
              "#tabbrowser-tabs .tabbrowser-tab, #tabbrowser-tabs .tab-group-label-container, #tabbrowser-tabs tab-split-view-wrapper"
            )
          ).filter(el => getComputedStyle(el).transform !== "none").length,
          placeholder: !!document.getElementById("varanis-tab-drop-placeholder"),
          spacer: !!document.querySelector(".varanis-tab-drag-spacer"),
          active: window.VaranisTabDrag.active,
        });
        done(JSON.stringify({ ok: true }));
        """)

        boundary = m.value(r"""
        const p = mk("about:blank?gp");
        const a1 = mk("about:blank?a1"), a2 = mk("about:blank?a2"), a3 = mk("about:blank?a3");
        const b1 = mk("about:blank?b1"), b2 = mk("about:blank?b2");
        await new Promise(r => setTimeout(r, 300));
        window.alpha = gBrowser.addTabGroup([a1, a2, a3], {
          label: "Alpha", color: "blue", isUserTriggered: true,
        });
        window.beta = gBrowser.addTabGroup([b1, b2], {
          label: "Beta", color: "green", isUserTriggered: true,
        });
        gBrowser.selectedTab = p;
        await new Promise(r => setTimeout(r, 450));
        const ar = a3.getBoundingClientRect();
        const during = await dragEl(a1, ar.left + ar.width / 2, ar.bottom - 2, { hover: 8 });
        done(JSON.stringify({
          during,
          snap: snapTabs(),
          alphaTabs: alpha.tabs.map(t => t.linkedBrowser?.currentURI?.spec),
          betaTabs: beta.tabs.map(t => t.linkedBrowser?.currentURI?.spec),
          a1Group: a1.group?.label || "",
        }));
        """)
        check(
            "drag intra-group boundary stays in group",
            boundary.get("during", {}).get("active") is True
            and boundary.get("alphaTabs") == [
                "about:blank?a2",
                "about:blank?a3",
                "about:blank?a1",
            ]
            and boundary.get("betaTabs") == ["about:blank?b1", "about:blank?b2"]
            and boundary.get("a1Group") == "Alpha"
            and boundary.get("snap", {}).get("transforms") == 0
            and boundary.get("snap", {}).get("active") is False,
            str(boundary),
        )

        end_drop = m.value(r"""
        const a2 = Array.from(gBrowser.tabs).find(
          t => t.linkedBrowser?.currentURI?.spec?.includes("about:blank?a2")
        );
        const box = gBrowser.tabContainer.arrowScrollbox.getBoundingClientRect();
        const during = await dragEl(a2, box.left + box.width / 2, box.bottom - 2, { hover: 8 });
        done(JSON.stringify({
          during,
          snap: snapTabs(),
          a2Group: a2.group?.label || "",
          last: gBrowser.tabs[gBrowser.tabs.length - 1]?.linkedBrowser?.currentURI?.spec,
        }));
        """)
        check(
            "drag out to strip end ungroups",
            end_drop.get("a2Group") == ""
            and end_drop.get("last") == "about:blank?a2"
            and end_drop.get("snap", {}).get("transforms") == 0
            and end_drop.get("snap", {}).get("placeholder") is False
            and end_drop.get("snap", {}).get("active") is False,
            str(end_drop),
        )

        collapsed_drop = m.value(r"""
        alpha.collapsed = true;
        const c = mk("about:blank?collapse-drop");
        gBrowser.selectedTab = c;
        await new Promise(r => setTimeout(r, 450));
        const lr = alpha.labelElement.getBoundingClientRect();
        const during = await dragEl(
          c, lr.left + lr.width / 2, lr.top + lr.height / 2, { hold: 650, hover: 4 }
        );
        done(JSON.stringify({
          during,
          collapsed: alpha.collapsed,
          alphaTabs: alpha.tabs.map(t => t.linkedBrowser?.currentURI?.spec),
          snap: snapTabs(),
        }));
        """)
        check(
            "drag into collapsed group label dwell",
            collapsed_drop.get("during", {}).get("groupActive") is True
            and collapsed_drop.get("during", {}).get("shifts") == 0
            and collapsed_drop.get("collapsed") is True
            and "about:blank?collapse-drop" in collapsed_drop.get("alphaTabs", [])
            and collapsed_drop.get("snap", {}).get("transforms") == 0,
            str(collapsed_drop),
        )

        create_group = m.value(r"""
        const u1 = mk("about:blank?u1"), u2 = mk("about:blank?u2");
        await new Promise(r => setTimeout(r, 300));
        gBrowser.selectedTab = u1;
        await new Promise(r => setTimeout(r, 150));
        const ur = u2.getBoundingClientRect();
        const before = document.querySelectorAll("tab-group").length;
        const during = await dragEl(
          u1, ur.left + ur.width / 2, ur.top + ur.height / 2, { hold: 650, hover: 4 }
        );
        const groups = document.querySelectorAll("tab-group");
        done(JSON.stringify({
          during,
          before,
          after: groups.length,
          same: !!u1.group && u1.group === u2.group,
          tabs: u1.group ? u1.group.tabs.map(t => t.linkedBrowser?.currentURI?.spec) : [],
          snap: snapTabs(),
        }));
        """)
        check(
            "drag create group vertical",
            create_group.get("during", {}).get("groupActive") is True
            and create_group.get("after") == create_group.get("before", 0) + 1
            and create_group.get("same") is True
            and "about:blank?u1" in create_group.get("tabs", [])
            and "about:blank?u2" in create_group.get("tabs", [])
            and create_group.get("snap", {}).get("transforms") == 0,
            str(create_group),
        )

        label_drag = m.value(r"""
        const t = mk("about:blank?label-target");
        const x = mk("about:blank?lx"), y = mk("about:blank?ly");
        await new Promise(r => setTimeout(r, 300));
        const g = gBrowser.addTabGroup([x, y], {
          label: "LabelDrag", color: "green", isUserTriggered: true,
        });
        await new Promise(r => setTimeout(r, 400));
        gBrowser.selectedTab = t;
        await new Promise(r => setTimeout(r, 150));
        const tr = t.getBoundingClientRect();
        const label = g.labelElement;
        const during = await dragEl(
          label, tr.left + tr.width / 2, tr.top + 6, { hover: 8 }
        );
        const order = Array.from(gBrowser.tabs).map(tab => tab.linkedBrowser?.currentURI?.spec);
        done(JSON.stringify({
          during,
          order,
          collapsed: g.collapsed,
          tabs: g.tabs.map(tab => tab.linkedBrowser?.currentURI?.spec),
          selected: gBrowser.selectedTab?.linkedBrowser?.currentURI?.spec,
          snap: snapTabs(),
        }));
        """)
        label_order = label_drag.get("order", [])
        check(
            "drag group label vertical",
            label_drag.get("during", {}).get("active") is True
            and label_drag.get("collapsed") is False
            and label_drag.get("tabs") == ["about:blank?lx", "about:blank?ly"]
            and label_drag.get("selected") == "about:blank?label-target"
            and "about:blank?lx" in label_order
            and "about:blank?label-target" in label_order
            and label_order.index("about:blank?lx")
            < label_order.index("about:blank?label-target")
            and label_drag.get("snap", {}).get("transforms") == 0,
            str(label_drag),
        )

        horizontal_boundary = m.value(r"""
        Services.prefs.setBoolPref("sidebar.verticalTabs", false);
        await new Promise(r => setTimeout(r, 650));
        const hp = mk("about:blank?hp");
        const h1 = mk("about:blank?h1"), h2 = mk("about:blank?h2"), h3 = mk("about:blank?h3");
        const k1 = mk("about:blank?k1"), k2 = mk("about:blank?k2");
        await new Promise(r => setTimeout(r, 350));
        const ha = gBrowser.addTabGroup([h1, h2, h3], {
          label: "HAlpha", color: "blue", isUserTriggered: true,
        });
        gBrowser.addTabGroup([k1, k2], {
          label: "HBeta", color: "green", isUserTriggered: true,
        });
        gBrowser.selectedTab = hp;
        await new Promise(r => setTimeout(r, 450));
        const h3r = h3.getBoundingClientRect();
        const during = await dragEl(h1, h3r.right - 2, h3r.top + h3r.height / 2, { hover: 8 });
        done(JSON.stringify({
          during,
          tabs: ha.tabs.map(t => t.linkedBrowser?.currentURI?.spec),
          group: h1.group?.label || "",
          snap: snapTabs(),
        }));
        """)
        check(
            "drag intra-group boundary horizontal",
            horizontal_boundary.get("during", {}).get("active") is True
            and horizontal_boundary.get("tabs") == [
                "about:blank?h2",
                "about:blank?h3",
                "about:blank?h1",
            ]
            and horizontal_boundary.get("group") == "HAlpha"
            and horizontal_boundary.get("snap", {}).get("transforms") == 0,
            str(horizontal_boundary),
        )
    finally:
        b.stop()
        b.cleanup()


def test_drag_hint():
    b = Browser(COMMON_PREFS, "draghint")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (gb, url) =>
          gb.addTab(url, { triggeringPrincipal: principal, skipAnimation: true });
        const src1 = mk(gBrowser, "about:blank?hint1");
        const src2 = mk(gBrowser, "about:blank?hint2");
        await new Promise(r => setTimeout(r, 350));
        gBrowser.selectedTab = src1;
        await new Promise(r => setTimeout(r, 150));
        const startDrag = (win, el) => {
          const r = el.getBoundingClientRect();
          const dt = new win.DataTransfer();
          dt.mozSetDataAt("application/x-moz-tabbrowser-tab", el, 0);
          dt.effectAllowed = "move";
          el._dragData = {
            movingTabs: [el], movingTabsSet: new Set([el]), fromTabList: false,
            offsetX: 0, offsetY: 0, screenX: r.left + r.width / 2,
            screenY: r.top + r.height / 2,
          };
          const ev = (type, x, y) => new win.DragEvent(type, {
            bubbles: true, cancelable: true, clientX: x, clientY: y,
            screenX: x, screenY: y, dataTransfer: dt,
          });
          win.gBrowser.tabContainer.dispatchEvent(
            ev("dragstart", r.left + r.width / 2, r.top + r.height / 2)
          );
          return { dt, ev };
        };
        const readHint = (win, tag) => {
          const c = win.VaranisTabDrag;
          const shield = win.document.getElementById("varanis-tab-drag-shield");
          const morph = shield?.querySelector(".varanis-tab-drag-morph");
          const hint = shield?.querySelector(".varanis-tab-drag-hint");
          const sr = shield?.getBoundingClientRect();
          const mr = morph?.getBoundingClientRect();
          const hr = hint?.getBoundingClientRect();
          const hcs = hint ? win.getComputedStyle(hint) : null;
          const mcs = morph ? win.getComputedStyle(morph) : null;
          const ghost = c.dragImage;
          const gr = ghost?.getBoundingClientRect();
          const gcs = ghost ? win.getComputedStyle(ghost) : null;
          return {
            tag,
            mode: c.mode,
            active: c.active,
            hintText: hint?.textContent || "",
            hintHidden: hint?.hidden,
            shieldActive: shield?.hasAttribute("fg-active") || false,
            zone: shield?.getAttribute("fg-zone") || "",
            shieldW: sr?.width || 0,
            shieldH: sr?.height || 0,
            shieldBg: shield ? win.getComputedStyle(shield).backgroundColor : "",
            morphCount: win.document.querySelectorAll(".varanis-tab-drag-morph").length,
            oldZoneCount: win.document.querySelectorAll(".varanis-tab-drag-zone").length,
            morphW: mr?.width || 0,
            morphH: mr?.height || 0,
            morphOpacity: mcs?.opacity || "",
            morphBorder: mcs?.borderTopWidth || "",
            morphBorderColor: mcs?.borderTopColor || "",
            morphTransition: mcs?.transitionProperty || "",
            morphBg: mcs?.backgroundColor || "",
            morphRadius: mcs?.borderRadius || "",
            hintW: hr?.width || 0,
            hintH: hr?.height || 0,
            hintBorder: hcs?.borderTopWidth || "",
            hintBg: hcs?.backgroundColor || "",
            hintRadius: hcs?.borderRadius || "",
            hintPaddingTop: hcs?.paddingTop || "",
            hintPaddingLeft: hcs?.paddingLeft || "",
            hintShadow: hcs?.boxShadow || "",
            hintBefore: hint ? win.getComputedStyle(hint, "::before").content : "",
            rootRadius: win
              .getComputedStyle(win.document.documentElement)
              .getPropertyValue("--fg-radius")
              .trim(),
            hintAnim: hcs?.animationName || "",
            ghostVisible: gcs ? gcs.visibility !== "hidden" && gcs.opacity !== "0" : false,
            ghostX: gr ? gr.left + gr.width / 2 : -1,
            ghostY: gr ? gr.top + gr.height / 2 : -1,
            pointerX: win.innerWidth / 2,
            pointerY: win.innerHeight / 2,
          };
        };
        const { dt: srcDt, ev: srcEv } = startDrag(window, src1);
        await new Promise(r => setTimeout(r, 80));
        window.dispatchEvent(
          srcEv("dragover", window.innerWidth / 2, window.innerHeight / 2)
        );
        await new Promise(r => setTimeout(r, 180));
        const sourceHint = readHint(window, "source");
        window.VaranisTabDrag.cleanup();
        window.dispatchEvent(
          srcEv("dragend", window.innerWidth / 2, window.innerHeight / 2)
        );
        await new Promise(r => setTimeout(r, 180));
        const sourceClean = {
          active: window.VaranisTabDrag.active,
          placeholder: !!document.getElementById("varanis-tab-drop-placeholder"),
          shield: !!document.getElementById("varanis-tab-drag-shield"),
        };

        const w2 = window.OpenBrowserWindow({ private: false });
        await new Promise(r => setTimeout(r, 1500));
        mk(w2.gBrowser, "about:blank?dst0");
        mk(w2.gBrowser, "about:blank?dst1");
        await new Promise(r => setTimeout(r, 450));
        const src3 = mk(gBrowser, "about:blank?hint3");
        await new Promise(r => setTimeout(r, 250));
        const { dt, ev } = startDrag(window, src3);
        await new Promise(r => setTimeout(r, 80));
        const cx = w2.innerWidth / 2, cy = w2.innerHeight / 2;
        const w2Ev = (type, x, y) => new w2.DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y,
          screenX: x, screenY: y, dataTransfer: dt,
        });
        w2.dispatchEvent(w2Ev("dragenter", cx, cy));
        w2.dispatchEvent(w2Ev("dragover", cx, cy));
        await new Promise(r => setTimeout(r, 180));
        const targetHint = readHint(w2, "target");
        w2.dispatchEvent(w2Ev("dragleave", cx, cy));
        await new Promise(r => setTimeout(r, 250));
        window.dispatchEvent(ev("dragend", 300, 80));
        await new Promise(r => setTimeout(r, 180));
        const targetClean = {
          active: w2.VaranisTabDrag.active,
          placeholder: !!w2.document.getElementById("varanis-tab-drop-placeholder"),
          shield: !!w2.document.getElementById("varanis-tab-drag-shield"),
          sourceActive: window.VaranisTabDrag.active,
        };
        done(JSON.stringify({ sourceHint, sourceClean, targetHint, targetClean }));
        """)
        for name in ("sourceHint", "targetHint"):
            hint = result.get(name, {})
            check(
                f"drag hint {name} visible",
                hint.get("hintHidden") is False
                and hint.get("shieldActive") is True
                and hint.get("hintW", 0) > 100
                and 10 <= hint.get("hintH", 0) <= 30
                and hint.get("shieldW", 0) > 300
                and hint.get("shieldH", 0) > 200
                and hint.get("morphCount") == 1
                and hint.get("oldZoneCount") == 0
                and hint.get("morphOpacity") == "1"
                and hint.get("morphW", 0) > 0
                and hint.get("morphH", 0) > 0,
                str(hint),
            )
            check(
                f"drag hint {name} styling",
                hint.get("shieldBg") in ("rgba(0, 0, 0, 0)", "transparent")
                and hint.get("morphBorder") == "1px"
                and hint.get("morphBorderColor") not in ("", "transparent")
                and "left" in hint.get("morphTransition", "")
                and "width" in hint.get("morphTransition", "")
                and hint.get("morphRadius") == hint.get("rootRadius")
                and hint.get("morphRadius") not in ("", "0px")
                and "0.12" in hint.get("morphBg", "")
                and hint.get("hintBorder") == "0px"
                and hint.get("hintBg") in ("rgba(0, 0, 0, 0)", "transparent")
                and hint.get("hintRadius") == "0px"
                and hint.get("hintPaddingTop") == "0px"
                and hint.get("hintPaddingLeft") == "0px"
                and hint.get("hintShadow") == "none"
                and hint.get("hintBefore") == "none"
                and hint.get("hintAnim") == "varanis-hint-in",
                str(hint),
            )
            check(
                f"drag hint {name} ghost at cursor",
                hint.get("ghostVisible") is True
                and abs(hint.get("ghostX", -999) - hint.get("pointerX", 0)) < 2
                and abs(hint.get("ghostY", -999) - hint.get("pointerY", 0)) < 2,
                str(hint),
            )
        check(
            "drag hint source text",
            result.get("sourceHint", {}).get("hintText") == "Drop for new window"
            and result.get("sourceHint", {}).get("mode") == "move",
            str(result.get("sourceHint")),
        )
        check(
            "drag hint target text",
            result.get("targetHint", {}).get("hintText") == "Drop to this window"
            and result.get("targetHint", {}).get("mode") == "target",
            str(result.get("targetHint")),
        )
        check(
            "drag hint cleanup",
            result.get("sourceClean", {}).get("active") is False
            and result.get("sourceClean", {}).get("placeholder") is False
            and result.get("sourceClean", {}).get("shield") is False
            and result.get("targetClean", {}).get("active") is False
            and result.get("targetClean", {}).get("placeholder") is False
            and result.get("targetClean", {}).get("shield") is False
            and result.get("targetClean", {}).get("sourceActive") is False,
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_cross_window_group():
    b = Browser(COMMON_PREFS, "crossgroup")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (gb, url) =>
          gb.addTab(url, { triggeringPrincipal: principal, skipAnimation: true });
        for (let i = 0; i < 3; i++) mk(gBrowser, "about:blank?src" + i);
        await new Promise(r => setTimeout(r, 450));
        const srcTabs = Array.from(gBrowser.tabs).filter(t =>
          t.linkedBrowser?.currentURI?.spec?.includes("about:blank?src")
        );
        const group = gBrowser.addTabGroup([srcTabs[0], srcTabs[1]], {
          label: "CrossGroup", color: "blue", isUserTriggered: true,
        });
        await new Promise(r => setTimeout(r, 450));
        const label = group.labelElement;
        const w2 = window.OpenBrowserWindow({ private: false });
        await new Promise(r => setTimeout(r, 1500));
        for (let i = 0; i < 4; i++) mk(w2.gBrowser, "about:blank?dst" + i);
        await new Promise(r => setTimeout(r, 550));
        const dstTabs = Array.from(w2.gBrowser.tabs).filter(t =>
          t.linkedBrowser?.currentURI?.spec?.includes("about:blank?dst")
        );
        const evFor = (win, dt) => (type, x, y) =>
          new win.DragEvent(type, {
            bubbles: true, cancelable: true, clientX: x, clientY: y,
            screenX: x, screenY: y, dataTransfer: dt,
          });
        const lr = label.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", label, 0);
        dt.effectAllowed = "move";
        label._dragData = {
          movingTabs: [label], movingTabsSet: new Set([label]), fromTabList: false,
          offsetX: 0, offsetY: 0, screenX: lr.left + lr.width / 2,
          screenY: lr.top + lr.height / 2,
        };
        const srcEv = evFor(window, dt);
        const dstEv = evFor(w2, dt);
        gBrowser.tabContainer.dispatchEvent(
          srcEv("dragstart", lr.left + lr.width / 2, lr.top + lr.height / 2)
        );
        await new Promise(r => setTimeout(r, 90));
        const target = dstTabs[1];
        const tr0 = target.getBoundingClientRect();
        w2.dispatchEvent(dstEv("dragenter", tr0.left + 2, tr0.top + tr0.height / 2));
        for (let i = 0; i < 6; i++) {
          const tr = target.getBoundingClientRect();
          w2.dispatchEvent(dstEv("dragover", tr.left + 2, tr.top + tr.height / 2));
          await new Promise(r => setTimeout(r, 35));
        }
        await new Promise(r => setTimeout(r, 200));
        const ph = w2.document.getElementById("varanis-tab-drop-placeholder");
        const during = {
          mode: w2.VaranisTabDrag.mode,
          block: w2.VaranisTabDrag.block,
          placeholderHidden: !ph || ph.hidden,
          hintText: w2.document.querySelector(".varanis-tab-drag-hint")?.textContent || "",
        };
        const tr = target.getBoundingClientRect();
        w2.dispatchEvent(dstEv("drop", tr.left + 2, tr.top + tr.height / 2));
        await new Promise(r => setTimeout(r, 500));
        gBrowser.tabContainer.dispatchEvent(
          srcEv("dragend", tr.left + 2, tr.top + tr.height / 2)
        );
        await new Promise(r => setTimeout(r, 300));
        const dstTabsAfter = Array.from(w2.gBrowser.tabs);
        const dstGroups = Array.from(w2.document.querySelectorAll("tab-group"));
        done(JSON.stringify({
          during,
          dstCount: dstTabsAfter.length,
          dstUnlinked: dstTabsAfter.filter(t => !t.linkedBrowser).length,
          dstBrowsersOk: Array.from(w2.gBrowser.browsers).every(Boolean),
          dstGroups: dstGroups.map(g => ({
            label: g.label,
            tabs: g.tabs.map(t => t.linkedBrowser?.currentURI?.spec || ""),
          })),
          srcActive: window.VaranisTabDrag.active,
          dstActive: w2.VaranisTabDrag.active,
          cleaned:
            !w2.document.getElementById("varanis-tab-drop-placeholder") &&
            !w2.document.getElementById("varanis-tab-drag-shield") &&
            !w2.document.querySelector(".varanis-tab-drag-spacer"),
        }));
        """)
        check(
            "cross group target mode",
            result.get("during", {}).get("mode") == "target"
            and result.get("during", {}).get("block") is True
            and result.get("during", {}).get("placeholderHidden") is False,
            str(result.get("during")),
        )
        check(
            "cross group adopted",
            result.get("dstCount") == 7
            and result.get("dstUnlinked") == 0
            and result.get("dstBrowsersOk") is True
            and any(
                g.get("label") == "CrossGroup"
                and g.get("tabs") == ["about:blank?src0", "about:blank?src1"]
                for g in result.get("dstGroups", [])
            ),
            str(result),
        )
        check(
            "cross group cleanup",
            result.get("srcActive") is False
            and result.get("dstActive") is False
            and result.get("cleaned") is True,
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_group_close_spacing():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    b = Browser(prefs, "groupclose")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u =>
          gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const p = mk("about:blank?plain");
        const g1 = mk("about:blank?g1"), g2 = mk("about:blank?g2");
        const g3 = mk("about:blank?g3"), g4 = mk("about:blank?g4");
        await new Promise(r => setTimeout(r, 400));
        const group = gBrowser.addTabGroup([g1, g2, g3, g4], {
          label: "Closable", color: "blue", isUserTriggered: true,
        });
        gBrowser.selectedTab = p;
        await new Promise(r => setTimeout(r, 500));
        const read = tag => {
          const tc = gBrowser.tabContainer;
          const orient = tc.getAttribute("orient");
          const vertical = orient === "vertical";
          const labelBox = group.labelElement
            .closest(".tab-group-label-container")
            .getBoundingClientRect();
          const tabs = group.tabs.map(t => {
            const r = t.getBoundingClientRect();
            const cs = getComputedStyle(t);
            return {
              url: t.linkedBrowser?.currentURI?.spec || "",
              x: r.x,
              y: r.y,
              width: r.width,
              height: r.height,
              closing: t.closing,
              fadein: t.hasAttribute("fadein"),
              opacity: cs.opacity,
            };
          });
          const sorted = tabs.slice().sort((a, b) =>
            vertical ? a.y - b.y : a.x - b.x
          );
          const gaps = [];
          for (let i = 1; i < sorted.length; i++) {
            gaps.push(vertical
              ? sorted[i].y - (sorted[i - 1].y + sorted[i - 1].height)
              : sorted[i].x - (sorted[i - 1].x + sorted[i - 1].width));
          }
          return {
            tag,
            orient,
            groupCount: group.tabs.length,
            domCount: document.querySelectorAll(".tabbrowser-tab").length,
            closingInDom: document.querySelectorAll(".tabbrowser-tab[closing]").length,
            labelBox: {
              x: labelBox.x,
              y: labelBox.y,
              width: labelBox.width,
              height: labelBox.height,
            },
            labelGap: vertical
              ? sorted.length
                ? sorted[0].y - (labelBox.y + labelBox.height)
                : 0
              : sorted.length
                ? sorted[0].x - (labelBox.x + labelBox.width)
                : 0,
            tabs: sorted,
            gaps,
            transforms: Array.from(
              document.querySelectorAll(
                "#tabbrowser-tabs .tabbrowser-tab, #tabbrowser-tabs .tab-group-label-container, #tabbrowser-tabs tab-split-view-wrapper"
              )
            ).filter(el => getComputedStyle(el).transform !== "none").length,
          };
        };
        const states = {};
        gBrowser.removeTab(g2, { animate: true });
        await new Promise(r => setTimeout(r, 30));
        const closingTabV = Array.from(gBrowser.tabs).find(t => t.closing);
        states.vCloseTransition = closingTabV
          ? getComputedStyle(closingTabV).transition
          : "";
        await new Promise(r => setTimeout(r, 570));
        states.vAfterClose = read("vAfterClose");
        Services.prefs.setBoolPref("sidebar.verticalTabs", false);
        await new Promise(r => setTimeout(r, 650));
        states.hAfterClose = read("hAfterClose");
        gBrowser.removeTab(g4, { animate: true });
        await new Promise(r => setTimeout(r, 30));
        const closingTabH = Array.from(gBrowser.tabs).find(t => t.closing);
        states.hCloseTransition = closingTabH
          ? getComputedStyle(closingTabH).transition
          : "";
        await new Promise(r => setTimeout(r, 570));
        states.hAfterSecondClose = read("hAfterSecondClose");
        Services.prefs.setBoolPref("sidebar.verticalTabs", true);
        await new Promise(r => setTimeout(r, 650));
        states.vAgain = read("vAgain");
        Services.prefs.setBoolPref("sidebar.verticalTabs", false);
        await new Promise(r => setTimeout(r, 650));
        states.hAgain = read("hAgain");
        done(JSON.stringify(states));
        """)
        for name, state in result.items():
            if not isinstance(state, dict):
                continue
            vertical = state.get("orient") == "vertical"
            expected = 2 if name in ("hAfterSecondClose", "vAgain", "hAgain") else 3
            tabs = state.get("tabs", [])
            check(
                f"group close {name} counts",
                state.get("groupCount") == expected
                and len(tabs) == expected
                and state.get("closingInDom") == 0
                and state.get("transforms") == 0
                and all(t.get("closing") is False for t in tabs),
                str(state),
            )
            if vertical:
                check(
                    f"group close {name} vertical spacing",
                    all(abs(t.get("height", 0) - 36) < 0.6 for t in tabs)
                    and all(abs(gap) < 0.6 for gap in state.get("gaps", []))
                    and abs(state.get("labelGap", 99)) < 0.6,
                    str(state),
                )
            else:
                widths = [t.get("width", 0) for t in tabs]
                check(
                    f"group close {name} horizontal spacing",
                    widths
                    and all(abs(widths[0] - w) < 0.6 for w in widths)
                    and all(abs(gap) < 0.6 for gap in state.get("gaps", []))
                    and 0 <= state.get("labelGap", 99) <= 4,
                    str(state),
                )
        v_transition = str(result.get("vCloseTransition", ""))
        h_transition = str(result.get("hCloseTransition", ""))
        check(
            "group close vertical short transition",
            "max-height 0.1s" in v_transition
            and "opacity 0.1s" in v_transition
            and "flex-basis" not in v_transition,
            v_transition,
        )
        check(
            "group close horizontal short transition",
            "max-width 0.1s" in h_transition
            and "min-width 0.1s" in h_transition
            and "0.18s" not in h_transition,
            h_transition,
        )
    finally:
        b.stop()
        b.cleanup()


def test_drag_zones():
    b = Browser(COMMON_PREFS, "dragzones")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (gb, url) =>
          gb.addTab(url, { triggeringPrincipal: principal, skipAnimation: true });
        const specOf = t => t?.linkedBrowser?.currentURI?.spec || "";
        const a = mk(gBrowser, "about:blank?za");
        const btab = mk(gBrowser, "about:blank?zb");
        const c = mk(gBrowser, "about:blank?zc");
        await new Promise(r => setTimeout(r, 450));
        const startDrag = (win, el) => {
          const r = el.getBoundingClientRect();
          const dt = new win.DataTransfer();
          dt.mozSetDataAt("application/x-moz-tabbrowser-tab", el, 0);
          dt.effectAllowed = "move";
          el._dragData = {
            movingTabs: [el], movingTabsSet: new Set([el]), fromTabList: false,
            offsetX: 0, offsetY: 0, screenX: r.left + r.width / 2,
            screenY: r.top + r.height / 2,
          };
          const ev = (type, x, y) => new win.DragEvent(type, {
            bubbles: true, cancelable: true, clientX: x, clientY: y,
            screenX: x, screenY: y, dataTransfer: dt,
          });
          win.gBrowser.tabContainer.dispatchEvent(
            ev("dragstart", r.left + r.width / 2, r.top + r.height / 2)
          );
          return { dt, ev };
        };
        const readZone = win => {
          const shield = win.document.getElementById("varanis-tab-drag-shield");
          const morph = shield?.querySelector(".varanis-tab-drag-morph");
          const hint = shield?.querySelector(".varanis-tab-drag-hint");
          const sr = shield?.getBoundingClientRect();
          const mr = morph?.getBoundingClientRect();
          const hr = hint?.getBoundingClientRect();
          const mcs = morph ? win.getComputedStyle(morph) : null;
          const hcs = hint ? win.getComputedStyle(hint) : null;
          return {
            zone: shield?.getAttribute("fg-zone") || "",
            hintText: hint?.textContent || "",
            hintHidden: hint?.hidden ?? true,
            hintRatio: sr && hr && sr.width
              ? (hr.left + hr.width / 2 - sr.left) / sr.width
              : -1,
            shieldW: sr?.width || 0,
            shieldH: sr?.height || 0,
            morphW: mr?.width || 0,
            morphH: mr?.height || 0,
            morphOpacity: mcs?.opacity || "",
            morphTransition: mcs?.transitionProperty || "",
            morphBg: mcs?.backgroundColor || "",
            morphRadius: mcs?.borderRadius || "",
            rootRadius: win.getComputedStyle(win.document.documentElement)
              .getPropertyValue("--fg-radius").trim(),
            hintBorder: hcs?.borderTopWidth || "",
            hintBg: hcs?.backgroundColor || "",
            hintPad: hcs?.paddingTop || "",
            hintShadow: hcs?.boxShadow || "",
            morphCount: win.document.querySelectorAll(".varanis-tab-drag-morph").length,
            oldZoneCount: win.document.querySelectorAll(".varanis-tab-drag-zone").length,
          };
        };
        const pickerOf = win => {
          const picker = Array.from(win.gBrowser.tabs).find(
            t => specOf(t) === "about:opentabs"
          );
          return picker || null;
        };
        const cx = ratio => Math.round(window.innerWidth * ratio);
        const cy = Math.round(window.innerHeight * 0.6);
        gBrowser.selectedTab = a;
        await new Promise(r => setTimeout(r, 200));
        const d1 = startDrag(window, btab);
        await new Promise(r => setTimeout(r, 120));
        window.dispatchEvent(d1.ev("dragover", cx(0.15), cy));
        await new Promise(r => setTimeout(r, 150));
        const leftState = readZone(window);
        document.getElementById("varanis-tab-drag-shield")
          ?.dispatchEvent(d1.ev("drop", cx(0.15), cy));
        await new Promise(r => setTimeout(r, 500));
        const leftPicker = pickerOf(window);
        const beforeChoose = {
          pickerExists: !!leftPicker,
          split: leftPicker?.splitview ? leftPicker.splitview.tabs.map(specOf) : [],
          selected: specOf(gBrowser.selectedTab),
        };
        if (leftPicker?.splitview) {
          leftPicker.splitview.replaceTab(leftPicker, a);
        }
        await new Promise(r => setTimeout(r, 500));
        const afterLeftDrop = {
          split: btab.splitview ? btab.splitview.tabs.map(specOf) : [],
          selected: specOf(gBrowser.selectedTab),
          active: window.VaranisTabDrag.active,
          shield: !!document.getElementById("varanis-tab-drag-shield"),
          pickerLeft: !!pickerOf(window),
        };
        btab.splitview?.unsplitTabs();
        await new Promise(r => setTimeout(r, 400));
        gBrowser.selectedTab = a;
        const d2 = startDrag(window, c);
        await new Promise(r => setTimeout(r, 120));
        window.dispatchEvent(d2.ev("dragover", cx(0.5), cy));
        await new Promise(r => setTimeout(r, 150));
        const centerState = readZone(window);
        window.VaranisTabDrag.cleanup();
        window.dispatchEvent(d2.ev("dragend", cx(0.5), cy));
        await new Promise(r => setTimeout(r, 200));

        gBrowser.selectedTab = a;
        const dCancel = startDrag(window, c);
        await new Promise(r => setTimeout(r, 120));
        window.dispatchEvent(dCancel.ev("dragover", cx(0.85), cy));
        await new Promise(r => setTimeout(r, 150));
        const rightState = readZone(window);
        window.dispatchEvent(dCancel.ev("drop", cx(0.85), cy));
        await new Promise(r => setTimeout(r, 500));
        const rightPicker = pickerOf(window);
        const beforeCancel = {
          pickerExists: !!rightPicker,
          split: rightPicker?.splitview ? rightPicker.splitview.tabs.map(specOf) : [],
          selected: specOf(gBrowser.selectedTab),
        };
        if (rightPicker) {
          gBrowser.removeTab(rightPicker);
        }
        await new Promise(r => setTimeout(r, 400));
        const cancelState = {
          pickerClosed: !pickerOf(window),
          splitA: !!a.splitview,
          splitC: !!c.splitview,
          cVisible: c.isConnected && !c.closing,
          active: window.VaranisTabDrag.active,
        };
        window.dispatchEvent(dCancel.ev("dragend", cx(0.85), cy));
        await new Promise(r => setTimeout(r, 200));
        if (c.splitview) {
          c.splitview.unsplitTabs();
          await new Promise(r => setTimeout(r, 300));
        }

        const src = mk(gBrowser, "about:blank?zsrc");
        await new Promise(r => setTimeout(r, 300));
        const w2 = window.OpenBrowserWindow({ private: false });
        await new Promise(r => setTimeout(r, 1500));
        const x = mk(w2.gBrowser, "about:blank?zx");
        mk(w2.gBrowser, "about:blank?zy");
        await new Promise(r => setTimeout(r, 450));
        w2.gBrowser.selectedTab = x;
        await new Promise(r => setTimeout(r, 150));
        const d3 = startDrag(window, src);
        await new Promise(r => setTimeout(r, 120));
        const w2Ev = (type, px, py) => new w2.DragEvent(type, {
          bubbles: true, cancelable: true, clientX: px, clientY: py,
          screenX: px, screenY: py, dataTransfer: d3.dt,
        });
        const rx = Math.round(w2.innerWidth * 0.85);
        const ry = Math.round(w2.innerHeight * 0.6);
        w2.dispatchEvent(w2Ev("dragenter", rx, ry));
        w2.dispatchEvent(w2Ev("dragover", rx, ry));
        await new Promise(r => setTimeout(r, 200));
        const targetState = readZone(w2);
        w2.document.getElementById("varanis-tab-drag-shield")
          ?.dispatchEvent(w2Ev("drop", rx, ry));
        await new Promise(r => setTimeout(r, 500));
        const targetPicker = pickerOf(w2);
        const targetBefore = {
          pickerExists: !!targetPicker,
          split: targetPicker?.splitview ? targetPicker.splitview.tabs.map(specOf) : [],
          selected: specOf(w2.gBrowser.selectedTab),
        };
        if (targetPicker?.splitview) {
          targetPicker.splitview.replaceTab(targetPicker, x);
        }
        await new Promise(r => setTimeout(r, 500));
        const adopted = Array.from(w2.gBrowser.tabs).find(t =>
          specOf(t).includes("zsrc")
        );
        const afterTargetDrop = {
          split: adopted?.splitview ? adopted.splitview.tabs.map(specOf) : [],
          selected: specOf(w2.gBrowser.selectedTab),
          active: w2.VaranisTabDrag.active,
          pickerLeft: !!pickerOf(w2),
        };
        window.dispatchEvent(d3.ev("dragend", rx, ry));
        await new Promise(r => setTimeout(r, 200));
        done(JSON.stringify({
          leftState, beforeChoose, afterLeftDrop, centerState, rightState,
          beforeCancel, cancelState, targetState, targetBefore, afterTargetDrop,
        }));
        """)
        left_state = result.get("leftState", {})
        check(
            "drag zones left state",
            left_state.get("zone") == "left"
            and left_state.get("hintText") == "Drop to split left"
            and left_state.get("hintHidden") is False
            and 0 <= left_state.get("hintRatio", -1) < 0.34
            and left_state.get("morphCount") == 1
            and left_state.get("oldZoneCount") == 0
            and left_state.get("morphOpacity") == "1"
            and "left" in left_state.get("morphTransition", "")
            and "width" in left_state.get("morphTransition", "")
            and 0.3 * left_state.get("shieldW", 0)
            < left_state.get("morphW", 0)
            < 0.45 * left_state.get("shieldW", 0)
            and left_state.get("morphRadius") == left_state.get("rootRadius")
            and "0.12" in left_state.get("morphBg", "")
            and left_state.get("hintBorder") == "0px"
            and left_state.get("hintBg") in ("rgba(0, 0, 0, 0)", "transparent")
            and left_state.get("hintPad") == "0px"
            and left_state.get("hintShadow") == "none",
            str(left_state),
        )
        before_choose = result.get("beforeChoose", {})
        check(
            "drag zones native picker opens",
            before_choose.get("pickerExists") is True
            and before_choose.get("split")
            == ["about:blank?zb", "about:opentabs"]
            and before_choose.get("selected") == "about:opentabs",
            str(before_choose),
        )
        left_drop = result.get("afterLeftDrop", {})
        check(
            "drag zones left drop split",
            left_drop.get("split") == ["about:blank?zb", "about:blank?za"]
            and left_drop.get("selected") == "about:blank?za"
            and left_drop.get("active") is False
            and left_drop.get("shield") is False
            and left_drop.get("pickerLeft") is False,
            str(left_drop),
        )
        center_state = result.get("centerState", {})
        check(
            "drag zones center state",
            center_state.get("zone") == "center"
            and center_state.get("hintText") == "Drop for new window"
            and 0.5
            < center_state.get("morphW", 0) / max(1, center_state.get("shieldW", 1))
            < 0.7
            and 0.35
            < center_state.get("morphH", 0) / max(1, center_state.get("shieldH", 1))
            < 0.6
            and center_state.get("morphBg") == left_state.get("morphBg")
            and center_state.get("morphRadius") == center_state.get("rootRadius"),
            str(center_state),
        )
        right_state = result.get("rightState", {})
        check(
            "drag zones right shape",
            right_state.get("zone") == "right"
            and right_state.get("hintText") == "Drop to split right"
            and 0.3 * right_state.get("shieldW", 0)
            < right_state.get("morphW", 0)
            < 0.45 * right_state.get("shieldW", 0)
            and right_state.get("morphH", 0)
            > 0.9 * right_state.get("shieldH", 0)
            and right_state.get("morphBg") == left_state.get("morphBg"),
            str(right_state),
        )
        before_cancel = result.get("beforeCancel", {})
        check(
            "drag zones right picker order",
            before_cancel.get("pickerExists") is True
            and before_cancel.get("split")
            == ["about:opentabs", "about:blank?zc"]
            and before_cancel.get("selected") == "about:opentabs",
            str(before_cancel),
        )
        cancel_state = result.get("cancelState", {})
        check(
            "drag zones picker close restores tab",
            cancel_state.get("pickerClosed") is True
            and cancel_state.get("splitA") is False
            and cancel_state.get("splitC") is False
            and cancel_state.get("cVisible") is True
            and cancel_state.get("active") is False,
            str(cancel_state),
        )
        target_state = result.get("targetState", {})
        check(
            "drag zones target state",
            target_state.get("zone") == "right"
            and target_state.get("hintText") == "Drop to split right"
            and target_state.get("hintRatio", -1) > 0.66,
            str(target_state),
        )
        target_before = result.get("targetBefore", {})
        check(
            "drag zones target picker opens",
            target_before.get("pickerExists") is True
            and target_before.get("split")
            == ["about:opentabs", "about:blank?zsrc"]
            and target_before.get("selected") == "about:opentabs",
            str(target_before),
        )
        target_drop = result.get("afterTargetDrop", {})
        check(
            "drag zones target drop split",
            target_drop.get("split") == ["about:blank?zx", "about:blank?zsrc"]
            and target_drop.get("selected") == "about:blank?zx"
            and target_drop.get("active") is False
            and target_drop.get("pickerLeft") is False,
            str(target_drop),
        )
    finally:
        b.stop()
        b.cleanup()


def test_autocollapse_pins():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    prefs["varanis.sidebar.autoCollapseTabs"] = True
    b = Browser(prefs, "pinleak")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const a = mk("about:blank?pin-a");
        const btab = mk("about:blank?pin-b");
        await new Promise(r => setTimeout(r, 500));
        gBrowser.selectedTab = a;
        await new Promise(r => setTimeout(r, 150));
        const root = document.documentElement;
        const container = document.getElementById("vertical-tabs-container");
        const tabMenu = document.getElementById("tabContextMenu");
        const setState = (el, v) => {
          try { Object.defineProperty(el, "state", { value: v, configurable: true }); } catch (e) {}
        };
        const attrs = () => ({
          revealed: root.hasAttribute("fg-tabs-revealed"),
          ctx: root.hasAttribute("fg-tabs-context-pinned"),
          inter: root.hasAttribute("fg-tabs-interaction-pinned"),
        });
        root.setAttribute("fg-tabs-revealed", "");
        root.setAttribute("fg-tabs-open", "");
        await new Promise(r => setTimeout(r, 150));
        setState(tabMenu, "open");
        tabMenu.dispatchEvent(new Event("popupshowing"));
        tabMenu.dispatchEvent(new Event("popupshowing"));
        await new Promise(r => setTimeout(r, 150));
        const pinned = attrs();
        container.dispatchEvent(new MouseEvent("mouseleave", { bubbles: false }));
        await new Promise(r => setTimeout(r, 400));
        const heldAfterLeave = attrs();
        setState(tabMenu, "closed");
        tabMenu.dispatchEvent(new Event("popuphidden"));
        await new Promise(r => setTimeout(r, 900));
        const released = attrs();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", a, 0);
        const dev = (type, x, y) => new DragEvent(type, {
          bubbles: true, cancelable: true, clientX: x, clientY: y,
          screenX: x, screenY: y, dataTransfer: dt,
        });
        window.dispatchEvent(dev("dragenter", Math.round(innerWidth / 2), Math.round(innerHeight / 2)));
        await new Promise(r => setTimeout(r, 300));
        const dragPinned = attrs();
        window.dispatchEvent(new Event("blur"));
        await new Promise(r => setTimeout(r, 900));
        const afterBlur = attrs();
        done(JSON.stringify({ pinned, heldAfterLeave, released, dragPinned, afterBlur }));
        """)
        check(
            "pin double show holds",
            result.get("pinned", {}).get("ctx") is True
            and result.get("heldAfterLeave", {}).get("revealed") is True,
            str(result),
        )
        released = result.get("released", {})
        check(
            "pin single hidden releases",
            released.get("revealed") is False and released.get("ctx") is False,
            str(released),
        )
        check(
            "pin external drag holds",
            result.get("dragPinned", {}).get("inter") is True,
            str(result.get("dragPinned")),
        )
        after_blur = result.get("afterBlur", {})
        check(
            "pin blur releases",
            after_blur.get("inter") is False and after_blur.get("revealed") is False,
            str(after_blur),
        )
    finally:
        b.stop()
        b.cleanup()


def test_split_collapsed_tile():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    prefs["varanis.sidebar.autoCollapseTabs"] = True
    b = Browser(prefs, "splittile")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const a = mk("about:blank?st-a");
        const btab = mk("about:blank?st-b");
        const c = mk("about:blank?st-c");
        await new Promise(r => setTimeout(r, 500));
        const wrapper = gBrowser.addTabSplitView([a, btab]);
        await new Promise(r => setTimeout(r, 400));
        gBrowser.selectedTab = btab;
        await new Promise(r => setTimeout(r, 400));
        const root = document.documentElement;
        const read = () => {
          const wr = wrapper.getBoundingClientRect();
          const info = t => {
            const r = t.getBoundingClientRect();
            const cs = getComputedStyle(t);
            const icon = t.querySelector(".tab-icon-image");
            const ir = icon?.getBoundingClientRect();
            return {
              display: cs.display,
              w: r.width,
              h: r.height,
              iconW: ir?.width || 0,
              iconCx: ir ? (ir.left + ir.right) / 2 : 0,
              iconCy: ir ? (ir.top + ir.bottom) / 2 : 0,
              tabCx: (r.left + r.right) / 2,
              tabCy: (r.top + r.bottom) / 2,
            };
          };
          return {
            collapsed: root.hasAttribute("fg-autocollapse-tabs")
              && !root.hasAttribute("fg-tabs-revealed")
              && !root.hasAttribute("fg-tabs-open"),
            hasActive: wrapper.hasAttribute("hasactivetab"),
            wrapperW: wr.width,
            wrapperH: wr.height,
            wrapperCx: (wr.left + wr.right) / 2,
            wrapperCy: (wr.top + wr.bottom) / 2,
            a: info(a),
            b: info(btab),
            c: info(c),
          };
        };
        const active = read();
        gBrowser.selectedTab = c;
        await new Promise(r => setTimeout(r, 400));
        const dormant = read();
        done(JSON.stringify({ active, dormant }));
        """)
        active = result.get("active", {})
        wrapper_h = active.get("wrapperH", 0)
        wrapper_w = active.get("wrapperW", 0)
        check(
            "split tile active shows selected only",
            active.get("collapsed") is True
            and active.get("hasActive") is True
            and active.get("a", {}).get("display") == "none"
            and active.get("b", {}).get("display") != "none"
            and abs(active.get("b", {}).get("w", 0) - wrapper_w) <= 1
            and abs(active.get("b", {}).get("h", 0) - wrapper_h) <= 1.5
            and active.get("b", {}).get("iconW") == 18
            and abs(active.get("b", {}).get("iconCx", 0) - active.get("wrapperCx", 0)) <= 0.6
            and abs(active.get("b", {}).get("iconCy", 0) - active.get("wrapperCy", 0)) <= 0.6,
            str(active),
        )
        dormant = result.get("dormant", {})
        check(
            "split tile dormant shows first only",
            dormant.get("hasActive") is False
            and dormant.get("a", {}).get("display") != "none"
            and dormant.get("b", {}).get("display") == "none"
            and abs(dormant.get("a", {}).get("h", 0) - wrapper_h) <= 1.5
            and dormant.get("a", {}).get("iconW") == 18
            and abs(dormant.get("a", {}).get("iconCx", 0) - dormant.get("wrapperCx", 0)) <= 0.6
            and abs(dormant.get("a", {}).get("iconCy", 0) - dormant.get("wrapperCy", 0)) <= 0.6,
            str(dormant),
        )
        check(
            "collapsed tab icon centered",
            dormant.get("collapsed") is True
            and dormant.get("c", {}).get("iconW") == 18
            and abs(dormant.get("c", {}).get("iconCx", 0) - dormant.get("c", {}).get("tabCx", 0)) <= 0.6
            and abs(dormant.get("c", {}).get("iconCy", 0) - dormant.get("c", {}).get("tabCy", 0)) <= 0.6,
            str(dormant.get("c")),
        )
    finally:
        b.stop()
        b.cleanup()


def test_favicon_icons():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "favicon.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            '<circle cx="32" cy="32" r="30" fill="#e63946"/>'
            '<path d="M18 34 L28 44 L48 22" fill="none" stroke="#fff" '
            'stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
            "</svg>"
        )
        Path(tmp, "index.html").write_text(
            "<!doctype html><title>SVG Icon</title>"
            '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
            "<h1>SVG Icon</h1>"
        )

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__(*args, directory=tmp, **kwargs)

            def log_message(self, format: str, *args: Any) -> None:
                pass

        httpd = http.server.ThreadingHTTPServer((HOST, 0), Handler)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        url = f"http://{HOST}:{port}/index.html"
        b = Browser({**COMMON_PREFS}, "favicons")
        try:
            m = b.start()
            result = m.value(r"""
            const url = %s;
            await new Promise(r => setTimeout(r, 1400));
            const principal = Services.scriptSecurityManager.getSystemPrincipal();
            const tab = gBrowser.addTab(url, { triggeringPrincipal: principal });
            gBrowser.selectedTab = tab;
            await new Promise(r => setTimeout(r, 1800));
            const icon = tab.querySelector(".tab-icon-image");
            const stack = tab.querySelector(".tab-icon-stack");
            const r = icon?.getBoundingClientRect();
            const sr = stack?.getBoundingClientRect();
            const cs = icon ? getComputedStyle(icon) : null;
            const { OpenTabsController } = ChromeUtils.importESModule(
              "resource:///modules/OpenTabsController.sys.mjs"
            );
            const listIcon =
              new OpenTabsController().getTabListItems([tab])[0]?.icon || "";
            done(JSON.stringify({
              src: icon?.currentSrc || icon?.src || "",
              naturalW: icon?.naturalWidth || 0,
              naturalH: icon?.naturalHeight || 0,
              rendering: cs?.imageRendering || "",
              objectFit: cs?.objectFit || "",
              w: r?.width || 0,
              h: r?.height || 0,
              stackW: sr?.width || 0,
              listIcon,
            }));
            """ % json.dumps(url))
            src = result.get("src", "")
            check(
                "svg favicon requests tab icon size",
                "width=18&height=18" in src,
                src[:200],
            )
            check(
                "svg favicon renders smoothly at 18px",
                result.get("w") == 18
                and result.get("h") == 18
                and result.get("naturalW", 0) >= 18
                and result.get("naturalH", 0) >= 18
                and result.get("rendering") == "auto"
                and result.get("objectFit") == "contain"
                and str(result.get("listIcon", "")).startswith(
                    "data:image/svg+xml"
                )
                and "moz-remote-image" not in str(result.get("listIcon", "")),
                str(result),
            )
        finally:
            b.stop()
            b.cleanup()
            httpd.shutdown()


def test_split_chrome():
    horizontal = Browser(COMMON_PREFS, "splitchromeh")
    vertical = Browser(
        {**COMMON_PREFS, "sidebar.verticalTabs": True},
        "splitchromev",
    )
    try:
        m = horizontal.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        h = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const a = mk("about:blank?sc-a");
        const b = mk("about:blank?sc-b");
        const c = mk("about:blank?sc-c");
        await new Promise(r => setTimeout(r, 500));
        gBrowser.selectedTab = c;
        await new Promise(r => setTimeout(r, 300));
        const normalContainer = gBrowser.selectedBrowser.closest(".browserContainer");
        const normalRect = normalContainer?.getBoundingClientRect() || {left: 0, top: 0, right: 0, bottom: 0};
        const normalStyle = normalContainer ? getComputedStyle(normalContainer) : null;
        const normalTop = normalRect.top;
        const wrapper = gBrowser.addTabSplitView([a, b]);
        await new Promise(r => setTimeout(r, 300));
        gBrowser.selectedTab = a;
        await new Promise(r => setTimeout(r, 400));
        const rootRadius = getComputedStyle(document.documentElement).getPropertyValue("--fg-radius").trim();
        const wr = wrapper.getBoundingClientRect();
        const cr = c.getBoundingClientRect();
        const ar = a.getBoundingClientRect();
        const br = b.getBoundingClientRect();
        const acs = getComputedStyle(a.querySelector(".tab-background"));
        const bcs = getComputedStyle(b.querySelector(".tab-background"));
        const wb = c.querySelector(".tab-background").getBoundingClientRect();
        const wcs = getComputedStyle(wrapper);
        const wbcs = getComputedStyle(wrapper, "::before");
        const splitBoxes = Array.from(document.querySelectorAll(
          "#tabbrowser-tabpanels .split-view-panel .browserContainer"
        )).map(el => {
          const rect = el.getBoundingClientRect();
          const cs = getComputedStyle(el);
          return {
            left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom,
            width: rect.width, height: rect.height,
            selected: !!el.closest(".split-view-panel")?.classList.contains("deck-selected"),
            outlineStyle: cs.outlineStyle,
            borderTopWidth: cs.borderTopWidth,
            borderBottomWidth: cs.borderBottomWidth,
            borderBottomColor: cs.borderBottomColor,
          };
        }).filter(box => box.width > 0 && box.height > 0);
        const accentProbe = document.createElementNS("http://www.w3.org/1999/xhtml", "div");
        accentProbe.style.color = "var(--fg-accent)";
        document.documentElement.appendChild(accentProbe);
        const accentColor = getComputedStyle(accentProbe).color;
        accentProbe.remove();
        done(JSON.stringify({
          accentColor,
          normalTop,
          normalLeft: normalRect.left,
          normalRight: normalRect.right,
          normalBottom: normalRect.bottom,
          normalBorderBottom: normalStyle?.borderBottomColor || "",
          normalOutline: normalStyle?.outlineStyle || "",
          normalW: cr.width,
          normalH: cr.height,
          normalBgW: wb.width,
          normalBgH: wb.height,
          wrapperW: wr.width,
          wrapperH: wr.height,
          wrapperRadius: wcs.borderRadius,
          wrapperBg: wcs.backgroundColor,
          frameContent: wbcs.content,
          frameBorder: wbcs.borderTopWidth,
          frameColor: wbcs.borderTopColor,
          frameRadius: wbcs.borderRadius,
          frameBg: wbcs.backgroundColor,
          rootRadius,
          gap: wcs.columnGap,
          aW: ar.width, bW: br.width,
          aH: ar.height, bH: br.height,
          aTop: ar.top, bTop: br.top,
          aRight: ar.right, bLeft: br.left,
          aBg: acs.backgroundColor, bBg: bcs.backgroundColor,
          aBorder: acs.borderTopColor, bBorder: bcs.borderTopColor,
          splitBoxes,
        }));
        """)
        check(
            "split horizontal width matches tab",
            abs(h.get("wrapperW", 0) - h.get("normalW", 0)) < 1.5
            and abs(h.get("wrapperH", 0) - h.get("normalH", 0)) < 1.5,
            str(h),
        )
        check(
            "split horizontal two halves",
            abs(h.get("aW", 0) - h.get("bW", 0)) < 1
            and abs(h.get("aTop", 0) - h.get("bTop", 0)) < 1
            and h.get("aRight", 0) <= h.get("bLeft", 0) + 0.5
            and h.get("aW", 0) > 70
            and h.get("aH", 0) < h.get("normalH", 0) - 2
            and h.get("aH", 0) == h.get("bH", 0),
            str(h),
        )
        check(
            "split horizontal styling",
            h.get("wrapperRadius") == h.get("rootRadius")
            and h.get("frameContent") == '""'
            and h.get("frameBorder") == "1px"
            and h.get("frameColor") not in ("", "transparent", "rgba(0, 0, 0, 0)")
            and h.get("frameRadius") == h.get("rootRadius")
            and h.get("frameBg") not in ("rgba(0, 0, 0, 0)", "transparent")
            and h.get("aBg") != h.get("bBg")
            and h.get("aBorder") != h.get("frameColor")
            and h.get("aBg") not in ("rgba(0, 0, 0, 0)", "transparent")
            and h.get("bBg") not in ("rgba(0, 0, 0, 0)", "transparent"),
            str(h),
        )
        boxes = h.get("splitBoxes", [])
        check(
            "split content box matches normal",
            len(boxes) >= 2
            and abs(boxes[0].get("left", 0) - h.get("normalLeft", 0)) <= 1
            and abs(boxes[-1].get("right", 0) - h.get("normalRight", 0)) <= 1
            and all(abs(box.get("top", 0) - h.get("normalTop", 0)) <= 1 for box in boxes)
            and all(abs(box.get("bottom", 0) - h.get("normalBottom", 0)) <= 1 for box in boxes),
            str(h),
        )
        check(
            "split content border matches normal",
            all(
                box.get("outlineStyle") == h.get("normalOutline")
                and box.get("borderTopWidth") == "1px"
                and box.get("borderBottomWidth") == "1px"
                and box.get("borderBottomColor") == (
                    h.get("accentColor")
                    if box.get("selected")
                    else h.get("normalBorderBottom")
                )
                and box.get("borderBottomColor") not in ("", "transparent", "rgba(0, 0, 0, 0)")
                for box in boxes
            )
            and any(box.get("selected") for box in boxes)
            and any(not box.get("selected") for box in boxes)
            and h.get("accentColor") not in ("", h.get("normalBorderBottom")),
            str(h),
        )

        m = vertical.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        v = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const a = mk("about:blank?sv-a");
        const b = mk("about:blank?sv-b");
        const c = mk("about:blank?sv-c");
        await new Promise(r => setTimeout(r, 500));
        const wrapper = gBrowser.addTabSplitView([a, b]);
        await new Promise(r => setTimeout(r, 400));
        gBrowser.selectedTab = a;
        await new Promise(r => setTimeout(r, 300));
        const wr = wrapper.getBoundingClientRect();
        const cr = c.getBoundingClientRect();
        const cbr = c.querySelector(".tab-background").getBoundingClientRect();
        const ar = a.getBoundingClientRect();
        const br = b.getBoundingClientRect();
        const wcs = getComputedStyle(wrapper);
        done(JSON.stringify({
          wrapperW: wr.width, wrapperH: wr.height,
          normalW: cr.width, normalH: cr.height,
          normalBgW: cbr.width, normalBgH: cbr.height,
          aW: ar.width, bW: br.width,
          aH: ar.height, bH: br.height,
          aLeft: ar.left, bLeft: br.left,
          aRight: ar.right, bLeft: br.left,
          aTop: ar.top, aBottom: ar.bottom,
          bTop: br.top, bBottom: br.bottom,
          wrapperTop: wr.top, wrapperBottom: wr.bottom,
          wrapperLeft: wr.left, wrapperRight: wr.right,
          cols: wcs.gridTemplateColumns,
          rows: wcs.gridTemplateRows,
        }));
        """)
        check(
            "split vertical two halves",
            abs(v.get("aW", 0) - v.get("bW", 0)) < 1
            and abs(v.get("aTop", 0) - v.get("bTop", 0)) < 1
            and v.get("aRight", 0) <= v.get("bLeft", 0) + 0.5
            and v.get("aW", 0) > 70
            and v.get("aH", 0) < v.get("normalH", 0) - 2
            and v.get("aH", 0) == v.get("bH", 0),
            str(v),
        )
        check(
            "split vertical fits normal tab",
            abs(v.get("wrapperW", 0) - v.get("normalBgW", 0)) < 2
            and abs(v.get("wrapperH", 0) - v.get("normalBgH", 0)) < 2
            and v.get("aTop", 0) >= v.get("wrapperTop", 0) - 0.5
            and v.get("bBottom", 0) <= v.get("wrapperBottom", 0) + 0.5
            and v.get("aLeft", 0) >= v.get("wrapperLeft", 0) - 0.5
            and v.get("bLeft", 0) >= v.get("wrapperLeft", 0) - 0.5,
            str(v),
        )
    finally:
        horizontal.stop()
        horizontal.cleanup()
        vertical.stop()
        vertical.cleanup()


def test_split_close():
    prefs = {**COMMON_PREFS, "sidebar.verticalTabs": True}
    b = Browser(prefs, "splitclose")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const sleep = ms => new Promise(r => setTimeout(r, ms));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const read = () => ({
          tabs: [...gBrowser.tabs].map(tab => ({
            uri: tab.linkedBrowser?.currentURI?.spec || "",
            selected: tab.selected,
            closing: tab.closing,
            split: !!tab.splitview,
          })),
          wrappers: document.querySelectorAll("#tabbrowser-tabs tab-split-view-wrapper").length,
          panels: document.querySelectorAll("#tabbrowser-tabpanels .split-view-panel").length,
          selected: gBrowser.selectedTab?.linkedBrowser?.currentURI?.spec || "",
        });
        const a = mk("about:blank?close-a");
        const btab = mk("about:blank?close-b");
        await sleep(300);
        gBrowser.selectedTab = a;
        await sleep(100);
        const wrapper = gBrowser.addTabSplitView([a, btab]);
        await sleep(20);
        const created = {
          attr: document.documentElement.hasAttribute("fg-split-created"),
          wrapperAnimation: getComputedStyle(wrapper).animationName,
          panelAnimation: getComputedStyle(
            document.querySelector("#tabbrowser-tabpanels .split-view-panel-active")
          ).animationName,
        };
        await sleep(400);
        gBrowser.selectedTab = a;
        await sleep(100);
        a.querySelector(".tab-close-button")?.click();
        await sleep(50);
        const mid = read();
        await sleep(550);
        const closedState = read();
        const removedAnim = {
          attr: document.documentElement.hasAttribute("fg-split-removed"),
        };
        document.documentElement.removeAttribute("fg-split-removed");
        done(JSON.stringify({
          created,
          mid,
          done: closedState,
          removedAnim,
          aConnected: a.isConnected,
          bConnected: btab.isConnected,
        }));
        """)
        created = result.get("created", {})
        done = result.get("done", {})
        done_tabs = done.get("tabs", [])
        check(
            "split creation animates",
            created.get("attr") is True
            and "fg-split-wrapper-in" in str(created.get("wrapperAnimation", ""))
            and "fg-split-pane-in" in str(created.get("panelAnimation", "")),
            str(created),
        )
        check(
            "split close removes closing tab",
            result.get("aConnected") is False
            and result.get("bConnected") is True
            and result.get("mid", {}).get("tabs", [{}])[1].get("closing") is True
            and done.get("wrappers") == 0
            and done.get("panels") == 0,
            str(result),
        )
        check(
            "split close keeps remaining tab normal",
            len(done_tabs) == 2
            and done.get("selected") == "about:blank?close-b"
            and done_tabs[1].get("split") is False
            and done_tabs[1].get("selected") is True,
            str(done),
        )
    finally:
        b.stop()
        b.cleanup()


def test_split_drag_ghost():
    prefs = {**COMMON_PREFS, "sidebar.verticalTabs": True}
    b = Browser(prefs, "splitdrag")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const sleep = ms => new Promise(r => setTimeout(r, ms));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const a = mk("about:blank?dg-a");
        const btab = mk("about:blank?dg-b");
        await sleep(400);
        const wrapper = gBrowser.addTabSplitView([a, btab]);
        await sleep(400);
        gBrowser.selectedTab = btab;
        await sleep(300);
        const wr = wrapper.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", wrapper, 0);
        dt.effectAllowed = "move";
        wrapper._dragData = {
          movingTabs: [wrapper],
          movingTabsSet: new Set([wrapper]),
          fromTabList: false,
          offsetX: 0,
          offsetY: 0,
          screenX: wr.left + wr.width / 2,
          screenY: wr.top + wr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true,
          cancelable: true,
          clientX: x,
          clientY: y,
          screenX: x,
          screenY: y,
          dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(
          ev("dragstart", wr.left + wr.width / 2, wr.top + wr.height / 2)
        );
        await sleep(100);
        const image = document.querySelector(".varanis-tab-drag-image");
        const ir = image?.getBoundingClientRect();
        const surface = image?.querySelector(".varanis-tab-drag-split");
        const panes = Array.from(
          image?.querySelectorAll(".varanis-tab-drag-split-pane") || []
        );
        const out = {
          wrapperW: wr.width,
          wrapperH: wr.height,
          imageW: ir?.width || 0,
          imageH: ir?.height || 0,
          split: !!surface,
          panes: panes.map(pane => {
            const icon = pane.querySelector(".varanis-tab-drag-icon");
            const iconRect = icon?.getBoundingClientRect();
            return {
              label: pane.querySelector(".varanis-tab-drag-label")?.textContent || "",
              selected: pane.hasAttribute("selected"),
              iconW: iconRect?.width || 0,
              iconH: iconRect?.height || 0,
            };
          }),
          badge: !!image?.querySelector(".varanis-tab-drag-badge"),
        };
        gBrowser.tabContainer.dispatchEvent(ev("dragend", wr.left, wr.top));
        await sleep(100);
        done(JSON.stringify(out));
        """)
        panes = result.get("panes", [])
        check(
            "split drag ghost matches wrapper",
            result.get("split") is True
            and abs(result.get("imageW", 0) - result.get("wrapperW", 0)) <= 1
            and abs(result.get("imageH", 0) - result.get("wrapperH", 0)) <= 1
            and len(panes) == 2
            and panes[0].get("label") == "about:blank?dg-a"
            and panes[1].get("label") == "about:blank?dg-b"
            and panes[1].get("selected") is True
            and all(
                pane.get("iconW") == 18 and pane.get("iconH") == 18
                for pane in panes
            )
            and result.get("badge") is False,
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_split_picker_close():
    b = Browser(COMMON_PREFS, "splitpick")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        res = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = u => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const specOf = t => t?.linkedBrowser?.currentURI?.spec || "";
        const state = () => ({
          tabs: [...gBrowser.tabs].map(specOf),
          wrappers: [...document.querySelectorAll("#tabbrowser-tabs tab-split-view-wrapper")]
            .map(w => w.tabs.map(specOf)),
          selected: specOf(gBrowser.selectedTab),
          pickers: document.querySelectorAll('#tabbrowser-tabs tab[varanis-split-picker]').length,
        });
        const sleep = ms => new Promise(r => setTimeout(r, ms));
        const openPicker = async tab => {
          const picker = gBrowser.addTrustedTab("about:opentabs");
          gBrowser.addTabSplitView([tab, picker], {
            insertBefore: tab,
            trigger: "menu_add",
          });
          gBrowser.selectedTab = picker;
          await sleep(300);
          return picker;
        };
        const closeBtn = tab => tab.querySelector(".tab-close-button")?.click();
        const out = {};

        const a = mk("about:blank?ga");
        await sleep(350);
        await openPicker(a);
        out.openedA = state();
        closeBtn(a);
        await sleep(450);
        out.closedA = state();

        const btab = mk("about:blank?gb");
        await sleep(350);
        const pb = await openPicker(btab);
        closeBtn(pb);
        await sleep(450);
        out.closedPicker = state();
        out.bConnected = btab.isConnected && !btab.splitview;

        const c = mk("about:blank?gc");
        await sleep(350);
        const pc = await openPicker(c);
        closeBtn(c);
        closeBtn(pc);
        await sleep(500);
        out.closedBoth = state();
        out.cConnected = c.isConnected;

        const d = mk("about:blank?gd");
        await sleep(350);
        const pd = await openPicker(d);
        gBrowser.removeTab(d);
        await sleep(450);
        out.removedDragged = state();
        out.pickerGone = !pd.isConnected;
        done(JSON.stringify(out));
        """)
        for name in ("openedA",):
            st = res.get(name, {})
            check(
                f"split picker {name}",
                len(st.get("wrappers", [])) == 1
                and len(st.get("wrappers", [[]])[0]) == 2
                and st.get("wrappers", [[]])[0][1] == "about:opentabs"
                and "about:opentabs" in st.get("tabs", []),
                str(st),
            )
        for name in ("closedA", "closedPicker", "closedBoth", "removedDragged"):
            st = res.get(name, {})
            check(
                f"split picker {name} clean",
                st.get("wrappers") == []
                and st.get("pickers") == 0
                and "about:opentabs" not in st.get("tabs", [])
                and st.get("selected") != "about:opentabs",
                str(st),
            )
        check("split picker remaining tab normal", res.get("bConnected") is True, str(res))
        check("split picker both tabs gone", res.get("cConnected") is False, str(res))
        check("split picker removed dragged picker gone", res.get("pickerGone") is True, str(res))
    finally:
        b.stop()
        b.cleanup()


def test_private_theme():
    b = Browser(COMMON_PREFS, "privtheme")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        res = m.value(r"""
        const sleep = ms => new Promise(r => setTimeout(r, ms));
        const readChrome = win => {
          const root = win.document.documentElement;
          const gcs = win.getComputedStyle.bind(win);
          const cs = sel => {
            const el = win.document.querySelector(sel);
            if (!el) return null;
            const st = gcs(el);
            return {
              bg: st.backgroundColor,
              img: st.backgroundImage,
              color: st.color,
              border: st.borderTopColor,
            };
          };
          const selected = win.document.querySelector(".tabbrowser-tab[selected] .tab-background");
          const ss = selected ? gcs(selected) : null;
          return {
            accent: gcs(root).getPropertyValue("--fg-accent").trim(),
            bg: gcs(root).getPropertyValue("--fg-bg").trim(),
            scheme: gcs(root).colorScheme,
            rootBg: gcs(root).backgroundColor,
            bodyBg: gcs(win.document.body).backgroundColor,
            navBg: cs("#nav-bar")?.bg || "",
            contentBg: cs("#tabbrowser-tabpanels")?.bg || "",
            tabBg: ss?.backgroundColor || "",
            tabBorder: ss?.borderTopColor || "",
          };
        };
        const readContent = (browser, token, body) =>
          new Promise(resolve => {
            const mm = browser.messageManager;
            const listener = msg => {
              mm.removeMessageListener(token, listener);
              resolve(msg.data);
            };
            mm.addMessageListener(token, listener);
            const script = `
              const doc = content.document;
              const gcs = content.getComputedStyle.bind(content);
              const token = ${JSON.stringify(token)};
              ${body}
            `;
            mm.loadFrameScript(
              "data:text/javascript," + encodeURIComponent(script),
              false
            );
            setTimeout(() => resolve({ timeout: true }), 8000);
          });
        const pageScript = `
          const html = doc.documentElement;
          const info = doc.querySelector(".info-border");
          const search = doc.querySelector("content-search-handoff-ui");
          sendAsyncMessage(token, {
            url: content.location.href,
            scheme: gcs(html).colorScheme,
            htmlBg: gcs(html).backgroundColor,
            htmlImg: gcs(html).backgroundImage,
            bodyImg: gcs(doc.body).backgroundImage,
            beforeDisplay: gcs(doc.body, "::before").display,
            infoBg: info ? gcs(info).backgroundColor : "",
            infoBorder: info ? gcs(info).borderTopColor : "",
            infoBody: doc.querySelector("#info-body")
              ? gcs(doc.querySelector("#info-body")).color
              : "",
            accent: gcs(html).getPropertyValue("--fg-accent").trim(),
            searchBg: search
              ? gcs(search).getPropertyValue("--content-search-handoff-ui-background-color").trim()
              : "",
            logoFill: doc.querySelector(".logo")
              ? gcs(doc.querySelector(".logo")).fill
              : "",
            wordmarkDisplay: doc.querySelector(".logo-and-wordmark .wordmark")
              ? gcs(doc.querySelector(".logo-and-wordmark .wordmark")).display
              : "",
            logoW: doc.querySelector(".logo-and-wordmark .logo")
              ? gcs(doc.querySelector(".logo-and-wordmark .logo")).width
              : "",
            logoH: doc.querySelector(".logo-and-wordmark .logo")
              ? gcs(doc.querySelector(".logo-and-wordmark .logo")).height
              : "",
          });
        `;
        const prefsScript = `
          const appearance = doc.querySelector("setting-group[groupid='appearance']");
          const chooser = doc.getElementById("web-appearance-chooser");
          const manage = doc.getElementById("web-appearance-manage-themes-link");
          const themeGroup = doc.querySelector("setting-group[groupid='browserTheme']");
          sendAsyncMessage(token, {
            appearanceHidden: !appearance
              || appearance.hidden
              || appearance.hasAttribute("data-hidden-by-setting-group")
              || gcs(appearance).display === "none",
            chooserVisible: !!chooser
              && !chooser.hidden
              && chooser.getClientRects().length > 0,
            manageVisible: !!manage
              && !manage.hidden
              && manage.getClientRects().length > 0,
            themeGroupVisible: !!themeGroup
              && !themeGroup.hidden
              && !themeGroup.hasAttribute("data-hidden-by-setting-group")
              && gcs(themeGroup).display !== "none",
          });
        `;

        const normal = readChrome(window);
        Services.prefs.setBoolPref("browser.theme.dark-private-windows", false);
        const { AddonManager } = ChromeUtils.importESModule(
          "resource://gre/modules/AddonManager.sys.mjs"
        );
        const light = await AddonManager.getAddonByID("firefox-compact-light@mozilla.org");
        await light.enable();
        await sleep(400);
        const w1 = window.OpenBrowserWindow({ private: true });
        await sleep(2200);
        const p1 = readChrome(w1);
        const page1 = await readContent(
          w1.gBrowser.selectedBrowser,
          "VaranisTest:PrivatePage1",
          pageScript
        );
        w1.SidebarController.show("viewHistorySidebar");
        await sleep(900);
        const sb = w1.SidebarController.browser;
        const sdoc = sb.contentDocument;
        const sroot = sdoc?.documentElement;
        const sgs = sb.contentWindow?.getComputedStyle.bind(sb.contentWindow);
        const sidebar = sroot
          ? {
              marked: sroot.hasAttribute("varanis-private"),
              scheme: sgs(sroot).colorScheme,
              bgVar: sgs(sroot).getPropertyValue("--fg-bg").trim(),
              cardVar: sgs(sroot).getPropertyValue("--card-background-color").trim(),
              bodyBg: sgs(sdoc.body).backgroundColor,
              bodyColor: sgs(sdoc.body).color,
            }
          : {};
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const prefsTab = w1.gBrowser.addTab("about:preferences#general", {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        w1.gBrowser.selectedTab = prefsTab;
        await sleep(3000);
        const prefs = await readContent(
          w1.gBrowser.selectedBrowser,
          "VaranisTest:PrivatePrefs",
          prefsScript
        );
        const dark = await AddonManager.getAddonByID("firefox-compact-dark@mozilla.org");
        await dark.enable();
        await sleep(400);
        const w2 = window.OpenBrowserWindow({ private: true });
        await sleep(2200);
        const p2 = readChrome(w2);
        const page2 = await readContent(
          w2.gBrowser.selectedBrowser,
          "VaranisTest:PrivatePage2",
          pageScript
        );
        done(JSON.stringify({ normal, p1, p2, page1, page2, prefs, sidebar }));
        """)
        normal = res.get("normal", {})
        check(
            "private theme normal window unchanged",
            normal.get("accent") == "AccentColor"
            and normal.get("tabBorder") != "rgb(110, 70, 216)",
            str(normal),
        )
        for name in ("p1", "p2"):
            p = res.get(name, {})
            check(
                f"private theme chrome {name}",
                p.get("accent") == "#6e46d8"
                and p.get("bg") == "#18131f"
                and p.get("navBg") == "rgb(33, 26, 43)"
                and p.get("contentBg") == "rgb(24, 19, 31)"
                and p.get("tabBg") == "rgb(38, 30, 50)"
                and p.get("tabBorder") == "rgb(110, 70, 216)",
                str(p),
            )
        for name in ("page1", "page2"):
            pg = res.get(name, {})
            check(
                f"private theme page {name}",
                pg.get("scheme") == "dark"
                and pg.get("htmlBg") == "rgb(24, 19, 31)"
                and pg.get("htmlImg") == "none"
                and pg.get("bodyImg") == "none"
                and pg.get("beforeDisplay") == "none"
                and pg.get("infoBg") == "rgb(30, 24, 39)"
                and pg.get("infoBorder") == "rgb(68, 54, 88)"
                and pg.get("infoBody") == "rgb(183, 168, 202)"
                and pg.get("accent") == "#6e46d8"
                and pg.get("searchBg") == "#261e32"
                and pg.get("logoFill") == "rgb(110, 70, 216)"
                and pg.get("wordmarkDisplay") == "none"
                and pg.get("logoW") == "150px"
                and pg.get("logoH") == "150px",
                str(pg),
            )
        prefs = res.get("prefs", {})
        check(
            "private theme settings hidden",
            prefs.get("appearanceHidden") is True
            and prefs.get("chooserVisible") is False
            and prefs.get("manageVisible") is False
            and prefs.get("themeGroupVisible") is False,
            str(prefs),
        )
        sidebar = res.get("sidebar", {})
        check(
            "private theme sidebar panel",
            sidebar.get("marked") is True
            and sidebar.get("scheme") == "dark"
            and sidebar.get("bgVar") == "#18131f"
            and sidebar.get("cardVar") == "#261e32"
            and sidebar.get("bodyBg") == "rgb(24, 19, 31)"
            and sidebar.get("bodyColor") == "rgb(242, 236, 251)",
            str(sidebar),
        )
        check(
            "private theme pages match",
            res.get("page1", {}).get("htmlBg") == res.get("page2", {}).get("htmlBg")
            and res.get("p1", {}).get("tabBorder") == res.get("p2", {}).get("tabBorder"),
            str(res),
        )
    finally:
        b.stop()
        b.cleanup()


def test_private_split_picker():
    b = Browser(COMMON_PREFS, "privpicker")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1600)); done('ok');", 30000)
        res = m.value(r"""
        const sleep = ms => new Promise(r => setTimeout(r, ms));
        const win = window.OpenBrowserWindow({ private: true });
        await sleep(1500);
        const gb = win.gBrowser;
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const real = gb.addTrustedTab("about:privatebrowsing?x", {
          triggeringPrincipal: principal,
        });
        const picker = gb.addTrustedTab("about:opentabs");
        gb.addTabSplitView([real, picker]);
        gb.selectedTab = picker;
        await sleep(1500);
        const pb = picker.linkedBrowser;
        const token = "Probe:" + Math.random();
        const out = await new Promise(resolve => {
          const mm = pb.messageManager;
          const listener = msg => {
            mm.removeMessageListener(token, listener);
            resolve(msg.data);
          };
          mm.addMessageListener(token, listener);
          const script = `
            const doc = content.document;
            const html = doc.documentElement;
            const gcs = content.getComputedStyle.bind(content);
            const host = doc.querySelector("splitview-opentabs");
            const sr = host?.shadowRoot;
            const header = sr?.querySelector(".sticky-header");
            const card = sr?.querySelector("moz-card");
            const list = sr?.querySelector("sidebar-tab-list");
            const row = list?.shadowRoot?.querySelector("sidebar-tab-row");
            const search = sr?.querySelector("moz-input-search");
            sendAsyncMessage(${JSON.stringify("__T__")}, {
              priv: html.hasAttribute("varanis-private"),
              bg: gcs(html).backgroundColor,
              headerBg: header ? gcs(header).backgroundColor : "",
              color: gcs(html).color,
              scheme: gcs(html).colorScheme,
              cardBg: card ? gcs(card).backgroundColor : "",
              cardBorder: card ? gcs(card).borderColor : "",
              rowColor: row ? gcs(row).color : "",
              searchBg: search
                ? gcs(search).getPropertyValue("--input-text-background-color").trim()
                : "",
              accent: gcs(html).getPropertyValue("--fg-accent").trim(),
            });
          `.replace("__T__", token);
          mm.loadFrameScript(
            "data:text/javascript," + encodeURIComponent(script),
            false
          );
          setTimeout(() => resolve({ timeout: true }), 3000);
        });
        win.close();
        done(JSON.stringify(out));
        """)
        check(
            "private split picker themed",
            res.get("priv") is True
            and res.get("bg") == "rgb(24, 19, 31)"
            and res.get("headerBg") == res.get("bg")
            and res.get("color") == "rgb(242, 236, 251)"
            and res.get("scheme") == "dark"
            and res.get("cardBg") in ("rgb(38, 30, 50)", "rgb(30, 24, 39)")
            and res.get("cardBorder") == "rgb(68, 54, 88)"
            and res.get("rowColor") == "rgb(242, 236, 251)"
            and res.get("searchBg") == "#261e32"
            and res.get("accent") == "#6e46d8",
            str(res),
        )
    finally:
        b.stop()
        b.cleanup()


def test_menu_dividers():
    prefs = {**COMMON_PREFS, "varanis.workspaces.enabled": True}
    b = Browser(prefs, "menudiv")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        res = m.value(r"""
        const X = "http://www.mozilla.org/keymaster/gatekeeper/there.is.only.xul";
        const pop = document.createElementNS(X, "menupopup");
        const mk = (tag, attrs = {}) => {
          const el = document.createElementNS(X, tag);
          for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
          return el;
        };
        const els = [
          mk("menuitem"), mk("menuseparator"),
          mk("menuitem", { id: "context-openlinkincontainertab" }), mk("menuseparator"),
          mk("menuitem"), mk("menuseparator"),
          mk("menuitem", { hidden: "true" }), mk("menuseparator"),
          mk("menuitem"), mk("menuseparator"),
        ];
        for (const el of els) pop.appendChild(el);
        document.documentElement.appendChild(pop);
        pop.openPopupAtScreen(50, 50, false);
        await new Promise(r => setTimeout(r, 150));
        const mod = ChromeUtils.importESModule(
          "chrome://browser/content/nsContextMenu.sys.mjs"
        );
        const fake = {
          window,
          showHideSeparators: mod.nsContextMenu.prototype.showHideSeparators,
        };
        fake.showHideSeparators(pop);
        const seps = els.filter(el => el.localName === "menuseparator");
        const hidden = seps.map(el => el.hidden);
        pop.hidePopup();
        pop.remove();
        const ws = document.getElementById("varanis-workspaces");
        const firstBg = document.querySelector(
          "#tabbrowser-tabs .tabbrowser-tab .tab-background"
        );
        const gap = firstBg
          ? +(firstBg.getBoundingClientRect().left - ws.getBoundingClientRect().right).toFixed(1)
          : -1;
        PanelUI.show();
        await new Promise(r => setTimeout(r, 300));
        const sep = document.querySelector("#appMenu-popup toolbarseparator");
        const sepColor = sep ? getComputedStyle(sep).color : "";
        const probe = document.createElementNS("http://www.w3.org/1999/xhtml", "div");
        probe.style.color = "var(--fg-separator)";
        document.documentElement.appendChild(probe);
        const expected = getComputedStyle(probe).color;
        probe.remove();
        const zap = sep ? getComputedStyle(sep, "::before").borderImageSource : "";
        PanelUI.hide();
        done(JSON.stringify({ hidden, gap, sepColor, expected, zap }));
        """)
        check(
            "menu separators collapse",
            res.get("hidden") == [False, True, False, True, True],
            str(res),
        )
        check(
            "workspace tab gap",
            abs(res.get("gap", -1) - 4) < 0.6,
            str(res),
        )
        check(
            "app menu separator color",
            res.get("sepColor") == res.get("expected")
            and res.get("sepColor") not in ("", "rgb(179, 179, 179)"),
            str(res),
        )
    finally:
        b.stop()
        b.cleanup()


def test_chrome_layout():
    b = Browser({**COMMON_PREFS, "varanis.workspaces.enabled": True}, "layout")
    try:
        m = b.start()
        layout = m.value(r"""
        await new Promise(r => setTimeout(r, 2600));
        const root = document.documentElement;
        root.setAttribute("customtitlebar", "true");
        root.setAttribute("sizemode", "normal");
        await new Promise(r => setTimeout(r, 100));
        const spacers = [];
        for (const el of document.querySelectorAll(".titlebar-spacer")) {
          const rect = el.getBoundingClientRect();
          spacers.push({
            parent: el.parentElement.id,
            type: el.getAttribute("type"),
            display: getComputedStyle(el).display,
            width: rect.width,
          });
        }
        const buttons = [];
        for (const el of document.querySelectorAll("#nav-bar toolbarbutton")) {
          const rect = el.getBoundingClientRect();
          if (!rect.width || !rect.height) continue;
          const icon = el.querySelector(".toolbarbutton-icon, .toolbarbutton-badge-stack, image");
          const iconRect = icon ? icon.getBoundingClientRect() : null;
          buttons.push({
            id: el.id,
            width: rect.width,
            leftGap: iconRect ? iconRect.left - rect.left : null,
            rightGap: iconRect ? rect.right - iconRect.right : null,
            topGap: iconRect ? iconRect.top - rect.top : null,
            bottomGap: iconRect ? rect.bottom - iconRect.bottom : null,
          });
        }
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const motionTab = gBrowser.addTab("about:blank?motion", {
          triggeringPrincipal: principal,
          skipAnimation: false,
        });
        const motionStart = motionTab.getBoundingClientRect().width;
        const motionTransition = getComputedStyle(motionTab).transition;
        await new Promise(r => setTimeout(r, 180));
        const motionEnd = motionTab.getBoundingClientRect().width;
        gBrowser.removeTab(motionTab);
        await new Promise(r => setTimeout(r, 250));
        const tabMotion = {
          start: motionStart,
          end: motionEnd,
          transition: motionTransition,
          closed: !motionTab.isConnected,
        };

        const menu = document.getElementById("varanis-workspace-menu");
        const menuIcons = {};
        try {
          menu.openPopupAtScreen(20, 20, true);
          await new Promise(r => setTimeout(r, 150));
          for (const id of ["varanis-workspace-new", "varanis-workspace-rename", "varanis-workspace-delete"]) {
            const item = document.getElementById(id);
            const icon = item.querySelector(".menu-icon");
            const rect = item.getBoundingClientRect();
            const iconRect = icon.getBoundingClientRect();
            menuIcons[id] = {
              iconic: item.classList.contains("menuitem-iconic"),
              content: getComputedStyle(icon).content,
              display: getComputedStyle(icon).display,
              iconWidth: iconRect.width,
              iconHeight: iconRect.height,
              width: rect.width,
              height: rect.height,
            };
          }
        } finally {
          menu.hidePopup();
        }
        const stripMargins = {};
        for (const id of ["varanis-workspaces", "tabs-newtab-button"]) {
          const el = document.getElementById(id);
          if (!el) continue;
          const style = getComputedStyle(el);
          stripMargins[id] = {
            top: style.marginTop,
            right: style.marginRight,
            bottom: style.marginBottom,
            left: style.marginLeft,
          };
        }
        const ublock = WebExtensionPolicy.getByID("uBlock0@raymondhill.net");
        done(JSON.stringify({
          spacers,
          buttons,
          menuIcons,
          stripMargins,
          tabMotion,
          ublock: ublock
            ? { active: ublock.active, version: ublock.extension?.version }
            : null,
          devtoolsHost: Services.prefs.getStringPref("devtools.toolbox.host"),
          devtoolsPrevious: Services.prefs.getStringPref("devtools.toolbox.previousHost"),
          profileSchema: Services.prefs.getIntPref("varanis.schema", -1),
          devtoolsGuard: Services.prefs.prefHasUserValue("varanis.migration.devtoolsHost.v1"),
        }));
        """)
        left_spacers = [
            item
            for item in layout.get("spacers", [])
            if item.get("type") == "pre-tabs"
            and item.get("parent") in ("TabsToolbar", "nav-bar")
        ]
        check(
            "titlebar left spacer hidden",
            left_spacers
            and all(item.get("display") == "none" for item in left_spacers),
            str(left_spacers),
        )
        buttons = layout.get("buttons", [])
        check("toolbar buttons found", len(buttons) >= 5, str(buttons))
        check(
            "toolbar button sides equal",
            buttons
            and all(
                abs(item.get("leftGap", 0) - item.get("rightGap", 0)) < 0.75
                for item in buttons
            ),
            str(buttons),
        )
        check(
            "toolbar button widths equal",
            buttons and len({round(item.get("width", 0), 2) for item in buttons}) == 1,
            str(buttons),
        )
        check(
            "toolbar button vertical centers equal",
            buttons
            and all(
                abs(item.get("topGap", 0) - item.get("bottomGap", 0)) < 0.75
                for item in buttons
            ),
            str(buttons),
        )
        menu_icons = layout.get("menuIcons", {})
        check(
            "workspace action icons",
            len(menu_icons) == 3
            and all(
                item.get("iconic") is True
                and "url(" in item.get("content", "")
                and item.get("display") != "none"
                and item.get("iconWidth", 0) > 0
                and item.get("iconHeight", 0) > 0
                and item.get("width", 0) > 0
                for item in menu_icons.values()
            ),
            str(menu_icons),
        )
        strip_margins = layout.get("stripMargins", {})
        tab_motion = layout.get("tabMotion", {})
        check(
            "tab open animation",
            tab_motion.get("end", 0) > tab_motion.get("start", 0) + 50
            and "min-width" in tab_motion.get("transition", ""),
            str(tab_motion),
        )
        check("tab close cleanup", tab_motion.get("closed") is True, str(tab_motion))
        workspace_margins = strip_margins.get("varanis-workspaces", {})
        newtab_margins = strip_margins.get("tabs-newtab-button", {})
        check(
            "tab strip button margins",
            len(strip_margins) == 2
            and workspace_margins == {
                "top": "4px",
                "right": "2px",
                "bottom": "4px",
                "left": "4px",
            }
            and newtab_margins == {
                "top": "4px",
                "right": "4px",
                "bottom": "4px",
                "left": "4px",
            },
            str(strip_margins),
        )
        ublock = layout.get("ublock") or {}
        check(
            "uBlock extension loaded",
            ublock.get("active") is True and ublock.get("version") == UBLOCK_VERSION,
            str(ublock),
        )
        check("devtools dock right", layout.get("devtoolsHost") == "right", str(layout))
        check(
            "devtools previous host",
            layout.get("devtoolsPrevious") == "bottom",
            str(layout),
        )
        check("profile schema", layout.get("profileSchema") == 2, str(layout))
        check("devtools guard removed", layout.get("devtoolsGuard") is False, str(layout))
    finally:
        b.stop()
        b.cleanup()


def test_findbar():
    b = Browser(COMMON_PREFS, "findbar")
    try:
        m = b.start()
        wait_for(m, "window.gBrowser && window.gFindBarPromise")
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const body = '<!doctype html><title>Find</title>' +
          '<p>hello world. hello again. hello there.</p>' +
          '<p>end hello</p>';
        const tab = gBrowser.addTab(
          'data:text/html;charset=utf-8,' + encodeURIComponent(body),
          { triggeringPrincipal: principal, skipAnimation: true }
        );
        gBrowser.selectedTab = tab;
        await new Promise(r => setTimeout(r, 400));
        const findbar = await gFindBarPromise;
        findbar.open();
        const field = findbar.querySelector('.findbar-textbox');
        field.value = 'hello';
        field.dispatchEvent(new Event('input', { bubbles: true }));
        await new Promise(r => setTimeout(r, 400));

        const rect = findbar.getBoundingClientRect();
        const parent = findbar.parentNode.getBoundingClientRect();
        const browser = gBrowser.selectedBrowser.getBoundingClientRect();
        const container = findbar.querySelector('.findbar-container');
        const containerRect = container.getBoundingClientRect();
        const wrapper = findbar.querySelector(
          '[anonid="findbar-textbox-wrapper"]'
        );
        const wrapperRect = wrapper.getBoundingClientRect();
        const wrapperBefore = getComputedStyle(wrapper, '::before');
        const input = findbar.querySelector('.findbar-textbox');
        const inputRect = input.getBoundingClientRect();
        const status =
          findbar.querySelector('.found-matches:not([hidden])') ||
          findbar.querySelector('.findbar-find-status:not([hidden])');
        const statusRect = status.getBoundingClientRect();
        const checkbox = findbar.querySelector('checkbox');
        const checkboxRect = checkbox.getBoundingClientRect();
        const prev = findbar.querySelector('.findbar-find-previous');
        const prevRect = prev.getBoundingClientRect();
        const next = findbar.querySelector('.findbar-find-next');
        const nextRect = next.getBoundingClientRect();
        const close = findbar.querySelector('.findbar-closebutton');
        const closeRect = close.getBoundingClientRect();
        const fbStyle = getComputedStyle(findbar);
        const center = rect => rect.top + rect.height / 2;
        const rowCenter = center(containerRect);
        const find = {
          position: fbStyle.position,
          top: rect.top - parent.top,
          leftGap: rect.left - parent.left,
          rightGap: parent.right - rect.right,
          width: rect.width,
          parentWidth: parent.width,
          browserTop: browser.top - rect.bottom,
          borderTop: fbStyle.borderTopWidth,
          borderBottom: fbStyle.borderBottomWidth,
          background: fbStyle.backgroundColor,
          containerHeight: containerRect.height,
          wrapperWidth: wrapperRect.width,
          wrapperHeight: wrapperRect.height,
          wrapperRadius: getComputedStyle(wrapper).borderRadius,
          wrapperMask: wrapperBefore.maskImage,
          wrapperAlign: getComputedStyle(wrapper).alignItems,
          inputLeft: inputRect.left,
          statusLeft: statusRect.left,
          prevHeight: prevRect.height,
          nextHeight: nextRect.height,
          checkboxLeft: checkboxRect.left,
          statusValue: status.value || status.textContent,
          closeRight: rect.right - closeRect.right,
          closeCenter: Math.abs(
            closeRect.top + closeRect.height / 2 -
              (rect.top + rect.height / 2)
          ),
          rowAligned: [
            center(inputRect),
            center(statusRect),
            center(checkboxRect),
            center(prevRect),
            center(nextRect),
            center(closeRect),
          ].every(value => Math.abs(value - rowCenter) <= 0.5),
        };

        const command = document.getElementById("cmd_find");
        command.doCommand();
        await new Promise(r => setTimeout(r, 300));
        const toggledClosed = findbar.hidden;
        command.doCommand();
        await new Promise(r => setTimeout(r, 300));
        const toggledOpen = !findbar.hidden;

        findbar.close();
        await new Promise(r => setTimeout(r, 250));
        const urlbar = gURLBar;
        urlbar.focus();
        urlbar.value = 'tactalapaca';
        urlbar.setPageProxyState('invalid');
        await new Promise(r => setTimeout(r, 80));
        const urlbarInput = document.querySelector('#urlbar-input');
        const base = urlbarInput.getBoundingClientRect().x;
        urlbar.setAttribute('persistsearchterms', 'true');
        await new Promise(r => setTimeout(r, 80));
        const after = urlbarInput.getBoundingClientRect().x;
        const identityGap = getComputedStyle(
          document.querySelector('#identity-box')
        ).marginInlineEnd;
        done(JSON.stringify({ find, base, after, identityGap, toggledClosed, toggledOpen }));
        """)
        find = result.get("find") or {}
        check(
            "findbar bar at top",
            find.get("position") == "static"
            and 0 <= find.get("top", -1) <= 2
            and find.get("leftGap", 99) <= 2
            and find.get("rightGap", 99) <= 2
            and abs(
                find.get("width", 0) - (find.get("parentWidth", 0) - 2)
            ) <= 1
            and find.get("borderTop") == "0px"
            and find.get("borderBottom") == "1px"
            and abs(find.get("browserTop", 99)) <= 1,
            str(find),
        )
        check(
            "findbar keeps stock row",
            find.get("background") not in (None, "", "rgba(0, 0, 0, 0)")
            and find.get("containerHeight") == 28
            and 325 <= find.get("wrapperWidth", 0) <= 345
            and find.get("wrapperHeight") == 25
            and find.get("wrapperRadius") == "8px"
            and find.get("wrapperAlign") == "center"
            and find.get("prevHeight") == 20
            and find.get("nextHeight") == 20
            and "search-glass.svg" in str(find.get("wrapperMask", "")),
            str(find),
        )
        check(
            "findbar inner order",
            find.get("inputLeft", 0) < find.get("statusLeft", 0)
            < find.get("checkboxLeft", 0)
            and "of" in str(find.get("statusValue", ""))
            and find.get("closeRight", 99) <= 8
            and find.get("closeCenter", 99) <= 2
            and find.get("rowAligned") is True,
            str(find),
        )
        check(
            "findbar shortcut toggles",
            result.get("toggledClosed") is True
            and result.get("toggledOpen") is True,
            str(result),
        )
        check(
            "urlbar text stays still",
            abs(result.get("after", 0) - result.get("base", 0)) <= 0.5
            and result.get("identityGap") == "0px",
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_webpanel_quick():
    b = Browser(
        {
            **COMMON_PREFS,
            "sidebar.verticalTabs": True,
            "varanis.sidebar.webPanelsEnabled": True,
        },
        "webpanelquick",
    )
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const shown = await SidebarController.show("viewCustomizeSidebar");
        const deep = sel => {
          const out = [];
          const walk = node => {
            if (node.querySelectorAll) out.push(...node.querySelectorAll(sel));
            for (const el of node.querySelectorAll?.("*") || []) {
              if (el.shadowRoot) walk(el.shadowRoot);
            }
          };
          const sbDoc = SidebarController.browser?.contentDocument;
          if (sbDoc) walk(sbDoc);
          walk(document);
          return out;
        };
        for (let i = 0; i < 25 && !deep(".varanis-quick-site").length; i++) {
          await new Promise(r => setTimeout(r, 200));
        }
        const details = deep(".varanis-quick-sites")[0];
        const closedInitially = !!details && !details.open;
        details?.querySelector("summary")?.click();
        await new Promise(r => setTimeout(r, 300));
        const rows = () => deep(".varanis-quick-site");
        const rowFor = name =>
          rows().find(r =>
            (r.querySelector("moz-checkbox")?.label || "").includes(name)
          );
        const labels = rows().map(
          r => r.querySelector("moz-checkbox")?.label || ""
        );
        const input = deep("#varanis-gemini-account")[0];
        window.VaranisWebPanels.quickToggle(
          "https://gemini.google.com/u/7/", "Google Gemini 7"
        );
        await new Promise(r => setTimeout(r, 500));
        const discovered = {
          value: deep("#varanis-gemini-account")[0]?.value,
          label: rowFor("Gemini")?.querySelector("moz-checkbox")?.label,
          checked: rowFor("Gemini")?.querySelector("moz-checkbox")?.checked,
        };
        window.VaranisWebPanels.quickToggle(
          "https://gemini.google.com/u/7/", "Google Gemini 7"
        );
        await new Promise(r => setTimeout(r, 500));
        const discoveredCleared = {
          value: deep("#varanis-gemini-account")[0]?.value,
          label: rowFor("Gemini")?.querySelector("moz-checkbox")?.label,
          checked: rowFor("Gemini")?.querySelector("moz-checkbox")?.checked,
        };
        const sanitized = {};
        if (input) {
          const typeText = async text => {
            input.value = text;
            input.dispatchEvent(new Event("input", { bubbles: true }));
            await new Promise(r => setTimeout(r, 120));
            return input.value;
          };
          sanitized.letter = await typeText("e5x");
          sanitized.over99 = await typeText("100");
          sanitized.zero = await typeText("0");
          sanitized.leadingZero = await typeText("04");
          await new Promise(r => setTimeout(r, 300));
        }
        const gemLabel = rowFor("Gemini")?.querySelector("moz-checkbox")?.label;
        rowFor("ChatGPT")?.querySelector("moz-checkbox")?.click();
        await new Promise(r => setTimeout(r, 400));
        rowFor("Gemini")?.querySelector("moz-checkbox")?.click();
        await new Promise(r => setTimeout(r, 400));
        const afterAdd = window.VaranisWebPanels.quickUrls();
        const chatChecked = rowFor("ChatGPT")?.querySelector("moz-checkbox")?.checked;
        const gemChecked = rowFor("Gemini")?.querySelector("moz-checkbox")?.checked;
        rowFor("ChatGPT")?.querySelector("moz-checkbox")?.click();
        await new Promise(r => setTimeout(r, 400));
        const afterRemove = window.VaranisWebPanels.quickUrls();
        window.VaranisWebPanels.quickToggle("https://chatgpt.com/", "ChatGPT");
        await new Promise(r => setTimeout(r, 500));
        const chatCheckedExternal = rowFor("ChatGPT")?.querySelector("moz-checkbox")?.checked;
        const freshInput = deep("#varanis-gemini-account")[0];
        if (freshInput) {
          freshInput.value = "";
          freshInput.dispatchEvent(new Event("input", { bubbles: true }));
          await new Promise(r => setTimeout(r, 200));
        }
        const gemUncheckedOnEmpty = rowFor("Gemini")?.querySelector("moz-checkbox")?.checked;
        if (freshInput) {
          freshInput.value = "4";
          freshInput.dispatchEvent(new Event("input", { bubbles: true }));
          await new Promise(r => setTimeout(r, 200));
        }
        const gemCheckedOnFour = rowFor("Gemini")?.querySelector("moz-checkbox")?.checked;
        done(JSON.stringify({
          shown,
          rowCount: rows().length,
          labels,
          hasInput: !!input,
          discovered,
          discoveredCleared,
          sanitized,
          closedInitially,
          openAfterToggles: deep(".varanis-quick-sites")[0]?.open ?? null,
          gemLabel,
          afterAdd,
          chatChecked,
          gemChecked,
          afterRemove,
          chatCheckedExternal,
          gemUncheckedOnEmpty,
          gemCheckedOnFour,
        }));
        """)
        check(
            "quick sites list",
            result.get("shown") is True
            and result.get("closedInitially") is True
            and result.get("openAfterToggles") is True
            and result.get("rowCount") == 8
            and result.get("labels") == [
                "ChatGPT",
                "DeepSeek",
                "Google Gemini",
                "Claude",
                "Grok",
                "Qwen",
                "Kimi",
                "Z.ai",
            ],
            str(result),
        )
        check(
            "quick sites gemini discovers external panel",
            result.get("discovered") == {
                "value": "7",
                "label": "Google Gemini 7",
                "checked": True,
            }
            and result.get("discoveredCleared") == {
                "value": "",
                "label": "Google Gemini",
                "checked": False,
            },
            str(result),
        )
        check(
            "quick sites gemini sanitized",
            result.get("sanitized") == {
                "letter": "5",
                "over99": "10",
                "zero": "",
                "leadingZero": "4",
            },
            str(result.get("sanitized")),
        )
        check(
            "quick sites gemini account",
            result.get("hasInput") is True
            and result.get("gemLabel") == "Google Gemini 4"
            and "https://gemini.google.com/u/4/" in (result.get("afterAdd") or [])
            and result.get("gemChecked") is True,
            str(result),
        )
        check(
            "quick sites sync external",
            result.get("chatCheckedExternal") is True
            and result.get("gemUncheckedOnEmpty") is False
            and result.get("gemCheckedOnFour") is True,
            str(result),
        )
        check(
            "quick sites toggle",
            "https://chatgpt.com/" in (result.get("afterAdd") or [])
            and result.get("chatChecked") is True
            and "https://chatgpt.com/" not in (result.get("afterRemove") or []),
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_profile_migration():
    b = Browser(COMMON_PREFS, "migration")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 3000)); done('ok');", 30000)
        first = m.value(r"""
        done(JSON.stringify({
          schema: Services.prefs.getIntPref("varanis.schema", -1),
        }));
        """)
        check("profile schema current", first.get("schema") == 2, str(first))

        m.value(r"""
        Services.prefs.setIntPref("varanis.schema", 0);
        Services.prefs.setBoolPref("varanis.migration.strictTracking", true);
        Services.prefs.setBoolPref("varanis.migration.strictTracking.v2", true);
        Services.prefs.setBoolPref("varanis.migration.globalPrivacyControl", true);
        Services.prefs.setBoolPref("varanis.migration.devtoolsHost.v1", true);
        Services.prefs.setBoolPref("varanis.migration.defaultBookmarks", true);
        Services.prefs.setBoolPref("varanis.migration.webappDesktopEntries.v1", true);
        Services.prefs.setIntPref("varanis.sidebar.width", 640);
        done('ok');
        """)
        b.stop()

        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 3200)); done('ok');", 30000)
        result = m.value(r"""
        const guards = [
          "varanis.migration.strictTracking",
          "varanis.migration.strictTracking.v2",
          "varanis.migration.globalPrivacyControl",
          "varanis.migration.devtoolsHost.v1",
          "varanis.migration.defaultBookmarks",
          "varanis.migration.webappDesktopEntries.v1",
        ];
        done(JSON.stringify({
          schema: Services.prefs.getIntPref("varanis.schema", -1),
          guards: guards.map(name => Services.prefs.prefHasUserValue(name)),
          width: Services.prefs.getIntPref("varanis.sidebar.width", 0),
        }));
        """)
        check("profile schema after upgrade", result.get("schema") == 2, str(result))
        check(
            "legacy migration guards removed",
            result.get("guards") and not any(result.get("guards")),
            str(result),
        )
        check("user setting preserved", result.get("width") == 640, str(result))
        b.stop()

        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 2600)); done('ok');", 30000)
        third = m.value(r"""
        done(JSON.stringify({
          schema: Services.prefs.getIntPref("varanis.schema", -1),
          width: Services.prefs.getIntPref("varanis.sidebar.width", 0),
        }));
        """)
        check("profile schema stable", third.get("schema") == 2, str(third))
        check("user setting stable", third.get("width") == 640, str(third))
    finally:
        b.stop()
        b.cleanup()


def test_session():
    prefs = {
        "browser.startup.page": 3,
        "browser.sessionstore.resume_from_crash": True,
        "browser.sessionstore.restore_hidden_tabs": True,
        "varanis.workspaces.enabled": True,
        "varanis.workspaces.list": '[{"id":"ws-a","name":"Default"},{"id":"ws-b","name":"Work"}]',
    }
    b = Browser(prefs, "session")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1600)); done('ok');", 30000)
        create = m.value(r"""
        const { SessionStore } = ChromeUtils.importESModule("resource:///modules/sessionstore/SessionStore.sys.mjs");
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = (u) => gBrowser.addTab(u, { triggeringPrincipal: principal, skipAnimation: true });
        const setWs = (t, id) => { t.setAttribute("varanis.workspace", id); SessionStore.setCustomTabValue(t, "varanis.workspace", id); };
        const a1 = mk("about:blank?sa1"), a2 = mk("about:blank?sa2");
        const ga = gBrowser.addTabGroup([a1, a2], { label: "Alpha", color: "blue" });
        setWs(a1, "ws-a"); setWs(a2, "ws-a");
        const b1 = mk("about:blank?sb1"), b2 = mk("about:blank?sb2");
        const gb = gBrowser.addTabGroup([b1, b2], { label: "Beta", color: "orange" });
        setWs(b1, "ws-b"); setWs(b2, "ws-b");
        gb.collapsed = true;
        gBrowser.selectedTab = b1;
        await new Promise(r => setTimeout(r, 1200));
        done(JSON.stringify({
          groups: Array.from(document.querySelectorAll("tab-group")).map(g => ({ label: g.label, collapsed: g.collapsed, display: g.style.display })),
          selected: gBrowser.selectedTab?.linkedBrowser?.currentURI?.spec,
        }));
        """)
        check("session create", create.get("selected") == "about:blank?sb1", str(create))
        b.stop()
        b.m = None
        b.proc = None

        for round in (1, 2):
            m = b.start()
            restored = m.value(r"""
            await new Promise(r => setTimeout(r, 4500));
            const tabs = Array.from(gBrowser.tabs).map(t => ({
              url: t.linkedBrowser?.currentURI?.spec,
              ws: t.getAttribute("varanis.workspace"),
              hidden: t.hidden,
              selected: t.selected,
              group: t.group?.label || "",
            }));
            const groups = Array.from(document.querySelectorAll("tab-group")).map(g => ({
              label: g.label,
              collapsed: g.collapsed,
              display: g.style.display,
            }));
            done(JSON.stringify({
              tabs,
              groups,
              selected: gBrowser.selectedTab?.linkedBrowser?.currentURI?.spec,
              workspace: document.querySelector("#varanis-workspaces")?.getAttribute("label"),
            }));
            """)
            groups = {g["label"]: g for g in restored.get("groups", [])}
            check(f"session {round} Beta visible", groups.get("Beta", {}).get("display") == "")
            check(f"session {round} Alpha hidden", groups.get("Alpha", {}).get("display") == "none")
            check(f"session {round} Beta collapsed", groups.get("Beta", {}).get("collapsed") is True)
            check(f"session {round} selected", restored.get("selected") == "about:blank?sb1")
            check(f"session {round} workspace", restored.get("workspace") == "Work")
            check(f"session {round} active tab visible", any(
                t for t in restored.get("tabs", [])
                if t.get("url") == "about:blank?sb1" and not t.get("hidden")
            ))
            b.stop()
            b.m = None
            b.proc = None
    finally:
        b.stop()
        b.cleanup()


def test_workspace_discard():
    b = Browser(
        {
            **COMMON_PREFS,
            "varanis.workspaces.enabled": True,
            "varanis.workspaces.list": '[{"id":"ws-a","name":"Default"},{"id":"ws-b","name":"Work"}]',
            "varanis.workspaces.discardHidden": True,
            "varanis.workspaces.discardDelaySec": 0,
        },
        "workspace-discard",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const { SessionStore } = ChromeUtils.importESModule("resource:///modules/sessionstore/SessionStore.sys.mjs");
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const mk = url => gBrowser.addTab(url, {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        const setWs = (tab, id) => {
          tab.setAttribute("varanis.workspace", id);
          SessionStore.setCustomTabValue(tab, "varanis.workspace", id);
        };
        const first = mk("about:blank?ws-a");
        setWs(first, "ws-a");
        const second = mk("about:blank?ws-b");
        setWs(second, "ws-b");
        gBrowser.selectedTab = first;
        await new Promise(r => setTimeout(r, 600));
        const menu = document.getElementById("varanis-workspace-menu");
        let item = null;
        try {
          menu.openPopupAtScreen(20, 20, true);
          await new Promise(r => setTimeout(r, 250));
          item = Array.from(menu.querySelectorAll(".varanis-workspace-item"))
            .find(el => (el.getAttribute("label") || el.textContent || "").includes("Work"));
          if (item) {
            item.dispatchEvent(new Event("command", { bubbles: true }));
          }
        } finally {
          menu.hidePopup();
        }
        await new Promise(r => setTimeout(r, 800));
        done(JSON.stringify({
          found: !!item,
          discarded: first.hasAttribute("discarded"),
          hidden: first.hidden,
          selected: gBrowser.selectedTab?.linkedBrowser?.currentURI?.spec,
        }));
        """)
        check("workspace switch item found", result.get("found") is True, str(result))
        check("workspace switch selected", result.get("selected") == "about:blank?ws-b", str(result))
        check("workspace hidden tab discarded", result.get("discarded") is True, str(result))
        check("workspace hidden tab stays hidden", result.get("hidden") is True, str(result))
    finally:
        b.stop()
        b.cleanup()


def test_app():
    prefs = {
        "browser.startup.page": 1,
        "sidebar.verticalTabs": True,
        "browser.taskbarTabs.enabled": True,
        "varanis.sidebar.autoCollapseTabs": True,
    }
    handler = http.server.SimpleHTTPRequestHandler
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    b = Browser(prefs, "app")
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const { TaskbarTabs } = ChromeUtils.importESModule("resource:///modules/taskbartabs/TaskbarTabs.sys.mjs");
        const tab = gBrowser.addTab("http://localhost:%d/", { triggeringPrincipal: principal });
        gBrowser.selectedTab = tab;
        await new Promise(r => setTimeout(r, 500));
        await TaskbarTabs.moveTabIntoTaskbarTab(tab);
        await new Promise(r => setTimeout(r, 2000));
        let win = null;
        for (const w of Services.wm.getEnumerator("navigator:browser")) {
          if (w.document.documentElement.hasAttribute("taskbartab")) { win = w; break; }
        }
        if (!win) { done(JSON.stringify({ error: "no app window" })); }
        else {
          const doc = win.document;
          const read = id => {
            const e = doc.getElementById(id);
            if (!e) return null;
            const c = win.getComputedStyle(e);
            const r = e.getBoundingClientRect();
            return {
                display: c.display,
                x: r.x,
                y: r.y,
                w: r.width,
                h: r.height,
                bg: c.backgroundColor,
            };
          };
          const content = doc.querySelector(".browserContainer");
          const trust = doc.getElementById("trust-icon-container");
          let trustHover = "";
          if (trust) {
            try {
              win.windowUtils.addPseudoClassLock(trust, ":hover");
              trustHover = win.getComputedStyle(trust).backgroundColor;
              win.windowUtils.removePseudoClassLock(trust, ":hover");
            } catch (e) {
              trustHover = "error:" + e;
            }
          }
          done(JSON.stringify({
            tabs: read("tabbrowser-tabs"),
            vertical: read("vertical-tabs-container"),
            sidebar: read("sidebar-container"),
            toolbox: read("navigator-toolbox"),
            sensor: read("varanis-tabs-sensor"),
            slot: read("varanis-tabs-slot"),
            identity: read("identity-box"),
            permissions: read("identity-permission-box"),
            trust: read("trust-icon-container"),
            trustIcon: read("trust-icon"),
            urlbar: read("urlbar-container"),
            remote: read("remote-control-box"),
            actions: read("page-action-buttons"),
            back: read("back-button"),
            reload: read("stop-reload-button"),
            reloadCommand: doc.getElementById("reload-button")?.getAttribute("command") || "",
            forward: read("forward-button"),
            ublock: read("ublock0_raymondhill_net-browser-action"),
            trustHover,
            contentBorder: content ? win.getComputedStyle(content).borderTopWidth : "missing",
          }));
        }
        """ % port)
        check("app window exists", result.get("error") != "no app window", str(result))
        check("app window no tab strip", result.get("tabs", {}).get("display") == "none")
        check("app window no tabs column", result.get("vertical", {}).get("display") == "none")
        check("app window no sidebar", result.get("sidebar", {}).get("display") == "none")
        check("app window no tabs sensor", (result.get("sensor") or {}).get("display") == "none", str(result.get("sensor")))
        check("app window no tabs slot", (result.get("slot") or {}).get("display") == "none", str(result.get("slot")))
        check("app window permissions hidden", (result.get("permissions") or {}).get("display") == "none", str(result.get("permissions")))
        check("app window identity box hidden", (result.get("identity") or {}).get("display") == "none", str(result.get("identity")))
        check(
            "app window trust chip",
            (result.get("trust") or {}).get("w") == 32
            and (result.get("trust") or {}).get("h") == 32,
            str(result.get("trust")),
        )
        trust = result.get("trust") or {}
        trust_icon = result.get("trustIcon") or {}
        check(
            "app window trust chip aligned",
            trust.get("x") == (result.get("urlbar") or {}).get("x")
            and trust.get("y") == (result.get("urlbar") or {}).get("y"),
            str(result),
        )
        check(
            "app window trust chip rest transparent",
            (result.get("trust") or {}).get("bg") == "rgba(0, 0, 0, 0)",
            str(result.get("trust")),
        )
        check(
            "app window trust chip hover visible",
            result.get("trustHover") not in ("", "rgba(0, 0, 0, 0)", "transparent"),
            str(result.get("trustHover")),
        )
        check(
            "app window trust icon centered",
            abs(
                (trust.get("x", 0) + trust.get("w", 0) / 2)
                - (trust_icon.get("x", 0) + trust_icon.get("w", 0) / 2)
            )
            <= 0.5
            and abs(
                (trust.get("y", 0) + trust.get("h", 0) / 2)
                - (trust_icon.get("y", 0) + trust_icon.get("h", 0) / 2)
            )
            <= 0.5,
            str(result),
        )
        check("app window compact urlbar", (result.get("urlbar") or {}).get("w", 999) <= 32.5, str(result.get("urlbar")))
        check("app window no remote control", (result.get("remote") or {}).get("display") == "none", str(result.get("remote")))
        check("app window no page actions", (result.get("actions") or {}).get("display") == "none", str(result.get("actions")))
        check("app window no extension button", (result.get("ublock") or {}).get("display") == "none", str(result.get("ublock")))
        back = result.get("back") or {}
        reload = result.get("reload") or {}
        forward = result.get("forward") or {}
        check(
            "app window nav order",
            back.get("x", 0) < reload.get("x", 0) < forward.get("x", 0)
            and reload.get("display") != "none"
            and result.get("reloadCommand") == "Browser:ReloadOrDuplicate",
            str({"back": back, "reload": reload, "forward": forward, "command": result.get("reloadCommand")}),
        )
        check(
            "app window nav spacing",
            abs(
                (reload.get("x", 0) - (back.get("x", 0) + back.get("w", 0)))
                - (forward.get("x", 0) - (reload.get("x", 0) + reload.get("w", 0)))
            )
            <= 0.75,
            str({"back": back, "reload": reload, "forward": forward}),
        )
        check("app window content borderless", result.get("contentBorder") == "0px", str(result.get("contentBorder")))
        check("app window one top bar", result.get("toolbox", {}).get("h") == 40, str(result.get("toolbox")))
        apps = b.home / ".local" / "share" / "applications"
        entries = list(apps.glob("varanis.webapp-*.desktop")) if apps.exists() else []
        text = entries[0].read_text() if entries else ""
        check("app desktop entry present", bool(entries))
        check("app desktop entry hidden", "NoDisplay=true" in text)
        check("app desktop entry category", "Categories=Network;WebBrowser;" in text)
    finally:
        b.stop()
        httpd.shutdown()
        b.cleanup()


def test_popup_guard():
    b = Browser(
        {
            **COMMON_PREFS,
            "sidebar.verticalTabs": True,
            "varanis.sidebar.autoCollapseTabs": True,
        },
        "popupguard",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const root = document.documentElement;
        const tabs = document.getElementById("vertical-tabs-container");
        const sensor = document.getElementById("varanis-tabs-sensor");
        root.setAttribute("chromehidden", "toolbar");
        Services.prefs.setBoolPref("sidebar.verticalTabs", false);
        Services.prefs.setBoolPref("sidebar.verticalTabs", true);
        await new Promise(r => setTimeout(r, 250));
        const content = document.querySelector(".browserContainer");
        const noCollapse = !root.hasAttribute("fg-autocollapse-tabs");
        const tabsDisplay = tabs ? getComputedStyle(tabs).display : "missing";
        const sensorDisplay = sensor ? getComputedStyle(sensor).display : "missing";
        const popupBorder = content ? getComputedStyle(content).borderTopWidth : "missing";
        root.removeAttribute("chromehidden");
        Services.prefs.setBoolPref("sidebar.verticalTabs", false);
        Services.prefs.setBoolPref("sidebar.verticalTabs", true);
        await new Promise(r => setTimeout(r, 250));
        const restored = root.hasAttribute("fg-autocollapse-tabs");
        const normalBorder = content ? getComputedStyle(content).borderTopWidth : "missing";
        done(JSON.stringify({ noCollapse, tabsDisplay, sensorDisplay, popupBorder, restored, normalBorder }));
        """)
        check("popup guard removes auto collapse", result.get("noCollapse") is True, str(result))
        check("popup guard hides tabs", result.get("tabsDisplay") == "none", str(result))
        check("popup guard hides sensor", result.get("sensorDisplay") == "none", str(result))
        check("popup guard content borderless", result.get("popupBorder") == "0px", str(result))
        check("popup guard restores normal window", result.get("restored") is True, str(result))
        check("normal window keeps content border", result.get("normalBorder") == "1px", str(result))
    finally:
        b.stop()
        b.cleanup()


def test_fullscreen_settle():
    b = Browser(
        {
            **COMMON_PREFS,
            "sidebar.verticalTabs": True,
            "varanis.sidebar.autoCollapseTabs": True,
        },
        "fullscreen",
    )
    try:
        m = b.start()
        m.js("await new Promise(r => setTimeout(r, 1800)); done('ok');", 30000)
        result = m.value(r"""
        const root = document.documentElement;
        const tabs = document.getElementById("vertical-tabs-container");
        const before = root.hasAttribute("fg-autocollapse-tabs");
        root.setAttribute("inFullscreen", "");
        await new Promise(r => setTimeout(r, 350));
        root.removeAttribute("inFullscreen");
        await new Promise(r => setTimeout(r, 0));
        const during = root.hasAttribute("fg-tabs-settling");
        const revealed = root.hasAttribute("fg-tabs-revealed") || root.hasAttribute("fg-tabs-open");
        const transition = tabs ? getComputedStyle(tabs).transitionDuration : "";
        await new Promise(r => setTimeout(r, 300));
        const after = root.hasAttribute("fg-tabs-settling");
        const revealedAfter = root.hasAttribute("fg-tabs-revealed") || root.hasAttribute("fg-tabs-open");
        done(JSON.stringify({ before, during, revealed, transition, after, revealedAfter }));
        """)
        check("fullscreen tabs start collapsed", result.get("before") is True, str(result))
        check("fullscreen tabs settle on exit", result.get("during") is True, str(result))
        check("fullscreen tabs stay closed", result.get("revealed") is False, str(result))
        check(
            "fullscreen tabs snap transition",
            all(part.strip() == "0s" for part in str(result.get("transition", "")).split(",")),
            str(result.get("transition")),
        )
        check("fullscreen settle clears", result.get("after") is False, str(result))
        check("fullscreen tabs stay closed after settle", result.get("revealedAfter") is False, str(result))
    finally:
        b.stop()
        b.cleanup()


def test_vertical_motion():
    prefs = dict(COMMON_PREFS)
    prefs["sidebar.verticalTabs"] = True
    b = Browser(prefs, "vmotion")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tab = gBrowser.addTab("about:blank?motion", {
          triggeringPrincipal: principal,
          skipAnimation: false,
        });
        const start = tab.getBoundingClientRect().height;
        const transition = getComputedStyle(tab).transition;
        await new Promise(r => setTimeout(r, 180));
        const end = tab.getBoundingClientRect().height;
        const fullyOpen = !!tab._fullyOpen;
        const victim = gBrowser.addTab("about:blank?close", {
          triggeringPrincipal: principal,
          skipAnimation: true,
        });
        await new Promise(r => setTimeout(r, 60));
        const victimStart = victim.getBoundingClientRect().height;
        gBrowser.removeTab(victim, { animate: true });
        const connectedAtDrop = victim.isConnected;
        await new Promise(r => setTimeout(r, 40));
        const mid = victim.isConnected ? victim.getBoundingClientRect().height : 0;
        const connectedMid = victim.isConnected;
        await new Promise(r => setTimeout(r, 300));
        done(JSON.stringify({
          start, end, transition, fullyOpen, victimStart, mid,
          connectedAtDrop, connectedMid, removed: !victim.isConnected,
        }));
        """)
        check("vertical tab opens", result.get("end", 0) > result.get("start", 0), str(result))
        check(
            "vertical tab open transition",
            "max-height" in str(result.get("transition", "")),
            str(result.get("transition")),
        )
        check("vertical tab fully open", result.get("fullyOpen") is True, str(result))
        check(
            "vertical tab close animates",
            result.get("connectedAtDrop") is True
            and result.get("connectedMid") is True
            and result.get("mid", 0) < result.get("victimStart", 0),
            str(result),
        )
        check("vertical tab close finishes", result.get("removed") is True, str(result))
    finally:
        b.stop()
        b.cleanup()


def test_link_preview():
    b = Browser({**COMMON_PREFS}, "linkpreview")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1400));
        const label = document.getElementById("statuspanel-label");
        const panel = document.getElementById("statuspanel");
        XULBrowserWindow.setOverLink(
          "https://example.com/a/very/long/path?with=query",
          { hideStatusPanelImmediately: true }
        );
        await new Promise(r => setTimeout(r, 220));
        const active = {
          value: label.value,
          hidden: panel.hidden,
          inactive: panel.hasAttribute("inactive"),
          opacity: getComputedStyle(label).opacity,
          radius: getComputedStyle(label).borderRadius,
          bottom: getComputedStyle(panel).bottom,
          left: getComputedStyle(panel).left,
        };
        XULBrowserWindow.setOverLink("", {
          hideStatusPanelImmediately: true,
        });
        await new Promise(r => setTimeout(r, 320));
        const idle = {
          hidden: panel.hidden,
          inactive: panel.hasAttribute("inactive"),
          opacity: getComputedStyle(label).opacity,
        };
        done(JSON.stringify({ active, idle }));
        """)
        active = result.get("active", {})
        idle = result.get("idle", {})
        check(
            "link preview shows url",
            "example.com" in str(active.get("value", "")),
            str(active),
        )
        check(
            "link preview visible",
            active.get("hidden") is False
            and active.get("inactive") is False
            and active.get("opacity") == "1",
            str(active),
        )
        check(
            "link preview styled",
            active.get("radius") == "8px"
            and active.get("bottom") == "10px"
            and active.get("left") == "10px",
            str(active),
        )
        check(
            "link preview idle hides",
            idle.get("hidden") is True
            and idle.get("inactive") is True
            and idle.get("opacity") == "0",
            str(idle),
        )
    finally:
        b.stop()
        b.cleanup()


def test_link_preview_overlay():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "index.html").write_text(
            "<!doctype html><title>Start</title>"
            '<a href="next.html">Next</a>'
        )
        Path(tmp, "next.html").write_text(
            "<!doctype html><title>Next Page</title><h1>Next</h1>"
        )

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__(*args, directory=tmp, **kwargs)

            def log_message(self, format: str, *args: Any) -> None:
                pass

        httpd = http.server.ThreadingHTTPServer((HOST, 0), Handler)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        index = f"http://{HOST}:{port}/index.html"
        b = Browser({**COMMON_PREFS}, "previewoverlay")
        try:
            m = b.start()
            result = m.value(r"""
            const url = %s;
            await new Promise(r => setTimeout(r, 1400));
            const principal = Services.scriptSecurityManager.getSystemPrincipal();
            const tab = gBrowser.addTab(url, { triggeringPrincipal: principal });
            gBrowser.selectedTab = tab;
            await new Promise(r => setTimeout(r, 1200));
            const mm = gBrowser.selectedBrowser.messageManager;
            const script = `
              const doc = content.document;
              const link = doc.querySelector("a");
              doc.notifyUserGestureActivation();
              link.dispatchEvent(new content.MouseEvent("click", {
                bubbles: true,
                cancelable: true,
                shiftKey: true,
                button: 0,
              }));
              sendAsyncMessage("VaranisTest:Clicked", {});
            `;
            mm.loadFrameScript(
              "data:text/javascript," + encodeURIComponent(script),
              false
            );
            await new Promise(resolve => {
              const listener = () => {
                mm.removeMessageListener("VaranisTest:Clicked", listener);
                resolve();
              };
              mm.addMessageListener("VaranisTest:Clicked", listener);
              setTimeout(resolve, 3000);
            });
            await new Promise(r => setTimeout(r, 1000));
            const overlay = document.getElementById("varanis-link-preview");
            const body = overlay?.querySelector(".varanis-link-preview-body");
            const pb = overlay?.querySelector("browser");
            const title = overlay?.querySelector(".varanis-link-preview-title");
            const buttons = overlay
              ? [...overlay.querySelectorAll("toolbarbutton")]
              : [];
            const bodyRect = body?.getBoundingClientRect();
            const contentRect = gBrowser.selectedBrowser.getBoundingClientRect();
            const out = {
              hidden: overlay?.hidden,
              overlayChildren: overlay?.children.length,
              cardChildren: [...(body?.children || [])].map(
                child => child.className || child.tagName
              ),
              boxShadow: body ? getComputedStyle(body).boxShadow : "",
              src: pb?.currentURI?.spec || "",
              current: gBrowser.selectedBrowser.currentURI?.spec || "",
              title: title?.textContent || "",
              buttons: buttons.map(b => {
                const br = b.getBoundingClientRect();
                const icon = b.querySelector(".toolbarbutton-icon");
                const ir = icon ? icon.getBoundingClientRect() : null;
                return {
                  cls: b.className,
                  tip: b.getAttribute("tooltiptext"),
                  aria: b.getAttribute("aria-label"),
                  centerX: ir
                    ? Math.abs(
                        br.left +
                          br.width / 2 -
                          (ir.left + ir.width / 2)
                      )
                    : 99,
                  centerY: ir
                    ? Math.abs(
                        br.top +
                          br.height / 2 -
                          (ir.top + ir.height / 2)
                      )
                    : 99,
                };
              }),
              bodyClass: body?.className || "",
              bodyOpacity: body ? getComputedStyle(body).opacity : "",
              bodyTransform: body ? getComputedStyle(body).transform : "",
              bodyBg: body ? getComputedStyle(body).backgroundColor : "",
              browserBg: pb ? getComputedStyle(pb).backgroundColor : "",
              browserBgImage: pb ? getComputedStyle(pb).backgroundImage : "",
              transparent: pb?.getAttribute("transparent"),
              smaller:
                !!bodyRect &&
                bodyRect.width < contentRect.width &&
                bodyRect.height < contentRect.height,
              centeredX:
                !!bodyRect &&
                Math.abs(
                  bodyRect.left -
                    contentRect.left -
                    (contentRect.right - bodyRect.right)
                ) <= 2,
              centeredY:
                !!bodyRect &&
                Math.abs(
                  bodyRect.top -
                    contentRect.top -
                    (contentRect.bottom - bodyRect.bottom)
                ) <= 2,
              contextItem: !!document.getElementById(
                "varanis-context-open-preview"
              ),
              contextLabel:
                document
                  .getElementById("varanis-context-open-preview")
                  ?.getAttribute("label") || "",
              childWindow: !!Services.wm.getMostRecentWindow(
                "Varanis:Preview"
              ),
            };
            const open = overlay?.querySelector(".varanis-link-preview-open");
            const tabsBefore = gBrowser.tabs.length;
            open?.click();
            await new Promise(r => setTimeout(r, 700));
            out.openUrl = gBrowser.selectedBrowser.currentURI?.spec || "";
            out.openHidden = overlay?.hidden;
            out.openTabs = gBrowser.tabs.length;
            out.openTabsBefore = tabsBefore;

            window.VaranisPreviewLink.open(url);
            await new Promise(r => setTimeout(r, 1000));
            const close = overlay?.querySelector(".varanis-link-preview-close");
            close?.click();
            await new Promise(r => setTimeout(r, 60));
            out.closingClass = body?.classList.contains(
              "varanis-preview-closing"
            );
            out.closingOpacity = body ? getComputedStyle(body).opacity : "";
            await new Promise(r => setTimeout(r, 500));
            out.closed = overlay?.hidden;

            window.VaranisPreviewLink.open(url);
            await new Promise(r => setTimeout(r, 1000));
            document.dispatchEvent(
              new KeyboardEvent("keydown", {
                key: "Escape",
                bubbles: true,
                cancelable: true,
              })
            );
            await new Promise(r => setTimeout(r, 100));
            out.chromeEscClosing = body?.classList.contains(
              "varanis-preview-closing"
            );
            await new Promise(r => setTimeout(r, 600));
            out.chromeEscClosed = overlay?.hidden;

            window.VaranisPreviewLink.open(url);
            await new Promise(r => setTimeout(r, 1000));
            const escScript = `
              content.dispatchEvent(
                new content.KeyboardEvent("keydown", {
                  key: "Escape",
                  bubbles: true,
                })
              );
              sendAsyncMessage("VaranisTest:Esc", {});
            `;
            pb.messageManager.loadFrameScript(
              "data:text/javascript," + encodeURIComponent(escScript),
              false
            );
            await new Promise(r => setTimeout(r, 100));
            out.escClosing = body?.classList.contains(
              "varanis-preview-closing"
            );
            await new Promise(r => setTimeout(r, 600));
            out.escClosed = overlay?.hidden;
            done(JSON.stringify(out));
            """ % json.dumps(index))
            check(
                "preview overlay opens",
                result.get("hidden") is False,
                str(result),
            )
            check(
                "preview loads link",
                str(result.get("src", "")).endswith("/next.html"),
                str(result),
            )
            check(
                "preview keeps current tab",
                str(result.get("current", "")).endswith("/index.html"),
                str(result),
            )
            check(
                "preview overlay title",
                result.get("title") == "Next Page",
                str(result),
            )
            buttons = result.get("buttons", [])
            check(
                "preview header buttons",
                len(buttons) == 2
                and "varanis-link-preview-open" in str(buttons[0].get("cls"))
                and buttons[0].get("tip") == "Open in a new tab"
                and buttons[0].get("aria") == "Open in a new tab"
                and "varanis-link-preview-close" in str(buttons[1].get("cls"))
                and buttons[1].get("tip") == "Close"
                and buttons[1].get("aria") == "Close",
                str(buttons),
            )
            check(
                "preview buttons centered",
                all(
                    button.get("centerX", 99) <= 0.5
                    and button.get("centerY", 99) <= 0.5
                    for button in buttons
                ),
                str(buttons),
            )
            check(
                "preview open button",
                str(result.get("openUrl", "")).endswith("/next.html")
                and result.get("openHidden") is True
                and result.get("openTabs")
                == result.get("openTabsBefore", 0) + 1,
                str(result),
            )
            check(
                "preview overlay surface",
                result.get("bodyBg") in ("rgb(250, 250, 250)", "rgb(31, 31, 31)")
                and result.get("browserBg") == result.get("bodyBg")
                and result.get("browserBgImage") == "none"
                and result.get("transparent") == "true",
                str(result),
            )
            check(
                "preview single container",
                result.get("overlayChildren") == 1
                and result.get("cardChildren")
                == [
                    "varanis-link-preview-header",
                    "varanis-link-preview-browser-wrap",
                ]
                and result.get("boxShadow") == "none",
                str(result),
            )
            check(
                "preview overlay fixed size",
                result.get("smaller") is True
                and result.get("centeredX") is True
                and result.get("centeredY") is True,
                str(result),
            )
            check(
                "preview overlay scale in",
                "varanis-preview-open" in str(result.get("bodyClass", ""))
                and result.get("bodyOpacity") == "1",
                str(result),
            )
            check(
                "preview overlay scale out",
                result.get("closingClass") is True
                and float(result.get("closingOpacity", 1)) < 1,
                str(result),
            )
            check(
                "preview overlay closes",
                result.get("closed") is True,
                str(result),
            )
            check(
                "preview overlay closes with chrome esc",
                result.get("chromeEscClosing") is True
                and result.get("chromeEscClosed") is True,
                str(result),
            )
            check(
                "preview overlay closes with esc",
                result.get("escClosing") is True
                and result.get("escClosed") is True,
                str(result),
            )
            check(
                "preview context item",
                result.get("contextItem") is True
                and result.get("contextLabel") == "Open in preview",
                str(result),
            )
            check(
                "preview is not a child window",
                result.get("childWindow") is False,
                str(result),
            )
        finally:
            b.stop()
            b.cleanup()
            httpd.shutdown()


def test_shortcuts():
    b = Browser({**COMMON_PREFS}, "shortcuts")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tab = gBrowser.addTab("about:preferences#shortcuts", {
          triggeringPrincipal: principal,
          inBackground: true,
          skipAnimation: true,
        });
        await new Promise(r => setTimeout(r, 2600));
        const pick = entries => id => entries.find(entry => entry.id === id);
        const tabBrowser = gBrowser.getBrowserForTab(tab);
        const doc = tabBrowser.contentDocument;
        const list = doc?.querySelector("varanis-shortcuts-list");
        const rows = list
          ? [...list.querySelectorAll(".varanis-shortcut-row")]
          : [];
        const labelFor = row =>
          row.querySelector(".varanis-shortcut-label")?.textContent || "";
        const labels = rows.map(labelFor);
        const rowFor = label => rows.find(row => labelFor(row) === label);
        const buttonFor = label =>
          rowFor(label)?.querySelector(".varanis-shortcut-key") || null;
        const resetFor = label =>
          rowFor(label)?.querySelector(".varanis-shortcut-reset") || null;
        const shortcutOf = label => buttonFor(label)?.dataset.shortcut || "";

        const entries = await window.VaranisShortcuts.entries();
        const find = pick(entries);
        const before = shortcutOf("Copy page link");

        const send = (label, event) => {
          const button = buttonFor(label);
          button?.click();
          const KeyboardEventCtor = doc.defaultView.KeyboardEvent;
          doc.dispatchEvent(
            new KeyboardEventCtor("keydown", {
              bubbles: true,
              cancelable: true,
              ...event,
            })
          );
        };

        send("Copy page link", { key: "Y", ctrlKey: true, altKey: true });
        await new Promise(r => setTimeout(r, 120));
        const edited = pick(await window.VaranisShortcuts.entries())(
          "key_varanisCopyPageLink"
        )?.shortcut;
        const editedInput = shortcutOf("Copy page link");
        resetFor("Copy page link")?.click();
        await new Promise(r => setTimeout(r, 120));
        const reset = pick(await window.VaranisShortcuts.entries())(
          "key_varanisCopyPageLink"
        )?.shortcut;

        send("Duplicate tab", { key: "Backspace" });
        await new Promise(r => setTimeout(r, 120));
        const cleared = pick(await window.VaranisShortcuts.entries())(
          "key_duplicateTab"
        )?.shortcut;
        const clearedInput = shortcutOf("Duplicate tab");
        resetFor("Duplicate tab")?.click();
        await new Promise(r => setTimeout(r, 120));

        const filter = list?.querySelector(".varanis-shortcuts-filter");
        if (filter) {
          filter.value = "history";
          filter.dispatchEvent(
            new doc.defaultView.Event("input", { bubbles: true })
          );
        }
        await new Promise(r => setTimeout(r, 120));
        const searchLabels = [
          ...list.querySelectorAll(
            ".varanis-shortcut-row:not([hidden]) .varanis-shortcut-label"
          ),
        ].map(node => node.textContent);
        const countText =
          list?.querySelector(".varanis-shortcuts-count")?.textContent || "";

        done(JSON.stringify({
          labels,
          before,
          edited,
          editedInput,
          reset,
          cleared,
          clearedInput,
          searchLabels,
          countText,
          copy: find("key_varanisCopyPageLink"),
          duplicate: find("key_duplicateTab"),
          split: find("key_addTabSplitView"),
          bookmarkAll: find("bookmarkAllTabsKb"),
          history: find("key_gotoHistory"),
          task: find("key_aboutProcesses"),
          pip: find("key_togglePictureInPicture"),
          rowCount: rows.length,
          entryCount: entries.length,
        }));
        """)
        labels = result.get("labels", [])
        check("shortcuts page lists rows", len(labels) > 20, str(labels[:5]))
        check("shortcuts page copy link", "Copy page link" in labels, str(labels[:10]))
        check("shortcuts page duplicate tab", "Duplicate tab" in labels)
        check("shortcuts page split view", "Split view" in labels)
        check("shortcuts page history sidebar", "History sidebar" in labels)
        check("shortcuts page history library", "History library" in labels)
        check("shortcuts page task manager", "Task manager" in labels)
        check("shortcuts no list all tabs", "List all tabs" not in labels)
        check("shortcuts no remove split", "Remove split view" not in labels)
        check(
            "shortcuts rows match entries",
            result.get("rowCount") == result.get("entryCount"),
            str(result),
        )
        check(
            "shortcut copy link default",
            result.get("before") == "Ctrl+Shift+L"
            and result.get("reset") == "Ctrl+Shift+L",
            str(result),
        )
        check(
            "shortcut edit applies",
            result.get("edited") == "Ctrl+Alt+Y"
            and result.get("editedInput") == "Ctrl+Alt+Y",
            str(result),
        )
        check(
            "shortcut clear applies",
            result.get("cleared") == "" and result.get("clearedInput") == "",
            str(result),
        )
        check(
            "shortcut duplicate default",
            result.get("duplicate", {}).get("shortcut") == "Ctrl+Shift+D",
            str(result.get("duplicate")),
        )
        check(
            "shortcut split default",
            result.get("split", {}).get("shortcut") == "Ctrl+Alt+S",
            str(result.get("split")),
        )
        check(
            "shortcut bookmark all default",
            result.get("bookmarkAll", {}).get("shortcut") == "Ctrl+Alt+B",
            str(result.get("bookmarkAll")),
        )
        check(
            "shortcut extras",
            result.get("history", {}).get("shortcut") == "Ctrl+H"
            and result.get("task", {}).get("shortcut") == "Shift+Esc",
            str(result),
        )
        check(
            "shortcut picture in picture default",
            result.get("pip", {}).get("shortcut") == "Ctrl+Alt+P",
            str(result.get("pip")),
        )
        check(
            "shortcut search filters",
            "History sidebar" in result.get("searchLabels", [])
            and "History library" in result.get("searchLabels", [])
            and "Copy page link" not in result.get("searchLabels", []),
            str(result.get("searchLabels")),
        )
        check(
            "shortcut search count",
            "/" in str(result.get("countText", "")),
            str(result.get("countText")),
        )
        check("shortcut list count", result.get("entryCount", 0) >= 55, str(result.get("entryCount")))
    finally:
        b.stop()
        b.cleanup()


def test_page_nav_logo():
    b = Browser(
        {**COMMON_PREFS, "ui.systemUsesDarkTheme": 1},
        "pagenav",
    )
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tab = gBrowser.addTab("about:preferences", {
          triggeringPrincipal: principal,
          inBackground: true,
          skipAnimation: true,
        });
        await new Promise(r => setTimeout(r, 2600));
        const doc = gBrowser.getBrowserForTab(tab).contentDocument;
        const nav = doc?.querySelector("moz-page-nav");
        const logo = nav?.shadowRoot?.querySelector(".logo");
        const style = logo ? getComputedStyle(logo) : null;
        done(JSON.stringify({
          found: !!logo,
          fill: style?.fill || "",
          background: style?.backgroundImage || "",
          dark: matchMedia("(prefers-color-scheme: dark)").matches,
        }));
        """)
        check("page nav logo present", result.get("found") is True, str(result))
        check("page nav logo is accent", "about-logo-accent.svg" in str(result.get("background", "")), str(result))
        check(
            "page nav logo not black in dark",
            result.get("dark") is not True
            or result.get("fill") not in ("rgb(0, 0, 0)", "black"),
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_drop_settle():
    b = Browser({**COMMON_PREFS}, "settle")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tabs = [];
        for (let i = 0; i < 4; i++) {
          tabs.push(gBrowser.addTab("about:blank?s" + i, {
            triggeringPrincipal: principal,
            skipAnimation: true,
          }));
        }
        await new Promise(r => setTimeout(r, 400));
        window.VaranisTabDrag.testMode = true;
        const dragged = tabs[1];
        const target = tabs[3];
        const dr = dragged.getBoundingClientRect();
        const tr = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.mozSetDataAt("application/x-moz-tabbrowser-tab", dragged, 0);
        dt.effectAllowed = "move";
        dragged._dragData = {
          movingTabs: [dragged],
          movingTabsSet: new Set([dragged]),
          fromTabList: false,
          offsetX: 0,
          offsetY: 0,
          screenX: dr.left + dr.width / 2,
          screenY: dr.top + dr.height / 2,
        };
        const ev = (type, x, y) => new DragEvent(type, {
          bubbles: true,
          cancelable: true,
          clientX: x,
          clientY: y,
          screenX: x,
          screenY: y,
          dataTransfer: dt,
        });
        gBrowser.tabContainer.dispatchEvent(
          ev("dragstart", dr.left + dr.width / 2, dr.top + dr.height / 2)
        );
        await new Promise(r => setTimeout(r, 80));
        const go = { x: tr.left + tr.width / 2, y: tr.top + tr.height / 2 };
        for (let i = 0; i < 5; i++) {
          window.dispatchEvent(ev("dragover", go.x, go.y));
          await new Promise(r => setTimeout(r, 30));
        }
        window.dispatchEvent(ev("drop", go.x, go.y));
        const animations = dragged.getAnimations().length;
        const order = Array.from(gBrowser.tabs).map(
          t => t.linkedBrowser?.currentURI?.spec
        );
        await new Promise(r => setTimeout(r, 250));
        const finalOrder = Array.from(gBrowser.tabs).map(
          t => t.linkedBrowser?.currentURI?.spec
        );
        done(JSON.stringify({ animations, order, finalOrder }));
        """)
        check("drop starts settle animation", result.get("animations", 0) > 0, str(result))
        order = result.get("finalOrder", [])
        check(
            "drop settles at the target",
            "about:blank?s1" in str(order)
            and order.index("about:blank?s1") >= 3,
            str(order),
        )
    finally:
        b.stop()
        b.cleanup()


def test_external_drag():
    b = Browser({**COMMON_PREFS}, "external")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        const tabs = [];
        for (let i = 0; i < 10; i++) {
          tabs.push(gBrowser.addTab("about:blank?e" + i, {
            triggeringPrincipal: principal,
            skipAnimation: true,
          }));
        }
        await new Promise(r => setTimeout(r, 500));
        window.VaranisTabDrag.testMode = true;
        const beforeWidth = tabs[2].getBoundingClientRect().width;
        const url = "https://example.com/varanis-drop";
        const dt = new DataTransfer();
        dt.setData("text/uri-list", url);
        dt.setData("text/plain", url);
        const rect = tabs[1].getBoundingClientRect();
        const x = rect.left + 2;
        const y = rect.top + rect.height / 2;
        const ev = (type) => new DragEvent(type, {
          bubbles: true,
          cancelable: true,
          clientX: x,
          clientY: y,
          screenX: x,
          screenY: y,
          dataTransfer: dt,
        });
        tabs[1].dispatchEvent(ev("dragenter"));
        tabs[1].dispatchEvent(ev("dragover"));
        await new Promise(r => setTimeout(r, 140));
        const placeholder = document.getElementById("varanis-tab-drop-placeholder");
        const spacer = document.querySelector(".varanis-tab-drag-spacer");
        const visible = !!placeholder && !placeholder.hidden;
        const placeholderRect = placeholder ? placeholder.getBoundingClientRect() : null;
        const duringWidth = tabs[2].getBoundingClientRect().width;
        const spacerWidth = spacer ? spacer.getBoundingClientRect().width : 0;
        const placeholderAnimation = placeholder
          ? getComputedStyle(placeholder).animationName
          : "";
        const prevRect = tabs[0].getBoundingClientRect();
        const nextRect = tabs[1].getBoundingClientRect();
        const gapLeft = placeholderRect
          ? Math.abs(placeholderRect.left - prevRect.right)
          : -1;
        const gapRight = placeholderRect
          ? Math.abs(placeholderRect.right - nextRect.left)
          : -1;
        const shifted = tabs[2].style.transform !== "";
        const rootDrag = document.documentElement.hasAttribute(
          "fg-custom-tab-drag"
        );
        const externalDrag = document.documentElement.hasAttribute(
          "fg-external-tab-drag"
        );
        tabs[1].dispatchEvent(ev("drop"));
        await new Promise(r => setTimeout(r, 1200));
        const urls = Array.from(gBrowser.tabs).map(
          t => t.linkedBrowser?.currentURI?.spec
        );
        const dtText = new DataTransfer();
        dtText.setData("text/plain", "varanis search test");
        const rect2 = tabs[1].getBoundingClientRect();
        const evText = (type) => new DragEvent(type, {
          bubbles: true,
          cancelable: true,
          clientX: rect2.left + 2,
          clientY: rect2.top + rect2.height / 2,
          screenX: rect2.left + 2,
          screenY: rect2.top + rect2.height / 2,
          dataTransfer: dtText,
        });
        tabs[1].dispatchEvent(evText("dragenter"));
        tabs[1].dispatchEvent(evText("dragover"));
        await new Promise(r => setTimeout(r, 80));
        const textVisible = !!document.getElementById("varanis-tab-drop-placeholder");
        const textSpacer = document.querySelector(".varanis-tab-drag-spacer");
        tabs[1].dispatchEvent(evText("drop"));
        await new Promise(r => setTimeout(r, 1400));
        const textUrls = Array.from(gBrowser.tabs).map(
          t => t.linkedBrowser?.currentURI?.spec
        );
        const dtOut = new DataTransfer();
        dtOut.setData("text/plain", "varanis cancel test");
        const rect3 = tabs[1].getBoundingClientRect();
        const evOut = (type, x, y) => new DragEvent(type, {
          bubbles: true,
          cancelable: true,
          clientX: x,
          clientY: y,
          screenX: x,
          screenY: y,
          dataTransfer: dtOut,
        });
        tabs[1].dispatchEvent(
          evOut("dragenter", rect3.left + 2, rect3.top + rect3.height / 2)
        );
        tabs[1].dispatchEvent(
          evOut("dragover", rect3.left + 2, rect3.top + rect3.height / 2)
        );
        await new Promise(r => setTimeout(r, 120));
        const spacerOut = document.querySelector(".varanis-tab-drag-spacer");
        const placeholderOut = document.getElementById(
          "varanis-tab-drop-placeholder"
        );
        const fullWidth = spacerOut
          ? spacerOut.getBoundingClientRect().width
          : 0;
        window.dispatchEvent(evOut("dragover", 300, 400));
        const leavingWidth = spacerOut
          ? spacerOut.getBoundingClientRect().width
          : 0;
        await new Promise(r => setTimeout(r, 120));
        const endedWidth =
          spacerOut && spacerOut.isConnected
            ? spacerOut.getBoundingClientRect().width
            : 0;
        const placeholderGone =
          !placeholderOut || placeholderOut.hidden;
        window.dispatchEvent(
          new DragEvent("dragleave", {
            bubbles: true,
            cancelable: true,
            relatedTarget: null,
          })
        );
        await new Promise(r => setTimeout(r, 120));
        done(JSON.stringify({
          visible,
          placeholderWidth: placeholderRect?.width || 0,
          beforeWidth,
          duringWidth,
          spacerWidth,
          placeholderAnimation,
          gapLeft,
          gapRight,
          shifted,
          rootDrag,
          externalDrag,
          fullWidth,
          leavingWidth,
          endedWidth,
          placeholderGone,
          urls,
          index: urls.findIndex(u => u && u.startsWith(url)),
          cleaned: !document.getElementById("varanis-tab-drop-placeholder"),
          spacerCleaned: !document.querySelector(".varanis-tab-drag-spacer"),
          textVisible,
          textSpacer: !!textSpacer,
          textUrls,
          searchOpened: textUrls.some(u => u && u.includes("q=varanis")),
        }));
        """)
        check("external drag shows placeholder", result.get("visible") is True, str(result))
        check(
            "external drag placeholder has size",
            result.get("placeholderWidth", 0) > 0,
            str(result),
        )
        check(
            "external drag reserves a slot",
            result.get("spacerWidth", 0) > 0,
            str(result),
        )
        check(
            "external drag shrinks tabs",
            result.get("duringWidth", 0) < result.get("beforeWidth", 0) - 0.5,
            str(result),
        )
        check(
            "external drag placeholder motion",
            result.get("placeholderAnimation") == "varanis-placeholder-in",
            str(result),
        )
        check(
            "external drag uses target layout",
            result.get("rootDrag") is True
            and result.get("externalDrag") is True
            and result.get("shifted") is True,
            str(result),
        )
        check(
            "external drag placeholder in gap",
            result.get("gapLeft", 99) <= 1.5
            and result.get("gapRight", 99) <= 1.5,
            str(result),
        )
        check(
            "external drag out animates spacer",
            result.get("fullWidth", 0) > 0
            and result.get("leavingWidth", 0) > 0
            and result.get("endedWidth", 1) == 0,
            str(result),
        )
        check(
            "external drag out hides placeholder",
            result.get("placeholderGone") is True,
            str(result),
        )
        check(
            "external drop opens at the gap",
            result.get("index") == 2,
            str(result),
        )
        check("external drag cleans up", result.get("cleaned") is True, str(result))
        check(
            "external drag removes spacer",
            result.get("spacerCleaned") is True,
            str(result),
        )
        check(
            "external text drop shows placeholder",
            result.get("textVisible") is True,
            str(result),
        )
        check(
            "external text drop reserves a slot",
            result.get("textSpacer") is True,
            str(result),
        )
        check(
            "external text drop opens a search",
            result.get("searchOpened") is True,
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


def test_external_drag_vertical():
    b = Browser({**COMMON_PREFS, "sidebar.verticalTabs": True}, "externalv")
    try:
        m = b.start()
        result = m.value(r"""
        await new Promise(r => setTimeout(r, 1800));
        const principal = Services.scriptSecurityManager.getSystemPrincipal();
        for (let i = 0; i < 8; i++) {
          gBrowser.addTab("about:blank?v" + i, {
            triggeringPrincipal: principal,
            skipAnimation: true,
          });
        }
        await new Promise(r => setTimeout(r, 500));
        window.VaranisTabDrag.testMode = true;
        const tabs = [...gBrowser.tabs];
        const target = tabs[4];
        const rect = target.getBoundingClientRect();
        const dt = new DataTransfer();
        dt.setData("text/plain", "varanis vertical drag");
        const ev = (type) => new DragEvent(type, {
          bubbles: true,
          cancelable: true,
          clientX: rect.left + rect.width / 2,
          clientY: rect.top + 2,
          screenX: rect.left + rect.width / 2,
          screenY: rect.top + 2,
          dataTransfer: dt,
        });
        target.dispatchEvent(ev("dragenter"));
        target.dispatchEvent(ev("dragover"));
        await new Promise(r => setTimeout(r, 80));
        const drag = window.VaranisTabDrag;
        const ph = document.getElementById("varanis-tab-drop-placeholder");
        const spacer = document.querySelector(".varanis-tab-drag-spacer");
        const out = {
          vertical: drag.vertical,
          visible: !!ph && !ph.hidden,
          placeholderHeight: ph ? ph.getBoundingClientRect().height : 0,
          spacerHeight: spacer ? spacer.getBoundingClientRect().height : 0,
          insertIndex: drag.insertIndex,
        };
        target.dispatchEvent(ev("drop"));
        await new Promise(r => setTimeout(r, 1200));
        out.cleaned = !document.getElementById("varanis-tab-drop-placeholder");
        out.spacerCleaned = !document.querySelector(".varanis-tab-drag-spacer");
        done(JSON.stringify(out));
        """)
        check("vertical external drag shows placeholder", result.get("visible") is True, str(result))
        check(
            "vertical external drag reserves a slot",
            result.get("spacerHeight", 0) > 0,
            str(result),
        )
        check(
            "vertical external drag placeholder height",
            result.get("placeholderHeight", 0) > 0,
            str(result),
        )
        check(
            "vertical external drag cleans up",
            result.get("cleaned") is True and result.get("spacerCleaned") is True,
            str(result),
        )
    finally:
        b.stop()
        b.cleanup()


TESTS = {
    "static": check_static_css,
    "brand": check_brand,
    "newtab": check_newtab_shortcuts,
    "ublock": check_bundled_extension,
    "launcher": test_launcher_cache,
    "install_tarball": test_install_tarball,
    "rename": test_rename_migration,
    "weather": test_weather_removed,
    "horizontal": test_horizontal,
    "horizontal_geometry": test_horizontal_geometry,
    "pinned": test_pinned,
    "cross_window": test_cross_window,
    "cross_window_edge": test_cross_window_edge,
    "multi": test_multi,
    "vertical": test_vertical,
    "vertical_motion": test_vertical_motion,
    "vertical_group_motion": test_vertical_group_motion,
    "vertical_label_fade": test_vertical_label_fade,
    "group_layout_orientation": test_group_layout_orientation,
    "group_close_spacing": test_group_close_spacing,
    "drag_groups": test_drag_groups,
    "drag_hint": test_drag_hint,
    "drag_zones": test_drag_zones,
    "autocollapse_pins": test_autocollapse_pins,
    "split_collapsed_tile": test_split_collapsed_tile,
    "favicon_icons": test_favicon_icons,
    "split_chrome": test_split_chrome,
    "split_close": test_split_close,
    "split_picker_close": test_split_picker_close,
    "split_drag_ghost": test_split_drag_ghost,
    "private_theme": test_private_theme,
    "private_split_picker": test_private_split_picker,
    "menu_dividers": test_menu_dividers,
    "cross_window_group": test_cross_window_group,
    "chrome_layout": test_chrome_layout,
    "findbar": test_findbar,
    "webpanel_quick": test_webpanel_quick,
    "page_nav_logo": test_page_nav_logo,
    "link_preview": test_link_preview,
    "link_preview_overlay": test_link_preview_overlay,
    "shortcuts": test_shortcuts,
    "drop_settle": test_drop_settle,
    "external_drag": test_external_drag,
    "external_drag_vertical": test_external_drag_vertical,
    "profile_migration": test_profile_migration,
    "session": test_session,
    "workspace_discard": test_workspace_discard,
    "app": test_app,
    "popup_guard": test_popup_guard,
    "fullscreen": test_fullscreen_settle,
}

QUICK = [
    "static",
    "brand",
    "newtab",
    "ublock",
    "findbar",
    "webpanel_quick",
    "link_preview",
    "link_preview_overlay",
    "shortcuts",
]


def run_tests(names):
    timings = []
    for name in names:
        start = time.perf_counter()
        try:
            TESTS[name]()
        except Exception as exc:
            check(f"{name} crashed", False, repr(exc))
        elapsed = time.perf_counter() - start
        timings.append((elapsed, name))
    return timings


def main():
    if not BIN.exists():
        print(f"missing {BIN}")
        print("run scripts/customize.sh first")
        return 1
    parser = argparse.ArgumentParser(
        description="Headless UI checks for Varanis.",
        epilog=(
            "Examples: check-ui.py --quick, check-ui.py shortcuts, "
            "check-ui.py link_preview link_preview_overlay, check-ui.py --list"
        ),
    )
    parser.add_argument("tests", nargs="*", help="test names to run")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="run the fast subset used during development",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list the available test names",
    )
    args = parser.parse_args()

    if args.list:
        for name in TESTS:
            print(name)
        return 0

    selected = []
    if args.quick:
        selected.extend(QUICK)
    for item in args.tests:
        name = item.removeprefix("test_").replace("-", "_")
        if name not in TESTS:
            print(f"unknown test: {item}")
            print("run check-ui.py --list to see the names")
            return 2
        selected.append(name)
    if not selected:
        selected = list(TESTS)

    seen = set()
    selected = [name for name in selected if not (name in seen or seen.add(name))]
    timings = run_tests(selected)

    print()
    if len(timings) > 1:
        print("TIME slowest")
        for elapsed, name in sorted(timings, reverse=True)[:8]:
            print(f"  {elapsed:6.1f}s {name}")
        print()

    if FAILURES:
        print(f"FAIL {len(FAILURES)} check(s)")
        for name in FAILURES:
            print(f"  {name}")
        return 1
    print("PASS all UI checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
