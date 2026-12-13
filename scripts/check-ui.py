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
        "css favicon inverts in dark",
        'image="chrome://branding/content/favicon.svg"' in tabs
        and "filter: invert(1)" in tabs,
    )
    check(
        "css throbber not inverted",
        'favicon.svg"] .tab-throbber' not in tabs,
    )
    check(
        "css tab loading accent",
        "--tab-loading-fill: AccentColor" in tab_tokens
        and "#TabsToolbar[brighttext] .tab-throbber[progress]:not([selected])::before" in tabs
        and "fill: AccentColor" in tabs,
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
        names = extra.namelist()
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
        and "fill: AccentColor" in page_nav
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
            "fill: AccentColor" in text and "fill: #000000" not in text,
        )
        check(
            f"newtab {index} dark logo",
            ".darkWallpaper .logo-and-wordmark .logo" in text
            and "fill: AccentColor" in text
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
        and "fill: AccentColor" in about_dialog
        and "fill: #ffffff" not in about_dialog,
    )
    check(
        "profile selector dark logo",
        "filter: invert(1)" in profile_selector,
    )
    check(
        "private page accent logo",
        "about-logo-accent.svg" in private_page
        and "fill: AccentColor" in private_page
        and "fill: #ffffff" not in private_page,
    )
    check(
        "about logo is vector",
        "<svg" in about_logo
        and "data:image/png" not in about_logo,
    )
    check(
        "about logo accent is context fill",
        "<svg" in about_logo_accent
        and 'fill="context-fill"' in about_logo_accent
        and "data:image/png" not in about_logo_accent,
    )
    check(
        "favicon follows theme",
        "<svg" in favicon
        and 'fill="#000000"' in favicon
        and favicon.count("<path") == 1,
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
        check("brand remote name", "RemotingName=varanis-esr" in text)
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
            and "StartupWMClass=Varanis" in text,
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
        (ROOT / "assets" / "icons" / "varanis-logo.svg").exists(),
    )
    for name in (
        "varanis-logo.svg",
        "varanis-logo-nobg.svg",
        "varanis-logo-inverted-nobg.svg",
    ):
        path = ROOT / "assets" / "icons" / name
        check(f"brand logo source {name}", path.exists())
        if path.exists():
            text = path.read_text()
            check(
                f"brand logo title {name}",
                "<title>Varanis" in text
                and "VARANIS" not in text
                and "Snake badge" not in text,
            )
    check(
        "brand old icon removed",
        not (ROOT / "assets" / "icons" / "firegila-512.png").exists(),
    )
    check(
        "brand rendered icon",
        (ROOT / "build" / "icons" / "icon512.png").exists(),
    )
    launcher = ROOT / "assets" / "varanis-launcher.sh"
    if launcher.exists():
        text = launcher.read_text()
        check(
            "brand launcher profiles",
            ".varanis" in text and ".firegila" in text,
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
        fake.write_text("#!/bin/sh\nexit 0\n")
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
        check(
            "tab strip button margins",
            len(strip_margins) == 2
            and all(
                set(item.values()) == {"4px"} for item in strip_margins.values()
            ),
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
    "chrome_layout": test_chrome_layout,
    "findbar": test_findbar,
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
