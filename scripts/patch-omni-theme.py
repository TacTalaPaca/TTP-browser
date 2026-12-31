#!/usr/bin/env python3
# Neutral theme for both omni jars. Palette:
# dark 171717 1f1f1f 2b2b2b, light fafafa f2f2f2 e6e6e6 d9d9d9.
# Accent follows the system accent color. No hardcoded brand colors.
# Scope: every theme. System follows the OS scheme with the same styles.
# Only user installed themes and forced colors are left alone.
# Usage: patch-omni-theme.py ROOT BUILD
import json
import os
import re
import shutil
from pathlib import Path
from urllib.parse import quote

from omnijar import extract, replace, require_paths  # pyright: ignore[reportImplicitRelativeImport]

ROOT, BUILD = require_paths()
LOGO_SVG = ROOT / "build" / "icons" / "varanis.svg"
FAVICON_ICON = "chrome://branding/content/icon32.png"
FAVICON_SVG = "chrome://branding/content/favicon.svg"

# Our defaults, written by customize.sh. Appended at the browser patch call.
VARANIS_PREFS = (BUILD / "defaults" / "pref" / "varanis.js").read_text(
    encoding="utf-8"
)

GRAY = [
    ("--color-gray-0", "#fafafa"), ("--color-gray-10", "#f2f2f2"),
    ("--color-gray-15", "#e6e6e6"), ("--color-gray-20", "#d9d9d9"),
    ("--color-gray-25", "#cccccc"), ("--color-gray-30", "#b8b8b8"),
    ("--color-gray-35", "#a6a6a6"), ("--color-gray-40", "#949494"),
    ("--color-gray-45", "#828282"), ("--color-gray-50", "#6e6e6e"),
    ("--color-gray-55", "#5a5a5a"), ("--color-gray-60", "#4a4a4a"),
    ("--color-gray-65", "#434343"), ("--color-gray-70", "#3d3d3d"),
    ("--color-gray-75", "#333333"), ("--color-gray-80", "#2e2e2e"),
    ("--color-gray-85", "#262626"), ("--color-gray-90", "#1f1f1f"),
    ("--color-gray-100", "#1f1f1f"),
    # Violet primitives neutralized to the ramp. Components that use them
    # follow automatically, without per file edits.
    ("--color-violet-0", "#fafafa"), ("--color-violet-10", "#f2f2f2"),
    ("--color-violet-20", "#e6e6e6"), ("--color-violet-30", "#d9d9d9"),
    ("--color-violet-40", "#cccccc"), ("--color-violet-50", "#b8b8b8"),
    ("--color-violet-60", "#8f8f8f"), ("--color-violet-70", "#6e6e6e"),
    ("--color-violet-80", "#4a4a4a"), ("--color-violet-90", "#333333"),
    ("--color-violet-100", "#262626"), ("--color-violet-110", "#1f1f1f"),
    ("--color-violet-desaturated-0", "#f2f2f2"),
    ("--color-violet-desaturated-10", "#e6e6e6"),
    ("--color-violet-desaturated-20", "#d9d9d9"),
    ("--color-violet-desaturated-30", "#c4c4c4"),
    ("--color-violet-desaturated-40", "#a6a6a6"),
    ("--color-violet-desaturated-50", "#8f8f8f"),
    ("--color-violet-desaturated-60", "#6e6e6e"),
    ("--color-violet-desaturated-70", "#4a4a4a"),
    ("--color-violet-desaturated-80", "#333333"),
    ("--color-violet-desaturated-90", "#1f1f1f"),
    # Varanis palette variables. The newtab palette is generated from
    # this list below.
    ("--fg-bg", "light-dark(#fafafa, #1f1f1f)"),
    ("--fg-bg-2", "light-dark(#f5f5f5, #1f1f1f)"),
    ("--fg-bg-3", "light-dark(#ececec, #262626)"),
    ("--fg-bg-4", "light-dark(#e0e0e0, #2e2e2e)"),
    ("--fg-tabbar", "light-dark(#f2f2f2, #1a1a1a)"),
    ("--fg-navbar", "light-dark(#f7f7f7, #262626)"),
    ("--fg-hover", "light-dark(#e0e0e0, #3d3d3d)"),
    ("--fg-active", "light-dark(#d4d4d4, #4a4a4a)"),
    ("--fg-border", "light-dark(#d0d0d0, #3d3d3d)"),
    ("--fg-divider", "light-dark(#e0e0e0, #2f2f2f)"),
    ("--fg-separator", "light-dark(#d9d9d9, #333333)"),
    ("--fg-text", "light-dark(#171717, #fafafa)"),
    ("--fg-text-dim", "light-dark(#4a4a4a, #b8b8b8)"),
]

# Old Firefox palette literals swept to the neutral ramp and accent.
# Applied to every stylesheet so pages that hardcode them follow the theme.
OLD_GRAYS = [
    ("#2b2a33", "#1f1f1f"), ("#2B2A33", "#1f1f1f"),
    ("#42414d", "#2e2e2e"), ("#42414D", "#2e2e2e"),
    ("rgb(66, 65, 77)", "#2e2e2e"), ("rgb(66,65,77)", "#2e2e2e"),
    ("rgb(66, 65, 77,", "#2e2e2e"), ("rgb(66,65,77,", "#2e2e2e"),
    ("rgb(82, 82, 94)", "#4a4a4a"), ("rgb(82,82,94)", "#4a4a4a"),
    ("#52525e", "#4a4a4a"), ("#52525E", "#4a4a4a"),
    ("#5d5c66", "#4a4a4a"), ("#5D5C66", "#4a4a4a"),
    ("#15141a", "#171717"), ("#15141A", "#171717"),
    ("#23222b", "#262626"), ("#23222B", "#262626"),
    ("#1c1b22", "#1f1f1f"), ("#1C1B22", "#1f1f1f"),
    ("#fbfbfe", "#fafafa"), ("#FBFBFE", "#fafafa"),
    ("#f9f9fb", "#f2f2f2"), ("#F9F9FB", "#f2f2f2"),
    ("#deddde", "#d9d9d9"), ("#DEDDDE", "#d9d9d9"),
    ("#cfcfd8", "#cccccc"), ("#CFCFD8", "#cccccc"),
    ("#5b5b66", "#6e6e6e"), ("#5B5B66", "#6e6e6e"),
    ("#67676c", "#6e6e6e"), ("#67676C", "#6e6e6e"),
    ("#b1b1b3", "#b8b8b8"), ("#B1B1B3", "#b8b8b8"),
    ("rgb(43, 42, 51)", "#262626"), ("rgb(43,42,51)", "#262626"),
    ("rgb(58 57 68 / 0.2)", "rgb(0 0 0 / 0.2)"),
    ("ThreeDShadow", "light-dark(#d0d0d0, #1a1a1a)"),
]

OLD_ACCENTS = [
    ("#764edd", "var(--fg-accent)"), ("#764EDD", "var(--fg-accent)"),
    ("#9059ff", "var(--fg-accent)"), ("#9059FF", "var(--fg-accent)"),
    ("#0a84ff", "var(--fg-accent)"), ("#0A84FF", "var(--fg-accent)"),
    ("#0670cc", "var(--fg-accent)"), ("#0996f8", "var(--fg-accent)"),
    ("#005bab", "var(--fg-accent)"),
    ("#b89cff", "#cccccc"), ("#B89CFF", "#cccccc"),
]

# Token files keep violet primitives neutral instead of accent.
TOKEN_VIOLET = [
    ("#f5ecff", "#fafafa"), ("#eaddff", "#f2f2f2"), ("#d4c1ff", "#e6e6e6"),
    ("#b89cff", "#d9d9d9"), ("#9871ff", "#cccccc"), ("#764edd", "#b8b8b8"),
    ("#5939a8", "#8f8f8f"), ("#3e2976", "#6e6e6e"), ("#271c48", "#4a4a4a"),
    ("#161423", "#333333"),
    ("#f2f0f8", "#f2f2f2"), ("#e7e1f8", "#e6e6e6"), ("#d2c8ec", "#d9d9d9"),
    ("#b6aad9", "#c4c4c4"), ("#9687c0", "#a6a6a6"), ("#75669f", "#8f8f8f"),
    ("#584a7d", "#6e6e6e"), ("#3e315f", "#4a4a4a"),
    ("#f5ecff", "#fafafa"),
]

def is_token_file(rel):
    return rel.endswith("tokens-shared.css") or rel.endswith("tokens-platform.css")

# One motion token set for chrome and newtab.
MOTION_TOKENS = [
    ("--fg-motion-fast", "80ms"),
    ("--fg-motion-base", "140ms"),
    ("--fg-motion-panel", "180ms"),
    ("--fg-ease", "ease"),
    ("--fg-press-down", "90ms"),
    ("--fg-press-up", "220ms"),
    ("--fg-press-ease", "cubic-bezier(0.2, 0, 0, 1)"),
    ("--fg-press-ease-down", "cubic-bezier(0.3, 0, 0.2, 1)"),
]


# Unlayered block appended to tokens-shared.css. Unlayered beats the token
# layers. Forced colors are excluded so high contrast keeps working.
GLOBAL_OVERRIDE_CSS = (
    "\n/* Varanis neutral theme. Applied to every theme. */\n"
    "@media not (forced-colors) {\n"
    "  :root,\n"
    "  :host(.anonymous-content-host) {\n"
    "    --fg-accent: AccentColor;\n"
    "    --fg-accent-text: AccentColorText;\n"
    + "".join(f"    {k}: {v};\n" for k, v in GRAY)
    + "    --background-color-information: light-dark(#e6e6e6, #333333);\n"
    + "    --text-color: light-dark(#171717, #fafafa);\n"
    + "    --text-color-disabled: light-dark(#9f9f9f, #777777);\n"
    + "    --text-color-deemphasized: light-dark(#5b5b5b, #b8b8b8);\n"
    + "    --fg-audio: light-dark(#5b5b5b, #b8b8b8);\n"
    + "    --text-color-accent-primary-selected: var(--fg-accent-text);\n"
    + "    --color-accent-primary: var(--fg-accent);\n"
    + "    --color-accent-primary-hover: color-mix(in srgb, black 12%, var(--fg-accent));\n"
    + "    --color-accent-primary-active: color-mix(in srgb, black 25%, var(--fg-accent));\n"
    + "    --color-accent-primary-selected: color-mix(in srgb, black 25%, var(--fg-accent));\n"
    + "    --color-accent-attention: var(--fg-accent);\n"
    + "    --button-text-color-primary: var(--fg-accent-text);\n"
    + "    --link-color: var(--fg-accent);\n"
    + "    --link-color-hover: color-mix(in srgb, black 12%, var(--fg-accent));\n"
    + "    --link-color-active: color-mix(in srgb, black 25%, var(--fg-accent));\n"
    + "    --button-text-color: light-dark(#171717, #fafafa);\n"
    + "    --input-text-background-color: light-dark(#ffffff, #333333);\n"
    + "    --input-text-color: light-dark(#171717, #fafafa);\n"
    + "    --toolbar-field-text-color: var(--text-color);\n"
    + "    --toolbarbutton-icon-fill: currentColor;\n"
    + "    --panel-background-color: light-dark(#ffffff, #2e2e2e);\n"
    + "    --panel-border-color: light-dark(#d9d9d9, #3d3d3d);\n"
    + "    --panel-text-color: light-dark(#171717, #fafafa);\n"
    # Motion. One set of timings and one curve for the whole browser. Anything
    # that animates reads these, so nothing drifts apart. The sidebar
    # animation reads them back out in JS, see SB_BOOTSTRAP_JS.
    + "".join(f"    {name}: {value};\n" for name, value in MOTION_TOKENS)
    + "    --toolbar-field-text-color-focus: light-dark(#171717, #fafafa);\n"
    # The system theme keeps these out of the override because the native
    # platform sets them. Pin them so both theme choices match.
    + "    --toolbar-text-color: light-dark(#171717, #fafafa);\n"
    + "    --button-background-color: var(--fg-bg-3);\n"
    + "    --button-background-color-ghost: transparent;\n"
    + "    --button-background-color-primary: var(--fg-accent);\n"
    + "    --toolbarbutton-icon-fill-attention: var(--fg-accent);\n"
    + "    --toolbarbutton-icon-fill-attention-text: var(--fg-accent-text);\n"
    + "    --background-color-canvas: var(--fg-bg);\n"
    + "    --background-color-box-info: color-mix(in srgb, currentColor 6%, transparent);\n"
    + "    --background-color-dimmed: var(--fg-bg-4);\n"
    + "    --background-color-dimmed-further: var(--fg-active);\n"
    + "    --background-color-list-item-hover: var(--fg-hover);\n"
    + "    --sidebar-background-color: var(--fg-bg);\n"
    + "    --sidebar-border-color: var(--fg-border);\n"
    + "    --sidebar-text-color: var(--fg-text);\n"
    + "    --table-header-text-color: var(--fg-text);\n"
    + "    --table-row-background-color-alternate: var(--fg-bg-2);\n"
    + "    --toolbox-background-color: var(--fg-tabbar);\n"
    + "    --toolbox-background-color-inactive: var(--fg-tabbar);\n"
    + "    --toolbox-text-color: light-dark(#171717, #fafafa);\n"
    + "    --toolbox-text-color-inactive: light-dark(#777777, #9f9f9f);\n"
    + "    --chrome-content-separator-color: var(--fg-border);\n"
    + "    --tabs-navbar-separator-color: var(--fg-border);\n"
    + "    --toolbarseparator-color: var(--fg-border);\n"
    + "    --theme-toolbar-separator: var(--fg-border);\n"
    + "    --panel-separator-color: var(--fg-separator);\n"
    + "    --toolbar-background-color: var(--fg-navbar);\n"
    + "    --toolbar-field-background-color-focus: var(--fg-bg-3);\n"
    + "    --button-background-color-hover: var(--fg-hover);\n"
    + "    --button-background-color-active: var(--fg-active);\n"
    + "    --button-background-color-ghost-hover: var(--fg-hover);\n"
    + "    --button-background-color-ghost-active: var(--fg-active);\n"
    + "    --button-background-color-selected: var(--fg-active);\n"
    + "    --toolbarbutton-background-color-hover: var(--fg-hover);\n"
    + "    --toolbarbutton-background-color-active: var(--fg-active);\n"
    + "    --button-background-color-toolbar-hover: var(--fg-hover);\n"
    + "    --button-background-color-toolbar-active: var(--fg-active);\n"
    # Urlbar result rows. Stock leaves selected on the same tone as the
    # plain row, so picking a result reads as no change at all. Map the
    # three states onto the same ramp the buttons use.
    + "    --urlbarview-background-color-hover: var(--fg-hover);\n"
    + "    --urlbarview-background-color-selected: var(--fg-active);\n"
    + "    --urlbarview-text-color-selected: var(--fg-text);\n"
    + "    --input-text-border: 1px solid light-dark(#c4c4c4, #4a4a4a);\n"
    + "    --input-text-border-color-disabled: transparent;\n"
    + "    --input-text-background-color-disabled: light-dark(#f2f2f2, #2e2e2e);\n"
    + "    --input-text-color-disabled: light-dark(#9f9f9f, #777777);\n"
    + "    --input-text-opacity-disabled: 1;\n"
    + "    --select-border: 1px solid light-dark(#c4c4c4, #4a4a4a);\n"
    + "    --select-border-color-hover: var(--fg-accent);\n"
    + "    --select-background-color-hover: var(--select-background-color);\n"
    + "    --select-text-color-hover: var(--select-text-color);\n"
    + "    --select-border-color-disabled: transparent;\n"
    + "    --select-background-color-disabled: light-dark(#f2f2f2, #2e2e2e);\n"
    + "    --select-text-color-disabled: light-dark(#9f9f9f, #777777);\n"
    + "    --select-opacity-disabled: 1;\n"
    + "    --card-border-color: var(--fg-border);\n"
    + "    --border-color: var(--fg-border);\n"
    + "    --border-color-interactive: light-dark(#b8b8b8, #4a4a4a);\n"
    + "    --border-color-deemphasized: light-dark(#d9d9d9, #3a3a3a);\n"
    + "    --box-shadow-level-1: none;\n"
    + "    --box-shadow-level-2: none;\n"
    + "    --box-shadow-level-3: none;\n"
    + "    --box-shadow-level-4: none;\n"
    + "    --card-box-shadow: none;\n"
    + "    --popup-box-shadow: none;\n"
    + "    --tab-box-shadow: none;\n"
    + "    --card-box-shadow-hover: none;\n"
    + "    --panel-box-shadow: none;\n"
    + "    --panel-list-box-shadow: none;\n"
    + "    --content-area-shadow: none;\n"
    + "    --logins-dialog-shadow: none;\n"
    + "    --pip-box-shadow-default: none;\n"
    + "    --pip-box-shadow-hover: none;\n"
    + "    --smartwindow-shadow: none;\n"
    + "    --in-content-page-background: var(--fg-bg);\n"
    + "    --in-content-page-color: var(--fg-text);\n"
    + "    --in-content-box-background: var(--fg-bg-3);\n"
    + "    --in-content-box-background-odd: var(--fg-bg-2);\n"
    + "    --in-content-box-border-color: var(--fg-border);\n"
    + "    --in-content-border-color: var(--fg-border);\n"
    + "    --in-content-text-color: var(--fg-text);\n"
    + "    --in-content-deemphasized-text: var(--fg-text-dim);\n"
    + "    --focus-outline-width: 1px;\n"
    + "    --focus-outline-offset: 1px;\n"
    + "    --fg-radius: 8px;\n"
    + "    --fg-tabs-width: 220px;\n"
    + "    --fg-tabs-margin: 4px;\n"
    + "    --fg-tabs-inset: 8px;\n"
    + "    --border-radius-xsmall: 8px;\n"
    + "    --border-radius-small: 8px;\n"
    + "    --border-radius-medium: 8px;\n"
    + "    --border-radius-large: 8px;\n"
    + "    --border-radius-xlarge: 8px;\n"
    + "    --border-radius-xxlarge: 8px;\n"
    + "    --panel-menuitem-border-radius: calc(8px - 4px);\n"
    + "    --panel-list-border-radius: 8px;\n"
    + "    --button-border-radius: 8px;\n"
    + "    --toolbarbutton-border-radius: 8px;\n"
    + "    --urlbar-border-radius: 8px;\n"
    + "    --urlbarview-border-radius: 8px;\n"
    + "    --urlbar-inner-border-radius: calc(8px - 4px);\n"
    + "    --card-border-radius: 8px;\n"
    + "    --tab-border-radius: 8px;\n"
    + "    accent-color: var(--fg-accent);\n"
    + "  }\n"
    # Menus follow the platform geometry and colors. The rest of the chrome
    # stays on the Varanis theme.
    + "  menupopup {\n"
    + "    --border-radius-xsmall: 2px;\n"
    + "    --panel-box-shadow: 0 0 var(--panel-box-shadow-margin) hsla(0, 0%, 0%, 0.2);\n"
    + "    --text-color-disabled: color-mix(in srgb, currentColor 40%, transparent);\n"
    + "    --text-color-deemphasized: color-mix(in srgb, currentColor 69%, transparent);\n"
    + "  }\n"
    + "  :root .toolbarbutton-1 {\n"
    + "    align-items: center !important;\n"
    + "  }\n"
    + "  :root .toolbarbutton-1 > .toolbarbutton-icon,\n"
    + "  :root .toolbarbutton-1 > .toolbarbutton-badge-stack {\n"
    + "    margin-block: auto !important;\n"
    + "  }\n"
    # Hover and selected fills fade in step on every button in the chrome.
    + "  :root :where(toolbarbutton, button) {\n"
    + "    transition:\n"
    + "      background-color var(--fg-motion-fast) var(--fg-ease),\n"
    + "      border-color var(--fg-motion-fast) var(--fg-ease);\n"
    + "  }\n"
    + "  :root .toolbarbutton-1 > :where(.toolbarbutton-icon, .toolbarbutton-text, .toolbarbutton-badge-stack) {\n"
    + "    transition:\n"
    + "      background-color var(--fg-motion-fast) var(--fg-ease),\n"
    + "      border-color var(--fg-motion-fast) var(--fg-ease);\n"
    + "  }\n"
    + "  :root #urlbar .searchmode-switcher {\n"
    + "    --button-border-radius: calc(var(--urlbar-border-radius) - 2px) !important;\n"
    + "    border-radius: calc(var(--urlbar-border-radius) - 2px) !important;\n"
    + "  }\n"
    + "  :root #urlbar :is([urlbar-slot], .urlbar-page-action) {\n"
    + "    border-radius: calc(var(--urlbar-border-radius) - 2px) !important;\n"
    + "  }\n"
    + "  @media (prefers-color-scheme: dark) {\n"
    + "    :root, :root #navigator-toolbox, :root toolbar, :root panel {\n"
    + "      color-scheme: dark !important;\n"
    + "    }\n"
    + "  }\n"
    + "  @media (prefers-color-scheme: light) {\n"
    + "    :root, :root #navigator-toolbox, :root toolbar, :root panel {\n"
    + "      color-scheme: light !important;\n"
    + "    }\n"
    + "  }\n"
    + "}\n"
)

# Single intended border on text fields, search fields and dropdowns.
# Focus swaps the border color. No extra ring.
WIDGET_CSS = """
/* Varanis single border inputs. */
#input:focus-visible {
  outline: none;
  border-color: var(--fg-accent);
}
.select-wrapper:has(:focus-visible) {
  outline: none;
  border-color: var(--fg-accent);
}
"""

# Opaque newtab dialog. Accent Add button, neutral Cancel button.
NEWTAB_DIALOG_CSS = """
/* Varanis newtab dialog. */
.edit-topsites-wrapper .modal {
  background-color: light-dark(#ffffff, #2e2e2e);
  color: light-dark(#171717, #fafafa);
}
.actions button.cancel {
  background-color: var(--fg-bg-3);
  border-color: var(--fg-border);
  color: var(--fg-text);
}
.actions button.cancel:hover {
  background-color: var(--fg-hover);
  border-color: var(--fg-border);
  box-shadow: none;
}
.actions button.cancel:active {
  background-color: var(--fg-active);
}
.actions button.done {
  background-color: var(--color-accent-primary);
  border-color: var(--color-accent-primary);
  color: var(--fg-accent-text);
}
.actions button.done:hover {
  background-color: var(--color-accent-primary-hover);
  border-color: var(--color-accent-primary-hover);
  box-shadow: none;
}
.actions button.done:active {
  background-color: var(--color-accent-primary-active);
  border-color: var(--color-accent-primary-active);
}
.topsite-form input[type="text"],
.topsite-form input[type="url"] {
  outline: none;
}
.topsite-form input[type="text"]:focus-visible,
.topsite-form input[type="url"]:focus-visible {
  outline: none;
  border-color: var(--fg-accent);
}

/* Varanis newtab dialog transitions.
 *
 * Opening: the dialog is a real <dialog> opened with showModal() and React
 * mounts it in the same pass, so @starting-style covers the entry. The
 * allow-discrete parts keep it in the top layer while it fades, otherwise it
 * blinks out on the first frame.
 *
 * Closing: React unmounts the node the instant the state clears, so the bundle
 * is patched to hold that state back for one transition length and to put
 * .fg-closing on the dialog first. That is what this second half animates.
 */
@media not (prefers-reduced-motion: reduce) {
  .modalOverlayOuter {
    opacity: 0;
    transition:
      opacity var(--fg-motion-base) var(--fg-ease),
      overlay var(--fg-motion-base) allow-discrete,
      display var(--fg-motion-base) allow-discrete;
  }
  .modalOverlayOuter[open] {
    opacity: 1;
  }
  .modalOverlayOuter::backdrop {
    transition: background-color var(--fg-motion-base) var(--fg-ease);
  }
  .edit-topsites-wrapper .modal,
  .edit-search-shortcuts .modal {
    opacity: 0;
    scale: 0.98;
    transition:
      opacity var(--fg-motion-base) var(--fg-ease),
      scale var(--fg-motion-base) var(--fg-ease);
  }
  .modalOverlayOuter[open] .modal {
    opacity: 1;
    scale: 1;
  }
  .modalOverlayOuter.fg-closing {
    opacity: 0;
    pointer-events: none;
  }
  .modalOverlayOuter.fg-closing::backdrop {
    background-color: transparent;
  }
  .modalOverlayOuter.fg-closing .modal {
    opacity: 0;
    scale: 0.98;
  }
}
@starting-style {
  .modalOverlayOuter[open] {
    opacity: 0;
  }
  .modalOverlayOuter[open] .modal {
    opacity: 0;
    scale: 0.98;
  }
}
"""

TOKENS_SHARED = "chrome/toolkit/skin/classic/global/design-system/tokens-shared.css"
# Last stylesheet in the global import chain, so appends here win the cascade.
GLOBAL_SHARED = "chrome/toolkit/skin/classic/global/global-shared.css"
MAIN_EDITS = {
    # App window desktop entries get a window class so the taskbar matches
    # the Varanis entry and icon.
    "moz-src/browser/components/shell/ShellService.sys.mjs": [
        ("""  async createLinuxDesktopEntry(
    appId,
    title,
    argv,
    iconPath,
    { window = null } = {}
  ) {
""",
         """  async createLinuxDesktopEntry(
    appId,
    title,
    argv,
    iconPath,
    { window = null, startupWMClass = null } = {}
  ) {
"""),
        ("""    ini.setString("Desktop Entry", "Icon", iconPath);
""",
         """    ini.setString("Desktop Entry", "Icon", iconPath);
    // Varanis web apps are taskbar windows, not application menu entries.
    // NoDisplay keeps them out of menus and menu indexes. Categories keeps
    // menu implementations from placing the hidden entry in Lost and Found.
    ini.setString("Desktop Entry", "NoDisplay", "true");
    ini.setString("Desktop Entry", "Categories", "Network;WebBrowser;");
    if (startupWMClass) {
      ini.setString("Desktop Entry", "StartupWMClass", startupWMClass);
    }
"""),
    ],
    # Always draw chrome ourselves instead of handing it to the native
    # platform theme. Without this the system theme skips the CSS that
    # colours the toolbox, urlbar and fields, so it renders differently
    # from the built in light and dark themes.
    "modules/LightweightThemeConsumer.sys.mjs": [
        ("    this._doc.forceNonNativeTheme = !!builtinThemeConfig?.nonNative;",
         "    this._doc.forceNonNativeTheme = true;"),
        # Private windows always use the Varanis private theme, whatever
        # browser theme or system color scheme is selected.
        ("""    } else if (
      shouldMakePrivateWindowDark &&
      this.BROWSER_NOVA_ENABLED &&
      DEFAULT_THEME_ID === themeId
    ) {
      // When in a private window, with nova enabled and the default theme active,
      // substitute the built-in private-window theme.
      // Other themes (including built-ins like light, dark, alpenglow) are unchanged.
      if (manager.privateThemeData) {""",
         """    } else if (this._isPrivateWindow && this.BROWSER_NOVA_ENABLED) {
      // Private windows always use the built-in private-window theme.
      if (manager.privateThemeData) {"""),
        ("""      if (!supportsDarkTheme) {
        return false;
      }

      if (this.darkThemeMediaQuery?.matches) {""",
         """      if (isPrivateThemeActive) {
        return true;
      }

      if (!supportsDarkTheme) {
        return false;
      }

      if (this.darkThemeMediaQuery?.matches) {"""),
    ],
    # Sidebar strip shows on a fresh profile. Stock hides it whenever
    # vertical tabs are off, which is our case.
    "moz-src/browser/components/sidebar/SidebarState.sys.mjs": [
        ("const DEFAULT_LAUNCHER_VISIBLE = false;",
         "const DEFAULT_LAUNCHER_VISIBLE = true;"),
        # The launcher stays collapsed in hide-sidebar mode: the tabs live in
        # their own column now, so there is nothing to expand for.
        ("""      case "hide-sidebar":
        if (lazy.verticalTabsEnabled) {
          forceExpandValue = visible;
        }
        this.launcherVisible = visible;
        break;""",
         """      case "hide-sidebar":
        forceExpandValue = false;
        this.launcherVisible = visible;
        break;"""),
        # The tab strip is still marked expanded while vertical tabs are on,
        # or it renders icons only. The launcher above never expands, so this
        # is the only place the attribute comes from outside hover mode.
        ("""    tabContainer.toggleAttribute("expanded", expanded);""",
         """    tabContainer.toggleAttribute(
      "expanded",
      expanded ||
        (lazy.verticalTabsEnabled && this.revampVisibility === "hide-sidebar")
    );"""),
        # Same for startup: the launcher starts collapsed, the tabs do not
        # need it expanded for it.
        ("""    } else {
      if (lazy.verticalTabsEnabled) {
        this.#props.launcherExpanded = true;
      }
      this.launcherVisible = showLauncher;
    }""",
         """    } else {
      this.launcherVisible = showLauncher;
    }"""),
    ],
    # Stock flips the visibility pref to "always-show" as soon as vertical tabs
    # are on, and does it on every startup through this one function. That is
    # what turns the toolbar button into an expand/collapse toggle and lets the
    # strip widen. Varanis keeps the hide/show layout in both orientations, so
    # pin the pref here and the rest of stock follows.
    "moz-src/browser/components/sidebar/SidebarManager.sys.mjs": [
        ("""  handleVerticalTabsPrefChange(isEnabled, resetVisibility = true) {
    if (!isEnabled) {
      const currentVisibility = Services.prefs.getStringPref(
        VISIBILITY_SETTING_PREF,
        "always-show"
      );
      if (currentVisibility == "expand-on-hover") {
        this.#savedVisibility = currentVisibility;
      }
      Services.prefs.setStringPref(VISIBILITY_SETTING_PREF, "hide-sidebar");
    } else if (resetVisibility) {
      if (this.#savedVisibility) {
        Services.prefs.setStringPref(
          VISIBILITY_SETTING_PREF,
          this.#savedVisibility
        );
        this.#savedVisibility = null;
      } else {
        Services.prefs.setStringPref(VISIBILITY_SETTING_PREF, "always-show");
      }
    }
  }""",
         """  handleVerticalTabsPrefChange(isEnabled, resetVisibility = true) {
    Services.prefs.setStringPref(VISIBILITY_SETTING_PREF, "hide-sidebar");
  }"""),
    ],
    # Platform token values are covered by the appended block above.
    # Only files without token coverage get direct edits here.
    "chrome/toolkit/skin/classic/global/pictureinpicture/player.css": [
        ("#0060df", "var(--fg-accent)"),
        ("#00ddff", "var(--fg-accent)"),
    ],
    "chrome/toolkit/skin/classic/global/media/videocontrols.css": [
        ("#00ddff", "var(--fg-accent)"),
    ],
    "chrome/toolkit/skin/classic/global/media/pipToggle.css": [
        ("#0060df", "var(--fg-accent)"),
    ],
    "chrome/pdfjs/content/web/viewer.css": [
        ("#0060df", "var(--fg-accent)"), ("#0250bb", "var(--fg-accent)"),
    ],
    "localization/en-US/toolkit/branding/brandings.ftl": [
        ("-firefox-home-brand-name = Firefox Home",
         "-firefox-home-brand-name = Varanis Home"),
    ],
    # Display name only. The compiled app name stays Firefox for the user agent.
    "modules/Troubleshoot.sys.mjs": [
        ("      name: Services.appinfo.name,",
         '      name: "Varanis",'),
    ],
    "chrome/en-US/locale/en-US/global/appstrings.properties": [
        ("Firefox", "Varanis"),
    ],
    "localization/en-US/toolkit/about/aboutAddons.ftl": [
        ("a selection Firefox <a",
         "a selection Varanis <a"),
        (".title = Firefox only recommends extensions",
         ".title = Varanis only recommends extensions"),
    ],
    # Default toolbar layout. Nav bar order and no Firefox View in the tab bar.
    "moz-src/browser/components/customizableui/CustomizableUI.sys.mjs": [
        ('''    // Add firefox-view if not present
    if (currentVersion < 18) {
      let tabstripPlacements =
        gSavedState.placements[CustomizableUI.AREA_TABSTRIP];
      if (
        tabstripPlacements &&
        !tabstripPlacements.includes("firefox-view-button")
      ) {
        tabstripPlacements.unshift("firefox-view-button");
      }
    }''',
         '''    // Varanis does not auto add the Firefox View button.'''),
        ('''      "back-button",
      "forward-button",
      "stop-reload-button",
      Services.policies.isAllowed("removeHomeButtonByDefault")
        ? null
        : "home-button",''',
         '''      "back-button",
      "stop-reload-button",
      "forward-button",
      "home-button",'''),
        ('''        defaultPlacements: [
          "firefox-view-button",
          "tabbrowser-tabs",
          "new-tab-button",
          "alltabs-button",
        ],''',
         '''        defaultPlacements: [
          "tabbrowser-tabs",
          "new-tab-button",
        ],'''),
        ('''        verticalTabsDefaultPlacements: [
          "firefox-view-button",
          "alltabs-button",
        ],''',
         '''        verticalTabsDefaultPlacements: [
          "firefox-view-button",
        ],'''),
        ('''      lazy.ippEnabled ? "ipprotection-button" : null,
      "fxa-toolbar-menu-button",
      lazy.resetPBMToolbarButtonEnabled ? "reset-pbm-toolbar-button" : null,''',
         '''      lazy.ippEnabled ? "ipprotection-button" : null,
      lazy.resetPBMToolbarButtonEnabled ? "reset-pbm-toolbar-button" : null,'''),
        ('''    // Add the FxA toolbar menu as the right most button item
    if (currentVersion < 16) {
      let navbarPlacements = gSavedState.placements[CustomizableUI.AREA_NAVBAR];
      // Place the menu item as the first item to the left of the hamburger menu
      if (navbarPlacements) {
        navbarPlacements.push("fxa-toolbar-menu-button");
      }
    }''',
         '''    // Varanis does not auto add the account button.'''),
        ('''      let index = navbarPlacements.indexOf("fxa-toolbar-menu-button");
      navbarPlacements.splice(index, 0, "ipprotection-button");''',
         '''      navbarPlacements.push("ipprotection-button");'''),
        ('''    Services.prefs.clearUserPref(kPrefSidebarPositionStartEnabled);
    gDefaultTheme.enable();
    gNewElementCount = 0;''',
         '''    Services.prefs.clearUserPref(kPrefSidebarPositionStartEnabled);
    // Varanis keeps the current theme on reset.
    gNewElementCount = 0;'''),
        ('''    this.registerArea(
      CustomizableUI.AREA_BOOKMARKS,
      {
        type: CustomizableUI.TYPE_TOOLBAR,
        defaultPlacements: ["personal-bookmarks"],
        defaultCollapsed: "newtab",
      },
      true
    );''',
         '''    this.registerArea(
      CustomizableUI.AREA_BOOKMARKS,
      {
        type: CustomizableUI.TYPE_TOOLBAR,
        defaultPlacements: ["personal-bookmarks"],
        defaultCollapsed: "never",
      },
      true
    );'''),
    ],
}

# New tab explicit hex values that are not palette tokens.
NEWTAB_TOKEN_PAIRS = [
    ("--button-text-color-primary: light-dark(var(--color-white), var(--color-gray-70));",
     "--button-text-color-primary: var(--fg-accent-text);"),
    ("#FCFBFF", "#fafafa"), ("#EFEDF2", "#f2f2f2"), ("#E3E2E7", "#e6e6e6"),
    ("#D6D5DA", "#d9d9d9"), ("#C7C6CB", "#cccccc"), ("#B7B6BA", "#b8b8b8"),
    ("#A6A4A9", "#a6a6a6"), ("#949297", "#949494"), ("#817F84", "#828282"),
    ("#67666A", "#6e6e6e"), ("#515054", "#5a5a5a"), ("#3F3E42", "#4a4a4a"),
    ("#312F33", "#434343"), ("#252428", "#3d3d3d"), ("#1D1B1F", "#333333"),
    ("#171519", "#2e2e2e"), ("#131215", "#262626"), ("#121114", "#1f1f1f"),
    ("rgba(66, 65, 77, 85%)", "#2c2c2c"),
    ("rgba(66, 65, 77, 0.85)", "#2c2c2c"),
    ("--newtab-background-color-secondary: #42414d;",
     "--newtab-background-color-secondary: #2e2e2e;"),
    ("#F0F0F4", "#f2f2f2"), ("#E0E0E6", "#e6e6e6"), ("#52525E", "#454545"),
    ("#CFCFD8", "#d9d9d9"), ("#5B5B66", "#555555"),
    ("--newtab-overlay-color: color-mix(in srgb, var(--newtab-background-color) 85%, transparent);",
     "--newtab-overlay-color: var(--newtab-background-color);"),
]

# Nova file only. The classic copy inherits box from the toolkit.
NEWTAB_NOVA_ONLY = [
    ("--background-color-box: light-dark(var(--color-white), var(--color-gray-70));",
     "--background-color-box: light-dark(#ffffff, #2e2e2e);"),
]

# Newtab palette. Accent from the system, violet neutralized. One block
# covers toggles, selects, buttons and cards.
NEWTAB_ACCENT = [
    ("--color-accent-primary", "var(--fg-accent)"),
    ("--color-accent-primary-hover", "color-mix(in srgb, black 12%, var(--fg-accent))"),
    ("--color-accent-primary-active", "color-mix(in srgb, black 25%, var(--fg-accent))"),
    ("--color-accent-primary-selected", "color-mix(in srgb, black 25%, var(--fg-accent))"),
    ("--color-accent-attention", "var(--fg-accent)"),
]
NEWTAB_PALETTE_EXTRA = """  --button-background-color-hover: var(--fg-hover);
  --button-background-color-active: var(--fg-active);
  --newtab-button-static-hover-background: var(--fg-hover);
  --newtab-button-static-active-background: var(--fg-active);
  --newtab-element-hover-color: var(--fg-hover);
  --newtab-element-active-color: var(--fg-active);
  --newtab-element-secondary-hover-color: var(--fg-hover);
  --newtab-element-secondary-active-color: var(--fg-active);
  --newtab-primary-element-hover-color: var(--color-accent-primary-hover);
  --newtab-primary-element-active-color: var(--color-accent-primary-active);
  --fg-hover-brightness: 0.85;
  --fg-search-min: 300px;
  --fg-search-max: 720px;
  --fg-search-gap: 24px;
  --fg-radius: 8px;
  --border-radius-small: 8px;
  --border-radius-medium: 8px;
  --border-radius-large: 8px;
  --panel-border-radius: 8px;
  --panel-menuitem-border-radius: calc(8px - 4px);
  --button-border-radius: 8px;
  --card-border-radius: 8px;
  --box-shadow-level-1: none;
  --box-shadow-level-2: none;
  --box-shadow-level-3: none;
  --box-shadow-level-4: none;
  --card-box-shadow: none;
  --card-box-shadow-hover: none;
  --popup-box-shadow: none;
  --panel-box-shadow: none;
  --text-color: var(--fg-text);
  --icon-color: var(--fg-text);
  --newtab-background-card: var(--fg-bg-3);
  --fg-accent: AccentColor;
  --fg-accent-text: AccentColorText;
"""
NEWTAB_PALETTE_CSS = (
    "\n/* Varanis neutral palette for newtab. Generated from GRAY above. */\n"
    ":root, :root.nova-tokens, .nova-tokens {\n"
    + "".join(
        f"  {name}: {value};\n"
        for name, value in NEWTAB_ACCENT
        + [
            pair
            for pair in GRAY
            if pair[0].startswith("--color-violet") or pair[0].startswith("--fg-")
        ]
    )
    + NEWTAB_PALETTE_EXTRA
    + "}\n"
)


# Solid accent for newtab action buttons. Appended to both newtab files.
NEWTAB_BUTTONS_CSS = (
    "\n/* Motion tokens. Same names and values as the chrome theme. */\n"
    ":root {\n"
    + "".join(f"  {name}: {value};\n" for name, value in MOTION_TOKENS)
    + "  --fg-fade-label: 120ms;\n}\n"
    + """/* Varanis newtab action buttons. Darker neutral fill in dark mode. */
.personalize-button,
.lightWallpaper .personalize-button,
.darkWallpaper .personalize-button {
  background-color: var(--fg-bg-3) !important;
  color: var(--fg-text) !important;
  fill: currentColor;
  border: 0;
  transition: background-color var(--fg-motion-fast) var(--fg-ease);
}
.personalize-button:hover {
  background-color: var(--fg-hover) !important;
  color: var(--fg-text) !important;
}
.personalize-button:active,
.personalize-button:focus-visible,
.personalize-button:focus-within {
  background-color: var(--fg-active) !important;
  color: var(--fg-text) !important;
}
.personalize-button:focus-visible {
  outline: 1px solid var(--fg-accent) !important;
  outline-offset: 1px;
}
.personalize-button > label,
.personalize-button > div {
  color: var(--fg-text) !important;
  fill: currentColor;
}
/* Nova wraps the customize button in moz-button, so the fill lives in a
 * shadow part. Stock sets --button-background-color to transparent and the
 * button disappears over a wallpaper. The part is centered and fixed to the
 * same height in both states, so only the label width changes. */
.open-customization-button::part(button) {
  background-color: var(--fg-bg-3) !important;
  color: var(--fg-text) !important;
  fill: currentColor;
  border: 0;
  align-items: center;
  justify-content: center;
  padding: 0 var(--space-small) !important;
}
.open-customization-button::part(moz-button-label) {
  color: var(--fg-text) !important;
}
.open-customization-button:hover::part(button) {
  background-color: var(--fg-hover) !important;
}
.open-customization-button:active::part(button),
.open-customization-button:focus-visible::part(button),
.open-customization-button:focus-within::part(button) {
  background-color: var(--fg-active) !important;
}
.open-customization-button:focus-visible::part(button) {
  outline: 1px solid var(--fg-accent) !important;
  outline-offset: 1px;
}
/* Flat buttons keep a background hover. Stock drew a box-shadow ring, which
 * this theme removes. Primary actions keep their accent hover. */
.button,
.actions button {
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}
.button:hover:not(.dismiss, .done, .primary),
.button:focus-visible:not(.dismiss, .done, .primary),
.actions button:hover:not(.dismiss, .done, .primary),
.actions button:focus-visible:not(.dismiss, .done, .primary) {
  background-color: var(--fg-hover) !important;
  box-shadow: none !important;
}
.button:active:not(.dismiss, .done, .primary),
.actions button:active:not(.dismiss, .done, .primary) {
  background-color: var(--fg-active) !important;
}
/* One press curve for every button icon. The press is quick and the release
 * is slower, so a short click still plays the full scale down and back. */
@media (prefers-reduced-motion: no-preference) {
  .personalize-button > label {
    transition:
      opacity var(--fg-fade-label) var(--fg-press-ease),
      margin var(--fg-press-up) var(--fg-press-ease),
      max-width var(--fg-press-up) var(--fg-press-ease);
  }
  .personalize-button > div > img,
  .fg-wallpaper-remove::before {
    transition: transform var(--fg-press-up) var(--fg-press-ease);
  }
  .personalize-button:active > div > img,
  .fg-wallpaper-remove:active::before {
    transform: scale(0.9);
    transition-duration: var(--fg-press-down);
    transition-timing-function: var(--fg-press-ease-down);
  }
  .open-customization-button::part(button) {
    transition:
      max-width var(--fg-press-up) var(--fg-press-ease),
      gap var(--fg-press-up) var(--fg-press-ease),
      background-color var(--fg-motion-fast) var(--fg-ease);
  }
  .open-customization-button::part(moz-button-label) {
    transition:
      opacity var(--fg-fade-label) var(--fg-press-ease),
      max-width var(--fg-press-up) var(--fg-press-ease);
  }
  .wallpaper-input.theme-custom-wallpaper::after {
    transition: transform var(--fg-press-up) var(--fg-press-ease);
  }
  .wallpaper-input.theme-custom-wallpaper:active::after {
    transform: translate(-50%, -50%) scale(0.85);
    transition-duration: var(--fg-press-down);
    transition-timing-function: var(--fg-press-ease-down);
  }
}
/* Image tiles tint on hover. Stock darkened them hard, and the empty add
 * tile had no background change at all. */
.wallpaper-input {
  transition:
    filter var(--fg-motion-fast) var(--fg-ease),
    background-color var(--fg-motion-fast) var(--fg-ease);
}
.wallpaper-input:hover {
  filter: brightness(var(--fg-hover-brightness));
}
.wallpaper-input.theme-custom-wallpaper:hover {
  background-color: var(--fg-hover);
}
.wallpapers-reset {
  transition: background-color var(--fg-motion-fast) var(--fg-ease);
}
.wallpapers-reset:hover {
  background-color: var(--fg-hover);
  border-radius: var(--border-radius-small);
}
.top-site-outer .context-menu-button {
  transition: background-color var(--fg-motion-fast) var(--fg-ease);
}
.top-site-outer .context-menu-button:hover {
  background-color: var(--fg-active) !important;
  fill: var(--fg-text);
  color: var(--fg-text);
}
.top-site-outer .context-menu-button:hover:active {
  background-color: var(--fg-active) !important;
}
.top-site-outer .icon-pin-small {
  display: none !important;
}
"""
)


BROWSER_EDITS = {
    "chrome/browser/content/browser/tabbrowser/opentabs-splitview.mjs": [
        ("""  connectedCallback() {
    super.connectedCallback();
    this.addListeners(true);
    this.currentWindow.addEventListener("TabSelect", this);
  }""",
         """  connectedCallback() {
    super.connectedCallback();
    this.ownerDocument.documentElement.toggleAttribute(
      "varanis-private",
      lazy.PrivateBrowsingUtils.isWindowPrivate(this.currentWindow)
    );
    this.addListeners(true);
    this.currentWindow.addEventListener("TabSelect", this);
  }"""),
    ],
    "modules/OpenTabsController.sys.mjs": [
        ("""  getTabListItems(tabs, isRecentBrowsing) {""",
         """  #getIcon(tab) {
    const icon = tab.getAttribute("image") || "";
    if (!icon.startsWith("moz-remote-image://")) {
      return icon;
    }
    try {
      return new URL(icon).searchParams.get("url") || "";
    } catch (e) {
      return "";
    }
  }

  getTabListItems(tabs, isRecentBrowsing) {"""),
        ("""        icon: tab.getAttribute("image"),""",
         """        icon: this.#getIcon(tab),"""),
    ],
    "modules/FaviconLoader.sys.mjs": [
        ("const PREFERRED_WIDTH = 16;", "const PREFERRED_WIDTH = 18;"),
    ],
    "chrome/browser/content/browser/browser-fullScreenAndPointerLock.js": [
        ("""      this._mouseTargetRect = {
        top: rect.top + 50,
        bottom: rect.bottom,
        left: rect.left,
        right: rect.right,
      };
""",
         """      this._mouseTargetRect = {
        top: rect.top + gNavToolbox.getBoundingClientRect().height,
        bottom: rect.bottom,
        left: rect.left,
        right: rect.right,
      };
"""),
        ("""  showNavToolbox(trackMouse = true) {
    if (BrowserHandler.kiosk) {
      return;
    }
    this.fullScreenToggler.hidden = true;
    gNavToolbox.removeAttribute("fullscreenShouldAnimate");
    gNavToolbox.style.marginTop = "";
""",
         """  showNavToolbox(trackMouse = true) {
    if (BrowserHandler.kiosk) {
      return;
    }
    if (
      trackMouse &&
      document.documentElement.hasAttribute("inDOMFullscreen")
    ) {
      return;
    }
    if (
      !trackMouse &&
      document.documentElement.hasAttribute("inFullscreen") &&
      !document.documentElement.hasAttribute("inDOMFullscreen")
    ) {
      return;
    }
    this.fullScreenToggler.hidden = true;
    gNavToolbox.removeAttribute("fullscreenShouldAnimate");
    gNavToolbox.removeAttribute("fg-navbar-hidden");
    gNavToolbox.style.marginTop = "";
"""),
        ("""  hideNavToolbox(aAnimate = false) {
    if (this._isChromeCollapsed) {
      return;
    }
    if (!Services.prefs.getBoolPref("browser.fullscreen.autohide")) {
      return;
    }
""",
         """  hideNavToolbox(aAnimate = false) {
    if (this._isChromeCollapsed) {
      return;
    }
"""),
        ("""    if (
      aAnimate &&
      window.matchMedia("(prefers-reduced-motion: no-preference)").matches &&
      !BrowserHandler.kiosk
    ) {
      gNavToolbox.setAttribute("fullscreenShouldAnimate", true);
    }

    gNavToolbox.style.marginTop =
      -gNavToolbox.getBoundingClientRect().height + "px";
""",
         """    gNavToolbox.removeAttribute("fullscreenShouldAnimate");
    gNavToolbox.style.marginTop = "";
    document.documentElement.style.setProperty(
      "--fg-fullscreen-toolbox-height",
      `${gNavToolbox.getBoundingClientRect().height}px`
    );
    gNavToolbox.setAttribute("fg-navbar-hidden", "");
"""),
    ],
    # App windows. Taskbar Tabs is stock and works on Linux. Varanis enables
    # it, brands the desktop entry, and adds compact chrome.
    "modules/taskbartabs/TaskbarTabsChrome.sys.mjs": [
        ("""    // Add a button to control muting/unmuting
    initAudioButton(aWindow);
  },
};
""",
         """    // Add a button to control muting/unmuting
    initAudioButton(aWindow);

    // Varanis compact app window. Keep the identity chip and hide the URL
    // text until the user opens the location bar.
    document.documentElement.setAttribute("varanis-compact-app", "true");
    initCompactAddressBar(aWindow);

    // App windows read as back, reload, forward. Some taskbar windows omit
    // the stock stop-reload item, so create a reload button when it is
    // missing and keep the three controls in one group.
    const back = document.getElementById("back-button");
    const forward = document.getElementById("forward-button");
    if (back && forward) {
      let reload = document.getElementById("stop-reload-button");
      if (!reload) {
        reload = document.createXULElement("toolbaritem");
        reload.id = "stop-reload-button";
        reload.className = "chromeclass-toolbar-additional";
        reload.setAttribute("data-l10n-id", "toolbar-button-stop-reload");
        reload.setAttribute("removable", "true");
        reload.setAttribute("overflows", "false");
        const button = document.createXULElement("toolbarbutton");
        button.id = "reload-button";
        button.className = "toolbarbutton-1";
        button.setAttribute("data-l10n-id", "toolbar-button-reload");
        button.setAttribute("command", "Browser:ReloadOrDuplicate");
        button.setAttribute("tooltip", "dynamic-shortcut-tooltip");
        reload.append(button);
      }
      back.after(reload, forward);
    }

    // The tab strip is hidden. A spacer keeps the right controls at the edge
    // without a page title in the toolbar.
    const urlbar = document.getElementById("urlbar-container");
    if (urlbar && !document.getElementById("varanis-app-toolbar-space")) {
      const spacer = document.createXULElement("spacer");
      spacer.id = "varanis-app-toolbar-space";
      spacer.setAttribute("flex", "1");
      urlbar.after(spacer);
    }
  },
};
"""),
        ("""function initCornerIcon(aWindow) {
""",
         """function initCompactAddressBar(aWindow) {
  const document = aWindow.document;
  const root = document.documentElement;
  const urlbar = aWindow.gURLBar;
  const reveal = () => root.setAttribute("varanis-urlbar", "open");
  const collapse = () => {
    if (urlbar.view.isOpen) {
      return;
    }
    if (document.getElementById("identity-popup")?.state === "open") {
      return;
    }
    root.removeAttribute("varanis-urlbar");
  };
  const scheduleCollapse = () => aWindow.setTimeout(collapse, 0);

  aWindow.addEventListener(
    "command",
    event => {
      if (event.target.id === "Browser:OpenLocation") {
        reveal();
      }
    },
    true
  );
  urlbar.addEventListener("blur", scheduleCollapse, true);
  urlbar.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      scheduleCollapse();
    }
  });
  const notifications = document.getElementById("notification-popup");
  notifications?.addEventListener("popupshowing", reveal);
}

function initCornerIcon(aWindow) {
"""),
    ],
    "modules/taskbartabs/TaskbarTabsUtils.sys.mjs": [
        ('return `${lazy.ShellService.getGlibPrgname()}.webapp-${aTaskbarTabId}`;',
         "return `varanis.webapp-${aTaskbarTabId}`;"),
    ],
    "modules/taskbartabs/TaskbarTabsPin.sys.mjs": [
        ("""    await lazy.ShellService.createLinuxDesktopEntry(
      appId,
      aTaskbarTab.name,
      args,
      aFileIcon.path,
      { window: aWindow }
    );
""",
         """    await lazy.ShellService.createLinuxDesktopEntry(
      appId,
      aTaskbarTab.name,
      args,
      aFileIcon.path,
      { window: aWindow, startupWMClass: appId }
    );
"""),
    ],
    # The data promise sits in the existing Startup group.
    "chrome/browser/content/browser/preferences/main.js": [
        ("""      {
        id: "alwaysCheckDefault",
        l10nId: "always-check-default",
      },
    ],
  };
}
""",
         """      {
        id: "alwaysCheckDefault",
        l10nId: "always-check-default",
      },
      {
        id: "varanisDataKept",
        control: "moz-message-bar",
        controlAttrs: {
          role: "status",
        },
        l10nId: "varanis-data-kept",
      },
    ],
  };
}
"""),
        ("""SettingGroupManager.registerGroups({
  defaultBrowser: createDefaultBrowserConfig(),
""",
         """Preferences.addSetting({ id: "varanisDataKept" });

SettingGroupManager.registerGroups({
  defaultBrowser: createDefaultBrowserConfig(),
"""),
    ],
    # The save panel lists Bookmarks and Shortcuts only. New folders live
    # under Bookmarks, never under Shortcuts.
    "chrome/browser/content/browser/places/editBookmark.js": [
        ("""    // Update folder-tree selection
    var folderTreeRow = this._element("folderTreeRow");
    if (!folderTreeRow.hidden) {
      var selectedNode = this._folderTree.selectedNode;
      if (
        !selectedNode ||
        PlacesUtils.getConcreteItemGuid(selectedNode) != containerGuid
      ) {
        this._folderTree.selectItems([containerGuid]);
      }
    }
""",
         """    // Update folder-tree selection. Bookmarks is the tree root, so it has
    // no row to select; the tree already lists its subfolders.
    var folderTreeRow = this._element("folderTreeRow");
    if (!folderTreeRow.hidden) {
      var selectedNode = this._folderTree.selectedNode;
      if (
        containerGuid !==
          Services.prefs.getStringPref("varanis.bookmarks.folder", "") &&
        (!selectedNode ||
          PlacesUtils.getConcreteItemGuid(selectedNode) != containerGuid)
      ) {
        this._folderTree.selectItems([containerGuid]);
      }
    }
"""),
        ("""  // Check if the pane is initialized to show only read-only fields.
  get readOnly() {
""",
         """  // Check if the pane is initialized to show only read-only fields.
  get readOnly() {
    const guid = this._paneInfo?.itemGuid;
    if (
      guid &&
      (guid ===
        Services.prefs.getStringPref("varanis.bookmarks.folder", "") ||
        guid ===
          Services.prefs.getStringPref("varanis.bookmarks.shortcuts", ""))
    ) {
      return true;
    }
"""),
        ("""  async _initFolderMenuList(aSelectedFolderGuid) {
    // clean up first
    var menupopup = this._folderMenuList.menupopup;
""",
         """  async _initFolderMenuList(aSelectedFolderGuid) {
    const varanisBookmarks = Services.prefs.getStringPref(
      "varanis.bookmarks.folder",
      ""
    );
    const varanisShortcuts = Services.prefs.getStringPref(
      "varanis.bookmarks.shortcuts",
      ""
    );
    if (
      varanisBookmarks &&
      [
        PlacesUtils.bookmarks.toolbarGuid,
        PlacesUtils.bookmarks.menuGuid,
        PlacesUtils.bookmarks.unfiledGuid,
        PlacesUtils.bookmarks.mobileGuid,
      ].includes(aSelectedFolderGuid)
    ) {
      aSelectedFolderGuid = varanisBookmarks;
    }
    // clean up first
    var menupopup = this._folderMenuList.menupopup;
""")
        ,
        ("""    // Build the static list
    if (!this._staticFoldersListBuilt) {
      mobileItem.label = PlacesUtils.getString("MobileBookmarksFolderTitle");
      mobileItem.folderGuid = PlacesUtils.bookmarks.mobileGuid;
      let unfiledItem = this._element("unfiledRootItem");
      unfiledItem.label = PlacesUtils.getString("OtherBookmarksFolderTitle");
      unfiledItem.folderGuid = PlacesUtils.bookmarks.unfiledGuid;
      let bmMenuItem = this._element("bmRootItem");
      bmMenuItem.label = PlacesUtils.getString("BookmarksMenuFolderTitle");
      bmMenuItem.folderGuid = PlacesUtils.bookmarks.menuGuid;
      let toolbarItem = this._element("toolbarFolderItem");
      toolbarItem.label = PlacesUtils.getString("BookmarksToolbarFolderTitle");
      toolbarItem.folderGuid = PlacesUtils.bookmarks.toolbarGuid;
      this._staticFoldersListBuilt = true;
    }
""",
         """    // Build the static list
    if (!this._staticFoldersListBuilt) {
      mobileItem.hidden = true;
      let unfiledItem = this._element("unfiledRootItem");
      unfiledItem.label = "Bookmarks";
      unfiledItem.folderGuid =
        varanisBookmarks || PlacesUtils.bookmarks.unfiledGuid;
      let bmMenuItem = this._element("bmRootItem");
      bmMenuItem.label = "Shortcuts";
      bmMenuItem.folderGuid =
        varanisShortcuts || PlacesUtils.bookmarks.menuGuid;
      let toolbarItem = this._element("toolbarFolderItem");
      toolbarItem.hidden = true;
      this._staticFoldersListBuilt = true;
    }
"""),
        ("""    this._recentFolders = [];
    for (let guid of lastUsedFolderGuids) {
      let bm = await PlacesUtils.bookmarks.fetch(guid);
      if (bm) {
        let title = PlacesUtils.bookmarks.getLocalizedTitle(bm);
        this._recentFolders.push({ guid, title });
      }
    }
""",
         """    this._recentFolders = [];
    const skipGuids = new Set([
      PlacesUtils.bookmarks.toolbarGuid,
      PlacesUtils.bookmarks.menuGuid,
      PlacesUtils.bookmarks.unfiledGuid,
      PlacesUtils.bookmarks.mobileGuid,
      varanisBookmarks,
      varanisShortcuts,
    ]);
    for (let guid of lastUsedFolderGuids) {
      if (skipGuids.has(guid)) {
        continue;
      }
      let bm = await PlacesUtils.bookmarks.fetch(guid);
      if (bm) {
        let title = PlacesUtils.bookmarks.getLocalizedTitle(bm);
        this._recentFolders.push({ guid, title });
      }
    }
    if (!aSelectedFolderGuid) {
      aSelectedFolderGuid =
        varanisBookmarks || PlacesUtils.bookmarks.unfiledGuid;
    }
"""),
        ("""  _onFolderListSelected() {
    // Set a selectedGuid attribute to show special icons
    let folderGuid = this.selectedFolderGuid;
    if (folderGuid) {
      this._folderMenuList.setAttribute("selectedGuid", folderGuid);
    } else {
      this._folderMenuList.removeAttribute("selectedGuid");
    }
  },
""",
         """  _onFolderListSelected() {
    // Set a selectedGuid attribute to show special icons
    let folderGuid = this.selectedFolderGuid;
    if (folderGuid) {
      this._folderMenuList.setAttribute("selectedGuid", folderGuid);
    } else {
      this._folderMenuList.removeAttribute("selectedGuid");
    }
    const shortcuts = Services.prefs.getStringPref(
      "varanis.bookmarks.shortcuts",
      ""
    );
    const isShortcuts = !!shortcuts && folderGuid === shortcuts;
    const expander = this._element("foldersExpander");
    if (expander) {
      expander.hidden = isShortcuts;
    }
    if (isShortcuts) {
      const treeRow = this._element("folderTreeRow");
      if (treeRow) {
        treeRow.hidden = true;
      }
      if (expander) {
        expander.classList.remove("expander-up");
        expander.classList.add("expander-down");
      }
    }
  },
"""),
        ("""      const FOLDER_TREE_PLACE_URI =
        "place:excludeItems=1&excludeQueries=1&type=" +
        Ci.nsINavHistoryQueryOptions.RESULTS_AS_ROOTS_QUERY;
      this._folderTree.place = FOLDER_TREE_PLACE_URI;

      this._element("chooseFolderSeparator").hidden = this._element(
        "chooseFolderMenuItem"
      ).hidden = true;
      this._folderTree.selectItems([this._bookmarkState.parentGuid]);
      this._folderTree.focus();
""",
         """      const varanisBookmarks = Services.prefs.getStringPref(
        "varanis.bookmarks.folder",
        ""
      );
      const FOLDER_TREE_PLACE_URI = varanisBookmarks
        ? `place:parent=${varanisBookmarks}&excludeItems=1&excludeQueries=1`
        : "place:excludeItems=1&excludeQueries=1&type=" +
          Ci.nsINavHistoryQueryOptions.RESULTS_AS_ROOTS_QUERY;
      this._folderTree.place = FOLDER_TREE_PLACE_URI;

      this._element("chooseFolderSeparator").hidden = this._element(
        "chooseFolderMenuItem"
      ).hidden = true;
      if (this._bookmarkState.parentGuid !== varanisBookmarks) {
        this._folderTree.selectItems([this._bookmarkState.parentGuid]);
      }
      this._folderTree.focus();
"""),
    ],
    "chrome/browser/content/browser/places/placesContextMenu.js": [
        ("""    placesContext.addEventListener("popupshowing", event =>
      PlacesUIUtils.placesContextShowing(event)
    );
""",
         """    function collapseContextSeparators(popup) {
      const items = [...popup.children].filter(
        el =>
          el.localName === "menuitem" ||
          el.localName === "menu" ||
          el.localName === "menuseparator"
      );
      const isVisible = el =>
        !el.hidden && getComputedStyle(el).display !== "none";
      const shown = items.filter(
        el => el.localName !== "menuseparator" && isVisible(el)
      );
      for (const el of items) {
        if (el.localName === "menuseparator") {
          el.hidden = true;
        }
      }
      for (let i = 1; i < shown.length; i++) {
        const next = shown[i];
        let separator = null;
        for (
          let el = shown[i - 1].nextElementSibling;
          el && el !== next;
          el = el.nextElementSibling
        ) {
          if (el.localName === "menuseparator") {
            separator = el;
          }
        }
        if (separator) {
          separator.hidden = false;
        }
      }
    }

    placesContext.addEventListener("popupshowing", event => {
      PlacesUIUtils.placesContextShowing(event);
      if (event.defaultPrevented) {
        return;
      }
      const node = event.target._view?.selectedNode;
      const guid = node?.bookmarkGuid;
      if (!guid) {
        collapseContextSeparators(placesContext);
        return;
      }
      const bookmarks = Services.prefs.getStringPref(
        "varanis.bookmarks.folder",
        ""
      );
      const shortcuts = Services.prefs.getStringPref(
        "varanis.bookmarks.shortcuts",
        ""
      );
      const isRoot = guid === bookmarks || guid === shortcuts;
      const editFolder = document.getElementById(
        "placesContext_show_folder:info"
      );
      const deleteFolder = document.getElementById(
        "placesContext_deleteFolder"
      );
      const newFolder = document.getElementById(
        "placesContext_new:folder"
      );
      if (editFolder) {
        editFolder.hidden = isRoot;
      }
      if (deleteFolder) {
        deleteFolder.hidden = isRoot;
      }
      if (newFolder) {
        newFolder.hidden = guid === shortcuts;
      }
      collapseContextSeparators(placesContext);
    });
"""),
    ],
    "chrome/browser/content/browser/places/places.js": [
        ("""    this._places.addEventListener("focus", event =>
      this.updateDetailsPane(event)
    );

    this._initFolderTree();
""",
         """    this._places.addEventListener("focus", event =>
      this.updateDetailsPane(event)
    );

    this._initFolderTree();
"""),
        ("""  _initFolderTree() {
    this._places.place = `place:type=${Ci.nsINavHistoryQueryOptions.RESULTS_AS_LEFT_PANE_QUERY}&excludeItems=1&expandQueries=0`;
  },
""",
         """  _initFolderTree() {
    const varanisContainer = Services.prefs.getStringPref(
      "varanis.bookmarks.container",
      ""
    );
    this._places.place = varanisContainer
      ? `place:parent=${varanisContainer}&excludeItems=1&expandQueries=0`
      : `place:type=${Ci.nsINavHistoryQueryOptions.RESULTS_AS_LEFT_PANE_QUERY}&excludeItems=1&expandQueries=0`;
  },
"""),
        ("""    var leftPaneSelection = "AllBookmarks"; // default to all-bookmarks
""",
         """    var leftPaneSelection =
      Services.prefs.getStringPref("varanis.bookmarks.folder", "") ||
      "AllBookmarks";
"""),
    ],
    "chrome/browser/content/browser/browser-places.js": [
        ("""  showPlacesOrganizer(item) {
    var organizer = Services.wm.getMostRecentWindow("Places:Organizer");
""",
         """  showPlacesOrganizer(item) {
    const varanisBookmarks = Services.prefs.getStringPref(
      "varanis.bookmarks.folder",
      ""
    );
    if (
      varanisBookmarks &&
      [
        "AllBookmarks",
        "BookmarksMenu",
        "BookmarksToolbar",
        "UnfiledBookmarks",
      ].includes(item)
    ) {
      item = varanisBookmarks;
    }
    var organizer = Services.wm.getMostRecentWindow("Places:Organizer");
"""),
        ("""    this.updateLabel("panelMenu_viewBookmarksToolbar", !this.toolbar.collapsed);
    PanelUI.showSubView("PanelUI-bookmarks", anchor, event);
""",
         """    PanelUI.showSubView("PanelUI-bookmarks", anchor, event);
"""),
        ("""        } else if (aEvent.target.id == "panelMenu_viewBookmarksToolbar") {
          this.toggleBookmarksToolbar("bookmark-tools");
        }
""",
         """        }
"""),

    ],
    "localization/en-US/browser/places.ftl": [
        ("places-add-bookmark =\n  .label = Add Bookmark\u2026\n",
         "places-add-bookmark =\n  .label = New Bookmark\n"),
        ("places-add-folder-contextmenu =\n  .label = Add Folder\u2026\n",
         "places-add-folder-contextmenu =\n  .label = New Folder\n"),
        ("places-add-folder =\n  .label = Add Folder\u2026\n",
         "places-add-folder =\n  .label = New Folder\n"),
        ("places-edit-folder2 =\n  .label = Edit Folder\u2026\n",
         "places-edit-folder2 =\n  .label = Rename Folder\n"),
    ],
    # Vertical tabs get their own column after the strip, so the order is
    # strip, tabs, panel. The box moves out of the sidebar-main tabstrip slot
    # into a plain sibling. Stock finds it by ID everywhere it matters, and
    # the empty slot renders nothing. Auto-hide floats the column over the
    # edge, so the DOM order does not move it there.
    # Neither the pinned tabs nor the tools section is resizable. Both size to
    # their content. Without resize attributes a splitter is only a divider
    # and drags do nothing.
    "chrome/browser/content/browser/browser.xhtml": [
        ("""    <key id="viewBookmarksToolbarKb"
         data-l10n-id="bookmark-show-toolbar-shortcut"
         modifiers="accel,shift"/>
""", ""),
        ('<splitter orient="vertical" id="vertical-pinned-tabs-splitter" resizebefore="sibling" resizeafter="none" hidden="true"/>',
         '<splitter orient="vertical" id="vertical-pinned-tabs-splitter" hidden="true"/>'),
        ('    <command id="Browser:OpenLocation" />\n',
         ('    <command id="Browser:OpenLocation" />\n'
         '    <command id="varanis-install-app" />\n')),
        ("""      <toolbarbutton id="appMenu-save-file-button2"
                     class="subviewbutton"
                     data-l10n-id="appmenuitem-save-page"
                     key="key_savePage"
                     command="Browser:SavePage"/>
""",
         """      <toolbarbutton id="appMenu-save-file-button2"
                     class="subviewbutton"
                     data-l10n-id="appmenuitem-save-page"
                     key="key_savePage"
                     command="Browser:SavePage"/>
      <toolbarbutton id="appMenu-install-app"
                     class="subviewbutton"
                     data-l10n-id="appmenuitem-install-app"
                     command="varanis-install-app"
                     hidden="true"/>
"""),
        ("""  <menupopup id="sidebar-bookmarks-context-menu">
    <menuitem data-l10n-id="places-open-all-bookmarks"
              id="sidebar-bookmarks-context-open-all-bookmarks"/>
    <menuseparator id="sidebar-bookmarks-context-sep-open-all"/>
    <menuitem data-l10n-id="sidebar-context-menu-open-in-tab"
              id="sidebar-bookmarks-context-open-in-tab"/>
    <menu id="sidebar-bookmarks-context-open-in-container-tab"
            data-l10n-id="sidebar-context-menu-open-in-container-tab"
            hide-if-private-browsing="true"
            hide-if-usercontext-disabled="true">
      <menupopup id="sidebar-bookmarks-context-container-tab-popup"/>
    </menu>
    <menuitem data-l10n-id="sidebar-context-menu-open-in-window"
              id="sidebar-bookmarks-context-open-in-window"/>
    <menuitem data-l10n-id="sidebar-context-menu-open-in-private-window"
              id="sidebar-bookmarks-context-open-in-private-window"/>
    <menuitem data-l10n-id="places-show-in-folder"
              id="sidebar-bookmarks-context-show-in-folder"/>
    <menuseparator id="sidebar-bookmarks-context-sep-open-options"/>
    <menuitem data-l10n-id="sidebar-bookmarks-context-menu-edit-bookmark"
              id="sidebar-bookmarks-context-edit-bookmark"/>
    <menuitem data-l10n-id="sidebar-bookmarks-context-menu-delete-bookmark"
              id="sidebar-bookmarks-context-delete-bookmark"/>
    <menuseparator id="sidebar-bookmarks-context-sep-sort"/>
    <menuitem data-l10n-id="places-sortby-name"
              id="sidebar-bookmarks-context-sort-by-name"/>
    <menuseparator id="sidebar-bookmarks-context-sep-cut-copy"/>
    <menuitem data-l10n-id="text-action-cut"
              id="sidebar-bookmarks-context-cut"/>
    <menuitem data-l10n-id="text-action-copy"
              id="sidebar-bookmarks-context-copy"/>
    <menuitem data-l10n-id="text-action-paste"
              id="sidebar-bookmarks-context-paste"/>
    <menuseparator id="sidebar-bookmarks-context-sep-edit-copy"/>
    <menuitem data-l10n-id="sidebar-context-menu-copy-link"
              id="sidebar-bookmarks-context-copy-link"/>
    <menuseparator id="sidebar-bookmarks-context-sep-add"/>
    <menuitem data-l10n-id="places-add-bookmark"
              id="sidebar-bookmarks-context-add-bookmark"/>
    <menuitem data-l10n-id="places-add-folder-contextmenu"
              id="sidebar-bookmarks-context-add-folder"/>
    <menuitem data-l10n-id="places-add-separator"
              id="sidebar-bookmarks-context-add-separator"/>
  </menupopup>
""",
         """  <menupopup id="sidebar-bookmarks-context-menu">
    <menuitem data-l10n-id="places-open-all-bookmarks"
              id="sidebar-bookmarks-context-open-all-bookmarks"/>
    <menuseparator id="sidebar-bookmarks-context-sep-open-all"/>
    <menuitem data-l10n-id="sidebar-context-menu-open-in-tab"
              id="sidebar-bookmarks-context-open-in-tab"/>
    <menuitem data-l10n-id="sidebar-context-menu-open-in-window"
              id="sidebar-bookmarks-context-open-in-window"/>
    <menuitem data-l10n-id="sidebar-context-menu-open-in-private-window"
              id="sidebar-bookmarks-context-open-in-private-window"/>
    <menu id="sidebar-bookmarks-context-open-in-container-tab"
            data-l10n-id="sidebar-context-menu-open-in-container-tab"
            hide-if-private-browsing="true"
            hide-if-usercontext-disabled="true">
      <menupopup id="sidebar-bookmarks-context-container-tab-popup"/>
    </menu>
    <menuitem data-l10n-id="places-show-in-folder"
              id="sidebar-bookmarks-context-show-in-folder"/>
    <menuseparator id="sidebar-bookmarks-context-sep-open-options"/>
    <menuitem data-l10n-id="places-add-bookmark"
              id="sidebar-bookmarks-context-add-bookmark"/>
    <menuitem data-l10n-id="places-add-folder-contextmenu"
              id="sidebar-bookmarks-context-add-folder"/>
    <menuseparator id="sidebar-bookmarks-context-sep-add"/>
    <menuitem data-l10n-id="sidebar-bookmarks-context-menu-edit-bookmark"
              id="sidebar-bookmarks-context-edit-bookmark"/>
    <menuitem data-l10n-id="sidebar-bookmarks-context-menu-delete-bookmark"
              id="sidebar-bookmarks-context-delete-bookmark"/>
    <menuseparator id="sidebar-bookmarks-context-sep-edit-copy"/>
    <menuitem data-l10n-id="sidebar-context-menu-copy-link"
              id="sidebar-bookmarks-context-copy-link"/>
    <menuseparator id="sidebar-bookmarks-context-sep-sort"/>
    <menuitem data-l10n-id="places-sortby-name"
              id="sidebar-bookmarks-context-sort-by-name"/>
    <menuseparator id="sidebar-bookmarks-context-sep-cut-copy" hidden="true"/>
    <menuitem data-l10n-id="text-action-cut"
              id="sidebar-bookmarks-context-cut" hidden="true"/>
    <menuitem data-l10n-id="text-action-copy"
              id="sidebar-bookmarks-context-copy" hidden="true"/>
    <menuitem data-l10n-id="text-action-paste"
              id="sidebar-bookmarks-context-paste" hidden="true"/>
    <menuitem data-l10n-id="places-add-separator"
              id="sidebar-bookmarks-context-add-separator" hidden="true"/>
  </menupopup>
"""),
        ("""      <toolbarbutton id="panelMenu_viewBookmarksToolbar"
                     class="subviewbutton"
                     data-l10n-id="bookmarks-tools-toolbar-visibility-panel"
                     data-l10n-args='{ "isVisible": false }'
                     />
""", ""),
        ("""      <toolbarbutton id="panelMenu_searchBookmarks"
                     data-l10n-id="bookmarks-search"
                     class="subviewbutton"
                     />
""",
         """      <toolbarbutton id="panelMenu_searchBookmarks"
                     data-l10n-id="bookmarks-search"
                     class="subviewbutton"
                     />
      <toolbarbutton id="panelMenu_bookmarksFolder"
                     class="subviewbutton"
                     data-l10n-id="varanis-bookmarks-folder"/>
      <toolbarbutton id="panelMenu_shortcutsFolder"
                     class="subviewbutton"
                     data-l10n-id="varanis-shortcuts-folder"/>
"""),
        ("""        <menu id="BMB_bookmarksToolbar"
              class="bookmark-item menu-iconic"
              data-l10n-id="bookmarks-toolbar-menu"
              container="true">
""",
         """        <menu id="BMB_bookmarksToolbar"
              class="bookmark-item menu-iconic"
              data-l10n-id="bookmarks-toolbar-menu"
              container="true"
              hidden="true">
"""),
        ("""        <menu id="BMB_unsortedBookmarks"
              class="bookmark-item menu-iconic"
              data-l10n-id="bookmarks-other-bookmarks-menu"
              container="true">
""",
         """        <menu id="BMB_unsortedBookmarks"
              class="bookmark-item menu-iconic"
              data-l10n-id="bookmarks-other-bookmarks-menu"
              container="true"
              hidden="true">
"""),
        ("""      <menuseparator id="bookmarksMenuItemsSeparator"/>
      <!-- Bookmarks menu items -->
""",
         """      <menuseparator id="bookmarksMenuItemsSeparator"/>
      <menuitem id="varanisBookmarksMenuFolder"
                data-l10n-id="varanis-bookmarks-folder"/>
      <menuitem id="varanisShortcutsMenuFolder"
                data-l10n-id="varanis-shortcuts-folder"/>
      <!-- Bookmarks menu items -->
"""),
        ("""  <box context="sidebar-context-menu" id="sidebar-container" class="chrome-block" hidden="true">
    <html:sidebar-main flex="1">
      <box id="vertical-tabs" slot="tabstrip" customizable="true" contextmenu="toolbar-context-menu"></box>
    </html:sidebar-main>
  </box>
  <splitter id="sidebar-launcher-splitter" class="chromeclass-extrachrome sidebar-splitter" resizebefore="sibling" resizeafter="none" hidden="true"/>
""",
         """  <box context="sidebar-context-menu" id="sidebar-container" class="chrome-block" hidden="true">
    <html:sidebar-main flex="1">
    </html:sidebar-main>
  </box>
  <splitter id="sidebar-launcher-splitter" class="chromeclass-extrachrome sidebar-splitter" resizebefore="sibling" resizeafter="none" hidden="true"/>
  <box id="varanis-tabs-sensor"/>
  <box id="varanis-tabs-slot">
    <box id="vertical-tabs-container">
      <box id="vertical-tabs" customizable="true" contextmenu="toolbar-context-menu"></box>
    </box>
  </box>
"""),
        # Website panels get a header and their own content browser next to the
        # stock sidebar browser. The stock browser keeps chrome panel pages.
        ("""    <stack class="sidebar-browser-stack">
      <browser id="sidebar" autoscroll="false" disablehistory="true" disablefullscreen="true" tooltip="aHTMLTooltip"/>
    </stack>
""",
         """    <hbox id="varanis-webpanel-header" align="center" hidden="true">
      <label id="varanis-webpanel-title" crop="end" flex="1"/>
      <toolbarbutton id="varanis-webpanel-back" class="tabbable" data-l10n-id="varanis-webpanel-back"/>
      <toolbarbutton id="varanis-webpanel-forward" class="tabbable" data-l10n-id="varanis-webpanel-forward"/>
      <toolbarbutton id="varanis-webpanel-reload" class="tabbable" data-l10n-id="varanis-webpanel-reload"/>
      <toolbarbutton id="varanis-webpanel-close" class="tabbable" data-l10n-id="sidebar-panel-header-close-button"/>
    </hbox>
    <stack class="sidebar-browser-stack">
      <browser id="sidebar" autoscroll="false" disablehistory="true" disablefullscreen="true" tooltip="aHTMLTooltip"/>
    </stack>
"""),
        # Add popup and the panel button menu.
        ("""  <script src="chrome://browser/content/main-popupset.js" />
""",
         """  <script src="chrome://browser/content/main-popupset.js" />

  <panel id="varanis-webpanel-add-popup" type="arrow" orient="vertical" hidden="true">
    <vbox class="fg-webpanel-form">
      <label data-l10n-id="varanis-webpanel-add-heading"/>
      <html:input id="varanis-webpanel-url" type="text" data-l10n-id="varanis-webpanel-url-field"/>
      <html:input id="varanis-webpanel-name" type="text" data-l10n-id="varanis-webpanel-name-field"/>
      <label id="varanis-webpanel-error" class="fg-webpanel-error" hidden="true"/>
      <hbox class="fg-webpanel-buttons">
        <button id="varanis-webpanel-cancel" data-l10n-id="varanis-webpanel-cancel"/>
        <button id="varanis-webpanel-ok" class="primary" data-l10n-id="varanis-webpanel-add"/>
      </hbox>
    </vbox>
  </panel>

  <menupopup id="varanis-webpanel-menu">
    <menuitem id="varanis-webpanel-menu-reload" data-l10n-id="varanis-webpanel-menu-reload"/>
    <menuitem id="varanis-webpanel-menu-open-tab" data-l10n-id="varanis-webpanel-menu-open-tab"/>
    <menuseparator/>
    <menuitem id="varanis-webpanel-menu-remove" data-l10n-id="varanis-webpanel-menu-remove"/>
  </menupopup>

  <panel id="varanis-workspace-name-popup" type="arrow" orient="vertical" hidden="true">
    <vbox class="fg-webpanel-form">
      <label id="varanis-workspace-name-heading"/>
      <html:input id="varanis-workspace-name-input" type="text" maxlength="24"/>
      <label id="varanis-workspace-name-error" class="fg-webpanel-error" hidden="true"/>
      <hbox class="fg-webpanel-buttons">
        <button id="varanis-workspace-name-cancel" data-l10n-id="varanis-webpanel-cancel"/>
        <button id="varanis-workspace-name-ok" class="primary" data-l10n-id="varanis-workspace-save"/>
      </hbox>
    </vbox>
  </panel>

  <panel id="varanis-workspace-confirm-popup" type="arrow" orient="vertical" hidden="true">
    <vbox class="fg-webpanel-form">
      <label id="varanis-workspace-confirm-text"/>
      <hbox class="fg-webpanel-buttons">
        <button id="varanis-workspace-confirm-cancel" data-l10n-id="varanis-webpanel-cancel"/>
        <button id="varanis-workspace-confirm-ok" class="primary" data-l10n-id="varanis-workspace-delete-button"/>
      </hbox>
    </vbox>
  </panel>
"""),
        # Workspace switcher at the left of the tabs. The module moves it to
        # the top of the vertical tabs column when vertical tabs are on.
        ("""    <hbox flex="1" align="end" class="toolbar-items">
      <toolbartabstop/>
""",
         """    <hbox flex="1" align="end" class="toolbar-items">
      <toolbartabstop/>
      <toolbarbutton id="varanis-workspaces" type="menu" class="varanis-workspace-switcher" hidden="true">
        <box class="varanis-workspace-arrow-box">
          <box class="varanis-workspace-audio"/>
          <image class="varanis-workspace-arrow"/>
        </box>
        <menupopup id="varanis-workspace-menu">
          <menuseparator id="varanis-workspace-separator"/>
          <menuitem id="varanis-workspace-new" class="menuitem-iconic" data-l10n-id="varanis-workspace-new"/>
          <menuitem id="varanis-workspace-rename" class="menuitem-iconic" data-l10n-id="varanis-workspace-rename"/>
          <menuitem id="varanis-workspace-delete" class="menuitem-iconic" data-l10n-id="varanis-workspace-delete"/>
        </menupopup>
      </toolbarbutton>
"""),
        # The pin drop section is removed completely. Dragging never creates
        # a pinned tab now, so the indicator and promo have no purpose.
        ("""          <div id="pinned-drop-indicator">
            <html:img id="pinned-drop-indicator-icon" src="chrome://browser/skin/pin.svg" role="presentation" loading="lazy"/>
            <span id="pinned-drop-indicator-text" data-l10n-id="pinned-tabs-drop-indicator"></span>
          </div>
          <html:sidebar-pins-promo id="drag-to-pin-promo-card"></html:sidebar-pins-promo>
""", ""),
        # Page link and split view commands, context menu item and shortcuts.
        ("""    <command id="Browser:DuplicateTab" />
""",
         """    <command id="Browser:DuplicateTab" />
    <command id="varanis-cmd-copy-page-link" />
    <command id="varanis-cmd-toggle-split-view" />
"""),
        # Split view is one toggle. The old separate command stays in the
        # menus but carries no key of its own.
        ("""<key id="key_addTabSplitView" command="Browser:AddTabSplitView"/>
""",
         """<key id="key_addTabSplitView" command="varanis-cmd-toggle-split-view" key="S" modifiers="accel,alt"/>
"""),
        # Duplicate is common, so it takes the easier Ctrl+Shift+D. Bookmark
        # all tabs moves out of the way to Ctrl+Alt+B.
        ("""<key id="bookmarkAllTabsKb"
         data-l10n-id="bookmark-this-page-shortcut"
         modifiers="accel,shift"/>
""",
         """<key id="bookmarkAllTabsKb" key="B" modifiers="accel,alt"/>
"""),
        ("""<key id="key_duplicateTab" command="Browser:DuplicateTab"/>
""",
         """<key id="key_duplicateTab" command="Browser:DuplicateTab" key="D" modifiers="accel,shift"/>
<key id="key_varanisCopyPageLink" command="varanis-cmd-copy-page-link" key="L" modifiers="accel,shift"/>
"""),
        # Ctrl+Shift+Tab is handled by the tab strip. This dead key was the
        # "List all tabs" row in the editor and bound nothing. Drop the key
        # and its stale menu reference.
        ("""<key id="key_showAllTabs" keycode="VK_TAB" modifiers="control,shift"/>
""", ""),
        ("""<menuitem id="menu_showAllTabs"
                          hidden="true"
                          command="Browser:ShowAllTabs"
                          key="key_showAllTabs" data-l10n-id="menu-view-show-all-tabs"/>""",
         """<menuitem id="menu_showAllTabs"
                          hidden="true"
                          command="Browser:ShowAllTabs"
                          data-l10n-id="menu-view-show-all-tabs"/>"""),
        # Picture in picture takes a short, unused combination. The stock
        # alternate keys stay as aliases.
        ("""<key id="key_togglePictureInPicture" data-l10n-id="picture-in-picture-toggle-shortcut" command="View:PictureInPicture" modifiers="accel,shift"/>""",
         """<key id="key_togglePictureInPicture" command="View:PictureInPicture" key="P" modifiers="accel,alt"/>"""),
        # Give the stock alternate zoom and picture-in-picture keys an id so
        # the editor can clear them when a primary binding changes.
        ("""<key                                 data-l10n-id="picture-in-picture-toggle-shortcut-alt" command="View:PictureInPicture" modifiers="accel,shift"/>""",
         """<key id="key_togglePictureInPicture2" data-l10n-id="picture-in-picture-toggle-shortcut-alt" command="View:PictureInPicture" modifiers="accel,shift"/>"""),
        ("""<key                         data-l10n-id="full-zoom-reduce-shortcut-alt-a" command="cmd_fullZoomReduce"  modifiers="accel"/>""",
         """<key id="key_fullZoomReduce2" data-l10n-id="full-zoom-reduce-shortcut-alt-a" command="cmd_fullZoomReduce"  modifiers="accel"/>"""),
        ("""<key                         data-l10n-id="full-zoom-reduce-shortcut-alt-b" command="cmd_fullZoomReduce"  modifiers="accel"/>""",
         """<key id="key_fullZoomReduce3" data-l10n-id="full-zoom-reduce-shortcut-alt-b" command="cmd_fullZoomReduce"  modifiers="accel"/>"""),
        ("""<key                          data-l10n-id="full-zoom-enlarge-shortcut-alt" command="cmd_fullZoomEnlarge" modifiers="accel"/>""",
         """<key id="key_fullZoomEnlarge2" data-l10n-id="full-zoom-enlarge-shortcut-alt" command="cmd_fullZoomEnlarge" modifiers="accel"/>"""),
        ("""<key                          data-l10n-id="full-zoom-enlarge-shortcut-alt2" command="cmd_fullZoomEnlarge" modifiers="accel"/>""",
         """<key id="key_fullZoomEnlarge3" data-l10n-id="full-zoom-enlarge-shortcut-alt2" command="cmd_fullZoomEnlarge" modifiers="accel"/>"""),
        ("""<key                          data-l10n-id="full-zoom-reset-shortcut-alt"   command="cmd_fullZoomReset"   modifiers="accel"/>""",
         """<key id="key_fullZoomReset2" data-l10n-id="full-zoom-reset-shortcut-alt"   command="cmd_fullZoomReset"   modifiers="accel"/>"""),
        ("""      <menuitem id="context-selectall"
                data-l10n-id="text-action-select-all"
                command="cmd_selectAll"/>
""",
         """      <menuitem id="context-selectall"
                data-l10n-id="text-action-select-all"
                command="cmd_selectAll"/>
      <menuseparator id="varanis-context-sep-page-link"/>
      <menuitem id="varanis-context-copy-page-link"
                data-l10n-id="varanis-context-copy-page-link"
                command="varanis-cmd-copy-page-link"/>
"""),
    ],
    # Dragging never turns a tab into a pinned tab. The pin drop section is
    # hidden and the stock flag is forced off, so the drag stays under the
    # pointer instead of snapping to the pinned area.
    "chrome/browser/content/browser/tabbrowser/drag-and-drop.js": [
        ("""        let shouldPin =
          movingTabs.some(t => isTab(t)) &&
          !draggedTab.pinned &&
          (overPinnedDropIndicator ||
            dragToPinTargets.some(el => el.contains(event.target)));
""",
         """        let shouldPin = false;
"""),
        ("""      this._pinnedDropIndicator = document.getElementById(
        "pinned-drop-indicator"
      );
      this._dragToPinPromoCard = document.getElementById(
        "drag-to-pin-promo-card"
      );
""",
         """      this._pinnedDropIndicator =
        document.getElementById("pinned-drop-indicator") ||
        document.createXULElement("box");
      this._dragToPinPromoCard =
        document.getElementById("drag-to-pin-promo-card") ||
        document.createXULElement("box");
      this._dragToPinPromoCard.shouldRender = false;
"""),
        ("""      let pinnedDropIndicator = draggedTabDocument.getElementById(
        "pinned-drop-indicator"
      );
      let draggedTabContainer =
        draggedTabDocument.documentGlobal.gBrowser.tabContainer;
      pinnedDropIndicator.removeAttribute("visible");
      pinnedDropIndicator.removeAttribute("interactive");
""",
         """      let pinnedDropIndicator = draggedTabDocument.getElementById(
        "pinned-drop-indicator"
      );
      let draggedTabContainer =
        draggedTabDocument.documentGlobal.gBrowser.tabContainer;
      pinnedDropIndicator?.removeAttribute("visible");
      pinnedDropIndicator?.removeAttribute("interactive");
"""),
        ("""      dt.setDragImage(toDrag, dragImageOffset, dragImageOffset);
""",
         """      const varanisOwnImage =
        !!window.VaranisTabDrag &&
        !fromTabList &&
        isTab(tab) &&
        !tab.multiselected &&
        !tab.splitview &&
        !document.documentElement.hasAttribute("taskbartab");
      if (!varanisOwnImage) {
        dt.setDragImage(toDrag, dragImageOffset, dragImageOffset);
      }
"""),
        ("""      var draggedTab = dt.mozGetDataAt(TAB_DROP_TYPE, 0);

      // Prevent this code from running if a tabdrop animation is
      // running since calling finishAnimateTabMove would clear
      // any CSS transition that is running.
      if (draggedTab.hasAttribute("tabdrop-samewindow")) {
        return;
      }

      this.finishMoveTogetherSelectedTabs(draggedTab);
      this.finishAnimateTabMove();
      if (isTabGroupLabel(draggedTab)) {
        this._setIsDraggingTabGroup(draggedTab.group, false);
        this._expandGroupOnDrop(draggedTab);
      }
      this._resetTabsAfterDrop(draggedTab.ownerDocument);

      if (
        dt.mozUserCancelled ||
        dt.dropEffect != "none" ||
        !Services.prefs.getBoolPref("browser.tabs.allowTabDetach") ||
        this._tabbrowserTabs._isCustomizing
      ) {
        delete draggedTab._dragData;
        return;
      }

      // Disable detach within the browser toolbox
      let [tabAxisPos, tabAxisStart, tabAxisEnd] = this._tabbrowserTabs
        .verticalMode
        ? [event.screenY, window.screenY, window.screenY + window.outerHeight]
        : [event.screenX, window.screenX, window.screenX + window.outerWidth];

      if (tabAxisPos > tabAxisStart && tabAxisPos < tabAxisEnd) {
""",
         """      var draggedTab = dt.mozGetDataAt(TAB_DROP_TYPE, 0);
      var varanisDrag = draggedTab?._dragData;
      if (varanisDrag?.varanisHandled) {
        delete draggedTab._dragData;
        return;
      }
      var varanisDetach = !!varanisDrag?.varanisDetach;

      // Prevent this code from running if a tabdrop animation is
      // running since calling finishAnimateTabMove would clear
      // any CSS transition that is running.
      if (draggedTab.hasAttribute("tabdrop-samewindow")) {
        return;
      }

      this.finishMoveTogetherSelectedTabs(draggedTab);
      this.finishAnimateTabMove();
      if (isTabGroupLabel(draggedTab)) {
        this._setIsDraggingTabGroup(draggedTab.group, false);
        this._expandGroupOnDrop(draggedTab);
      }
      this._resetTabsAfterDrop(draggedTab.ownerDocument);

      if (
        varanisDetach
          ? !Services.prefs.getBoolPref("browser.tabs.allowTabDetach") ||
            this._tabbrowserTabs._isCustomizing
          : dt.mozUserCancelled ||
            dt.dropEffect != "none" ||
            !Services.prefs.getBoolPref("browser.tabs.allowTabDetach") ||
            this._tabbrowserTabs._isCustomizing
      ) {
        delete draggedTab._dragData;
        return;
      }

      // Disable detach within the browser toolbox
      let [tabAxisPos, tabAxisStart, tabAxisEnd] = this._tabbrowserTabs
        .verticalMode
        ? [event.screenY, window.screenY, window.screenY + window.outerHeight]
        : [event.screenX, window.screenX, window.screenX + window.outerWidth];

      if (!varanisDetach && tabAxisPos > tabAxisStart && tabAxisPos < tabAxisEnd) {
"""),
    ],
    # The sidebar menu belongs to the strip in vertical tabs mode too. Stock
    # only updates the items when vertical tabs are off and then cancels the
    # default menu, so the strip had no right click menu at all.
    "chrome/browser/content/browser/sidebar/sidebar-main.mjs": [
        # Saved websites get their own strip block: divider, buttons, add.
        ("""            ${when(!this.isToolsOverflowing(), () =>
              repeat(
                this.getToolsAndExtensions().values(),
                action => action.view,
                action => this.entrypointTemplate(action)
              )
            )}
""",
         """            ${when(!this.isToolsOverflowing(), () =>
              repeat(
                this.getToolsAndExtensions().values(),
                action => action.view,
                action => this.entrypointTemplate(action)
              )
            )}
            ${this.webPanelActions()}
"""),
        # The customize button moves out of the tools group so it can sit at
        # the bottom of the strip, below the saved websites.
        ("""            ${this.webPanelActions()}
            ${when(window.SidebarController.sidebarVerticalTabsEnabled, () =>
              repeat(
                this.bottomActions,
                action => action.view,
                action => this.entrypointTemplate(action)
              )
            )}
            ${when(this.isToolsOverflowing(), () =>
""",
         """            ${this.webPanelActions()}
            ${when(this.isToolsOverflowing(), () =>
"""),
        ("""          ${when(
            !window.SidebarController.sidebarVerticalTabsEnabled,
            () =>
              html` <div class="bottom-actions actions-list">
                ${repeat(
                  this.bottomActions,
                  action => action.view,
                  action => this.entrypointTemplate(action)
                )}
              </div>`
          )}
""",
         """          <div class="bottom-actions actions-list">
            ${repeat(
              this.bottomActions,
              action => action.view,
              action => this.entrypointTemplate(action)
            )}
          </div>
"""),
        ("""  render() {
    /* Add 1 to tools and extensions count for "Customize sidebar" option */
""",
         """  webPanelActions() {
    const panels = window.VaranisWebPanels;
    if (!panels?.enabled) {
      return nothing;
    }
    return html`
      <div class="fg-webpanel-divider" role="separator"></div>
      <div
        class="fg-webpanel-list actions-list"
        @contextmenu=${event => panels.onContextMenu(event)}
      >
        ${repeat(
          panels.actions,
          action => action.view,
          action => this.entrypointTemplate(action)
        )}
        <moz-button
          class="fg-webpanel-add"
          type="icon ghost"
          .iconSrc=${"chrome://global/skin/icons/plus.svg"}
          title=${panels.addTooltip}
          @click=${event => panels.openAdd(event.currentTarget)}
        ></moz-button>
      </div>
    `;
  }

  render() {
    /* Add 1 to tools and extensions count for "Customize sidebar" option */
"""),
        ("""    if (
      this.contextMenuTarget?.localName === "sidebar-main" &&
      !window.SidebarController.sidebarVerticalTabsEnabled
    ) {
      this.updateSidebarContextMenuItems();
      return;
    }""",
         """    if (this.contextMenuTarget?.localName === "sidebar-main") {
      this.updateSidebarContextMenuItems();
      return;
    }"""),
        ("""    toolsSplitter.setAttribute("id", "sidebar-tools-and-extensions-splitter");
    toolsSplitter.setAttribute("resizebefore", "none");
    toolsSplitter.setAttribute("resizeafter", "sibling");
""",
         """    toolsSplitter.setAttribute("id", "sidebar-tools-and-extensions-splitter");
"""),
    ],
    # The visibility setting is pinned to hide-sidebar, so this checkbox would
    # only be able to break the layout. Drop the control. The expand on hover
    # control becomes the auto-hide tabs switch, which only touches the tabs
    # column and never writes sidebar.visibility.
    "chrome/browser/content/browser/sidebar/sidebar-customize.mjs": [
        ("""            ${when(
              this.verticalTabsEnabled,
              () => html`
                ${when(
                  this.expandOnHoverEnabled,
                  () => html`
                    <moz-checkbox
                      slot="nested"
                      type="checkbox"
                      id="expand-on-hover"
                      name="expand-on-hover"
                      data-l10n-id="expand-sidebar-on-hover"
                      @change=${this.#toggleExpandOnHover}
                      ?checked=${this.getWindow().SidebarController._state
                        .revampVisibility === "expand-on-hover"}
                      ?disabled=${this.visibility == "hide-sidebar"}
                    ></moz-checkbox>
                  `
                )}
                <moz-checkbox
                  slot="nested"
                  type="checkbox"
                  id="hide-sidebar"
                  name="hideSidebar"
                  data-l10n-id="sidebar-hide-tabs-and-sidebar"
                  @change=${this.#handleVisibilityChange}
                  ?checked=${this.visibility == "hide-sidebar"}
                  ?disabled=${this.getWindow().SidebarController._state
                    .revampVisibility === "expand-on-hover"}
                ></moz-checkbox>
              `
            )}
            </moz-checkbox>
          </moz-fieldset>
""",
         """            </moz-checkbox>
            ${when(
              this.verticalTabsEnabled,
              () => html`
                <moz-checkbox
                  type="checkbox"
                  id="auto-hide-tabs"
                  name="autoHideTabs"
                  data-l10n-id="varanis-auto-hide-tabs"
                  @change=${this.#toggleAutoHideTabs}
                  ?checked=${Services.prefs.getBoolPref(
                    "varanis.sidebar.autoHideTabs",
                    false
                  )}
                ></moz-checkbox>
                <moz-checkbox
                  type="checkbox"
                  id="auto-collapse-tabs"
                  name="autoCollapseTabs"
                  data-l10n-id="varanis-auto-collapse-tabs"
                  @change=${this.#toggleAutoCollapseTabs}
                  ?checked=${Services.prefs.getBoolPref(
                    "varanis.sidebar.autoCollapseTabs",
                    false
                  )}
                ></moz-checkbox>
              `
            )}
          </moz-fieldset>
"""),
        # Website panels sit next to the position switch in the same group.
        ("""              ?checked=${!this.isPositionStart}
          ></moz-checkbox>
          </moz-fieldset>
""",
         """              ?checked=${!this.isPositionStart}
          ></moz-checkbox>
            <moz-checkbox
              type="checkbox"
              id="tabs-opposite"
              name="tabsOpposite"
              data-l10n-id="varanis-tabs-opposite"
              @change=${this.#toggleTabsOpposite}
              ?checked=${Services.prefs.getBoolPref(
                "varanis.sidebar.tabsOpposite",
                false
              )}
            ></moz-checkbox>
            <moz-checkbox
              type="checkbox"
              id="web-panels-enabled"
              name="webPanelsEnabled"
              data-l10n-id="varanis-webpanels-toggle"
              @change=${this.#toggleWebPanels}
              ?checked=${Services.prefs.getBoolPref(
                "varanis.sidebar.webPanelsEnabled",
                false
              )}
            ></moz-checkbox>
            ${when(
              Services.prefs.getBoolPref(
                "varanis.sidebar.webPanelsEnabled",
                false
              ),
              () => html`
                <details
                  class="varanis-quick-sites"
                  ?open=${!!this._quickOpen}
                  @click=${e => {
                    if (e.target.closest(".varanis-quick-sites-summary")) {
                      e.preventDefault();
                      this._quickOpen = !this._quickOpen;
                      this.requestUpdate();
                    }
                  }}
                >
                  <summary
                    class="varanis-quick-sites-summary"
                    data-l10n-id="varanis-quick-sites-heading"
                    >Quick add websites</summary>
                  <div class="varanis-quick-sites-list">
                    ${this.#quickSites().map(
                      site => html`
                        <div class="varanis-quick-site">
                          <moz-checkbox
                            type="checkbox"
                            label=${site.label}
                            ?checked=${this.#quickSiteChecked(site)}
                            @change=${e => this.#toggleQuickSite(e, site)}
                          ></moz-checkbox>
                          ${site.gemini
                            ? html`<label
                                  class="varanis-quick-gemini-label"
                                  data-l10n-id="varanis-quick-gemini-account-label"
                                  >Account No.</label
                                ><span
                                  class="varanis-quick-gemini-slot"
                                ></span>`
                            : ""}
                        </div>
                      `
                    )}
                    ${this._quickLimit
                      ? html`<div
                          class="varanis-quick-limit"
                          data-l10n-id="varanis-webpanel-error-limit"
                        ></div>`
                      : ""}
                  </div>
                </details>
              `
            )}
          </moz-fieldset>
"""),
        ("""  #toggleExpandOnHover(e) {
    e.stopPropagation();
    if (e.target.checked) {
      Services.prefs.setStringPref("sidebar.visibility", "expand-on-hover");
      Glean.sidebarCustomize.expandOnHoverEnabled.record({
        checked: true,
      });
    } else {
      Services.prefs.setStringPref("sidebar.visibility", "always-show");
    }
  }
""",
         """  #toggleAutoHideTabs(e) {
    e.stopPropagation();
    Services.prefs.setBoolPref(
      "varanis.sidebar.autoHideTabs",
      e.target.checked
    );
    if (e.target.checked) {
      Services.prefs.setBoolPref(
        "varanis.sidebar.autoCollapseTabs",
        false
      );
    }
    this.requestUpdate();
  }

  #toggleAutoCollapseTabs(e) {
    e.stopPropagation();
    Services.prefs.setBoolPref(
      "varanis.sidebar.autoCollapseTabs",
      e.target.checked
    );
    if (e.target.checked) {
      Services.prefs.setBoolPref(
        "varanis.sidebar.autoHideTabs",
        false
      );
    }
    this.requestUpdate();
  }

  #toggleTabsOpposite(e) {
    e.stopPropagation();
    Services.prefs.setBoolPref(
      "varanis.sidebar.tabsOpposite",
      e.target.checked
    );
  }

  #toggleWebPanels(e) {
    e.stopPropagation();
    Services.prefs.setBoolPref(
      "varanis.sidebar.webPanelsEnabled",
      e.target.checked
    );
    this.requestUpdate();
  }

  connectedCallback() {
    super.connectedCallback();
    this._quickSyncHandler = () => this.requestUpdate();
    Services.prefs.addObserver(
      "varanis.sidebar.webPanels",
      this._quickSyncHandler
    );
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    if (this._quickSyncHandler) {
      Services.prefs.removeObserver(
        "varanis.sidebar.webPanels",
        this._quickSyncHandler
      );
      this._quickSyncHandler = null;
    }
  }

  #geminiAccountDigits() {
    const value =
      this._geminiAccount !== undefined
        ? this._geminiAccount
        : this.#discoveredGeminiDigits();
    const digits = String(value).trim().replace(/\\D+/g, "").slice(0, 2);
    const number = Number(digits);
    return digits && number >= 1 && number <= 99 ? String(number) : "";
  }

  updated() {
    const slot =
      this.querySelector(".varanis-quick-gemini-slot") ||
      this.shadowRoot?.querySelector(".varanis-quick-gemini-slot");
    if (!slot) {
      return;
    }
    const existing = slot.querySelector("input");
    if (existing) {
      // A panel added or removed outside the panel updates the field while
      // the user has not typed a value of their own.
      if (this._geminiAccount === undefined) {
        const discovered = this.#discoveredGeminiDigits();
        if (existing.value !== discovered) {
          existing.value = discovered;
        }
      }
      return;
    }
    const input = document.createElement("input");
    input.id = "varanis-gemini-account";
    input.className = "varanis-quick-gemini-account";
    input.type = "text";
    input.inputMode = "numeric";
    input.autocomplete = "off";
    input.placeholder = "Optional";
    input.setAttribute("data-l10n-id", "varanis-quick-gemini-account");
    input.value = this.#geminiAccountDigits();
    input.maxLength = 2;
    input.addEventListener("input", e => {
      const digits = e.target.value.replace(/\\D+/g, "").slice(0, 2);
      const number = Number(digits);
      e.target.value =
        digits && number >= 1 && number <= 99 ? String(number) : "";
      this._geminiAccount = e.target.value;
      const box = e.target
        .closest(".varanis-quick-site")
        ?.querySelector("moz-checkbox");
      if (box) {
        const target = this.#geminiUrlAndLabel();
        box.label = target.label;
        box.checked = this.#quickUrls().includes(target.url);
      }
    });
    slot.appendChild(input);
  }

  #quickUrls() {
    return this.getWindow().VaranisWebPanels?.quickUrls?.() || [];
  }

  #discoveredGeminiDigits() {
    for (const url of this.#quickUrls()) {
      const match = url.match(/^https:\\/\\/gemini\\.google\\.com\\/u\\/(\\d+)\\/$/);
      const number = match ? Number(match[1]) : NaN;
      if (number >= 1 && number <= 99) {
        return String(number);
      }
    }
    return "";
  }

  #geminiUrlAndLabel() {
    const digits = this.#geminiAccountDigits();
    return {
      url: digits
        ? `https://gemini.google.com/u/${digits}/`
        : "https://gemini.google.com/",
      label: digits ? `Google Gemini ${digits}` : "Google Gemini",
    };
  }

  #quickSites() {
    return [
      { label: "ChatGPT", url: "https://chatgpt.com/" },
      { label: "DeepSeek", url: "https://chat.deepseek.com/" },
      { ...this.#geminiUrlAndLabel(), gemini: true },
      { label: "Claude", url: "https://claude.ai/" },
      { label: "Grok", url: "https://grok.com/" },
      { label: "Qwen", url: "https://chat.qwen.ai/" },
      { label: "Kimi", url: "https://www.kimi.com/" },
      { label: "Z.ai", url: "https://chat.z.ai/" },
    ];
  }

  #quickSiteChecked(site) {
    return this.#quickUrls().includes(site.url);
  }

  #toggleQuickSite(e, site) {
    e.stopPropagation();
    const api = this.getWindow().VaranisWebPanels;
    if (!api?.quickToggle) {
      this.requestUpdate();
      return;
    }
    const target = site.gemini ? this.#geminiUrlAndLabel() : site;
    const result = api.quickToggle(target.url, target.label);
    this._quickLimit = result === null;
    this.requestUpdate();
  }
"""),
    ],
    # The expand on hover control becomes the two tabs switches. Website
    # panel strings live here too, the add popup and strip read them.
    "localization/en-US/browser/sidebar.ftl": [
        ("expand-sidebar-on-hover =\n  .label = Expand sidebar on hover",
         ("varanis-auto-hide-tabs =\n  .label = Auto-hide tabs\n\n"
         "varanis-auto-collapse-tabs =\n  .label = Auto-collapse tabs\n\n"
         "varanis-tabs-opposite =\n  .label = Tabs on the opposite side\n\n"
         "varanis-webpanels-toggle =\n  .label = Add websites to sidebar\n\n"
         "varanis-quick-sites-heading = Quick add websites\n\n"
         "varanis-quick-gemini-account =\n  .placeholder = Optional\n  .aria-label = Google Gemini account number\n\n"
         "varanis-quick-gemini-account-label = Account No.\n\n"
         "varanis-webpanel-add-heading = Add website to sidebar\n\n"
         "varanis-webpanel-url-field =\n  .placeholder = https://example.com\n\n"
         "varanis-webpanel-name-field =\n  .placeholder = Name (optional)\n\n"
         "varanis-webpanel-add =\n  .label = Add\n\n"
         "varanis-webpanel-cancel =\n  .label = Cancel\n\n"
         "varanis-webpanel-menu-reload =\n  .label = Reload\n\n"
         "varanis-webpanel-menu-open-tab =\n  .label = Open in a new tab\n\n"
         "varanis-webpanel-menu-remove =\n  .label = Remove website\n\n"
         "varanis-webpanel-error-invalid = Enter a website address that starts with http or https.\n\n"
         "varanis-webpanel-error-limit = You can add up to 8 websites.\n\n"
         "varanis-webpanel-add-tooltip = Add website\n\n"
         "varanis-webpanel-back =\n  .tooltiptext = Back\n\n"
         "varanis-webpanel-forward =\n  .tooltiptext = Forward\n\n"
         "varanis-webpanel-reload =\n  .tooltiptext = Reload\n\n"
         "varanis-workspace-new =\n  .label = New\n\n"
         "varanis-workspace-rename =\n  .label = Rename\n\n"
         "varanis-workspace-delete =\n  .label = Delete\n\n"
         "varanis-workspace-delete-button =\n  .label = Delete\n\n"
         "varanis-workspace-save =\n  .label = Save\n\n"
         "varanis-workspace-new-heading = New workspace\n\n"
         "varanis-workspace-rename-heading = Rename workspace\n\n"
         "varanis-workspace-name-empty = Enter a name.\n\n"
         "varanis-workspace-name-taken = That name is already used.\n\n"
         "varanis-workspace-limit = You can add up to 12 workspaces.\n\n"
         "varanis-workspace-delete-text = Delete \"{ $name }\" and close its { $count } tabs?\n\n")),
    ],
    # Bookmarks use the same card surface as history, open tabs and the
    # customizer. The stock page drops the list straight into the panel.
    "chrome/browser/content/browser/sidebar/sidebar-bookmarks.mjs": [
        ("""      editBookmark,
      deleteBookmark,
      showInFolder,
      paste,
    } = this.#contextMenuItems;

    openAllBookmarks.hidden = false;
    openAllBookmarks.disabled = false;
""",
         """      editBookmark,
      deleteBookmark,
      showInFolder,
      sepAdd,
      addBookmark,
      addFolder,
      addSeparator,
      paste,
    } = this.#contextMenuItems;

    openAllBookmarks.hidden = false;
    openAllBookmarks.disabled = false;
"""),
        ("""      copyLink,
      sepEditCopy,
      sepAdd,
      addBookmark,
      addFolder,
      addSeparator,
      paste,
""",
         """      copyLink,
      sepEditCopy,
      sepCutCopy,
      cut,
      copy,
      sepOpenOptions,
      sepAdd,
      addBookmark,
      addFolder,
      addSeparator,
      paste,
      sepSort,
"""),
        ("      alwaysShownItems: [sepCutCopy, cut, copy],\n",
         "      alwaysShownItems: [],\n"),
        ("""  async getBookmarksList() {
    const tree = await lazy.PlacesUtils.promiseBookmarksTree("root________");
    const { bookmarks } = lazy.PlacesUtils;
    const guidToL10nId = {
      [bookmarks.menuGuid]: "sidebar-bookmarks-folder-menu",
      [bookmarks.toolbarGuid]: "sidebar-bookmarks-folder-toolbar",
      [bookmarks.unfiledGuid]: "sidebar-bookmarks-folder-other",
      [bookmarks.mobileGuid]: "sidebar-bookmarks-folder-mobile",
    };
    this.#normalizeBookmarkNode(tree, guidToL10nId);
    tree.children?.sort((a, b) => {
      if (a.guid === bookmarks.toolbarGuid) {
        return -1;
      }
      if (b.guid === bookmarks.toolbarGuid) {
        return 1;
      }
      return 0;
    });
    return tree;
  }
""",
         """  async getBookmarksList() {
    const win = Services.wm.getMostRecentWindow("navigator:browser");
    await win?.VaranisBookmarks?.ready;
    const container = Services.prefs.getStringPref(
      "varanis.bookmarks.container",
      ""
    );
    const bookmarksGuid = Services.prefs.getStringPref(
      "varanis.bookmarks.folder",
      ""
    );
    if (container) {
      try {
        const tree = await lazy.PlacesUtils.promiseBookmarksTree(container);
        this.#normalizeBookmarkNode(tree, {});
        tree.isRootFolder = true;
        tree.children?.sort((a, b) => {
          if (a.guid === bookmarksGuid) {
            return -1;
          }
          if (b.guid === bookmarksGuid) {
            return 1;
          }
          return 0;
        });
        return tree;
      } catch (e) {}
    }
    return lazy.PlacesUtils.promiseBookmarksTree("root________");
  }
"""),
        # Add actions belong to folders only. The fixed roots cannot be
        # renamed or deleted, and Shortcuts never offers a new folder.
        ("""    openInPrivateWindow.hidden =
      !isBookmark || !lazy.PrivateBrowsingUtils.enabled;
    editBookmark.hidden = isSeparator;
    editBookmark.disabled = isRootFolder;
    paste.hidden = !this.#hasClipboardData();
""",
         """    openInPrivateWindow.hidden =
      !isBookmark || !lazy.PrivateBrowsingUtils.enabled;
    const fixedBookmarks = Services.prefs.getStringPref(
      "varanis.bookmarks.folder",
      ""
    );
    const fixedShortcuts = Services.prefs.getStringPref(
      "varanis.bookmarks.shortcuts",
      ""
    );
    const isFixedFolder =
      isFolder &&
      (this.triggerNode.guid === fixedBookmarks ||
        this.triggerNode.guid === fixedShortcuts);
    const isShortcuts = this.triggerNode.guid === fixedShortcuts;
    editBookmark.hidden = isSeparator || isFixedFolder;
    editBookmark.disabled = isRootFolder;
    deleteBookmark.hidden = isFixedFolder;
    paste.hidden = true;
    sepCutCopy.hidden = true;
    cut.hidden = true;
    copy.hidden = true;
    addSeparator.hidden = true;
    sepOpenOptions.hidden = !isBookmark;
"""),
        ("""    const isSearchResult = isBookmark && !!this.searchQuery;
    showInFolder.hidden = !isSearchResult;
    if (isSearchResult) {
      copyLink.hidden = true;
      paste.hidden = true;
      sepEditCopy.hidden = true;
      sepAdd.hidden = true;
      addBookmark.hidden = true;
      addFolder.hidden = true;
      addSeparator.hidden = true;
    } else {
      sepAdd.hidden = false;
      addBookmark.hidden = false;
      addFolder.hidden = false;
      addSeparator.hidden = false;
    }
""",
         """    const isSearchResult = isBookmark && !!this.searchQuery;
    showInFolder.hidden = !isSearchResult;
    if (isSearchResult) {
      copyLink.hidden = true;
      paste.hidden = true;
      sepEditCopy.hidden = true;
      sepAdd.hidden = true;
      addBookmark.hidden = true;
      addFolder.hidden = true;
      addSeparator.hidden = true;
    } else {
      const canAdd = isFolder;
      sepAdd.hidden = !canAdd;
      addBookmark.hidden = !canAdd;
      addFolder.hidden = !canAdd || isShortcuts;
      addSeparator.hidden = true;
    }
    sepEditCopy.hidden = !isBookmark || isSearchResult;
    sepSort.hidden =
      !isFolder ||
      (editBookmark.hidden && deleteBookmark.hidden && copyLink.hidden);
"""),
        ("""    sepSort.hidden = true;
    sortByName.hidden = true;

    sepCutCopy.hidden = false;
    cut.hidden = isTagContainer;
    copy.hidden = false;
    paste.hidden = true;

    sepEditCopy.hidden = true;
    copyLink.hidden = true;

    sepAdd.hidden = true;
    addBookmark.hidden = true;
    addFolder.hidden = true;
    addSeparator.hidden = true;
  }
""",
         """    sepSort.hidden = true;
    sortByName.hidden = true;

    sepCutCopy.hidden = true;
    cut.hidden = true;
    copy.hidden = true;
    paste.hidden = true;

    sepEditCopy.hidden = true;
    copyLink.hidden = true;

    sepAdd.hidden = true;
    addBookmark.hidden = true;
    addFolder.hidden = true;
    addSeparator.hidden = true;
  }
"""),
        ("""    sepSort.hidden = true;
    sortByName.hidden = true;

    sepCutCopy.hidden = false;
    cut.hidden = false;
    copy.hidden = false;
    paste.hidden = !this.#hasClipboardData();

    sepEditCopy.hidden = true;
    copyLink.hidden = true;
  }
""",
         """    sepSort.hidden = true;
    sortByName.hidden = true;

    sepCutCopy.hidden = true;
    cut.hidden = true;
    copy.hidden = true;
    paste.hidden = true;

    sepEditCopy.hidden = true;
    copyLink.hidden = true;

    sepAdd.hidden = true;
    addBookmark.hidden = true;
    addFolder.hidden = true;
    addSeparator.hidden = true;
  }
"""),

        ("""    return html`
      <h3
        data-l10n-id="firefoxview-search-results-header"
        data-l10n-args=${JSON.stringify({
          query: escapeHtmlEntities(this.searchQuery),
        })}
      ></h3>
      <span
        data-l10n-id="firefoxview-search-results-count"
        data-l10n-args=${JSON.stringify({ count: this.searchResults.length })}
      ></span>
      <sidebar-bookmark-list
        maxTabsLength="-1"
        secondaryActionClass="delete-button"
        .tabItems=${this.searchResults}
        @fxview-tab-list-primary-action=${this.onPrimaryAction}
        @fxview-tab-list-secondary-action=${this.onSecondaryAction}
        @fxview-tab-list-middleclick-action=${this.onPrimaryAction}
      ></sidebar-bookmark-list>
    `;""",
         """    return html`<moz-card
      data-l10n-id="firefoxview-search-results-header"
      data-l10n-args=${JSON.stringify({
        query: escapeHtmlEntities(this.searchQuery),
      })}
    >
      <span
        slot="secondary-header"
        data-l10n-id="firefoxview-search-results-count"
        data-l10n-args=${JSON.stringify({ count: this.searchResults.length })}
      ></span>
      <sidebar-bookmark-list
        maxTabsLength="-1"
        secondaryActionClass="delete-button"
        .tabItems=${this.searchResults}
        @fxview-tab-list-primary-action=${this.onPrimaryAction}
        @fxview-tab-list-secondary-action=${this.onSecondaryAction}
        @fxview-tab-list-middleclick-action=${this.onPrimaryAction}
      ></sidebar-bookmark-list>
    </moz-card>`;"""),
        ("""            () =>
              html`<sidebar-bookmark-list
                maxTabsLength="-1"
                secondaryActionClass="delete-button"
                .tabItems=${this.bookmarks.children?.filter(
                  b =>
                    b.children &&
                    (b.children.length ||
                      b.guid !== lazy.PlacesUtils.bookmarks.mobileGuid)
                ) ?? []}
                .expandedFolderGuids=${this.#expandedFolderGuids}
                @fxview-tab-list-primary-action=${this.onPrimaryAction}
                @fxview-tab-list-secondary-action=${this.onSecondaryAction}
                @fxview-tab-list-middleclick-action=${this.onPrimaryAction}
                @bookmark-folder-toggle=${this.#onFolderToggle}
                @bookmark-folder-middleclick=${({ detail }) =>
                  this.#openBookmarks([detail])}
              ></sidebar-bookmark-list>`
""",
         """            () =>
              html`<moz-card><sidebar-bookmark-list
                maxTabsLength="-1"
                secondaryActionClass="delete-button"
                .tabItems=${this.bookmarks.children?.filter(
                  b =>
                    b.children &&
                    (b.children.length ||
                      b.guid !== lazy.PlacesUtils.bookmarks.mobileGuid)
                ) ?? []}
                .expandedFolderGuids=${this.#expandedFolderGuids}
                @fxview-tab-list-primary-action=${this.onPrimaryAction}
                @fxview-tab-list-secondary-action=${this.onSecondaryAction}
                @fxview-tab-list-middleclick-action=${this.onPrimaryAction}
                @bookmark-folder-toggle=${this.#onFolderToggle}
                @bookmark-folder-middleclick=${({ detail }) =>
                  this.#openBookmarks([detail])}
              ></sidebar-bookmark-list></moz-card>`
"""),
    ],
    # Every sidebar page imports SidebarPage, so one import here registers the
    # card element for history, bookmarks, synced tabs and open tabs.
    "chrome/browser/content/browser/sidebar/sidebar-page.mjs": [
        (('// eslint-disable-next-line import/no-unassigned-import\n'
         'import "chrome://browser/content/sidebar/sidebar-panel-header.mjs";'),
         ('// eslint-disable-next-line import/no-unassigned-import\n'
         'import "chrome://browser/content/sidebar/sidebar-panel-header.mjs";\n'
         '// eslint-disable-next-line import/no-unassigned-import\n'
         'import "chrome://global/content/elements/moz-card.mjs";')),
    ],
    # The shared import above replaces this one.
    "chrome/browser/content/browser/sidebar/sidebar-syncedtabs.html": [
        ("""    <script
      type="module"
      src="chrome://global/content/elements/moz-card.mjs"
    ></script>
""", ""),
    ],
    # Workspace toggles in the Tabs and browsing pane. Containers are removed
    # from the UI here: pref entry, settings, group and subpage.
    "chrome/browser/content/browser/preferences/config/tabs-browsing.mjs": [
        (('  { id: "browser.tabs.groups.smart.enabled", type: "bool" },\n'
         '  { id: "privacy.userContext.ui.enabled", type: "bool" },\n\n'
         '  { id: "privacy.userContext.enabled", type: "bool" },\n\n'),
         ('  { id: "browser.tabs.groups.smart.enabled", type: "bool" },\n'
         '  { id: "varanis.workspaces.enabled", type: "bool" },\n'
         '  { id: "varanis.workspaces.scrollSwitch", type: "bool" },\n'
         '  { id: "toolkit.tabbox.switchByScrolling", type: "bool" },\n\n')),
        ("""// "Containers" tabs settings
Preferences.addSetting({
  id: "privacyUserContextUI",
  pref: "privacy.userContext.ui.enabled",
});
Preferences.addSetting({
  id: "browserContainersbox",
  deps: ["privacyUserContextUI"],
  visible: ({ privacyUserContextUI }) => !!privacyUserContextUI.value,
});
Preferences.addSetting({
  id: "browserContainersCheckbox",
  pref: "privacy.userContext.enabled",
  controllingExtensionInfo: {
    storeId: "privacy.containers",
    l10nId: "extension-controlling-privacy-containers",
  },
  async promptToCloseTabsAndDisable(count, setting) {
    let [title, message, okButton, cancelButton] =
      await document.l10n.formatValues([
        { id: "containers-disable-alert-title" },
        { id: "containers-disable-alert-desc", args: { tabCount: count } },
        { id: "containers-disable-alert-ok-button", args: { tabCount: count } },
        { id: "containers-disable-alert-cancel-button" },
      ]);

    let buttonFlags =
      Ci.nsIPrompt.BUTTON_TITLE_IS_STRING * Ci.nsIPrompt.BUTTON_POS_0 +
      Ci.nsIPrompt.BUTTON_TITLE_IS_STRING * Ci.nsIPrompt.BUTTON_POS_1;

    let rv = Services.prompt.confirmEx(
      window,
      title,
      message,
      buttonFlags,
      okButton,
      cancelButton,
      null,
      null,
      {}
    );

    // User confirmed - disable containers and close container tabs.
    if (rv == 0) {
      await lazy.ContextualIdentityService.closeContainerTabs();
      setting.pref.value = false;
    }

    // Keep the checkbox checked when the user opts not to close tabs.
    return true;
  },
  set(val, _, setting) {
    // When enabling container tabs, just set the pref value.
    if (val) {
      return val;
    }

    // When disabling container tabs, check if there are container tabs currently
    // open. If there aren't, then proceed with disabling.
    let count = lazy.ContextualIdentityService.countContainerTabs();
    if (count == 0) {
      return false;
    }

    // When disabling container tabs with container tabs currently open show a
    // dialog to determine whether or not the tabs should be closed.
    return this.promptToCloseTabsAndDisable(count, setting);
  },
});
Preferences.addSetting({
  id: "browserContainersSettings",
  deps: ["browserContainersCheckbox"],
  /**
   * Displays container panel for customising and adding containers.
   */
  onUserClick: () => {
    window.gotoPref("containers");
  },
  disabled: ({ browserContainersCheckbox }) => !browserContainersCheckbox.value,
});

""", ""),
        (('  ContextualIdentityService:\n'
         '    "resource://gre/modules/ContextualIdentityService.sys.mjs",\n'), ""),
        ("""      {
        id: "browserContainersbox",
        control: "moz-fieldset",
        l10nId: "tabs-containers-heading",
        headingLevel: 3,
        items: [
          {
            id: "browserContainersCheckbox",
            l10nId: "browser-containers-enabled-2",
            supportPage: "containers",
          },
          {
            id: "browserContainersSettings",
            loadPane: "containers",
            l10nId: "browser-containers-settings-2",
            control: "moz-box-button",
          },
        ],
      },
""", ""),
        ("""SettingGroupManager.registerGroups({
""",
         """Preferences.addSetting({
  id: "varanisWorkspaces",
});
Preferences.addSetting({
  id: "varanisWorkspacesEnabled",
  pref: "varanis.workspaces.enabled",
});
Preferences.addSetting({
  id: "varanisWorkspaceScroll",
  pref: "varanis.workspaces.scrollSwitch",
  deps: ["varanisWorkspacesEnabled"],
  disabled: ({ varanisWorkspacesEnabled }) => !varanisWorkspacesEnabled.value,
});
Preferences.addSetting({
  id: "varanisTabScroll",
  pref: "toolkit.tabbox.switchByScrolling",
});

SettingGroupManager.registerGroups({
"""),
        ("""          {
            id: "warnOnQuitKey",
            l10nId: "ask-on-quit-with-key",
          },
        ],
      },
    ],
""",
         """          {
            id: "warnOnQuitKey",
            l10nId: "ask-on-quit-with-key",
          },
        ],
      },
      {
        id: "varanisWorkspaces",
        control: "moz-fieldset",
        l10nId: "varanis-workspaces-heading",
        controlAttrs: {
          headingLevel: 3,
        },
        items: [
          {
            id: "varanisWorkspacesEnabled",
            l10nId: "varanis-workspaces-enabled",
          },
          {
            id: "varanisWorkspaceScroll",
            l10nId: "varanis-workspaces-scroll",
          },
          {
            id: "varanisTabScroll",
            l10nId: "varanis-tabs-scroll",
          },
        ],
      },
    ],
"""),
        ('  { id: "layers.acceleration.disabled", type: "bool", inverted: true },\n',
         ('  { id: "layers.acceleration.disabled", type: "bool", inverted: true },\n'
         '  { id: "media.ffmpeg.vaapi.enabled", type: "bool" },\n')),
        ("""Preferences.addSetting({
  id: "allowHWAccel",
  pref: "layers.acceleration.disabled",
  deps: ["useRecommendedPerformanceSettings"],
  visible({ useRecommendedPerformanceSettings }) {
    return !useRecommendedPerformanceSettings.value;
  },
});
""",
         """Preferences.addSetting({
  id: "allowHWAccel",
  pref: "layers.acceleration.disabled",
  deps: ["useRecommendedPerformanceSettings"],
  visible({ useRecommendedPerformanceSettings }) {
    return !useRecommendedPerformanceSettings.value;
  },
});
Preferences.addSetting({
  id: "allowVAAPI",
  pref: "media.ffmpeg.vaapi.enabled",
  deps: ["useRecommendedPerformanceSettings"],
  visible({ useRecommendedPerformanceSettings }) {
    return !useRecommendedPerformanceSettings.value;
  },
});
"""),
        ("""      {
        id: "allowHWAccel",
        l10nId: "performance-allow-hw-accel",
      },
""",
         """      {
        id: "allowHWAccel",
        l10nId: "performance-allow-hw-accel",
      },
      {
        id: "allowVAAPI",
        l10nId: "performance-allow-vaapi",
      },
"""),
    ],
    "chrome/browser/content/browser/preferences/dialogs/syncChooseWhatToSync.xhtml": [
        ("""      <html:div class="sync-engine-bookmarks">
        <checkbox
          id="syncEngineBookmarks"
          data-l10n-id="sync-engine-bookmarks"
          preference="services.sync.engine.bookmarks"
        />
      </html:div>
""", ""),
        ("""      <html:div class="sync-engine-tabs">
        <checkbox
          id="syncEngineTabs"
          data-l10n-id="sync-engine-tabs"
          preference="services.sync.engine.tabs"
        />
      </html:div>
""", ""),
    ],
    "chrome/browser/content/browser/preferences/dialogs/syncChooseWhatToSync.js": [
        ("""      let checkboxValue = document.getElementById(checkboxId).checked;
""",
         """      let checkbox = document.getElementById(checkboxId);
      if (!checkbox) {
        continue;
      }
      let checkboxValue = checkbox.checked;
"""),
    ],
    "chrome/browser/content/browser/preferences/preferences.xhtml": [
        ('  <link rel="shortcut icon" href="chrome://global/skin/icons/settings.svg"/>',
         '  <link rel="shortcut icon" type="image/svg+xml" href="chrome://branding/content/favicon.svg"/>'),
        ("""      <html:moz-page-nav-button id="category-tabs-browsing"
        view="paneTabsBrowsing"
        iconsrc="chrome://global/skin/icons/cursor-arrow.svg"
        data-l10n-id="pane-tabs-browsing-title2">
      </html:moz-page-nav-button>
""",
         """      <html:moz-page-nav-button id="category-tabs-browsing"
        view="paneTabsBrowsing"
        iconsrc="chrome://global/skin/icons/cursor-arrow.svg"
        data-l10n-id="pane-tabs-browsing-title2">
      </html:moz-page-nav-button>
      <html:moz-page-nav-button id="category-shortcuts"
        view="paneShortcuts"
        iconsrc="chrome://global/skin/icons/settings.svg"
        data-l10n-id="varanis-shortcuts-section">
      </html:moz-page-nav-button>
"""),
    ],
    "chrome/browser/content/browser/preferences/preferences.js": [
        ("""  tabsBrowsing: {
    l10nId: "tabs-browsing-section",
""", """  shortcuts: {
    l10nId: "varanis-shortcuts-section",
    iconSrc: "chrome://global/skin/icons/settings.svg",
    groupIds: ["varanisShortcuts"],
    module:
      "chrome://browser/content/preferences/config/varanis-shortcuts.mjs",
    visible: () => true,
  },
  tabsBrowsing: {
    l10nId: "tabs-browsing-section",
"""),
        ("""  containers: {
    parent: srdSectionEnabled("tabsBrowsing") ? "tabsBrowsing" : "general",
    l10nId: "containers-section-header2",
    groupIds: ["containers"],
    module: "chrome://browser/content/preferences/config/containers.mjs",
  },
""", ""),
    ],
    # Panel open and close transitions like every other sidebar state change.
    # Stock flips the box on and off with no animation at all. The call is
    # left un-awaited on purpose: it reads the from rects first, yields, then
    # reads the to rects once the toggle below has landed.
    "chrome/browser/content/browser/sidebar/browser-sidebar.js": [
        (("      this.selectMenuItem(commandID);\n"
         "      this._box.hidden = this._splitter.hidden = false;"),
         ("      this.selectMenuItem(commandID);\n"
         "      if (this._animationEnabled && !window.gReduceMotion) {\n"
         "        this._animateSidebarContainer();\n"
         "      }\n"
         "      this._box.hidden = this._splitter.hidden = false;")),
        # Panels keep their page when the sidebar hides. Stock unloads to
        # about:blank, which loses state and forces a reload on reopen.
        (("    // Replace the document currently displayed in the sidebar with about:blank\n"
         "    // so that we can free memory by unloading the page. We need to explicitly\n"
         "    // create a new content viewer because the old one doesn't get destroyed\n"
         "    // until about:blank has loaded (which does not happen as long as the\n"
         "    // element is hidden).\n"
         "    this.browser.setAttribute(\"src\", \"about:blank\");\n"
         "    this.browser.docShell?.createAboutBlankDocumentViewer(null, null);\n"
         "\n"
         "    this._box.removeAttribute(\"checked\");\n"
         "    this._box.removeAttribute(\"context\");\n"
         "    this._box.hidden = this._splitter.hidden = true;"),
         ("    if (this._animationEnabled && !window.gReduceMotion) {\n"
         "      this._animateSidebarContainer();\n"
         "    }\n"
         "    this._box.removeAttribute(\"checked\");\n"
         "    this._box.removeAttribute(\"context\");\n"
         "    this._box.hidden = this._splitter.hidden = true;")),
    ],
    "chrome/browser/content/branding/aboutDialog.css": [
        ("#20123a", "#262626"),
        ("hsla(235, 43%, 10%, 0.5)", "#2e2e2e"),
    ],
    "chrome/browser/content/browser/contentSearchHandoffUI.css": [
        ("--content-search-handoff-ui-border-radius: var(--border-radius-circle);",
         "--content-search-handoff-ui-border-radius: 8px;"),
    ],
    "chrome/browser/content/browser/firefoxview/firefoxview.css": [
        ("#0061e0", "var(--fg-accent)"), ("#00ddff", "var(--fg-accent)"),
        ("--newtab-background-color: light-dark(#f9f9fb, #2b2a33);",
         "--newtab-background-color: light-dark(#fafafa, #1f1f1f);"),
    ],
    "chrome/browser/content/browser/aboutwelcome/aboutwelcome.css": [
        ("#0061E0", "var(--fg-accent)"), ("#00DDFF", "var(--fg-accent)"), ("#9059FF", "var(--fg-accent)"),
    ],
    "chrome/browser/content/browser/protections.css": [
        ("#0250bb", "var(--fg-accent)"), ("#9059ff", "var(--fg-accent)"),
    ],
    "chrome/browser/content/browser/backup/archive.css": [
        ("#0060df", "var(--fg-accent)"), ("#0250bb", "var(--fg-accent)"),
    ],
    "chrome/browser/builtin-addons/webcompat/about-compat/aboutCompat.css": [
        ("#0061e0", "var(--fg-accent)"), ("#00ddff", "var(--fg-accent)"),
    ],
    "chrome/browser/builtin-addons/newtab/data/css/activity-stream.css": [
        ("#20123A", "#171717"), ("#fbfbfe", "#fafafa"),
        ("#F9F9FB", "#fafafa"), ("#2B2A33", "#1f1f1f"),
    ] + NEWTAB_TOKEN_PAIRS,
    "chrome/browser/builtin-addons/newtab/data/css/nova/activity-stream.css": [
        ("#20123A", "#171717"), ("#fbfbfe", "#fafafa"),
        ("#F9F9FB", "#fafafa"), ("#2B2A33", "#1f1f1f"),
    ] + NEWTAB_TOKEN_PAIRS + NEWTAB_NOVA_ONLY,
    "chrome/browser/builtin-addons/newtab/data/content/activity-stream.bundle.js": [
        # A fixed limit replaces rows. Every offered limit is a multiple of
        # the 3, 6 and 8 column breakpoints, so all rows stay full.
        ("""const TOP_SITES_DEFAULT_ROWS = 1;
const TOP_SITES_MAX_SITES_PER_ROW = 8;""",
         """const TOP_SITES_DEFAULT_ROWS = 1;
const TOP_SITES_MAX_SITES_PER_ROW = 8;
function varanisShortcutLimit(value) {
  const limit = Number(value) || 24;
  return Math.max(24, Math.floor(limit / 24) * 24);
}"""),
        # Logo stays centered at any row count. Stock moves it aside past 2 rows.
        ("const logoShouldBeCentered = !pocketEnabled && !hasContentWidgets && !hasManyTopSitesRows;",
         "const logoShouldBeCentered = true;"),
        # Shortcuts are bookmarks now. The menu only opens them or deletes the
        # bookmark. Pin, edit, dismiss and history deletion are gone.
        ("""const TOP_SITES_CONTEXT_MENU_OPTIONS = [
  "CheckPinTopSite",
  "EditTopSite",
  "Separator",
  "OpenInNewWindow",
  "OpenInPrivateWindow",
  "Separator",
  "BlockUrl",
  "DeleteUrl",
];
""",
         """const TOP_SITES_CONTEXT_MENU_OPTIONS = [
  "OpenInNewWindow",
  "OpenInPrivateWindow",
  "DeleteShortcut",
];
"""),
        ("""  EditTopSite: (site, index) => ({
""",
         """  DeleteShortcut: site => ({
    ...LinkMenuOptions.UnpinTopSite(site),
    id: "newtab-menu-delete-shortcut",
    icon: "delete",
  }),
  EditTopSite: (site, index) => ({
"""),
        # Slot count ignores the experiment config and uses the plain default.
        ("TopSitesMaxSitesPerRow: prefs.trainhopConfig?.topSites?.maxSitesPerRow ?? prefs.topSitesMaxSitesPerRow ?? TOP_SITES_MAX_SITES_PER_ROW",
         "TopSitesMaxSitesPerRow: prefs.topSitesMaxSitesPerRow ?? TOP_SITES_MAX_SITES_PER_ROW"),
        # Add tile starts in the first free slot. Stock starts it at the last
        # slot when the grid is empty, so the first shortcut pins there and
        # the add tile has nowhere left to go.
        ("    let targetPosition = topSites.length - 1;",
         "    let targetPosition = 0;"),
        # One fixed shortcut limit replaces the row setting. The limit is a
        # multiple of the 3, 6 and 8 column breakpoints, so a full grid has
        # even rows at every width. The add tile only occupies a free slot.
        ("""  _getVisibleTopSites() {
    const novaEnabled = this.props.Prefs.values[TopSites_PREF_NOVA_ENABLED];
    let sitesPerRow = this.props.TopSitesMaxSitesPerRow;
    if (novaEnabled) {
      sitesPerRow = getTopSiteGridCols(sitesPerRow);
    } else if (!globalThis.matchMedia("(min-width: 1072px)").matches) {
      sitesPerRow = 6;
    } else if (sitesPerRow > 8 && !globalThis.matchMedia("(min-width: 1374px)").matches) {
      sitesPerRow = 8;
    }
    return this.props.TopSites.rows.slice(0, this.props.TopSitesRows * sitesPerRow);
  }""",
         """  _getVisibleTopSites() {
    return this.props.TopSites.rows.slice(
      0,
      varanisShortcutLimit(this.props.VaranisShortcutsMax)
    );
  }"""),
        ("""    let topSites = this.props.TopSites.rows.slice();
    topSites.length = (this.props.TopSitesRows ?? 0) * (this.props.topSitesMaxSitesPerRow ?? TOP_SITES_MAX_SITES_PER_ROW);""",
         """    const maxShortcuts = varanisShortcutLimit(
      this.props.VaranisShortcutsMax
    );
    let topSites = this.props.TopSites.rows
      .filter(site => !site?.isAddButton)
      .slice(0, maxShortcuts);
    topSites.length = maxShortcuts;"""),
        ("""    TopSitesRows: prefs.topSitesRows,
    TopSitesMaxSitesPerRow: prefs.topSitesMaxSitesPerRow ?? TOP_SITES_MAX_SITES_PER_ROW
  };""",
         """    VaranisShortcutsMax: prefs.varanisShortcutsMax ?? 24,
    TopSitesMaxSitesPerRow: prefs.topSitesMaxSitesPerRow ?? TOP_SITES_MAX_SITES_PER_ROW
  };"""),
        ("""      TopSites: props.TopSites,
      TopSitesRows: props.TopSitesRows,
      topSitesMaxSitesPerRow: props.TopSitesMaxSitesPerRow,""",
         """      TopSites: props.TopSites,
      VaranisShortcutsMax: props.VaranisShortcutsMax,
      topSitesMaxSitesPerRow: props.TopSitesMaxSitesPerRow,"""),
        # Rows are gone. The one Shortcuts toggle stays, and the limit select
        # replaces the row count. Both limits are a multiple of 3, 6 and 8.
        ('''/*#__PURE__*/external_React_default().createElement("moz-select", ContentSection_extends({
      id: "row-selector",
      className: "selector",
      name: "row-count",
      "data-preference": "topSitesRows",
      value: topSitesRowsCount,
      "aria-labelledby": "custom-shortcuts-title",
      onChange: this.onPreferenceSelect
      // @nova-cleanup(remove-conditional): Remove novaEnabled conditional and spread operator, keep the attributes
    }, novaEnabled && {
      "data-l10n-id": "newtab-custom-row-description",
      inputLayout: "inline-end"
    }), [1, 2, 3, 4].map(num =>
    // @nova-cleanup(remove-conditional): Remove the conditional and "else" block after Nova lands
    novaEnabled ? /*#__PURE__*/external_React_default().createElement("moz-option", {
      key: num,
      value: String(num),
      label: String(num)
    }) : /*#__PURE__*/external_React_default().createElement("moz-option", {
      key: num,
      value: String(num),
      "data-l10n-id": "newtab-custom-row-selector2",
      "data-l10n-args": `{"num": ${num}}`
    })))))))),''',
         '''/*#__PURE__*/external_React_default().createElement("moz-select", {
      id: "shortcut-limit",
      className: "selector",
      name: "shortcut-limit",
      "data-preference": "varanisShortcutsMax",
      value: String(shortcutsMax),
      "aria-label": "Maximum shortcuts",
      onChange: this.onPreferenceSelect
    }, [24, 48].map(num => /*#__PURE__*/external_React_default().createElement("moz-option", {
      key: num,
      value: String(num),
      label: `${num} shortcuts`
    })))))))),'''),
        ("""      showInferredPersonalizationEnabled: prefs[Base_PREF_INFERRED_PERSONALIZATION_USER],
      topSitesRowsCount: prefs.topSitesRows,
      weatherEnabled:""",
         """      showInferredPersonalizationEnabled: prefs[Base_PREF_INFERRED_PERSONALIZATION_USER],
      shortcutsMax: Number(prefs.varanisShortcutsMax) || 24,
      weatherEnabled:"""),
        ("""      showInferredPersonalizationEnabled,
      topSitesRowsCount
    } = enabledSections;""",
         """      showInferredPersonalizationEnabled,
      shortcutsMax
    } = enabledSections;"""),
        # Hold a newtab dialog on screen long enough to fade out. React unmounts
        # the node the instant the edit state clears, which leaves nothing for a
        # close transition to animate. fgDeferDialogClose puts .fg-closing on
        # the dialog, waits for the transition, and only then lets the state go.
        ("class _TopSites extends (external_React_default()).PureComponent {",
         """// Varanis. Hold a newtab dialog on screen long enough to fade out.
function fgDeferDialogClose(selector, done) {
  var dialog = globalThis.document?.querySelector(selector);
  if (!dialog || dialog.fgClosing) {
    done();
    return;
  }
  dialog.fgClosing = true;
  dialog.classList.add("fg-closing");
  var settled = false;
  var finish = () => {
    if (settled) {
      return;
    }
    settled = true;
    dialog.removeEventListener("transitionend", finish);
    dialog.classList.remove("fg-closing");
    dialog.fgClosing = false;
    done();
  };
  dialog.addEventListener("transitionend", finish);
  // Fallback for reduced motion, where nothing transitions at all.
  globalThis.setTimeout(finish, 400);
}
class _TopSites extends (external_React_default()).PureComponent {"""),
        ("""  onEditFormClose() {
    this.props.dispatch(actionCreators.UserEvent({
      source: TOP_SITES_SOURCE,
      event: "TOP_SITES_EDIT_CLOSE"
    }));
    this.props.dispatch({
      type: actionTypes.TOP_SITES_CANCEL_EDIT
    });
  }""",
         """  onEditFormClose() {
    fgDeferDialogClose(".edit-topsites-wrapper .modalOverlayOuter", () => {
      this.props.dispatch(actionCreators.UserEvent({
        source: TOP_SITES_SOURCE,
        event: "TOP_SITES_EDIT_CLOSE"
      }));
      this.props.dispatch({
        type: actionTypes.TOP_SITES_CANCEL_EDIT
      });
    });
  }"""),
        ("""  onSearchShortcutsFormClose() {
    this.props.dispatch(actionCreators.UserEvent({
      source: TOP_SITES_SOURCE,
      event: "SEARCH_EDIT_CLOSE"
    }));
    this.props.dispatch({
      type: actionTypes.TOP_SITES_CLOSE_SEARCH_SHORTCUTS_MODAL
    });
  }""",
         """  onSearchShortcutsFormClose() {
    fgDeferDialogClose(".edit-search-shortcuts .modalOverlayOuter", () => {
      this.props.dispatch(actionCreators.UserEvent({
        source: TOP_SITES_SOURCE,
        event: "SEARCH_EDIT_CLOSE"
      }));
      this.props.dispatch({
        type: actionTypes.TOP_SITES_CLOSE_SEARCH_SHORTCUTS_MODAL
      });
    });
  }"""),
        # Every slot stays visible. Stock caps rows at 6 and 8 per viewport
        # width, which hides the add tile on narrower windows. Row length
        # is fixed at 8 by CSS instead.
        ("""      if (novaEnabled) {
        if (i >= maxSmallVisibleIndex) {
          slotProps.className = "nova-hide-for-s";
        } else if (i >= maxNarrowVisibleIndex) {
          slotProps.className = "nova-hide-for-xs";
        }
      } else if (i >= maxSmallVisibleIndex) {
        slotProps.className = "hide-for-small";
      } else if (i >= maxNarrowVisibleIndex) {
        slotProps.className = "hide-for-narrow";
      }""",
         ""),
        ("""    // On narrow viewports, we only show 6 sites per row. We'll mark the rest as
    // .hide-for-narrow to hide in CSS via @media query.
    const novaEnabled = this.props.Prefs.values["nova.enabled"];
    const maxNarrowVisibleIndex = props.TopSitesRows * 6;
    const maxSmallVisibleIndex = props.TopSitesRows * 8;
""",
         ""),
        # Wallpaper uploads. Stock keeps one custom image. The list pref keeps
        # several, shown as a grid in the custom wallpaper subpanel. The
        # subpanel already scrolls, so only the slots are added.
        ("""      case "firefox":
        fluent_id = "newtab-wallpaper-category-title-firefox";
        break;
    }
    this.setState({
      activeCategoryFluentID: fluent_id
    });""",
         """      case "firefox":
        fluent_id = "newtab-wallpaper-category-title-firefox";
        break;
      case "custom-wallpaper":
        fluent_id = "newtab-wallpaper-title";
        break;
    }
    this.setState({
      activeCategoryFluentID: fluent_id
    });"""),
        ("""  handleWallpaperListEntered() {
    this.arrowButtonRef.current?.focus();
  }

  // Record user interaction when changing wallpaper and reseting wallpaper to default""",
         """  handleWallpaperListEntered() {
    this.arrowButtonRef.current?.focus();
  }

  handleUploadedSelect(uuid, theme) {
    this.props.setPref("newtabWallpapers.customWallpaper.uuid", uuid);
    this.props.setPref(
      "newtabWallpapers.customWallpaper.theme",
      theme || "dark"
    );
    this.props.setPref("newtabWallpapers.wallpaper", "custom");
    this.props.setPref("newtabWallpapers.initialWallpaper", "");
    this.props.setPref("newtabWallpapers.user.enabled", true);
  }

  handleUploadedRemove(event, uuid) {
    event.preventDefault();
    event.stopPropagation();
    this.props.dispatch(
      actionCreators.OnlyToMain({
        type: actionTypes.WALLPAPER_REMOVE_UPLOAD,
        data: { uuid },
      })
    );
  }

  // Record user interaction when changing wallpaper and reseting wallpaper to default"""),
        ("""    const wallpapersUserEnabled = prefs["newtabWallpapers.user.enabled"];
    const selectedWallpaper = prefs["newtabWallpapers.wallpaper"];""",
         """    const wallpapersUserEnabled = prefs["newtabWallpapers.user.enabled"];
    const selectedWallpaper = prefs["newtabWallpapers.wallpaper"];
    let uploadedWallpapers = [];
    try {
      uploadedWallpapers = JSON.parse(
        prefs["newtabWallpapers.customWallpaper.list"] || "[]"
      );
    } catch (e) {
      uploadedWallpapers = [];
    }
    if (!Array.isArray(uploadedWallpapers)) {
      uploadedWallpapers = [];
    }
    uploadedWallpapers = uploadedWallpapers.filter(item => item && item.uuid);
    const activeUuid = prefs["newtabWallpapers.customWallpaper.uuid"];
    if (!uploadedWallpapers.length && activeUuid) {
      uploadedWallpapers = [
        {
          uuid: activeUuid,
          theme: prefs["newtabWallpapers.customWallpaper.theme"] || "dark",
        },
      ];
    }"""),
        ("""        const activeWallpaperObj = activeWallpaper && sortedList.find(wp => wp.title === activeWallpaper);
        // Detect custom solid color
        const isCustomSolidColor = category === "solid-colors" && activeWallpaper.startsWith("solid-color-picker");
        const thumbnail = activeWallpaperObj || sortedList[0];""",
         """        const activeWallpaperObj = activeWallpaper && sortedList.find(wp => wp.title === activeWallpaper);
        // Detect custom solid color
        const isCustomSolidColor = category === "solid-colors" && activeWallpaper.startsWith("solid-color-picker");
        const customWallpaper = category === "custom-wallpaper" ? uploadedWallpapers.find(item => item.uuid === activeUuid) || uploadedWallpapers[0] : null;
        const hasCustomWallpaper = !!customWallpaper;
        const thumbnail = activeWallpaperObj || sortedList[0];"""),
        ("""          case "custom-wallpaper":
            // @nova-cleanup(remove-conditional): Remove novaEnabled conditional and always use newtab-wallpaper-add-an-image
            fluent_id = novaEnabled ? "newtab-wallpaper-add-an-image" : "newtab-wallpaper-upload-image";
            break;""",
         """          case "custom-wallpaper":
            // @nova-cleanup(remove-conditional): Remove novaEnabled conditional and always use newtab-wallpaper-add-an-image
            fluent_id = hasCustomWallpaper ? "newtab-wallpaper-title" : novaEnabled ? "newtab-wallpaper-add-an-image" : "newtab-wallpaper-upload-image";
            break;"""),
        ("""        } else {
          style.backgroundColor = thumbnail?.solid_color || "";
        }""",
         """        } else {
          style.backgroundColor = thumbnail?.solid_color || "";
        }
        if (customWallpaper) {
          style.backgroundImage = `url(moz-newtab-wallpaper://${customWallpaper.uuid})`;
          style.backgroundPosition = "center";
          style.backgroundColor = "";
        }"""),
        ("""        const isCategorySelected = wallpapersUserEnabled && (activeWallpaperObj || isCustomSolidColor);""",
         """        const isCustomWallpaperActive = category === "custom-wallpaper" && selectedWallpaper === "custom";
        const isCategorySelected = wallpapersUserEnabled && (activeWallpaperObj || isCustomSolidColor || isCustomWallpaperActive);"""),
        ("""          className: `wallpaper-input
                      ${category === "custom-wallpaper" ? "theme-custom-wallpaper" : ""}
                      ${isCategorySelected ? "selected" : ""}`,""",
         """          className: `wallpaper-input
                      ${category === "custom-wallpaper" ? "theme-custom-wallpaper" : ""}
                      ${customWallpaper ? "fg-has-upload" : ""}
                      ${isCategorySelected ? "selected" : ""}`,"""),
        ("""            if (category !== "custom-wallpaper") {
              this.handleCategory(event);
            } else {
              this.handleUpload();
            }""",
         """            this.handleCategory(event);"""),
        ("""      }), colorPickerInput)))))""",
         """      }), activeCategory === "custom-wallpaper" ? [
        ...uploadedWallpapers.map(item => /*#__PURE__*/external_React_default().createElement("div", {
          className: "fg-wallpaper-slot",
          key: `upload-${item.uuid}`
        }, /*#__PURE__*/external_React_default().createElement("input", {
          type: "radio",
          name: `wallpaper-upload-${item.uuid}`,
          id: `wallpaper-upload-${item.uuid}`,
          className: "wallpaper-input fg-uploaded-wallpaper",
          style: {
            backgroundImage: `url(moz-newtab-wallpaper://${item.uuid})`
          },
          checked: selectedWallpaper === "custom" && item.uuid === activeUuid,
          onChange: () => this.handleUploadedSelect(item.uuid, item.theme),
          "aria-label": "Uploaded wallpaper"
        }), /*#__PURE__*/external_React_default().createElement("button", {
          type: "button",
          className: "fg-wallpaper-remove",
          title: "Remove wallpaper",
          "aria-label": "Remove wallpaper",
          onClick: event => this.handleUploadedRemove(event, item.uuid)
        }))),
        /*#__PURE__*/external_React_default().createElement("div", {
          className: "fg-wallpaper-slot fg-wallpaper-add-slot",
          key: "fg-add-wallpaper"
        }, /*#__PURE__*/external_React_default().createElement("button", {
          type: "button",
          className: "wallpaper-input theme-custom-wallpaper fg-wallpaper-add",
          title: "Add an image",
          "aria-label": "Add an image",
          onClick: this.handleUpload
        }))
      ] : colorPickerInput)))))"""),
    ],
    # New tab wallpapers. Varanis offers only the custom upload from the PC,
    # so the stock wallpaper records are not read. The category dispatch below
    # the removed block still runs, and that is what adds the upload entry.
    "chrome/browser/builtin-addons/newtab/lib/Wallpapers/WallpaperFeed.sys.mjs": [
        ('''    // retrieving all records in collection
    const records = await this.wallpaperClient.get();
    if (!records?.length) {
      return;
    }

    const customWallpaperEnabled = Services.prefs.getBoolPref(
      PREF_WALLPAPERS_CUSTOM_WALLPAPER_ENABLED
    );

    let baseAttachmentURL = RS_FALLBACK_BASE_URL;
    try {
      baseAttachmentURL = await lazy.Utils.baseAttachmentsURL();
    } catch (error) {
      console.error(
        `Error fetching remote settings base url from CDN. Falling back to ${RS_FALLBACK_BASE_URL}`,
        error
      );
    }

    const wallpapers = [
      ...records.map(record => {
        return {
          ...record,
          ...(record.attachment
            ? {
                wallpaperUrl: `${baseAttachmentURL}${record.attachment.location}`,
              }
            : {}),
          background_position: record.background_position || "center",
          category: record.category || "",
          order: record.order || 0,
          thumbnail: record.thumbnail || null,
        };
      }),
    ];
''',
         '''    const customWallpaperEnabled = Services.prefs.getBoolPref(
      PREF_WALLPAPERS_CUSTOM_WALLPAPER_ENABLED
    );

    const wallpapers = [];
'''),
        ('''const PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID =
  "browser.newtabpage.activity-stream.newtabWallpapers.customWallpaper.uuid";''',
         '''const PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID =
  "browser.newtabpage.activity-stream.newtabWallpapers.customWallpaper.uuid";

const PREF_WALLPAPERS_CUSTOM_WALLPAPER_THEME =
  "browser.newtabpage.activity-stream.newtabWallpapers.customWallpaper.theme";

const PREF_WALLPAPERS_CUSTOM_WALLPAPER_LIST =
  "browser.newtabpage.activity-stream.newtabWallpapers.customWallpaper.list";

const PREF_WALLPAPERS_CUSTOM_WALLPAPER_MAX =
  "browser.newtabpage.activity-stream.newtabWallpapers.customWallpaper.max";'''),
        ('''  // Constructs a moz-newtab-wallpaper:// URI for the given wallpaper UUID.
  getWallpaperURL(uuid) {
    return `moz-newtab-wallpaper://${uuid}`;
  }''',
         '''  // Constructs a moz-newtab-wallpaper:// URI for the given wallpaper UUID.
  getWallpaperURL(uuid) {
    return `moz-newtab-wallpaper://${uuid}`;
  }

  readUploadedWallpapers() {
    let list = [];
    try {
      list = JSON.parse(
        Services.prefs.getStringPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_LIST, "[]")
      );
    } catch (error) {
      list = [];
    }
    if (!Array.isArray(list)) {
      list = [];
    }
    list = list.filter(
      item => item && typeof item.uuid === "string" && item.uuid
    );
    const currentUuid = Services.prefs.getStringPref(
      PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID,
      ""
    );
    if (currentUuid && !list.some(item => item.uuid === currentUuid)) {
      list.push({
        uuid: currentUuid,
        theme:
          Services.prefs.getStringPref(
            PREF_WALLPAPERS_CUSTOM_WALLPAPER_THEME,
            ""
          ) || "dark",
      });
    }
    return list;
  }

  writeUploadedWallpapers(list) {
    Services.prefs.setStringPref(
      PREF_WALLPAPERS_CUSTOM_WALLPAPER_LIST,
      JSON.stringify(list)
    );
  }

  async removeWallpaperFile(uuid) {
    if (!uuid) {
      return;
    }
    const wallpaperDir = PathUtils.join(PathUtils.profileDir, "wallpaper");
    await IOUtils.remove(PathUtils.join(wallpaperDir, uuid), {
      ignoreAbsent: true,
    });
  }'''),
        ('''      let uuid = Services.uuid.generateUUID().toString().slice(1, -1);
      Services.prefs.setStringPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID, uuid);

      const filePath = PathUtils.join(wallpaperDir, uuid);

      // convert to Uint8Array for IOUtils
      const arrayBuffer = await file.arrayBuffer();
      const uint8Array = new Uint8Array(arrayBuffer);

      await IOUtils.write(filePath, uint8Array, { tmpPath: `${filePath}.tmp` });

      const wallpaperURI = this.getWallpaperURL(uuid);''',
         '''      let uuid = Services.uuid.generateUUID().toString().slice(1, -1);

      const filePath = PathUtils.join(wallpaperDir, uuid);

      // convert to Uint8Array for IOUtils
      const arrayBuffer = await file.arrayBuffer();
      const uint8Array = new Uint8Array(arrayBuffer);

      await IOUtils.write(filePath, uint8Array, { tmpPath: `${filePath}.tmp` });

      const list = this.readUploadedWallpapers();
      list.unshift({ uuid, theme: wallpaperTheme });
      const max = Math.max(
        1,
        Services.prefs.getIntPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_MAX, 100)
      );
      while (list.length > max) {
        const oldest = list.pop();
        if (oldest.uuid !== uuid) {
          await this.removeWallpaperFile(oldest.uuid);
        }
      }
      this.writeUploadedWallpapers(list);
      Services.prefs.setStringPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID, uuid);

      const wallpaperURI = this.getWallpaperURL(uuid);'''),
        ('''  async removeCustomWallpaper() {
    try {
      let uuid = Services.prefs.getStringPref(
        PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID,
        ""
      );

      if (!uuid) {
        return;
      }

      const wallpaperDir = PathUtils.join(PathUtils.profileDir, "wallpaper");
      const filePath = PathUtils.join(wallpaperDir, uuid);

      await IOUtils.remove(filePath, { ignoreAbsent: true });

      Services.prefs.clearUserPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID);

      this.store.dispatch(
        ac.BroadcastToContent({
          type: at.WALLPAPERS_CUSTOM_SET,
          data: null,
        })
      );
    } catch (error) {
      console.error("Failed to remove custom wallpaper:", error);
    }
  }''',
         '''  async removeCustomWallpaper(uuid) {
    try {
      const currentUuid = Services.prefs.getStringPref(
        PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID,
        ""
      );
      const target = uuid || currentUuid;

      if (!target) {
        return;
      }

      const list = this.readUploadedWallpapers();
      const removedIndex = list.findIndex(item => item.uuid === target);
      const remaining = list.filter(item => item.uuid !== target);
      if (remaining.length !== list.length) {
        this.writeUploadedWallpapers(remaining);
      }

      await this.removeWallpaperFile(target);

      if (target !== currentUuid) {
        return;
      }

      if (remaining.length) {
        const next =
          remaining[Math.min(Math.max(removedIndex, 0), remaining.length - 1)];
        Services.prefs.setStringPref(
          PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID,
          next.uuid
        );
        Services.prefs.setStringPref(
          PREF_WALLPAPERS_CUSTOM_WALLPAPER_THEME,
          next.theme || "dark"
        );
        const userEnabled = Services.prefs.getBoolPref(
          "browser.newtabpage.activity-stream.newtabWallpapers.user.enabled",
          false
        );
        if (userEnabled) {
          this.store.dispatch(
            ac.SetPref("newtabWallpapers.wallpaper", "custom")
          );
          this.store.dispatch(
            ac.SetPref("newtabWallpapers.initialWallpaper", "")
          );
          this.store.dispatch(
            ac.SetPref("newtabWallpapers.user.enabled", true)
          );
        }
        this.store.dispatch(
          ac.BroadcastToContent({
            type: at.WALLPAPERS_CUSTOM_SET,
            data: this.getWallpaperURL(next.uuid),
          })
        );
        return;
      }

      if (
        Services.prefs.prefHasUserValue(PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID)
      ) {
        Services.prefs.clearUserPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_UUID);
      }
      if (
        Services.prefs.prefHasUserValue(PREF_WALLPAPERS_CUSTOM_WALLPAPER_THEME)
      ) {
        Services.prefs.clearUserPref(PREF_WALLPAPERS_CUSTOM_WALLPAPER_THEME);
      }

      this.store.dispatch(ac.SetPref("newtabWallpapers.wallpaper", ""));
      this.store.dispatch(ac.SetPref("newtabWallpapers.initialWallpaper", ""));
      this.store.dispatch(ac.SetPref("newtabWallpapers.user.enabled", false));

      this.store.dispatch(
        ac.BroadcastToContent({
          type: at.WALLPAPERS_CUSTOM_SET,
          data: null,
        })
      );
    } catch (error) {
      console.error("Failed to remove custom wallpaper:", error);
    }
  }'''),
        ('''        if (
          action.data.name === "newtabWallpapers.customColor.enabled" ||
          action.data.name === "newtabWallpapers.customWallpaper.enabled" ||
          action.data.name === "newtabWallpapers.enabled" ||
          action.data.name === "nova.enabled"
        ) {
          this.wallpaperTeardown();
          await this.wallpaperSetup(false /* isStartup */);
        }
        if (action.data.name === "newtabWallpapers.highlightSeenCounter") {''',
         '''        if (
          action.data.name === "newtabWallpapers.customColor.enabled" ||
          action.data.name === "newtabWallpapers.customWallpaper.enabled" ||
          action.data.name === "newtabWallpapers.enabled" ||
          action.data.name === "nova.enabled"
        ) {
          this.wallpaperTeardown();
          await this.wallpaperSetup(false /* isStartup */);
        }
        if (action.data.name === "newtabWallpapers.customWallpaper.uuid") {
          const uuid = action.data.value;
          this.store.dispatch(
            ac.BroadcastToContent({
              type: at.WALLPAPERS_CUSTOM_SET,
              data: uuid ? this.getWallpaperURL(uuid) : null,
            })
          );
        }
        if (action.data.name === "newtabWallpapers.highlightSeenCounter") {'''),
        ('''      case at.WALLPAPER_REMOVE_UPLOAD:
        await this.removeCustomWallpaper();
        break;''',
         '''      case at.WALLPAPER_REMOVE_UPLOAD:
        await this.removeCustomWallpaper(action.data?.uuid);
        break;'''),
    ],
    "chrome/browser/builtin-addons/newtab/lib/ActivityStream.sys.mjs": [
        ('''  [
    "newtabWallpapers.customWallpaper.theme",
    {
      title: "theme ('light' | 'dark') of user uploaded wallpaper",
      value: "",
    },
  ],''',
         '''  [
    "newtabWallpapers.customWallpaper.theme",
    {
      title: "theme ('light' | 'dark') of user uploaded wallpaper",
      value: "",
    },
  ],
  [
    "newtabWallpapers.customWallpaper.list",
    {
      title: "JSON list of user uploaded wallpapers",
      value: "[]",
    },
  ],
  [
    "newtabWallpapers.customWallpaper.max",
    {
      title: "Maximum number of user uploaded wallpapers",
      value: 100,
    },
  ],
  [
    "varanisShortcutsMax",
    {
      title: "Maximum number of shortcuts on the New Tab page",
      value: 24,
    },
  ],'''),
    ],
    "chrome/browser/builtin-addons/newtab/lib/TopSitesFeed.sys.mjs": [
        ('''import { TOP_SITES_MAX_SITES_PER_ROW } from "resource:///modules/topsites/constants.mjs";
''',
         ""),
        ('''const ROWS_PREF = "topSitesRows";
const PREF_MAX_SITES_PER_ROW = "topSitesMaxSitesPerRow";''',
         '''const SHORTCUTS_MAX_PREF = "varanisShortcutsMax";'''),
        ('''function getTopSitesCount(prefValues) {
  return (
    prefValues[ROWS_PREF] *
    (prefValues.trainhopConfig?.topSites?.maxSitesPerRow ??
      prefValues[PREF_MAX_SITES_PER_ROW] ??
      TOP_SITES_MAX_SITES_PER_ROW)
  );
}''',
         '''function varanisShortcutLimit(value) {
  const limit = Number(value) || 24;
  return Math.max(24, Math.floor(limit / 24) * 24);
}

function getTopSitesCount(prefValues) {
  return varanisShortcutLimit(prefValues[SHORTCUTS_MAX_PREF]) + 8;
}'''),
        ('''          case ROWS_PREF:
          case FILTER_DEFAULT_SEARCH_PREF:''',
         '''          case SHORTCUTS_MAX_PREF:
          case FILTER_DEFAULT_SEARCH_PREF:'''),
        # Manual shortcuts only. History never fills the grid. Pinned
        # links still merge through insertPinned, so add, edit, drag and
        # remove keep working exactly as stock.
        ("    // Remove any duplicates from frecent and default sites\n",
         "    // Manual shortcuts only. History never fills the grid.\n    frecent = [];\n\n    // Remove any duplicates from frecent and default sites\n"),
        ('''    Services.obs.addObserver(this, "browser-search-engine-modified");
    Services.obs.addObserver(this, "browser-region-updated");
''',
         '''    Services.obs.addObserver(this, "browser-search-engine-modified");
    Services.obs.addObserver(this, "browser-region-updated");
    Services.obs.addObserver(this, "varanis-shortcuts-changed");
'''),
        ('''    Services.obs.removeObserver(this, "browser-search-engine-modified");
    Services.obs.removeObserver(this, "browser-region-updated");
''',
         '''    Services.obs.removeObserver(this, "browser-search-engine-modified");
    Services.obs.removeObserver(this, "browser-region-updated");
    Services.obs.removeObserver(this, "varanis-shortcuts-changed");
'''),
        ('''  observe(subj, topic, data) {
    switch (topic) {
      case "browser-search-engine-modified":
''',
         '''  observe(subj, topic, data) {
    switch (topic) {
      case "varanis-shortcuts-changed":
        lazy.NewTabUtils.pinnedLinks.resetCache();
        this._broadcastPinnedSitesUpdated();
        break;
      case "browser-search-engine-modified":
'''),
    ],
    # Home settings sections. Sponsored content and recent activity rows
    # are removed from Settings and the new tab customize panel.
    "chrome/en-US/locale/browser/appstrings.properties": [
        ("Firefox", "Varanis"),
    ],
    "localization/en-US/browser/preferences/preferences.ftl": [
        (".tooltiptext = Extensions and themes for Firefox desktop",
         ".tooltiptext = Extensions and themes for Varanis desktop"),
        ("tabs-group-header2 =\n  .label = Tabs",
         ("tabs-group-header2 =\n  .label = Tabs\n\n"
         "varanis-workspaces-heading =\n  .label = Workspaces\n\n"
         "varanis-workspaces-enabled =\n  .label = Enable workspaces\n\n"
         "varanis-workspaces-scroll =\n  .label = Switch workspaces by scrolling\n\n"
         "varanis-tabs-scroll =\n  .label = Switch tabs by scrolling")),
        ("""preferences-etp-level-standard =
    .label = Standard (default)
""",
         """preferences-etp-level-standard =
    .label = Standard
"""),
        ("""preferences-etp-level-strict =
    .label = Strict
""",
         """preferences-etp-level-strict =
    .label = Strict (default)
"""),
        ("""enhanced-tracking-protection-setting-strict =
  .label = Strict
""",
         """enhanced-tracking-protection-setting-strict =
  .label = Strict (default)
"""),
        ("    .description = Quickly access bookmarks, tabs from your phone, AI chatbots, and more without leaving your main view.",
         "    .description = Quickly access bookmarks and tabs from your phone without leaving your main view."),
        ("home-prefs-support-firefox-header =\n    .label = Support { -brand-product-name }",
         "home-prefs-support-firefox-header =\n    .label = Support Firefox"),
        ("    .description = Support { -brand-short-name } with occasional sponsored suggestions.",
         "    .description = Support Firefox with occasional sponsored suggestions."),
        ("    .description = Restore dismissed suggestions from sponsors and { -brand-short-name }.",
         "    .description = Restore dismissed suggestions from sponsors and Firefox."),
        ("""help-button-label2 = { -brand-short-name } support
  .title = { -brand-short-name } support""",
         """help-button-label2 = Firefox support
  .title = Firefox support"""),
        ("Visit <a data-l10n-name=\"url\">{ -brand-short-name } Support</a>",
         "Visit <a data-l10n-name=\"url\">Firefox Support</a>"),
        ("""support-application-heading =
    .label = { -brand-short-name } support""",
         """support-application-heading =
    .label = Firefox support"""),
    ],
    "localization/en-US/browser/profile/default-bookmarks.ftl": [
        ("default-bookmarks-firefox-heading = Mozilla Firefox",
         "default-bookmarks-firefox-heading = Varanis"),
        ("default-bookmarks-firefox-customize = Customize Firefox",
         "default-bookmarks-firefox-customize = Customize Varanis"),
    ],
    "localization/en-US/devtools/client/application.ftl": [
        ("manifest-loaded-devtools-error = Firefox DevTools error",
         "manifest-loaded-devtools-error = Varanis DevTools error"),
    ],
    # Split picker page uses the flat page background, not the stock gradient.
    "chrome/browser/content/browser/tabbrowser/opentabs.css": [
        ("  background: no-repeat light-dark(linear-gradient(#f0ebfd, #f7ebeb), linear-gradient(#332a50, #3f2a2f));",
         "  background: var(--fg-bg-2, light-dark(#f5f5f5, #1f1f1f));"),
    ],
    "chrome/browser/content/browser/tabbrowser/opentabs-splitview.css": [
        ("  background: linear-gradient(to bottom, light-dark(#f0ebfd, #332a50) 0%, light-dark(#f1ebf8, #342a47) 95%, transparent 100%);",
         "  background: var(--fg-bg-2, light-dark(#f5f5f5, #1f1f1f));"),
    ],
    # Service names stay Mozilla or Firefox. Product strings stay Varanis.
    "localization/en-US/browser/appmenu.ftl": [
        ("appmenuitem-fxa-sign-in = Sign in to { -brand-product-name }",
         "appmenuitem-fxa-sign-in = Sign in to your Mozilla account"),
    ],
    "localization/en-US/browser/menubar.ftl": [
        (".label = Reconnect to { -brand-product-name }…",
         ".label = Reconnect to your Mozilla account…"),
    ],
    "localization/en-US/browser/firefoxView.ftl": [
        ("firefoxview-syncedtabs-signin-header-2 = Your { -brand-product-name } on all your devices",
         "firefoxview-syncedtabs-signin-header-2 = Your tabs on all your devices"),
        ("Sign in to { -brand-product-name } on your phone or another computer",
         "Sign in to your Mozilla account on your phone or another computer"),
        ("firefoxview-syncedtabs-adddevice-primarybutton = Try { -brand-product-name } for mobile",
         "firefoxview-syncedtabs-adddevice-primarybutton = Try Firefox for mobile"),
    ],
    "localization/en-US/browser/preferences/fxaPairDevice.ftl": [
        ("fxa-qrcode-pair-title = Sync { -brand-product-name } on your phone or tablet",
         "fxa-qrcode-pair-title = Sync with Firefox on your phone or tablet"),
        ("fxa-qrcode-pair-step1 = 1. Open { -brand-product-name } on your mobile device.",
         "fxa-qrcode-pair-step1 = 1. Open Firefox on your mobile device."),
    ],
    "localization/en-US/browser/contentCrash.ftl": [
        ("To let { -brand-product-name } know about this issue and get it fixed faster, please submit a report.",
         "To let Firefox know about this issue and get it fixed faster, please submit a report.", 2),
        ("sending it will help us improve { -brand-product-name }.",
         "sending it will help us improve Firefox."),
        ("sending them will help us improve { -brand-product-name }.",
         "sending them will help us improve Firefox."),
    ],
    "localization/en-US/browser/aboutTabCrashed.ftl": [
        ("thank you for helping make { -brand-short-name } better!",
         "thank you for helping make Firefox better!"),
    ],
    "localization/en-US/browser/reportBrokenSite.ftl": [
        ("Your report helps us understand and fix issues in { -brand-product-name } to make it better for everyone.",
         "Your report helps us understand and fix issues in Firefox to make it better for everyone."),
        ("Thank you for helping { -brand-product-name } make the web more open, accessible, and better for everyone.",
         "Thank you for helping Firefox make the web more open, accessible, and better for everyone."),
    ],
    "localization/en-US/browser/termsofuse.ftl": [
        ("We’ve introduced a { -brand-short-name } <a data-l10n-name=\"terms-of-use-link\">Terms of Use</a>",
         "We’ve introduced a Firefox <a data-l10n-name=\"terms-of-use-link\">Terms of Use</a>"),
        ("to reflect the latest features in { -brand-short-name }.",
         "to reflect the latest features in Firefox."),
    ],
    "localization/en-US/browser/preonboarding.ftl": [
        ("you agree to the { -brand-product-name } Terms of Use and our Privacy Notice.",
         "you agree to the Firefox Terms of Use and our Privacy Notice."),
    ],
    "localization/en-US/browser/newtab/onboarding.ftl": [
        ("everywhere you’re signed in to { -brand-short-name }.",
         "everywhere you’re signed in to Firefox."),
        ("Thank you for using { -brand-short-name }, backed by the Mozilla Foundation. With your support, we’re working to make the internet more open, accessible, and better for everyone.",
         "Thank you for using { -brand-short-name }, a browser based on Firefox by the Mozilla Foundation."),
        ("Thank you for using { -brand-short-name }, backed by the Mozilla Foundation. With your support, we’re working to make the internet safer and more accessible for everyone.",
         "Thank you for using { -brand-short-name }, a browser based on Firefox by the Mozilla Foundation."),
        ("Thank you for using { -brand-short-name }, the only major browser backed by a non-profit. With your support, we’re working to make the internet safer and more accessible for everyone.",
         "Thank you for using { -brand-short-name }, a browser based on Firefox by the Mozilla Foundation."),
        ("Our non-profit backed browser helps stop companies from secretly following you around the web.",
         "This browser helps stop companies from secretly following you around the web."),
        ("mr2-onboarding-thank-you-text = { -brand-short-name } is an independent browser backed by a non-profit. Together, we’re making the web safer, healthier, and more private.",
         "mr2-onboarding-thank-you-text = { -brand-short-name } is an independent browser based on Firefox. Together, we’re making the web safer, healthier, and more private."),
        ("mr2022-onboarding-set-default-subtitle = Use a browser backed by a non-profit. We defend your privacy while you zip around the web.",
         "mr2022-onboarding-set-default-subtitle = Use a browser based on Firefox. We defend your privacy while you zip around the web."),
        ("QR code to download { -brand-product-name } for mobile",
         "QR code to download Firefox for mobile", 3),
    ],
    "localization/en-US/browser/newtab/asrouter.ftl": [
        ("everywhere you’re signed in to { -brand-short-name }.",
         "everywhere you’re signed in to Firefox."),
        ("welcome-back-spotlight-subtitle = Welcome back to the only major browser backed by a non-profit. We take extra steps to protect your data wherever you roam.",
         "welcome-back-spotlight-subtitle = Welcome back to your browser. We take extra steps to protect your data wherever you roam."),
    ],
    "localization/en-US/devtools/client/aboutdebugging.ftl": [
        ("Please update Firefox.",
         "Please update Varanis."),
    ],
    "chrome/browser/builtin-addons/newtab/lib/AboutPreferences.sys.mjs": [
        ('''    const allSections = [...PREFS_FOR_SETTINGS(), highlights];''',
         '''    const allSections = PREFS_FOR_SETTINGS();'''),
        ('''        {
          id: "supportFirefox",
          subcategory: "support-firefox",
          l10nId: "home-prefs-support-firefox-header-srd",
          control: "moz-toggle",
          items: [
            {
              id: "sponsoredShortcuts",
              l10nId: "home-prefs-shortcuts-by-option-sponsored-srd",
            },
            {
              id: "sponsoredStories",
              l10nId: "home-prefs-recommended-by-option-sponsored-stories-srd",
            },
            {
              id: "supportFirefoxPromo",
              l10nId: "home-prefs-mission-message2",
              control: "moz-promo",
              options: [
                {
                  control: "a",
                  l10nId: "home-prefs-mission-message-learn-more-link-srd",
                  slot: "support-link",
                  controlAttrs: {
                    is: "moz-support-link",
                    "support-page": "sponsor-privacy",
                    "utm-content": "inproduct",
                  },
                },
              ],
            },
          ],
        },
''',
         ''''''),
        ('''        {
          id: "recentActivity",
          subcategory: "highlights",
          l10nId: "home-prefs-recent-activity-header-srd",
          control: "moz-toggle",
          items: [
            {
              id: "recentActivityRows",
              l10nId: "home-prefs-recent-activity-select",
              control: "moz-select",
              options: [
                {
                  value: 1,
                  l10nId: "home-prefs-sections-rows-option-srd",
                  l10nArgs: { num: 1 },
                },
                {
                  value: 2,
                  l10nId: "home-prefs-sections-rows-option-srd",
                  l10nArgs: { num: 2 },
                },
                {
                  value: 3,
                  l10nId: "home-prefs-sections-rows-option-srd",
                  l10nArgs: { num: 3 },
                },
                {
                  value: 4,
                  l10nId: "home-prefs-sections-rows-option-srd",
                  l10nArgs: { num: 4 },
                },
              ],
            },
            {
              id: "recentActivityVisited",
              l10nId: "home-prefs-highlights-option-visited-pages-srd",
            },
            {
              id: "recentActivityBookmarks",
              l10nId: "home-prefs-highlights-options-bookmarks-srd",
            },
            {
              id: "recentActivityDownloads",
              l10nId: "home-prefs-highlights-option-most-recent-download-srd",
            },
          ],
        },
''',
         ''''''),
        ('''    // Support Firefox: sponsored content
    Preferences.addSetting({
      id: "supportFirefox",
      pref: "browser.newtabpage.activity-stream.showSponsoredCheckboxes",
      deps: ["sponsoredShortcuts", "sponsoredStories", ...firefoxHomeDeps],
      disabled: deps => !firefoxHomeActive(deps),
      onUserChange(value, { sponsoredShortcuts, sponsoredStories }) {
        // When supportFirefox changes, automatically update child preferences to match
        sponsoredShortcuts.value = !!value;
        sponsoredStories.value = !!value;
      },
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "sponsoredShortcuts",
      pref: "browser.newtabpage.activity-stream.showSponsoredTopSites",
      deps: ["topsitesEnabled"],
      disabled: ({ topsitesEnabled }) => !topsitesEnabled.value,
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "sponsoredStories",
      pref: "browser.newtabpage.activity-stream.showSponsored",
      deps: ["systemTopstories", "stories"],
      visible: ({ systemTopstories }) => !!systemTopstories.value,
      disabled: ({ stories }) => !stories.value,
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "supportFirefoxPromo",
      deps: ["supportFirefox"],
    });
''',
         ''''''),
        ('''    // Recent activity
    Preferences.addSetting({
      id: "recentActivity",
      pref: "browser.newtabpage.activity-stream.feeds.section.highlights",
      deps: firefoxHomeDeps,
      disabled: deps => !firefoxHomeActive(deps),
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "recentActivityRows",
      pref: "browser.newtabpage.activity-stream.section.highlights.rows",
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "recentActivityVisited",
      pref: "browser.newtabpage.activity-stream.section.highlights.includeVisited",
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "recentActivityBookmarks",
      pref: "browser.newtabpage.activity-stream.section.highlights.includeBookmarks",
    });
''',
         ''''''),
        ('''    Preferences.addSetting({
      id: "recentActivityDownloads",
      pref: "browser.newtabpage.activity-stream.section.highlights.includeDownloads",
    });
''',
         ''''''),
        ('''    {
      id: "support-firefox",
      pref: {
        feed: "showSponsoredCheckboxes",
        titleString: "home-prefs-support-firefox-header",
        nestedPrefs: [
          {
            name: "showSponsoredTopSites",
            titleString: "home-prefs-shortcuts-by-option-sponsored",
            eventSource: "SPONSORED_TOP_SITES",
          },
          {
            name: "showSponsored",
            titleString: "home-prefs-recommended-by-option-sponsored-stories",
            eventSource: "POCKET_SPOCS",
            shouldHidePref: !Services.prefs.getBoolPref(
              "browser.newtabpage.activity-stream.feeds.system.topstories",
              true
            ),
            shouldDisablePref: !Services.prefs.getBoolPref(
              "browser.newtabpage.activity-stream.feeds.section.topstories",
              true
            ),
          },
        ],
      },
    },
''',
         ''''''),
        ('''    // Special cases to like the nested prefs with another pref,
    // so we can disable it real time.
    if (id === "support-firefox") {
      function setupSupportFirefoxSubCheck(triggerPref, subPref) {
        const subCheckFullName = `browser.newtabpage.activity-stream.${triggerPref}`;
        const subCheckPref = Preferences.get(subCheckFullName);

        subCheckPref?.on("change", () => {
          const showSponsoredFullName = `browser.newtabpage.activity-stream.${subPref}`;
          const showSponsoredSubcheck = subChecks.find(
            subcheck =>
              subcheck.getAttribute("preference") === showSponsoredFullName
          );
          if (showSponsoredSubcheck) {
            showSponsoredSubcheck.disabled = !Services.prefs.getBoolPref(
              subCheckFullName,
              true
            );
          }
        });
      }

      setupSupportFirefoxSubCheck("feeds.section.topstories", "showSponsored");
      setupSupportFirefoxSubCheck("feeds.topsites", "showSponsoredTopSites");
    }
''',
         ''''''),
        ('''        // Update child preferences for the "Support Firefox" checkbox group
        // so that they're turned on and off at the same time.
        if (id === "support-firefox") {
          const subPref = Preferences.get(subcheck.getAttribute("preference"));
          subPref.value = pref.value;
        }

''',
         ''''''),
    ],
    "chrome/browser/skin/classic/browser/browser-colors.css": [
        ("--short-notification-background: #0250bb;",
         "--short-notification-background: var(--fg-accent);"),
        ("--short-notification-gradient: #9059ff;",
         "--short-notification-gradient: var(--fg-accent);"),
        ("--focus-outline-color: light-dark(#0061e0, #00ddff);",
         "--focus-outline-color: var(--fg-accent);"),
        ("--chrome-content-separator-color: var(--card-border-color);",
         "--chrome-content-separator-color: var(--fg-border);"),
        ("--chrome-content-separator-color: light-dark(rgb(204, 204, 204), hsl(240, 5%, 5%));",
         "--chrome-content-separator-color: var(--fg-border);"),
        ("--chrome-content-separator-color: light-dark(rgb(201, 192, 227), rgb(16, 17, 24));",
         "--chrome-content-separator-color: var(--fg-border);"),
        ("--tabs-navbar-separator-color: light-dark(rgba(0, 0, 0, 0.1), rgba(0, 0, 0, 0.3));",
         "--tabs-navbar-separator-color: var(--fg-border);"),
    ],
    "chrome/browser/skin/classic/browser/preferences/search.css": [
        ("fill: #0060df; /* Blue-60 */", "fill: var(--fg-accent);"),
    ],
    "chrome/browser/skin/classic/browser/controlcenter/panel.css": [
        ("fill: light-dark(#0090ed, #80ebff);", "fill: var(--fg-accent);"),
        ("--trustpanel-highlight-bg: light-dark(var(--color-violet-10), var(--color-violet-90));",
         "--trustpanel-highlight-bg: light-dark(#e6e6e6, #333333);"),
        ("--trustpanel-highlight-bg: light-dark(var(--color-violet-10), var(--color-violet-desaturated-70));",
         "--trustpanel-highlight-bg: light-dark(#e6e6e6, #333333);"),
        ("--trustpanel-inner-border: 1px solid var(--color-violet-20);",
         "--trustpanel-inner-border: 1px solid #c4c4c4;"),
    ],
    "chrome/browser/skin/classic/browser/customizableui/panelUI-shared.css": [
        ("--panel-banner-item-info-icon-bgcolor: light-dark(#0090ed, #80ebff);",
         "--panel-banner-item-info-icon-bgcolor: var(--fg-accent);"),
        ("  --panel-background-color: #0060df;\n  --panel-border-color: #0060df;\n  --panel-text-color: #fff;",
         "  --panel-background-color: var(--fg-accent);\n  --panel-border-color: var(--fg-accent);\n  --panel-text-color: var(--fg-accent-text);"),
        ("linear-gradient(90deg, #9059ff 0%, #ff4aa2 52.08%, #ffbd4f 100%)",
         "linear-gradient(var(--fg-separator), var(--fg-separator))"),
        ("border: 4px solid light-dark(#177ee6, #00ddff);",
         "border: 4px solid var(--fg-accent);"),
    ],
    "chrome/browser/content/browser/preferences/config/appearance.mjs": [
        ("""const FORCED_COLORS_QUERY = matchMedia("(forced-colors)");""",
         """const { PrivateBrowsingUtils } = ChromeUtils.importESModule(
  "resource://gre/modules/PrivateBrowsingUtils.sys.mjs"
);
const IS_PRIVATE_WINDOW = (() => {
  try {
    const win = window.browsingContext.topChromeWindow;
    return !!win && PrivateBrowsingUtils.isWindowPrivate(win);
  } catch (e) {
    return false;
  }
})();
const FORCED_COLORS_QUERY = matchMedia("(forced-colors)");"""),
        ("""  visible: () => {
    return FORCED_COLORS_QUERY.matches;
  },""",
         """  visible: () => {
    return !IS_PRIVATE_WINDOW && FORCED_COLORS_QUERY.matches;
  },"""),
        ("""    id: "web-appearance-chooser",
    themeNames: ["dark", "light", "auto"],
    pref: "layout.css.prefers-color-scheme.content-override",
    setup(emitChange) {""",
         """    id: "web-appearance-chooser",
    themeNames: ["dark", "light", "auto"],
    pref: "layout.css.prefers-color-scheme.content-override",
    visible: () => !IS_PRIVATE_WINDOW,
    setup(emitChange) {"""),
        ("""Preferences.addSetting({
  id: "web-appearance-manage-themes-link",
  onUserClick: e => {""",
         """Preferences.addSetting({
  id: "web-appearance-manage-themes-link",
  visible: () => !IS_PRIVATE_WINDOW,
  onUserClick: e => {"""),
        ("""    /** @param {string} val */
    set(val) {
      return this.themeNames.indexOf(val);
    },""",
         """    /** @param {string} val */
    set(val) {
      // Varanis links website scheme to the browser theme.
      const themes = {
        dark: "firefox-compact-dark@mozilla.org",
        light: "firefox-compact-light@mozilla.org",
        auto: "default-theme@mozilla.org",
      };
      const id = themes[val];
      if (id) {
        const { AddonManager } = ChromeUtils.importESModule(
          "resource://gre/modules/AddonManager.sys.mjs"
        );
        AddonManager.getAddonByID(id).then(addon => addon && addon.enable());
      }
      return this.themeNames.indexOf(val);
    },"""),
    ],
    "chrome/browser/skin/classic/browser/preferences/preferences.css": [
        (".nav-separator {",
         ("/* Varanis hides AI and Labs nav entries. Prefs gate the panes. */\n"
         "      #category-ai-features,\n"
         "      #category-experimental {\n"
         "        display: none;\n"
         "      }\n"
         "      .nav-separator {")),
    ],
    "chrome/browser/skin/classic/browser/urlbar-searchbar.css": [
        ("--cfr-active-color: #0060df;", "--cfr-active-color: var(--fg-accent);"),
    ],
    "chrome/browser/skin/classic/browser/downloads/download-blockedStates.css": [
        ("fill: light-dark(#0090ed, #80ebff);", "fill: var(--fg-accent);"),
    ],
    "chrome/browser/skin/classic/browser/smartbar.css": [
        ("--smartbar-border-color-gradient: linear-gradient(95deg, var(--color-violet-50) 1.22%, var(--color-pink-40) 49.98%, var(--color-yellow-30) 99.68%);",
         "--smartbar-border-color-gradient: var(--fg-accent);"),
        ("--smartbar-outline-color: light-dark(var(--color-violet-30), var(--color-violet-50));",
         "--smartbar-outline-color: var(--fg-accent);"),
        ("--link-color: light-dark(var(--color-violet-70), var(--color-violet-30));",
         "--link-color: var(--fg-accent);"),
        ("--multiline-editor-selection-color: light-dark(var(--color-violet-0), var(--color-violet-60));",
         "--multiline-editor-selection-color: var(--fg-accent);"),
        ("--smartbar-glow-color: color-mix(in srgb, var(--color-violet-40) 50%, transparent);",
         "--smartbar-glow-color: var(--fg-accent);"),
    ],
    "chrome/browser/skin/classic/browser/syncedtabs/sidebar.css": [
        ("  background-color: #0060df;\n  color: white;",
         "  background-color: var(--fg-accent);\n  color: var(--fg-accent-text);"),
    ],
    "chrome/browser/skin/classic/browser/toolbarbuttons.css": [
        ("--smartwindow-toggle-shadow-color: light-dark(\n    color-mix(in srgb, var(--color-violet-60) 20%, transparent),\n    color-mix(in srgb, var(--color-violet-40) 20%, transparent)\n  );",
         "--smartwindow-toggle-shadow-color: #8f8f8f;"),
        ("--smartwindow-ask-btn-bg-opened-dark: #321342;",
         "--smartwindow-ask-btn-bg-opened-dark: #333333;"),
        ("--smartwindow-ask-btn-bg-opened-hover: var(--color-violet-20);",
         "--smartwindow-ask-btn-bg-opened-hover: #e6e6e6;"),
        ("--smartwindow-ask-btn-text-color: light-dark(var(--color-violet-80), var(--color-white));",
         "--smartwindow-ask-btn-text-color: light-dark(#171717, #fafafa);"),
        ("--smartwindow-ask-btn-text-color-opened: light-dark(var(--color-violet-80), var(--color-violet-10));",
         "--smartwindow-ask-btn-text-color-opened: light-dark(#171717, #fafafa);"),
        ("--smartwindow-ask-btn-border-color-opened: light-dark(var(--color-violet-80), transparent);",
         "--smartwindow-ask-btn-border-color-opened: light-dark(#8f8f8f, transparent);"),
        ("--smartwindow-ask-btn-border-color-hover: light-dark(var(--color-violet-80), var(--color-white));",
         "--smartwindow-ask-btn-border-color-hover: var(--fg-accent);"),
        ("--smartwindow-ask-btn-icon-stroke-color: light-dark(#ecbcea, var(--color-violet-40));",
         "--smartwindow-ask-btn-icon-stroke-color: currentColor;"),
        ("--smartwindow-ask-btn-gradient: linear-gradient(83deg, #5119dc 0.73%, var(--color-violet-30) 98.05%);",
         "--smartwindow-ask-btn-gradient: var(--fg-accent);"),
    ],
    "chrome/browser/skin/classic/browser/toolbarbutton-icons.css": [
        ("fill: #0060df;", "fill: var(--fg-accent);"),
        ("background-color: #0060df33;", "background-color: var(--fg-accent);"),
        ("background-color: #0060df22;", "background-color: var(--fg-accent);"),
    ],
    "chrome/browser/skin/classic/browser/privatebrowsing/aboutPrivateBrowsing.css": [
        ("--background-color-canvas: #25003e;",
         "--background-color-canvas: #18131f;"),
        ("--content-search-handoff-ui-background-color: #321c64;",
         "--content-search-handoff-ui-background-color: #261e32;"),
        ("--content-search-handoff-ui-unfocused-border-color: rgb(149, 43, 185);",
         "--content-search-handoff-ui-unfocused-border-color: #443658;"),
        ("#0060df", "var(--fg-accent)"),
        ("rgba(149, 43, 185, 0.5)", "#30273e"),
        ("""@media not (prefers-contrast) {
  html.private {
    background: linear-gradient(45deg, #722291 0%, #45278d 50%, #393473 100%);
  }
}""",
         """@media not (prefers-contrast) {
  html.private {
    background: #18131f;
  }
}"""),
        ("""      background: url("chrome://browser/skin/privatebrowsing/fox-tail.svg") no-repeat bottom right / cover;""",
         """      background: none;"""),
    ],
    "chrome/browser/skin/classic/browser/tabbrowser/content-area.css": [
        ("    --tabpanel-background-color: linear-gradient(45deg, #722291 0%, #45278d 50%, #393473 100%) !important;",
         "    --tabpanel-background-color: #18131f !important;"),
    ],
    "chrome/browser/content/browser/privacy-metrics-card.css": [
        ("fill: var(--color-violet-50);", "fill: var(--fg-accent);"),
    ],
    "chrome/browser/content/browser/sidebar/sidebar-pins-promo.css": [
        ("/* This Source Code Form is subject to the terms of the Mozilla Public",
         ":host { display: none !important; }\n\n/* This Source Code Form is subject to the terms of the Mozilla Public"),
        ("#9059ff", "#8f8f8f"), ("#f4f0ff", "#f2f2f2"), ("#c7b2ff", "#c4c4c4"),
        ("#623ac3", "#666666"), ("#7844f0", "#7d7d7d"),
    ],
    "modules/BuiltInThemeConfig.sys.mjs": [
        ("""  [
    "firefox-alpenglow@mozilla.org",
    {
      version: "1.5.3",
      path: "resource://builtin-themes/alpenglow/",
    },
  ],
""", ""),
    ],
    "chrome/browser/content/browser/nsContextMenu.sys.mjs": [
        ("""  showHideSeparators(aPopup) {
    let lastVisibleSeparator = null;
    let count = 0;
    for (let menuItem of aPopup.children) {
      // Skip any items that were added by the page menu.
      if (menuItem.hasAttribute("generateditemid")) {
        count++;
        continue;
      }

      if (menuItem.localName == "menuseparator") {
        // Individual separators can have the `ensureHidden` attribute added to avoid them
        // becoming visible. We also set `count` to 0 below because otherwise the
        // next separator would be made visible, with the same visual effect.
        if (!count || menuItem.hasAttribute("ensureHidden")) {
          menuItem.hidden = true;
        } else {
          menuItem.hidden = false;
          lastVisibleSeparator = menuItem;
        }

        count = 0;
      } else if (!menuItem.hidden) {
        if (menuItem.localName == "menu" && menuItem.menupopup) {
          this.showHideSeparators(menuItem.menupopup);
        } else if (menuItem.localName == "menugroup") {
          this.showHideSeparators(menuItem);
        }
        count++;
      }
    }

    // If count is 0 yet lastVisibleSeparator is set, then there must be a separator
    // visible at the end of the menu, so hide it. Note that there could be more than
    // one but this isn't handled here.
    if (!count && lastVisibleSeparator) {
      lastVisibleSeparator.hidden = true;
    }
  }""",
         """  showHideSeparators(aPopup) {
    let lastVisibleSeparator = null;
    let count = 0;
    const isShown = item =>
      !item.hidden && this.window.getComputedStyle(item).display !== "none";
    for (let menuItem of aPopup.children) {
      // Skip any items that were added by the page menu.
      if (menuItem.hasAttribute("generateditemid")) {
        count++;
        continue;
      }

      if (menuItem.localName == "menuseparator") {
        // Individual separators can have the `ensureHidden` attribute added to avoid them
        // becoming visible. We also set `count` to 0 below because otherwise the
        // next separator would be made visible, with the same visual effect.
        if (
          !count ||
          menuItem.hasAttribute("ensureHidden") ||
          !isShown(menuItem)
        ) {
          menuItem.hidden = true;
        } else {
          menuItem.hidden = false;
          lastVisibleSeparator = menuItem;
        }

        count = 0;
      } else if (isShown(menuItem)) {
        if (menuItem.localName == "menu" && menuItem.menupopup) {
          this.showHideSeparators(menuItem.menupopup);
        } else if (menuItem.localName == "menugroup") {
          this.showHideSeparators(menuItem);
        }
        count++;
      }
    }

    // If count is 0 yet lastVisibleSeparator is set, then there must be a separator
    // visible at the end of the menu, so hide it. Note that there could be more than
    // one but this isn't handled here.
    if (!count && lastVisibleSeparator) {
      lastVisibleSeparator.hidden = true;
    }
  }"""),
    ],
    "chrome/browser/content/browser/tabbrowser/tabbrowser.js": [
        ("""      browser.parentNode.insertAdjacentElement("afterend", findBar);""",
         """      browser.parentNode.insertAdjacentElement("beforebegin", findBar);""", 1),
        ("""      let animate =
        !skipAnimation &&
        !pinned &&
        !this.tabContainer.verticalMode &&
        !this.tabContainer.overflowing &&
        !gReduceMotion;
""",
         """      let animate =
        !skipAnimation &&
        !pinned &&
        !this.tabContainer.overflowing &&
        !gReduceMotion;
"""),
        ("""        this.tabContainer.verticalMode ||
        this._removingTabs.size >
""",
         """        this._removingTabs.size >
"""),
        ("""      let options = {
        // 16px is hardcoded for .tab-icon-image in tabs.css
        size: Math.floor(16 * window.devicePixelRatio),""",
         """      let options = {
        // 18px matches --fg-tab-icon-size in tab.tokens.css
        size: Math.ceil(18 * window.devicePixelRatio),"""),
    ],
    "chrome/browser/content/browser/browser-sets.js": [
        ("""          case "cmd_find":
            gLazyFindCommand("onFindCommand");
            break;
""",
         """          case "cmd_find":
            if (gFindBarInitialized && !gFindBar.hidden) {
              gFindBar.close();
            } else {
              gLazyFindCommand("onFindCommand");
            }
            break;
""", 1),
    ],
    "chrome/browser/content/browser/tabbrowser/tabs.js": [
        ("""    on_transitionend(event) {
      if (event.propertyName != "max-width") {
        return;
      }
""",
         """    on_transitionend(event) {
      if (
        event.propertyName != "max-width" &&
        !(event.propertyName == "max-height" && this.verticalMode)
      ) {
        return;
      }
"""),
        ("""      let unpinnedChildren = Array.from(this.arrowScrollbox.children);
      // remove arrowScrollbox periphery element.
      unpinnedChildren.pop();
""",
         """      let unpinnedChildren = Array.from(this.arrowScrollbox.children);
      // remove arrowScrollbox periphery element.
      unpinnedChildren.pop();
      // The cross-window drop spacer is a flex child of the row, not a tab.
      unpinnedChildren = unpinnedChildren.filter(
        child =>
          child.tagName == "tab" ||
          child.tagName == "tab-group" ||
          child.tagName == "tab-split-view-wrapper"
      );
"""),
    ],
    # Shift+Click on a link opens the Varanis preview overlay. The check
    # runs before the stock new-window path, and falls through when the
    # preview API is not ready.
    "actors/ClickHandlerParent.sys.mjs": [
        ("""    // If the browser is not in a place where we can open links, bail out.
    // This can happen in osx sheets, dialogs, etc. that are not browser
    // windows.  Specifically the payments UI is in an osx sheet.
    if (window.openLinkIn === undefined) {
      return;
    }

""",
         """    // If the browser is not in a place where we can open links, bail out.
    // This can happen in osx sheets, dialogs, etc. that are not browser
    // windows.  Specifically the payments UI is in an osx sheet.
    if (window.openLinkIn === undefined) {
      return;
    }

    // Varanis link preview. Shift+Click shows the link in an overlay
    // instead of opening a new window.
    if (
      data.button === 0 &&
      data.href &&
      data.shiftKey &&
      !data.ctrlKey &&
      !data.altKey &&
      !data.metaKey &&
      window.VaranisPreviewLink?.open(data.href, data)
    ) {
      return;
    }

"""),
    ],
    # Preview browsers are not tabs, so favicon messages must ignore them.
    "actors/LinkHandlerParent.sys.mjs": [
        ("""        if (!aMsg.data.isRichIcon) {
          let tab = gBrowser.getTabForBrowser(browser);
          if (tab.hasAttribute("busy")) {
            tab.setAttribute("pendingicon", "true");
          }
        }
""",
         """        if (!aMsg.data.isRichIcon) {
          let tab = gBrowser.getTabForBrowser(browser);
          if (!tab) {
            break;
          }
          if (tab.hasAttribute("busy")) {
            tab.setAttribute("pendingicon", "true");
          }
        }
"""),
        ("""  clearPendingIcon(gBrowser, aBrowser) {
    let tab = gBrowser.getTabForBrowser(aBrowser);
    tab.removeAttribute("pendingicon");
  }
""",
         """  clearPendingIcon(gBrowser, aBrowser) {
    let tab = gBrowser.getTabForBrowser(aBrowser);
    if (!tab) {
      return;
    }
    tab.removeAttribute("pendingicon");
  }
"""),
    ],
}

REMOVE_DIRS_BROWSER = [
    "chrome/browser/content/builtin-themes/alpenglow",
]

# Layered tabs for every theme. Inactive tabs sit above the toolbar,
# the active tab sits above them with a full accent border.
# Unlayered beats token layers.
TAB_CSS = """
:root {
  --fg-tab-border: light-dark(#d0d0d0, #232323);
  --fg-tab-bg: light-dark(#ededed, #1d1d1d);
  --fg-tab-bg-hover: light-dark(#d9d9d9, #383838);
  --fg-tab-bg-opposite: light-dark(#ededed, #1f1f1f);
  --fg-tab-bg-opposite-hover: light-dark(#cccccc, #383838);
  --fg-tab-icon-size: 18px;
  /* Stock loading.svg is a 480x16 sprite (30 frames of 16px). Scale the
   * whole strip to 18px frames: 480 * 18 / 16 = 540px. */
  --fg-tab-throbber-width: 540px;
}
:root:not([lwtheme]) {
  --tab-background-color-selected: light-dark(#ffffff, #333333);
  --tab-background-color-hover: var(--fg-tab-bg-hover);
  --tab-selected-textcolor: light-dark(#171717, #fafafa);
  --tab-border-color-accent: var(--fg-accent);
  --tab-loading-fill: var(--fg-accent);
  --tab-selected-shadow: none;
}
.tabbrowser-tab:not([selected], [multiselected]) > .tab-stack > .tab-background {
  background-color: var(--fg-tab-bg);
  border: 1px solid var(--fg-tab-border);
}
.tabbrowser-tab[selected] > .tab-stack > .tab-background,
.tabbrowser-tab[multiselected] > .tab-stack > .tab-background {
  border: 1px solid var(--fg-accent);
}
/* Hover and selected use the same fade as the buttons and tiles. The stock
 * drag transition below still wins while a tab moves. */
.tabbrowser-tab > .tab-stack > .tab-background {
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}
.tab-audio-button::part(button) {
  -moz-context-properties: fill;
  fill: var(--fg-audio);
}
.tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]) {
  -moz-context-properties: fill;
  fill: var(--fg-audio);
}
/* Larger favicons in both tab strips. Audio overlay keeps its stock size.
 * Favicons scale smoothly: crisp-edges makes 16px icons and SVG favicons
 * jagged when they are drawn at 18px. */
.tab-throbber,
.tab-icon-pending,
.tab-icon-image,
.tab-sharing-icon-overlay {
  width: var(--fg-tab-icon-size) !important;
  height: var(--fg-tab-icon-size) !important;
  min-width: var(--fg-tab-icon-size) !important;
  min-height: var(--fg-tab-icon-size) !important;
  flex: 0 0 var(--fg-tab-icon-size) !important;
}

.tab-throbber {
  image-rendering: crisp-edges;
}

.tab-icon-pending,
.tab-icon-image,
.tab-sharing-icon-overlay {
  image-rendering: auto;
  object-fit: contain;
}

/* Keep the loading sprite on whole frames after the icon size change. */
:root[sessionrestored] .tab-throbber[busy]::before {
  width: var(--fg-tab-throbber-width) !important;
  height: 100% !important;
  background-size: 100% 100% !important;
  image-rendering: crisp-edges;
}
#tabbrowser-tabs[orient="horizontal"]::before {
  display: none !important;
}

/* The stock button is still in the markup, but the tab strip has no tab
 * pickup entry here. Hide it so the workspace switcher sits beside the first
 * tab. Vertical tabs collapse the strip, so it is out of sight there too. */
#TabsToolbar-customization-target > #firefox-view-button {
  display: none !important;
}
:root {
  --chrome-content-separator-color: var(--fg-border);
  --tabs-navbar-separator-color: var(--fg-tab-border);
  --toolbarseparator-color: var(--fg-border);
  --theme-toolbar-separator: var(--fg-border);
}
#tabbrowser-arrowscrollbox::part(overflow-start-indicator),
#tabbrowser-arrowscrollbox::part(overflow-end-indicator) {
  display: none !important;
}
/* Both strips use a 32px tab. The vertical column keeps a 2px inset, so its
 * background is the same size as a horizontal tab. The icon gap and the tab
 * inset are one value in both orientations. */
:root {
  --tab-min-height: 32px !important;
  --tab-icon-end-margin: 8px !important;
}

#tabbrowser-tabs[orient="vertical"] .tabbrowser-tab {
  padding: var(--fg-tabs-tab-padding) !important;
}
#tabbrowser-tabs[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background {
  margin-inline: 0 !important;
  margin-block: 0 !important;
  min-height: 32px !important;
}

/* Expanded vertical tabs use the same 8px inline inset as horizontal ones.
 * The stock value is derived from the collapsed width, which leaves a 18.5px
 * inset in the expanded column. */
#tabbrowser-tabs[orient="vertical"][expanded] {
  --tab-inline-padding: 8px !important;
  --tab-icon-end-margin: 8px !important;
}

/* The close button is a 16px square on every tab, the same box as the tab
 * icon, with the same 8px margin on all sides. The stock 24px box left a
 * wider gap on the right than the icon has on the left. */
#tabbrowser-tabs[orient="horizontal"] .tabbrowser-tab > .tab-stack > .tab-content > .tab-close-button,
#tabbrowser-tabs[orient="vertical"][expanded] .tabbrowser-tab > .tab-stack > .tab-content > .tab-close-button {
  width: 16px !important;
  min-width: 16px !important;
  height: 16px !important;
  min-height: 16px !important;
  margin-inline-end: 0 !important;
  padding: 2px !important;
}

/* The New Tab button is a 32px square in the horizontal strip and a full
 * width 32px row in the vertical one. */
#tabs-newtab-button {
  width: 32px !important;
  min-width: 32px !important;
  height: 32px !important;
  min-height: 32px !important;
  margin: 4px !important;
  padding: 0 !important;
}

/* No list all tabs button. It is static markup, so it stays in the document
 * even when it is not part of the tab strip placement. Hide it and keep it
 * out of the vertical tab strip defaults as well. */
#alltabs-button {
  display: none !important;
}

/* The fixed row in an overflowing vertical strip sits on the window edge.
 * Cover the stock bottom line so the button reads as the last row. */
#vertical-tabs-newtab-button::after {
  content: "";
  position: absolute;
  inset-inline: 0;
  inset-block-end: -1px;
  height: 1px;
  background-color: var(--fg-tabbar);
  pointer-events: none;
}

#tabbrowser-arrowscrollbox[orient="vertical"]::part(overflow-start-indicator),
#tabbrowser-arrowscrollbox[orient="vertical"]::part(overflow-end-indicator) {
  display: none !important;
}

#tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button,
#tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button {
  width: calc(100% - 2 * var(--fg-tabs-margin)) !important;
  min-width: 0 !important;
  margin-block: 2px !important;
  margin-inline: var(--fg-tabs-margin) !important;
  padding-inline: var(--fg-tabs-inset) !important;
  height: 32px !important;
  min-height: 32px !important;
  justify-content: start !important;
}
"""

# Tab groups. Folder labels use the group color and grouped tabs use a tint.
TAB_GROUP_CSS = """
/* Tab groups. Folder labels use the group color and grouped tabs use a tint.
 * One set of tokens drives both orientations and every interaction state. */

:root {
  --fg-group-label-pad: 24px;
  --fg-group-label-max-width: 10em;
  --fg-group-icon-size: 14px;
  --fg-group-chevron-size: 12px;
  --fg-group-chevron-size-compact: 8px;
  --fg-group-border-width: 1px;
  --fg-group-border-mix: 55%;
  --fg-group-border-mix-strong: 75%;
  --fg-group-tint: 18%;
  --fg-group-tint-closed: 24%;
  --fg-group-tint-hover: 26%;
  --fg-group-tint-active: 32%;
  --fg-tab-row-height: calc(var(--tab-min-height) + 2 * var(--fg-tabs-tab-padding));
}

/* Internal page favicons adapt inside the SVG itself. No CSS inversion. */

/* Loading progress uses the system accent, including on bright themes. */
#TabsToolbar[brighttext] .tab-throbber[progress]:not([selected])::before {
  fill: var(--fg-accent);
}

/* Vertical tabs use the same open and close motion as horizontal tabs.
 * The row collapses or expands on the height axis. */
#tabbrowser-tabs[orient="vertical"] .tabbrowser-tab:not([pinned]) {
  min-height: 0;
  max-height: var(--fg-tab-row-height);
  transition: max-height 100ms ease-out, opacity 100ms ease-out;
}

#tabbrowser-tabs[orient="vertical"] .tabbrowser-tab:not([pinned]):not([fadein]) {
  max-height: 0.1px;
  opacity: 0;
  overflow: clip;
}

@media (prefers-reduced-motion: reduce) {
  #tabbrowser-tabs[orient="vertical"] .tabbrowser-tab:not([pinned]) {
    transition: none;
  }
}

/* Drag motion. The stock 200ms transition leaves the rows behind the pointer
 * during a long drag. Rows only move one slot at a time, so a short decel
 * curve stays smooth without lag. Vertical rows travel less, so they settle
 * faster than horizontal tabs. */
:root {
  --tab-dragover-transition: transform 140ms cubic-bezier(0.2, 0, 0, 1);
}

#tabbrowser-tabs[orient="vertical"] {
  --tab-dragover-transition: transform 100ms cubic-bezier(0.2, 0, 0, 1);
}

#tabbrowser-tabs[movingtab] .tabbrowser-tab[dragtarget] {
  will-change: transform;
}

/* The stock group line and the overflow count are removed in both
 * orientations. The chevron on the folder label carries the state instead. */
.tab-group-line,
.tab-group-label-container::after,
.tab-group-overflow-count-container,
.tab-group-overflow-count {
  display: none !important;
}

tab-group {
  --fg-group-accent: var(
    --tab-group-background-color,
    var(--tab-group-color)
  );
  --fg-group-base: var(--fg-tab-bg);
  --fg-group-hover: var(--fg-tab-bg-hover);
}

tab-group > tab-split-view-wrapper {
  --fg-split-base: color-mix(
    in srgb,
    var(--fg-group-accent) var(--fg-group-tint),
    var(--fg-group-base)
  );
  --fg-split-border: color-mix(
    in srgb,
    var(--fg-group-accent) var(--fg-group-border-mix),
    var(--fg-tab-border)
  );
}

:root[fg-tabs-opposite] tab-group {
  --fg-group-base: var(--fg-tab-bg-opposite);
  --fg-group-hover: var(--fg-tab-bg-opposite-hover);
}

/* Grouped tabs. The group color is only a tint on the tab surface. */
tab-group > .tabbrowser-tab > .tab-stack > .tab-background,
tab-group > tab-split-view-wrapper .tabbrowser-tab > .tab-stack > .tab-background {
  border-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-border-mix), var(--fg-tab-border)) !important;
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint), var(--fg-group-base)) !important;
}

tab-group > .tabbrowser-tab:not([selected], [multiselected]):hover > .tab-stack > .tab-background,
tab-group > tab-split-view-wrapper .tabbrowser-tab:not([selected], [multiselected]):hover > .tab-stack > .tab-background {
  border-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-border-mix-strong), var(--fg-tab-border)) !important;
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint-hover), var(--fg-group-hover)) !important;
}

tab-group > .tabbrowser-tab:not([selected], [multiselected]):active > .tab-stack > .tab-background,
tab-group > tab-split-view-wrapper .tabbrowser-tab:not([selected], [multiselected]):active > .tab-stack > .tab-background {
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint-active), var(--fg-group-hover)) !important;
}

tab-group > .tabbrowser-tab[selected] > .tab-stack > .tab-background,
tab-group > .tabbrowser-tab[multiselected] > .tab-stack > .tab-background,
tab-group > tab-split-view-wrapper .tabbrowser-tab[selected] > .tab-stack > .tab-background,
tab-group > tab-split-view-wrapper .tabbrowser-tab[multiselected] > .tab-stack > .tab-background {
  border-color: var(--fg-accent) !important;
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint-hover), var(--tab-background-color-selected)) !important;
}

#tabbrowser-tabs[orient="vertical"][expanded] tab-group > .tabbrowser-tab {
  margin-inline-start: 0 !important;
}

/* The label row uses the same outer box as a tab row. */
.tab-group-label-container {
  position: relative;
  contain: none !important;
}

#tabbrowser-tabs[orient="vertical"] .tab-group-label-container {
  box-sizing: border-box;
  flex: 0 0 auto;
  width: calc(100% - 2 * var(--fg-tabs-margin)) !important;
  margin: 0 var(--fg-tabs-margin) !important;
  padding: var(--fg-tabs-tab-padding) 0 !important;
}

#tabbrowser-tabs[orient="vertical"][expanded] tab-group > .tab-group-label-container {
  margin-inline: var(--fg-tabs-margin) !important;
}

#tabbrowser-tabs[orient="horizontal"] .tab-group-label-container {
  flex: 0 0 auto;
  margin: 0 var(--fg-tabs-tab-padding) !important;
  padding: 0 !important;
}

.tab-group-label-hover-highlight {
  box-sizing: border-box;
  align-self: stretch;
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
  padding: 0 !important;
  background-color: transparent !important;
  box-shadow: none !important;
}

.tab-group-label {
  position: relative;
  box-sizing: border-box;
  display: block;
  width: 100%;
  min-width: var(--tab-min-height);
  height: var(--tab-min-height);
  min-height: var(--tab-min-height);
  margin: 0 !important;
  padding: 0 var(--fg-group-label-pad) !important;
  border: var(--fg-group-border-width) solid color-mix(in srgb, var(--fg-group-accent) var(--fg-group-border-mix), var(--fg-tab-border)) !important;
  border-radius: var(--fg-radius) !important;
  border-end-start-radius: var(--fg-radius) !important;
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint), var(--fg-group-base)) !important;
  color: var(--fg-group-accent) !important;
  font-weight: var(--font-weight-semibold) !important;
  line-height: calc(var(--tab-min-height) - 2 * var(--fg-group-border-width)) !important;
  text-align: center;
  text-shadow: none !important;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

.tab-group-label:not(.tablist-keyboard-focus) {
  outline: none !important;
}

/* Folder icon and state chevron. A down chevron means open, a side chevron
 * means closed. The transform uses the shared fast motion token. */
.tab-group-label::before,
.tab-group-label::after {
  content: "";
  position: absolute;
  inset-block-start: 50%;
  background-position: center;
  background-repeat: no-repeat;
  -moz-context-properties: fill;
  fill: currentColor;
  color: var(--fg-group-accent);
  pointer-events: none;
}

.tab-group-label::before {
  inset-inline-start: var(--fg-tabs-inset);
  width: var(--fg-group-icon-size);
  height: var(--fg-group-icon-size);
  transform: translateY(-50%);
  background-image: url("chrome://global/skin/icons/folder.svg");
  background-size: var(--fg-group-icon-size);
}

.tab-group-label::after {
  inset-inline-end: var(--fg-tabs-inset);
  width: var(--fg-group-chevron-size);
  height: var(--fg-group-chevron-size);
  transform: translateY(-50%);
  background-image: url("chrome://global/skin/icons/arrow-down-12.svg");
  background-size: var(--fg-group-chevron-size);
  opacity: 0.7;
  transition:
    transform var(--fg-motion-fast) var(--fg-ease),
    opacity var(--fg-motion-fast) var(--fg-ease);
}

tab-group[collapsed] > .tab-group-label-container .tab-group-label::after {
  transform: translateY(-50%) rotate(-90deg);
  opacity: 1;
}

tab-group[collapsed] > .tab-group-label-container .tab-group-label:-moz-locale-dir(rtl)::after {
  transform: translateY(-50%) rotate(90deg);
}

/* A closed folder reads as a denser tint and a stronger border. */
tab-group[collapsed] > .tab-group-label-container .tab-group-label {
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint-closed), var(--fg-group-base)) !important;
  border-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-border-mix-strong), var(--fg-tab-border)) !important;
}

tab-group .tab-group-label:hover,
tab-group[collapsed] > .tab-group-label-container .tab-group-label:hover {
  border-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-border-mix-strong), var(--fg-tab-border)) !important;
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint-hover), var(--fg-group-hover)) !important;
}

tab-group .tab-group-label:hover::after {
  opacity: 1;
}

tab-group .tab-group-label:active,
tab-group[collapsed] > .tab-group-label-container .tab-group-label:active {
  background-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-tint-active), var(--fg-group-hover)) !important;
  transition-duration: var(--fg-press-down);
}

tab-group[hasactivetab] > .tab-group-label-container .tab-group-label {
  border-color: color-mix(in srgb, var(--fg-group-accent) var(--fg-group-border-mix-strong), var(--fg-tab-border)) !important;
}

/* Vertical groups expand and collapse by animating each hidden tab row to
 * zero height. The row keeps its box, so the strip settles in one motion and
 * no other tab jumps. Stock hides these rows with display: none. */
#tabbrowser-tabs[orient="vertical"] #tabbrowser-arrowscrollbox[orient="vertical"] tab-group > .tabbrowser-tab {
  transition:
    flex-basis var(--fg-tabs-motion) var(--fg-ease),
    height var(--fg-tabs-motion) var(--fg-ease),
    min-height var(--fg-tabs-motion) var(--fg-ease),
    max-height var(--fg-tabs-motion) var(--fg-ease),
    padding-block var(--fg-tabs-motion) var(--fg-ease),
    opacity var(--fg-tabs-motion) var(--fg-ease);
}

/* Only open tabs hold the fixed row size. Closing tabs lose fadein and
 * must collapse through the stock max-height transition so the tab
 * container removes them and the remaining rows fill the gap. */
#tabbrowser-tabs[orient="vertical"] #tabbrowser-arrowscrollbox[orient="vertical"] tab-group > .tabbrowser-tab[fadein] {
  flex: 0 0 var(--fg-tab-row-height) !important;
  height: var(--fg-tab-row-height) !important;
  min-height: var(--fg-tab-row-height) !important;
  max-height: var(--fg-tab-row-height) !important;
  opacity: 1;
}

/* Closing tabs use the stock short row transition, not the slower group
 * open and collapse timing. */
#tabbrowser-tabs[orient="vertical"] #tabbrowser-arrowscrollbox[orient="vertical"] tab-group > .tabbrowser-tab:not([fadein]) {
  transition:
    max-height 100ms ease-out,
    opacity 100ms ease-out;
}

#tabbrowser-tabs[orient="vertical"] #tabbrowser-arrowscrollbox[orient="vertical"] tab-group[collapsed]:not([movingtabgroup]) > .tabbrowser-tab:not([visuallyselected], [multiselected]) {
  display: flex !important;
  flex: 0 0 0 !important;
  height: 0 !important;
  min-height: 0 !important;
  max-height: 0 !important;
  padding-block: 0 !important;
  opacity: 0;
  overflow: clip !important;
  overflow-clip-margin: 0 !important;
  pointer-events: none;
}

/* Horizontal groups animate the same way: the hidden tabs collapse their
 * inline size and fade, instead of snapping out of the strip. */
#tabbrowser-tabs[orient="horizontal"] tab-group > .tabbrowser-tab {
  transition:
    min-width var(--fg-tabs-motion) var(--fg-ease),
    max-width var(--fg-tabs-motion) var(--fg-ease),
    padding-inline var(--fg-tabs-motion) var(--fg-ease),
    opacity var(--fg-tabs-motion) var(--fg-ease);
}

#tabbrowser-tabs[orient="horizontal"] tab-group > .tabbrowser-tab:not([fadein]) {
  transition:
    min-width 100ms ease-out,
    max-width 100ms ease-out,
    opacity 100ms ease-out;
}

#tabbrowser-tabs[orient="horizontal"] tab-group[collapsed]:not([movingtabgroup]) > .tabbrowser-tab:not([visuallyselected], [multiselected]) {
  opacity: 0;
}

/* Collapsed groups hide split view wrappers. The split view size rules
 * carry important declarations and otherwise keep the wrapper in layout. */
#tabbrowser-tabs[orient="horizontal"] tab-group[collapsed] > tab-split-view-wrapper:not([hasactivetab]),
#tabbrowser-tabs[orient="horizontal"] tab-group[movingtabgroup][collapsed] > tab-split-view-wrapper,
#tabbrowser-tabs[orient="vertical"] tab-group[collapsed] > tab-split-view-wrapper:not([hasactivetab]),
#tabbrowser-tabs[orient="vertical"] tab-group[movingtabgroup][collapsed] > tab-split-view-wrapper {
  display: none !important;
}

.tab-group-label[dragover-groupTarget] {
  outline: 1px solid var(--fg-accent) !important;
  outline-offset: -1px;
}

/* Horizontal label. The label padding reserves the chevron. */
#tabbrowser-tabs[orient="horizontal"] .tab-group-label {
  width: auto;
  max-width: var(--fg-group-label-max-width);
  min-width: var(--tab-min-height);
  padding-inline: var(--fg-group-label-pad) !important;
  height: var(--tab-min-height) !important;
  min-height: var(--tab-min-height) !important;
  line-height: calc(var(--tab-min-height) - 2 * var(--fg-group-border-width)) !important;
  margin: auto 0 !important;
}

/* An unnamed group is a square folder tile, the same box as a tab. */
#tabbrowser-tabs[orient="horizontal"] tab-group[label="\\200b"] .tab-group-label {
  width: var(--tab-min-height) !important;
  min-width: var(--tab-min-height) !important;
  max-width: var(--tab-min-height) !important;
  padding: 0 !important;
  font-size: 0;
}

#tabbrowser-tabs[orient="horizontal"] tab-group[label="\\200b"] .tab-group-label::before {
  inset-inline-start: 50%;
  transform: translate(calc(-50% - var(--fg-tabs-tab-padding)), -50%);
}

#tabbrowser-tabs[orient="horizontal"] tab-group[label="\\200b"] .tab-group-label:-moz-locale-dir(rtl)::before {
  transform: translate(calc(-50% + var(--fg-tabs-tab-padding)), -50%);
}

#tabbrowser-tabs[orient="horizontal"] tab-group[label="\\200b"] .tab-group-label::after {
  inset-inline-end: var(--fg-tabs-tab-padding);
  width: var(--fg-group-chevron-size-compact);
  height: var(--fg-group-chevron-size-compact);
  background-size: var(--fg-group-chevron-size-compact);
}

#tabbrowser-tabs[orient="vertical"] .tab-group-label {
  width: 100% !important;
  max-width: none !important;
  height: var(--tab-min-height) !important;
  min-height: var(--tab-min-height) !important;
  line-height: calc(var(--tab-min-height) - 2 * var(--fg-group-border-width)) !important;
}

/* Collapsed strip tile. Same box and spacing as a collapsed tab. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-group-label-container {
  width: var(--tab-min-height) !important;
  margin: 0 var(--fg-tabs-margin) !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-group-label {
  width: var(--tab-min-height) !important;
  max-width: var(--tab-min-height) !important;
  min-width: var(--tab-min-height) !important;
  height: var(--tab-min-height) !important;
  min-height: var(--tab-min-height) !important;
  padding: 0 !important;
  font-size: 0;
  line-height: calc(var(--tab-min-height) - 2 * var(--fg-group-border-width)) !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-group-label::before {
  inset-inline-start: 50%;
  transform: translate(-50%, -50%);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-group-label:-moz-locale-dir(rtl)::before {
  transform: translate(-50%, -50%);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-group-label::after {
  display: none !important;
}

/* A wrapper with no tabs must never leave a slot or frame behind. */
#tabbrowser-tabs tab-split-view-wrapper:empty {
  display: none !important;
}

/* Split view. One card with two stacked tab rows. */
:root {
  --fg-split-base: var(--fg-tab-bg);
  --fg-split-track: var(--fg-tabbar);
  --fg-split-border: var(--fg-tab-border);
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper {
  display: grid !important;
  grid-template-columns: 1fr 1fr !important;
  grid-template-rows: 1fr !important;
  align-items: center !important;
  gap: var(--fg-tabs-tab-padding) !important;
  box-sizing: border-box;
  flex: 0 0 auto !important;
  width: calc(100% - 2 * var(--fg-tabs-margin)) !important;
  height: var(--tab-min-height) !important;
  margin: var(--fg-tabs-tab-padding) var(--fg-tabs-margin) !important;
  padding: var(--fg-tabs-tab-padding) !important;
  border: 1px solid color-mix(in srgb, var(--fg-accent) 35%, var(--fg-split-border)) !important;
  border-radius: var(--fg-radius) !important;
  background-color: var(--fg-split-track) !important;
  overflow: hidden;
  outline: none !important;
  box-shadow: none !important;
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab {
  box-sizing: border-box;
  width: 100% !important;
  align-self: center !important;
  height: calc(var(--tab-min-height) - 6px) !important;
  min-height: calc(var(--tab-min-height) - 6px) !important;
  max-height: calc(var(--tab-min-height) - 6px) !important;
  flex: 1 1 auto !important;
  margin: 0 !important;
  padding: 0 !important;
  border: 0 !important;
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack {
  height: 100% !important;
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack > .tab-background {
  box-sizing: border-box;
  width: 100% !important;
  min-width: 0 !important;
  height: 100% !important;
  min-height: 0 !important;
  margin: 0 !important;
  border: 1px solid transparent !important;
  border-radius: calc(var(--fg-radius) - 3px) !important;
  background-color: var(--fg-split-base) !important;
  outline: none !important;
  box-shadow: none !important;
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab:not([selected], [multiselected]):hover > .tab-stack > .tab-background {
  background-color: var(--fg-hover) !important;
  border-color: var(--fg-split-border) !important;
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab[selected] > .tab-stack > .tab-background,
#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab[multiselected] > .tab-stack > .tab-background {
  background-color: color-mix(in srgb, var(--fg-accent) 14%, var(--fg-split-base)) !important;
  border-color: var(--fg-accent) !important;
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-content {
  padding-inline: var(--fg-tabs-inset) !important;
}

/* The collapsed tile centers the 18px icon in the 32px strip. Match that
 * inset while the column is open so the icon never shifts during the motion. */
:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) > .tab-stack > .tab-content {
  padding-inline: calc(var(--fg-tabs-tab-padding) + (var(--tab-min-height) - var(--fg-tab-icon-size)) / 2) !important;
}

/* Collapsed strip tabs center their icon in the 32px tile. The selected
 * tab close button stays in the box but is hidden so it never shifts the
 * icon off center. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-close-button {
  display: none !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) > .tab-stack > .tab-content {
  padding-inline: 0 !important;
  justify-content: center !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) .tab-icon-stack {
  margin: 0 !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) .tab-icon-image,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) .tab-throbber {
  margin: 0 !important;
}

/* Collapsed split tile shows one tab icon: the selected tab, or the first
 * tab when neither is selected. The tile fills the same 32px box as a
 * normal collapsed tab. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper {
  display: grid !important;
  grid-template-columns: 1fr !important;
  grid-template-rows: 1fr !important;
  gap: 0 !important;
  width: var(--tab-min-height) !important;
  height: var(--tab-min-height) !important;
  margin: var(--fg-tabs-tab-padding) var(--fg-tabs-margin) !important;
  padding: 0 !important;
  border: 0 solid transparent !important;
  border-color: transparent !important;
  border-radius: var(--fg-radius) !important;
  background-color: transparent !important;
  background-image: none !important;
  outline: none !important;
  box-shadow: inset 0 0 0 1px var(--fg-tab-border) !important;
  overflow: hidden;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper[hasactivetab] {
  box-shadow: inset 0 0 0 1px var(--fg-accent) !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab {
  display: none !important;
  width: 100% !important;
  height: var(--tab-min-height) !important;
  min-height: var(--tab-min-height) !important;
  max-height: var(--tab-min-height) !important;
  margin: 0 !important;
  padding: 0 !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab[selected],
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab[visuallyselected],
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper:not(:has(.tabbrowser-tab[selected], .tabbrowser-tab[visuallyselected])) > .tabbrowser-tab:first-of-type {
  display: flex !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack {
  width: 100% !important;
  height: 100% !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack > .tab-background {
  width: 100% !important;
  height: 100% !important;
  min-height: 0 !important;
  margin: 0 !important;
  border: 0 solid transparent !important;
  border-color: transparent !important;
  border-radius: 0 !important;
  background-color: transparent !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-content {
  box-sizing: border-box;
  width: 100% !important;
  height: 100% !important;
  padding: 0 !important;
  justify-content: center !important;
  align-items: center !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-icon-stack {
  margin: 0 !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-icon-image,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-throbber {
  width: var(--fg-tab-icon-size) !important;
  height: var(--fg-tab-icon-size) !important;
  min-width: var(--fg-tab-icon-size) !important;
  min-height: var(--fg-tab-icon-size) !important;
  flex: 0 0 var(--fg-tab-icon-size) !important;
  margin: 0 !important;
  --fg-tab-throbber-width: 540px;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-close-button,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tab-label-container {
  display: none !important;
}

/* Horizontal split. One card with two side-by-side panes. */
#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper {
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr;
  align-items: center !important;
  gap: var(--fg-tabs-tab-padding) !important;
  box-sizing: border-box;
  flex: 100 100 !important;
  min-width: var(--tab-min-width-pref, var(--tab-min-width)) !important;
  max-width: var(--tab-max-width) !important;
  height: calc(var(--tab-min-height) + 2 * var(--tab-block-margin)) !important;
  margin: 0 !important;
  padding: calc(var(--fg-tabs-tab-padding) * 3 + 1px) calc(var(--fg-tabs-tab-padding) * 2 + 1px) !important;
  border: 0 !important;
  border-radius: var(--fg-radius) !important;
  background-color: transparent !important;
  outline: none !important;
  overflow: visible;
  box-shadow: none !important;
  position: relative;
}

/* The frame matches the visible box of a normal tab. The two inner tabs sit
 * inside it with one even inset and concentric radii. */
#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper::before {
  content: "";
  position: absolute;
  inset: var(--tab-block-margin) var(--fg-tabs-tab-padding);
  z-index: 0;
  box-sizing: border-box;
  border: 1px solid color-mix(in srgb, var(--fg-accent) 35%, var(--fg-split-border));
  border-radius: var(--fg-radius);
  background-color: var(--fg-split-track);
  pointer-events: none;
}

#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab {
  position: relative;
  z-index: 1;
  box-sizing: border-box;
  align-self: center !important;
  height: calc(var(--tab-min-height) - 6px) !important;
  min-height: calc(var(--tab-min-height) - 6px) !important;
  max-height: calc(var(--tab-min-height) - 6px) !important;
  margin: 0 !important;
  padding: 0 !important;
  border: 0 !important;
}

#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack {
  height: 100% !important;
}

#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab > .tab-stack > .tab-background {
  box-sizing: border-box;
  width: 100% !important;
  height: 100% !important;
  min-height: 0 !important;
  margin: 0 !important;
  border: 1px solid transparent !important;
  border-radius: calc(var(--fg-radius) - 3px) !important;
  background-color: var(--fg-split-base) !important;
  outline: none !important;
  box-shadow: none !important;
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab:not([selected], [multiselected]):hover > .tab-stack > .tab-background {
  background-color: var(--fg-hover) !important;
  border-color: var(--fg-split-border) !important;
}

#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab[selected] > .tab-stack > .tab-background,
#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab[multiselected] > .tab-stack > .tab-background {
  background-color: color-mix(in srgb, var(--fg-accent) 14%, var(--fg-split-base)) !important;
  border-color: var(--fg-accent) !important;
}

/* Closing tabs inside a split wrapper keep the stock collapse animation.
 * The split size rules use important heights, so closing tabs need a more
 * specific reset to reach max-height 0 and fire transitionend. */
#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab:not([fadein]),
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper .tabbrowser-tab:not([fadein]) {
  height: 0 !important;
  min-height: 0 !important;
  max-height: 0 !important;
  opacity: 0;
  overflow: clip !important;
  pointer-events: none;
  transition:
    height 100ms ease-out,
    min-height 100ms ease-out,
    max-height 100ms ease-out,
    opacity 100ms ease-out;
}

#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper .tabbrowser-tab:not([fadein]) {
  max-width: 0.1px !important;
  min-width: 0.1px !important;
  opacity: 0;
  pointer-events: none;
  transition:
    min-width 100ms ease-out,
    max-width 100ms ease-out,
    opacity 100ms ease-out !important;
}

/* Split wrappers enter with a short scale and fade. */
@keyframes fg-split-wrapper-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

#tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper,
#tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper {
  animation: fg-split-wrapper-in var(--fg-motion-panel, 180ms) var(--fg-ease) both;
}

/* Vertical drop indicator. Same pin look as the horizontal one, rotated for
 * rows. The element has no height, so it never shifts the strip. */
#tabbrowser-tabs[orient="vertical"] > .tab-drop-indicator {
  position: relative;
  width: calc(100% - 2 * var(--fg-tabs-margin)) !important;
  height: 0 !important;
  margin: 0 var(--fg-tabs-margin) !important;
  background: none !important;
}

#tabbrowser-tabs[orient="vertical"] > .tab-drop-indicator::before {
  content: "";
  position: absolute;
  inset-block-start: -5px;
  inset-inline-start: 0;
  width: 10px;
  height: 10px;
  box-sizing: border-box;
  border: 2px solid var(--fg-tabbar);
  border-radius: 50%;
  background-color: var(--fg-accent);
  box-shadow: 0 1px 2px light-dark(rgba(0, 0, 0, 0.25), rgba(0, 0, 0, 0.55));
  pointer-events: none;
}

#tabbrowser-tabs[orient="vertical"] > .tab-drop-indicator::after {
  content: "";
  position: absolute;
  inset-block-start: -1px;
  inset-inline: 5px 0;
  height: 2px;
  border-radius: 1px;
  background-color: var(--fg-accent);
  pointer-events: none;
}

/* Tab group editor. */
/* Tab group editor. */
.tab-group-editor-panel {
  --panel-background-color: var(--fg-bg);
  --panel-border-color: var(--fg-border);
  --panel-text-color: var(--fg-text);
  --panel-border-radius: var(--fg-radius);
}

.tab-group-editor-panel .tab-group-editor-name input {
  appearance: none;
  background-color: var(--fg-bg-3);
  border: 1px solid var(--fg-border);
  border-radius: var(--border-radius-medium);
  color: var(--fg-text);
  padding: 6px 10px;
}

.tab-group-editor-panel .tab-group-editor-name input:focus {
  border-color: var(--fg-accent);
  outline: none;
}

.tab-group-editor-panel .tab-group-editor-swatch {
  box-sizing: border-box;
  width: 18px;
  height: 18px;
  padding: 0;
  background-clip: border-box;
  border: 1px solid var(--fg-border);
  border-radius: 6px;
}

.tab-group-editor-panel input:checked + .tab-group-editor-swatch {
  border-color: var(--fg-accent);
  outline: 1px solid var(--fg-accent);
  outline-offset: 1px;
}

/* A group label drag moves the whole group. Keep its tabs out of the strip
 * for the whole gesture, including the active tab. */
#tabbrowser-tabs tab-group[movingtabgroup] > .tabbrowser-tab,
#tabbrowser-tabs tab-group[movingtabgroup] > tab-split-view-wrapper {
  display: none !important;
}

/* Drag targets use the accent color. */
/* One rounded group indicator. The neutral surface fades to an accent tint
 * and the single border fades to the accent color. */
.tabbrowser-tab[fg-group-candidate] > .tab-stack > .tab-background {
  background-color: color-mix(in srgb, var(--fg-accent) 12%, var(--fg-tab-bg)) !important;
  border: 1px solid var(--fg-accent) !important;
  outline: none !important;
  box-shadow: none !important;
}

.tab-group-label[fg-group-candidate] {
  background-color: color-mix(in srgb, var(--fg-accent) 12%, var(--fg-tab-bg)) !important;
  border: 1px solid var(--fg-accent) !important;
  outline: none !important;
  box-shadow: none !important;
}

.tabbrowser-tab[fg-group-candidate],
.tab-group-label[fg-group-candidate] {
  outline: none !important;
  box-shadow: none !important;
}

/* Custom tab drag. One placeholder look in both orientations. */
:root {
  --fg-tab-drag-motion: 80ms;
}

#varanis-tab-drop-placeholder {
  position: fixed;
  z-index: 7;
  box-sizing: border-box;
  pointer-events: none;
  border: 1px solid var(--fg-accent);
  border-radius: var(--fg-radius);
  background-color: color-mix(in srgb, var(--fg-accent) 10%, transparent);
  will-change: left, top, width, height;
  transition:
    left var(--fg-tab-drag-motion) var(--fg-ease),
    top var(--fg-tab-drag-motion) var(--fg-ease),
    width var(--fg-tab-drag-motion) var(--fg-ease),
    height var(--fg-tab-drag-motion) var(--fg-ease);
}

#varanis-tab-drop-placeholder[hidden],
#varanis-tab-drop-placeholder.fg-no-transition {
  transition: none !important;
}

#varanis-tab-drop-placeholder[hidden] {
  display: none !important;
}

#varanis-tab-drop-placeholder:not([hidden]) {
  animation: varanis-placeholder-in 80ms ease;
}

@keyframes varanis-placeholder-in {
  from {
    opacity: 0;
    transform: scale(0.96);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

#varanis-tab-drop-placeholder.fg-placeholder-out {
  animation: varanis-placeholder-out 80ms ease forwards;
}

@keyframes varanis-placeholder-out {
  to {
    opacity: 0;
    transform: scale(0.96);
  }
}

/* A cross-window drop or an external link/text drop adds one tab. The
 * invisible spacer reserves that slot, so the existing tabs shrink instead
 * of running under the window controls. The size change shares the tab
 * motion so the row resizes smoothly. */
.varanis-tab-drag-spacer {
  display: block;
  flex: 0 0 0;
  min-width: 0;
  min-height: 0;
  margin: 0;
  padding: 0;
  pointer-events: none;
  visibility: hidden;
}

.varanis-tab-drag-spacer.fg-spacer-out {
  transition:
    flex-basis var(--fg-tab-drag-motion) var(--fg-ease),
    width var(--fg-tab-drag-motion) var(--fg-ease),
    height var(--fg-tab-drag-motion) var(--fg-ease);
}

#tabbrowser-tabs[fg-custom-tab-drag] :is(.tabbrowser-tab, .tab-group-label-container, tab-split-view-wrapper) {
  transition: transform var(--fg-tab-drag-motion) var(--fg-ease) !important;
  will-change: transform;
}

:root[fg-custom-tab-drag] .tab-drop-indicator {
  display: none !important;
}

.varanis-tab-drag-image {
  position: fixed;
  z-index: 8;
  pointer-events: none;
  visibility: hidden;
}

.varanis-tab-drag-surface {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 8px;
  box-sizing: border-box;
  padding-inline: 7px;
  overflow: hidden;
  border: 1px solid var(--fg-tab-border);
  border-radius: var(--fg-radius);
}

.varanis-tab-drag-surface.varanis-tab-drag-group {
  justify-content: center;
  padding-inline: var(--fg-group-label-pad);
}

.varanis-tab-drag-group::before,
.varanis-tab-drag-group::after {
  content: "";
  position: absolute;
  inset-block-start: 50%;
  background-position: center;
  background-repeat: no-repeat;
  -moz-context-properties: fill;
  fill: currentColor;
  pointer-events: none;
}

.varanis-tab-drag-group::before {
  inset-inline-start: var(--fg-tabs-inset);
  width: var(--fg-group-icon-size);
  height: var(--fg-group-icon-size);
  transform: translateY(-50%);
  background-image: url("chrome://global/skin/icons/folder.svg");
  background-size: var(--fg-group-icon-size);
}

.varanis-tab-drag-group::after {
  inset-inline-end: var(--fg-tabs-inset);
  width: var(--fg-group-chevron-size);
  height: var(--fg-group-chevron-size);
  transform: translateY(-50%);
  background-image: url("chrome://global/skin/icons/arrow-down-12.svg");
  background-size: var(--fg-group-chevron-size);
  opacity: 0.7;
}

.varanis-tab-drag-group[data-collapsed] {
  padding-inline: 0;
}

.varanis-tab-drag-group[data-collapsed]::before {
  inset-inline-start: 50%;
  transform: translate(-50%, -50%);
}

.varanis-tab-drag-group[data-collapsed]::after {
  display: none;
}

.varanis-tab-drag-group[data-collapsed] .varanis-tab-drag-label {
  display: none;
}

.varanis-tab-drag-group .varanis-tab-drag-label {
  flex: 0 1 auto;
  font-weight: var(--font-weight-semibold, 600);
  line-height: calc(var(--tab-min-height) - 2px);
  text-align: center;
}

.varanis-tab-drag-split {
  position: absolute;
  inset: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr;
  align-items: center;
  gap: var(--fg-tabs-tab-padding);
  box-sizing: border-box;
  padding: var(--fg-tabs-tab-padding);
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--fg-accent) 35%, var(--fg-split-border));
  border-radius: var(--fg-radius);
  background-color: var(--fg-split-track);
}

.varanis-tab-drag-split[data-orient="horizontal"] {
  padding: calc(var(--fg-tabs-tab-padding) * 3 + 1px) calc(var(--fg-tabs-tab-padding) * 2 + 1px);
  overflow: visible;
  border: 0;
  background-color: transparent;
}

.varanis-tab-drag-split[data-orient="horizontal"]::before {
  content: "";
  position: absolute;
  inset: var(--tab-block-margin, 4px) var(--fg-tabs-tab-padding);
  z-index: 0;
  box-sizing: border-box;
  border: 1px solid color-mix(in srgb, var(--fg-accent) 35%, var(--fg-split-border));
  border-radius: var(--fg-radius);
  background-color: var(--fg-split-track);
  pointer-events: none;
}

.varanis-tab-drag-split-pane {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  box-sizing: border-box;
  width: 100%;
  height: calc(var(--tab-min-height) - 6px);
  min-height: calc(var(--tab-min-height) - 6px);
  max-height: calc(var(--tab-min-height) - 6px);
  padding-inline: var(--fg-tabs-inset);
  overflow: hidden;
  border: 1px solid transparent;
  border-radius: calc(var(--fg-radius) - 3px);
  background-color: var(--fg-split-base);
  color: var(--fg-text);
}

.varanis-tab-drag-split-pane[selected] {
  border-color: var(--fg-accent);
  background-color: color-mix(in srgb, var(--fg-accent) 14%, var(--fg-split-base));
}

.varanis-tab-drag-split-pane .varanis-tab-drag-icon {
  margin: 0;
}

.varanis-tab-drag-icon {
  width: var(--fg-tab-icon-size);
  height: var(--fg-tab-icon-size);
  flex: none;
  image-rendering: auto;
  background-position: center;
  background-repeat: no-repeat;
  background-size: var(--fg-tab-icon-size) var(--fg-tab-icon-size);
  -moz-context-properties: fill;
}

.varanis-tab-drag-label {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  line-height: 1.7;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.varanis-tab-drag-badge {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 16px;
  height: 16px;
  padding-inline: 4px;
  border-radius: var(--border-radius-circle);
  background-color: var(--fg-bg-3);
  color: var(--fg-text);
  font-size: 10px;
  line-height: 1;
}

#varanis-tab-drag-shield {
  position: fixed;
  z-index: 3;
  pointer-events: auto;
  background-color: transparent;
}

/* One preview morphs between the left, right and center drop zones. */
.varanis-tab-drag-morph {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  padding: 16px;
  opacity: 0;
  border: 1px solid color-mix(in srgb, var(--fg-accent) 55%, transparent);
  border-radius: var(--fg-radius);
  background-color: color-mix(in srgb, var(--fg-accent) 12%, transparent);
  color: var(--fg-text);
  pointer-events: none;
  transition:
    left var(--fg-motion-fast) var(--fg-ease),
    top var(--fg-motion-fast) var(--fg-ease),
    width var(--fg-motion-fast) var(--fg-ease),
    height var(--fg-motion-fast) var(--fg-ease),
    border-radius var(--fg-motion-fast) var(--fg-ease),
    background-color var(--fg-motion-fast) var(--fg-ease),
    opacity var(--fg-motion-fast) var(--fg-ease);
}

#varanis-tab-drag-shield[fg-active] .varanis-tab-drag-morph {
  opacity: 1;
}

.varanis-tab-drag-hint {
  color: var(--fg-text);
  font-size: 14px;
  font-weight: var(--font-weight-semibold);
  line-height: 1.2;
  white-space: nowrap;
  pointer-events: none;
  text-shadow: 0 1px 2px light-dark(rgba(250, 250, 250, 0.6), rgba(0, 0, 0, 0.6));
}

.varanis-tab-drag-hint[hidden] {
  display: none !important;
}

.varanis-tab-drag-hint:not([hidden]) {
  animation: varanis-hint-in 110ms var(--fg-ease);
}

@keyframes varanis-hint-in {
  from {
    opacity: 0;
    transform: scale(0.94);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  #varanis-tab-drop-placeholder,
  .varanis-tab-drag-spacer,
  .varanis-tab-drag-morph,
  #tabbrowser-tabs[fg-custom-tab-drag] :is(.tabbrowser-tab, .tab-group-label-container, tab-split-view-wrapper) {
    transition: none !important;
  }

  #varanis-tab-drop-placeholder:not([hidden]),
  #varanis-tab-drop-placeholder.fg-placeholder-out,
  .varanis-tab-drag-hint:not([hidden]) {
    animation: none;
  }
}

/* A drag owns the strip. No tab shows a keyboard focus ring while a tab is
 * being dragged. The selected accent border stays. */
:root[fg-custom-tab-drag] .tabbrowser-tab,
:root[fg-custom-tab-drag] .tabbrowser-tab > .tab-stack,
:root[fg-custom-tab-drag] .tabbrowser-tab > .tab-stack > .tab-background,
:root[fg-custom-tab-drag] .tab-group-label,
:root[fg-custom-tab-drag] .tab-group-label-container {
  outline: none !important;
}

/* While a tab comes from another window, the reserved slot changes size in
 * one frame. Only the row glide is animated. */
@media (prefers-reduced-motion: no-preference) {
  :root[fg-target-drag] #tabbrowser-tabs[orient="horizontal"] .tabbrowser-tab {
    transition: transform var(--fg-tab-drag-motion) var(--fg-ease) !important;
  }
}

/* A drag owns the strip. The new tab buttons take space but must not show
 * under the placeholder. Visibility keeps the layout still. */
:root:has(#tabbrowser-tabs[movingtab]) #tabs-newtab-button,
:root:has(#tabbrowser-tabs[movingtab]) #vertical-tabs-newtab-button,
:root:has(#tabbrowser-tabs[movingtab]) #new-tab-button {
  visibility: hidden !important;
  pointer-events: none !important;
}

/* Links and text use the same placeholder as tab drags. */
:root[fg-external-tab-drag] .tab-drop-indicator {
  display: none !important;
}

:root[fg-external-tab-drag] #tabs-newtab-button,
:root[fg-external-tab-drag] #vertical-tabs-newtab-button,
:root[fg-external-tab-drag] #new-tab-button {
  visibility: hidden !important;
  pointer-events: none !important;
}
"""# Flat content area. Stock draws a hairline outline around the page and rounds
# the corner next to the sidebar. Varanis keeps it square and borderless.
CONTENT_AREA_CSS = """
.browserContainer {
  box-sizing: border-box;
  outline: none;
  border: 1px solid var(--fg-divider);
  border-radius: 0 !important;
  overflow: clip;
}

@keyframes fg-split-pane-in {
  from {
    opacity: 0;
    transform: scale(0.985);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

@keyframes fg-split-pane-merge {
  from {
    opacity: 0.75;
    transform: scale(0.985);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

@keyframes fg-split-tab-merge {
  from {
    opacity: 0.75;
    transform: scale(0.96);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

:root[fg-split-created] #tabbrowser-tabpanels[splitview] .split-view-panel.split-view-panel-active {
  animation: fg-split-pane-in var(--fg-motion-panel) var(--fg-ease) both;
}

:root[fg-split-removed] #tabbrowser-tabpanels > .deck-selected > .browserContainer {
  animation: fg-split-pane-merge var(--fg-motion-panel) var(--fg-ease) both;
}

:root[fg-split-removed] #tabbrowser-tabs .tabbrowser-tab[selected] > .tab-stack {
  animation: fg-split-tab-merge var(--fg-motion-panel) var(--fg-ease) both;
}

@media (prefers-reduced-motion: reduce) {
  #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper,
  #tabbrowser-tabs[orient="horizontal"] tab-split-view-wrapper,
  :root[fg-split-created] #tabbrowser-tabpanels[splitview] .split-view-panel.split-view-panel-active,
  :root[fg-split-removed] #tabbrowser-tabpanels > .deck-selected > .browserContainer,
  :root[fg-split-removed] #tabbrowser-tabs .tabbrowser-tab[selected] > .tab-stack {
    animation: none !important;
  }
}

/* Split view panes fill the same content box as a normal page. The stock
 * outer margins and focus outline leave a wider left gap and clip the bottom
 * edge. The border stays inside the box on every pane. */
#tabbrowser-tabpanels[splitview] .split-view-panel.split-view-panel-active {
  margin: 0 !important;
}

#tabbrowser-tabpanels[splitview] .split-view-panel > .browserContainer {
  outline: none !important;
  border: 1px solid var(--fg-divider) !important;
}

#tabbrowser-tabpanels[splitview] .split-view-panel.deck-selected > .browserContainer {
  border-color: var(--fg-accent) !important;
}

/* Link preview. The stock status panel already tracks the hovered link, so
 * the preview is a styled surface with a short fade and no extra JS. */
#statuspanel:not([hidden]) {
  position: absolute !important;
  inset: auto auto 10px 10px !important;
  max-width: min(56ch, calc(100% - 20px)) !important;
  padding: 0 !important;
  pointer-events: none !important;
}

#statuspanel-label,
#statuspanel[type="overLink"] #statuspanel-label {
  max-width: 100%;
  margin: 0 !important;
  padding: 6px 10px !important;
  overflow: hidden;
  border: 1px solid var(--fg-border) !important;
  border-radius: var(--border-radius-medium) !important;
  background: var(--fg-bg-3) !important;
  color: var(--fg-text) !important;
  font: menu !important;
  font-size: 12px !important;
  line-height: 1.35 !important;
  text-shadow: none !important;
  text-overflow: ellipsis;
  white-space: nowrap;
  direction: ltr;
  unicode-bidi: plaintext;
  opacity: 0;
  transform: translateY(4px);
  transition:
    opacity var(--fg-motion-fast) var(--fg-ease),
    transform var(--fg-motion-fast) var(--fg-ease) !important;
}

#statuspanel:not([hidden]):not([inactive]) #statuspanel-label {
  opacity: 1;
  transform: none;
}

@media (prefers-reduced-motion: reduce) {
  #statuspanel-label {
    transition: none !important;
    transform: none;
  }
}
"""

# Fixed page preview. One in-window card, no native panel frame or shadow.
LINK_PREVIEW_CSS = """
#varanis-link-preview {
  position: absolute;
  inset: 0;
  z-index: 5;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
}

#varanis-link-preview[hidden] {
  display: none !important;
}

.varanis-link-preview-body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  border: 1px solid var(--fg-border);
  border-radius: var(--fg-radius);
  background: var(--fg-bg);
  color: var(--fg-text);
  opacity: 0;
  transform: scale(0.97);
  transform-origin: center center;
  transition:
    opacity 140ms ease,
    transform 140ms ease;
}

.varanis-link-preview-body:is(.varanis-preview-open, .varanis-preview-closing) {
  will-change: opacity, transform;
}

.varanis-link-preview-body.varanis-preview-open {
  opacity: 1;
  transform: scale(1);
}

.varanis-link-preview-body.varanis-preview-closing {
  opacity: 0;
  transform: scale(0.97);
}

.varanis-link-preview-header {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 34px;
  padding: 4px 6px 4px 10px;
  border-bottom: 1px solid var(--fg-border);
  background: var(--fg-bg-2);
}

.varanis-link-preview-title {
  flex: 1 1 auto;
  min-width: 0;
  margin: 0;
  overflow: hidden;
  color: var(--fg-text);
  font: menu;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.varanis-link-preview-button {
  appearance: none;
  flex: 0 0 auto;
  box-sizing: border-box;
  width: 28px;
  height: 28px;
  min-width: 28px;
  min-height: 28px;
  padding: 6px;
  margin: 0;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--fg-text);
  -moz-context-properties: fill;
  fill: currentColor;
}

.varanis-link-preview-button > .toolbarbutton-icon {
  width: 16px;
  height: 16px;
  margin: 0;
  padding: 0;
}

.varanis-link-preview-button:hover {
  background: var(--fg-hover);
}

.varanis-link-preview-button:active {
  background: var(--fg-active);
}

.varanis-link-preview-button:focus-visible {
  outline: 2px solid var(--focus-outline-color);
  outline-offset: -2px;
}

.varanis-link-preview-close {
  list-style-image: url("chrome://global/skin/icons/close.svg");
}

.varanis-link-preview-open {
  list-style-image: url("chrome://browser/skin/new-tab.svg");
}

.varanis-link-preview-browser-wrap {
  display: flex;
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
  border-radius: 0 0 9px 9px;
  background: var(--fg-bg);
}

.varanis-link-preview-browser {
  flex: 1 1 auto;
  min-height: 0;
  background-color: var(--fg-bg) !important;
  background-image: none !important;
}

@media (prefers-reduced-motion: reduce) {
  .varanis-link-preview-body {
    transition: none !important;
    opacity: 1;
    transform: none;
  }
}
"""

FINDBAR_CSS = """
/* The find bar keeps its stock surface and moves to the top of the content
 * area. The separator follows the new edge and the slide motion follows the
 * new position. */
:root .browserContainer > findbar {
  border-top: 0;
  border-bottom: 1px solid var(--chrome-content-separator-color);
  transition-property: margin-top, visibility;
}

:root .browserContainer > findbar[hidden] {
  display: flex;
  margin-top: calc(-1 * (28px + 12px + 1px));
  margin-bottom: 0 !important;
  visibility: collapse;
  transition-delay: 0s, 150ms;
}

/* The address field and the match arrows share one control. */
:root findbar [anonid="findbar-textbox-wrapper"] {
  display: flex;
  box-sizing: border-box;
  width: 24em;
  height: 25px;
  margin: 0;
  padding: 0 2px 0 0;
  border: 1px solid var(--input-border-color);
  border-radius: var(--border-radius-small);
  background-color: var(--input-text-background-color);
}

:root findbar [anonid="findbar-textbox-wrapper"]:focus-within {
  border-color: var(--fg-accent);
  background-color: var(--toolbar-field-background-color-focus);
}

:root findbar [anonid="findbar-textbox-wrapper"]::before {
  content: "";
  flex: 0 0 auto;
  width: 14px;
  height: 14px;
  margin-inline: 8px 6px;
  background-color: var(--fg-text-dim);
  mask-image: url("chrome://global/skin/icons/search-glass.svg");
  mask-position: center;
  mask-repeat: no-repeat;
  mask-size: contain;
}

:root findbar .findbar-textbox {
  flex: 1 1 auto;
  width: auto;
  min-width: 0;
  height: 23px;
  margin: 0;
  padding: 0 4px 0 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  color: var(--input-text-color);
  line-height: 23px;
  outline: none;
}

:root findbar .findbar-textbox:focus {
  background: transparent;
  border: 0;
  box-shadow: none;
  outline: none;
}

:root findbar .findbar-find-previous,
:root findbar .findbar-find-next {
  flex: 0 0 auto;
  width: 20px;
  height: 20px;
  min-width: 20px;
  min-height: 20px;
  padding: 2px;
  border: 0;
  border-radius: 6px;
  background: transparent;
}

:root findbar .findbar-find-previous {
  margin: 0 2px 0 0;
}

:root findbar .findbar-find-next {
  margin: 0 2px 0 0;
}

:root findbar .findbar-find-previous:not([disabled]):hover,
:root findbar .findbar-find-next:not([disabled]):hover {
  background-color: var(--fg-hover);
  fill: var(--fg-text);
}

:root findbar .findbar-find-previous:not([disabled]):active,
:root findbar .findbar-find-next:not([disabled]):active {
  background-color: var(--fg-active);
}

/* The match count sits next to the field. The options keep one row order. */
:root findbar .found-matches,
:root findbar .findbar-find-status {
  order: 2;
  height: 28px;
  margin: 0 8px;
  color: var(--fg-text-dim);
  font-size: 13px;
  line-height: 28px;
}

:root findbar .findbar-container > checkbox,
:root findbar .findbar-container > .findbar-label:not(.found-matches, .findbar-find-status) {
  order: 3;
}

:root findbar .checkbox-label {
  margin: 0;
  line-height: 19px;
}
"""

URLBAR_CSS = """
/* Persisted search terms keep an empty identity box in the urlbar. Its end
 * gap moved the address text after a search. Drop the gap unless the box
 * carries a permission or notification icon. */
:root #urlbar[persistsearchterms] .urlbar-input-container > #identity-box {
  margin-inline-end: 0 !important;
}

:root #urlbar[persistsearchterms] .urlbar-input-container > #identity-box > :is(#identity-permission-box, #notification-popup-box):not([hidden]) {
  margin-inline-end: var(--urlbar-input-gap);
}

/* Search chips use the theme surface, not the stock box colors. */
:root #urlbar-search-mode-indicator {
  background-color: var(--fg-bg-3);
  color: var(--fg-text);
}

:root #urlbar[focused] > .urlbar-input-container > #urlbar-search-mode-indicator {
  background-color: var(--fg-bg-4);
}

:root #urlbar .searchmode-switcher {
  --button-background-color: var(--fg-bg-3);
}

:root #urlbar[focused] .searchmode-switcher {
  --button-background-color: var(--fg-bg-4);
}
"""

# Shared card surface for the sidebar content pages. History, bookmarks,
# synced tabs, open tabs and the customizer use one card.
SIDEBAR_PAGE_CSS = """
:root {
  --card-background-color: var(--fg-bg-3);
  --card-border-color: var(--fg-border);
  --sidebar-box-background: var(--fg-bg-3);
  --sidebar-box-border-color: var(--fg-border);
}

/* Cards and the search bar share one inline edge. */
.sidebar-panel .sidebar-panel-scrollable-content {
  padding-inline: 0;
}
"""



# The password panel keeps the sidebar panel padding and the same search
# field as the other tools.
MEGALIST_CSS = """
.container.sidebar-panel {
  padding: var(--space-large);
}

.sidebar-panel .search-container {
  min-height: 32px;
  padding-inline: 8px;
  border: 1px solid var(--fg-border);
  border-radius: var(--border-radius-medium);
  background-color: var(--fg-bg-3);
  color: var(--fg-text);
}
"""

# Newtab layout tweaks. No shadows, framed menu, stacked logo, hover labels.
# Visual only, stock layout and behavior.
NEWTAB_TWEAKS_CSS = """
/* No shadows on the new tab. Stock paints over a hundred of them on cards,
   menus, tiles and widgets. Flat everywhere. */
*, *::before, *::after {
  box-shadow: none !important;
  text-shadow: none !important;
}
.customize-menu {
  border-radius: var(--fg-radius) !important;
  border: 1px solid var(--fg-border) !important;
  box-shadow: none !important;
  background-color: var(--newtab-background-color-secondary) !important;
}
.customize-menu.nova-enabled {
  --customize-menu-bg: var(--newtab-background-color-secondary);
  top: 8px !important;
  bottom: auto !important;
  height: calc(100vh - 16px) !important;
  max-height: calc(100vh - 16px) !important;
  min-height: 0 !important;
  margin: 0 !important;
  box-sizing: border-box !important;
  inset-inline-end: 8px !important;
}
@media (prefers-reduced-motion: no-preference) {
  .customize-menu.customize-animate-enter,
  .customize-menu.customize-animate-exit,
  .customize-menu.customize-animate-enter-done,
  .customize-menu.customize-animate-exit-done {
    transition:
      transform var(--fg-motion-panel) var(--fg-ease),
      visibility var(--fg-motion-panel) var(--fg-ease) !important;
  }
}
.customize-menu-content {
  padding: 8px 8px 48px !important;
}
.customize-menu-content .manage-settings-footer {
  padding: 8px !important;
}
/* Wrapping rows center each row on its own, so the add tile starts
   centered when it opens a new row. The row is pinned to exactly 8 slots
   and never shrinks while there is room for them, so a wide window always
   lays out 8. On a narrow window the box is capped to the space available
   instead of overflowing it, because an overflowing box cannot be centered
   by auto margins and the tiles then drift off to the right. Fewer tiles
   per row, still 8 at most. Row gap matches the column gap. */
.top-sites-list {
  display: flex !important;
  flex-wrap: wrap;
  justify-content: center !important;
  align-content: center;
  grid-template-columns: none !important;
  column-gap: var(--space-medium) !important;
  row-gap: var(--space-medium) !important;
  inline-size: min(calc(8 * var(--col-width, 75px) + 7 * var(--space-medium)), 100%);
  margin-inline: auto;
}
.top-sites-list > .top-site-outer {
  flex: none;
  margin-inline: 0;
}
.top-site-outer .tile,
.top-site-outer.add-button .tile,
.nova-enabled .top-site-outer .tile,
.nova-enabled .top-site-outer.add-button .tile {
  box-shadow: none !important;
  border: 1px solid var(--fg-border) !important;
  border-radius: var(--fg-radius) !important;
  background-color: var(--fg-bg-3) !important;
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease),
    width 100ms ease-out,
    height 100ms ease-out !important;
}
.top-site-outer:hover .tile,
.top-site-outer:focus-within .tile,
.top-site-outer.add-button:hover .tile,
.top-site-outer.add-button:focus-within .tile,
.nova-enabled .top-site-outer:hover .tile,
.nova-enabled .top-site-outer:focus-within .tile,
.nova-enabled .top-site-outer.add-button:hover .tile,
.nova-enabled .top-site-outer.add-button:focus-within .tile {
  background-color: var(--fg-hover) !important;
}
.top-site-outer .tile:active,
.top-site-outer.add-button .tile:active,
.nova-enabled .top-site-outer .tile:active,
.nova-enabled .top-site-outer.add-button .tile:active {
  box-shadow: none !important;
  border: 1px solid var(--fg-border) !important;
  background-color: var(--fg-active) !important;
}
.top-site-outer .top-site-button:focus-visible,
.top-site-outer .tile:focus-visible {
  outline: 1px solid var(--fg-accent) !important;
  outline-offset: 1px;
}
.top-site-outer.add-button .tile .icon-wrapper {
  fill: var(--fg-text) !important;
  color: var(--fg-text) !important;
}
.personalize-button,
.context-menu,
.panel-list,
.card-outer,
.collapsible-section,
.section-top-bar {
  box-shadow: none !important;
}
.search-wrapper content-search-handoff-ui {
  --content-search-handoff-ui-unfocused-border-color: var(--fg-border);
}
/* The search bar steps between fixed widths at the layout breakpoints, so it
   jumps the moment the window crosses one. One max, one min, and the gap it
   keeps from the edges as the window closes in.

   Nova lays the page out on a grid of fixed 75px columns, so anything
   spanning all of them jumps by a whole column, around 86px, whenever one is
   added. Flexible columns fill the content box exactly, so everything spanning
   them tracks the window smoothly. The tiles keep their fixed size from the
   wrapping flex rule below. */
.nova-enabled .content {
  grid-template-columns: repeat(auto-fill, minmax(var(--col-width), 1fr));
  justify-content: normal;
}
.activity-stream .search-wrapper .search-inner-wrapper,
.nova-enabled .search-inner-wrapper {
  width: clamp(
    var(--fg-search-min),
    calc(100% - 2 * var(--fg-search-gap)),
    var(--fg-search-max)
  );
}
.top-site-outer .title {
  opacity: 0;
  transition: opacity var(--fg-motion-fast) var(--fg-ease);
  position: absolute;
  top: calc(100% + 2px);
  left: 50%;
  transform: translateX(-50%);
  z-index: 2;
  pointer-events: none;
  text-align: center;
}
.top-site-outer .title .title-label {
  display: block !important;
  background: var(--fg-bg-3);
  border: 1px solid var(--fg-border) !important;
  border-radius: var(--fg-radius) !important;
  padding: 3px 8px !important;
  min-height: 0 !important;
  height: auto;
  width: max-content !important;
  max-width: 150px;
  text-align: center !important;
  line-height: 1.35;
  white-space: normal;
  overflow: visible;
  text-overflow: clip;
}
.top-site-outer {
  position: relative;
}
.top-site-outer:hover .title,
.top-site-outer:focus-within .title {
  opacity: 1;
}
.top-site-outer.add-button .title {
  display: none !important;
}
.logo-and-wordmark {
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  width: max-content !important;
}
.logo-and-wordmark .logo {
  width: 150px !important;
  height: 150px !important;
  background-image: url("chrome://branding/content/about-logo-accent.svg") !important;
  background-size: 150px 150px !important;
  -moz-context-properties: fill;
  fill: var(--fg-accent);
}
.darkWallpaper .logo-and-wordmark .logo {
  fill: var(--fg-accent);
}
.logo-and-wordmark .wordmark {
  display: none !important;
}
/* Uploaded wallpapers. The stock subpanel is already a three column grid
   with its own scroll, so each upload is one slot next to the add tile. */
.wallpaper-input.theme-custom-wallpaper.fg-has-upload::after {
  display: none;
}
.wallpaper-input.theme-custom-wallpaper.fg-has-upload {
  border: none;
}
.fg-wallpaper-slot {
  position: relative;
  min-width: 0;
}
.fg-wallpaper-slot .wallpaper-input {
  display: block;
}
.fg-wallpaper-remove {
  position: absolute;
  inset-block-start: 4px;
  inset-inline-end: 4px;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  inline-size: 22px;
  block-size: 22px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background-color: var(--fg-bg-3);
  color: var(--fg-text);
  cursor: pointer;
  transition: background-color var(--fg-motion-fast) var(--fg-ease);
}
.fg-wallpaper-remove::before {
  content: "";
  display: block;
  inline-size: 12px;
  block-size: 12px;
  background-image: url("chrome://global/skin/icons/close.svg");
  background-position: center;
  background-repeat: no-repeat;
  background-size: 12px;
  -moz-context-properties: fill;
  fill: var(--fg-text);
}
.fg-wallpaper-remove:hover {
  background-color: var(--fg-hover);
}
.fg-wallpaper-remove:active {
  background-color: var(--fg-active);
}
.fg-wallpaper-remove:focus-visible {
  outline: 1px solid var(--fg-accent);
  outline-offset: 1px;
}
"""

# Fox mascot art stays. Only the Mozilla mark is replaced.
ART_SVG_BROWSER = [
    "chrome/browser/skin/classic/browser/preferences/mozilla-logo.svg",
]


def patch_jar(jar, edits, remove_dirs=(), art=(), appends=(), sweep=False,
              overwrites=()):
    work = BUILD / "theme-work"
    extract(jar, work)
    for rel, pairs in edits.items():
        p = work / rel
        text = p.read_text(encoding="utf-8")
        for edit in pairs:
            old, new = edit[0], edit[1]
            expected = edit[2] if len(edit) > 2 else None
            n = text.count(old)
            if n < 1 or (expected is not None and n != expected):
                raise SystemExit(
                    f"theme: edit in {rel} matched {n} time(s), "
                    f"expected {expected or 'at least 1'}: {old[:70]!r}"
                )
            text = text.replace(old, new)
            print(f"{jar.name} {rel} {n}x")
        p.write_text(text, encoding="utf-8")
    if sweep:
        n_swept = 0
        for dirpath, dirnames, filenames in os.walk(work):
            for fn in sorted(filenames):
                if not fn.endswith(".css"):
                    continue
                full = Path(dirpath) / fn
                rel = full.relative_to(work).as_posix()
                text = full.read_text(encoding="utf-8")
                pairs = OLD_GRAYS + (TOKEN_VIOLET if is_token_file(rel) else OLD_ACCENTS)
                new_text = text
                for old, new in pairs:
                    if old in new_text:
                        new_text = new_text.replace(old, new)
                if new_text != text:
                    full.write_text(new_text, encoding="utf-8")
                    n_swept += 1
        print(f"{jar.name} swept {n_swept} stylesheets")
    for rel, block in appends:
        p = work / rel
        with p.open("a", encoding="utf-8") as f:
            f.write(block)
        print(f"{jar.name} appended {rel}")
    n_favicons = 0
    for dirpath, dirnames, filenames in os.walk(work):
        for fn in sorted(filenames):
            if not fn.endswith((".js", ".mjs", ".jsm", ".css", ".html", ".xhtml",
                                ".ftl", ".xml", ".json", ".properties")):
                continue
            full = Path(dirpath) / fn
            try:
                text = full.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if FAVICON_ICON in text:
                full.write_text(
                    text.replace(FAVICON_ICON, FAVICON_SVG), encoding="utf-8"
                )
                n_favicons += 1
    if n_favicons:
        print(f"{jar.name} favicon refs {n_favicons}x")
    for d in remove_dirs:
        shutil.rmtree(work / d, ignore_errors=True)
        print(f"{jar.name} removed {d}")
    if art:
        svg = LOGO_SVG.read_text(encoding="utf-8")
        svg = re.sub(r'width="[0-9]+" height="[0-9]+"',
                     'width="256" height="256"', svg, count=1)
        for rel in art:
            (work / rel).write_text(svg, encoding="utf-8")
            print(f"{jar.name} art {rel}")
    for rel, content in overwrites:
        (work / rel).write_text(content, encoding="utf-8")
        print(f"{jar.name} overwrote {rel}")
    replace(jar, work)
    print(f"theme: patched {jar.name}")


SB_CHROME_CSS = """
/* Strip width is the nav bar height. Neither measure has a token, the
 * bootstrap reads both off #nav-bar. */

:root {
  --fg-tabs-tab-padding: 2px;
  --fg-tabs-collapsed-width: var(--fg-navbar-height, var(--tab-min-height));
  --fg-pinned-columns: 4;
  --fg-navbar-button-pad: 4px;
  /* The tabs column reveal matches the other sliding panels. */
  --fg-tabs-motion: var(--fg-motion-panel, 180ms);
}

/* Linux window controls sit on the right in the default GTK placement. Stock
 * keeps a 40px pre-tabs spacer in a normal window, which leaves a blank strip
 * before the first tab. The spacer stays when the window controls are moved
 * to the left. */
@media (-moz-platform: linux) and (-moz-gtk-csd-reversed-placement: 0) {
  #TabsToolbar > .titlebar-spacer[type="pre-tabs"],
  #nav-bar > .titlebar-spacer[type="pre-tabs"] {
    display: none !important;
  }
}

/* Toolbar buttons keep one outer padding on every side. The nav bar is 40px
 * high and a button face is 32px, so 4px inline matches the 4px above and
 * below. Stock adds 8px only to the first button and the app menu. */
#nav-bar .toolbarbutton-1 {
  padding-inline: var(--fg-navbar-button-pad) !important;
}

/* Extension widgets add their own margin around the action button. Remove it
 * so every button box in the nav bar has the same width. */
#nav-bar-customization-target > toolbaritem.toolbaritem-combined-buttons {
  margin-inline: 0 !important;
}

#sidebar-container {
  inline-size: var(--fg-navbar-height, var(--tab-min-height));
  min-inline-size: var(--fg-navbar-height, var(--tab-min-height));
  background-color: var(--fg-navbar);
}

/* With vertical tabs the strip joins the tabs column, so it takes the tab bar
 * surface. Without them it is a plain launcher and follows the nav bar. */
@media -moz-pref("sidebar.verticalTabs") {
  #sidebar-container {
    background-color: var(--fg-tabbar);
  }
}

/* The panel-to-page boundary is the resize bar: wide grab area, one divider
 * line. */

#sidebar-splitter {
  width: var(--space-small);
  border-inline: calc((var(--space-small) - 1px) / 2) solid transparent;
  background-color: var(--fg-border);
  background-clip: content-box;
  margin-block-end: 0;
  transition: background-color var(--fg-motion-fast) var(--fg-ease);
}

#sidebar-splitter:hover {
  background-color: var(--focus-outline-color);
}

/* Panel: plain full height section, no radius, no divider on the strip side.
 * Width is the stored drag size when there is one, else 500px. */

#sidebar-box {
  box-sizing: border-box;
  padding-block-end: 0;
  margin-block-end: 0;
  overflow: clip;
  background-color: var(--fg-bg);
  border-radius: 0;
  outline: none;
  width: var(--fg-panel-width, 500px);
}

#sidebar {
  border-radius: 0;
  box-shadow: none;
  outline: none;
}

/* The launcher splitter would resize the strip, which this sheet overrides.
 * Hide it, a dead handle is worse than none. */

#sidebar-launcher-splitter {
  display: none;
}

/* Vertical tabs column. Auto width collapses to zero because the tab strip is
 * a scroll container, so the width is explicit, same as stock. Hidden with the
 * strip. Inline display during a transition beats this, so the fade-out still
 * plays. The column carries the strip surface, so strip and tabs form one
 * chrome section. The panel border is the only section divider. */

#vertical-tabs-container {
  position: relative;
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0;
  background-color: var(--fg-tabbar);
}

/* Cover the bottom edge of the column. In an overflowing strip the fixed
 * New Tab row sits on this edge and the stock hairline reads as a divider. */
#vertical-tabs-container::after {
  content: "";
  position: absolute;
  inset-inline: 0;
  inset-block-end: 0;
  height: 1px;
  background-color: var(--fg-tabbar);
  pointer-events: none;
  z-index: 20;
}

#vertical-tabs {
  flex-grow: 1;
  min-height: 0;
}

@media -moz-pref("sidebar.verticalTabs") {
  #vertical-tabs-container {
    width: var(--fg-tabs-width);
  }

  /* One spacing system for every vertical tabs mode. The tab row keeps the
   * same 4px side margin and 12px content inset whether auto-collapse is on,
   * off, or auto-hide. */
  #tabbrowser-tabs[orient="vertical"] {
    gap: 2px !important;
    width: 100% !important;
    min-width: 0 !important;
  }

  #vertical-tabs {
    width: 100% !important;
    min-width: 0 !important;
  }

  #tabbrowser-tabs[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background {
    /* The tab itself carries 2px of inline padding. The margin is reduced by
     * that amount so the visible gap still matches the 4px token. */
    width: calc(100% - 2 * (var(--fg-tabs-margin) - 2px)) !important;
    margin-inline: calc(var(--fg-tabs-margin) - 2px) !important;
  }

  #tabbrowser-tabs[orient="vertical"] .tab-content {
    padding-inline: calc(var(--fg-tabs-margin) + var(--fg-tabs-inset) - 2px) !important;
  }

  #tabbrowser-tabs[orient="vertical"] .tab-label-container {
    flex: 1 1 auto;
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
    mask-image: none !important;
  }

  #tabbrowser-tabs[orient="vertical"] .tab-label {
    flex: 1 1 auto;
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
  #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text {
    min-width: 0;
    max-width: 20ch;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

/* Hiding the sidebar keeps the tabs column. The hide button closes the
 * strip and panel only. */

/* The slot is a real flex item so the stock position code can order it. A
 * display:contents wrapper ignores its own order and moves the tabs to the
 * far edge. */
#varanis-tabs-slot {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

/* Without vertical tabs the stock strip lives in the toolbar. The held slot
 * must not keep an empty column in layout. */
@media not -moz-pref("sidebar.verticalTabs") {
  #varanis-tabs-slot {
    display: none !important;
  }
}

/* Pinned tabs in vertical mode. Up to four square tiles per row. The grid
 * fills the bar, so the tile size follows the row width. One tile per row in
 * the collapsed strip. Equal 4px gaps and padding, default tab border. No
 * splitter and no divider. */
#vertical-pinned-tabs-splitter {
  display: none !important;
}

#pinned-tabs-container[orient="vertical"] {
  flex: 0 0 auto !important;
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
  overflow: hidden !important;
  height: auto !important;
  max-height: none !important;
  min-height: 0 !important;
  padding-inline: 0 !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"]::part(scrollbox) {
  overflow: hidden !important;
  padding: 0 !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
  display: grid !important;
  grid-template-columns: repeat(var(--fg-pinned-columns), minmax(var(--tab-collapsed-background-width), 1fr)) !important;
  grid-auto-rows: 32px !important;
  justify-content: stretch !important;
  align-items: stretch !important;
  gap: var(--fg-tabs-margin) !important;
  padding: 2px var(--fg-tabs-margin) 0 !important;
}

/* The grid pans between the collapsed column and the full grid. The slide
 * shares the width timing, so the active tile stays in view and the tiles
 * never jump when the state flips. The layer is promoted only while the
 * column is moving. */
:root[fg-autocollapse-tabs] #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
  transition: transform var(--fg-tabs-motion) var(--fg-ease);
}

:root[fg-autocollapse-tabs]:is([fg-tabs-open], [fg-tabs-revealed], [fg-tabs-settling]) #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
  will-change: transform;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tabbrowser-tab {
  width: 100% !important;
  min-width: var(--tab-collapsed-background-width) !important;
  max-width: none !important;
  height: 32px !important;
  min-height: 32px !important;
  max-height: 32px !important;
  margin: 0 !important;
  padding: 0 !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background {
  box-sizing: border-box;
  width: 100% !important;
  min-width: 0 !important;
  height: 100% !important;
  min-height: 0 !important;
  margin: 0 !important;
  border: 1px solid var(--fg-tab-border) !important;
  border-radius: var(--fg-radius) !important;
  background-color: var(--fg-tab-bg) !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tabbrowser-tab:not([selected], [multiselected]):hover > .tab-stack > .tab-background {
  background-color: var(--fg-tab-bg-hover) !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tabbrowser-tab[selected] > .tab-stack > .tab-background,
:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tabbrowser-tab[multiselected] > .tab-stack > .tab-background {
  border-color: var(--fg-accent) !important;
  background-color: var(--tab-background-color-selected) !important;
}

/* In the collapsed strip the grid slides horizontally to the active pinned
 * column. The row and order stay the same, and one tab from every row stays
 * visible. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
  transform: translateX(
    calc(-1 * var(--fg-pinned-column, 0) * (var(--tab-collapsed-background-width) + var(--fg-tabs-margin)))
  );
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tab-content {
  padding: 0 !important;
  justify-content: center !important;
  align-items: center !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tab-icon-image,
:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tab-throbber {
  margin: 0 !important;
}

:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tab-label-container,
:root:not([sidebar-expand-on-hover]) #pinned-tabs-container[orient="vertical"] .tab-close-button {
  display: none !important;
}

/* Auto-hide tabs. The column keeps its full width and slides over the edge
 * with a transform, so nothing reflows and no frame is spent on layout. The
 * background and the tabs move as one surface.
 * A separate 3px chrome sensor at the edge keeps mousemove reachable when the
 * column sits over the page or its scrollbar. The sensor is earlier in the
 * DOM, so the revealed column paints above it and takes the clicks. */

@media -moz-pref("sidebar.verticalTabs") {
  :root[fg-autohide-tabs] #vertical-tabs-container {
    position: absolute;
    inset-block: 0;
    inset-inline-start: 0;
    z-index: var(--browser-area-z-index-sidebar-expand-on-hover);
    width: var(--fg-tabs-width);
    transform: translateX(-100%);
    transition: transform var(--fg-tabs-motion) var(--fg-ease);
  }

  :root[fg-autohide-tabs][fg-sidebar-end] #vertical-tabs-container {
    inset-inline-start: auto;
    inset-inline-end: 0;
    transform: translateX(100%);
  }

  :root[fg-autohide-tabs][fg-tabs-opposite] #vertical-tabs-container {
    inset-inline-start: auto;
    inset-inline-end: 0;
    transform: translateX(100%);
  }

  :root[fg-autohide-tabs][fg-tabs-opposite][fg-sidebar-end] #vertical-tabs-container {
    inset-inline-start: 0;
    inset-inline-end: auto;
    transform: translateX(-100%);
  }

  :root[fg-autohide-tabs][fg-tabs-revealed] #vertical-tabs-container {
    transform: translateX(0);
  }

  :root[fg-autohide-tabs] #vertical-tabs {
    min-inline-size: var(--fg-tabs-width);
  }

  :root[fg-autohide-tabs] #varanis-tabs-sensor {
    display: block;
    position: absolute;
    inset-block: 0;
    inset-inline-start: 0;
    width: 3px;
    z-index: var(--browser-area-z-index-sidebar-expand-on-hover);
  }

  :root[fg-autohide-tabs][fg-sidebar-end] #varanis-tabs-sensor {
    inset-inline-start: auto;
    inset-inline-end: 0;
  }

  :root[fg-autohide-tabs][fg-tabs-opposite] #varanis-tabs-sensor {
    inset-inline-start: auto;
    inset-inline-end: 0;
  }

  :root[fg-autohide-tabs][fg-tabs-opposite][fg-sidebar-end] #varanis-tabs-sensor {
    inset-inline-start: 0;
    inset-inline-end: auto;
  }
}

/* Auto-collapse tabs. The column keeps the sidebar strip width in layout and
 * expands to the full vertical bar on hover. The container always holds the
 * final width. A clip-path transition shows the strip width at rest and the
 * full width when revealed, so the motion changes no layout at all. Inner
 * layout switches between the tile width at rest and the final width while
 * revealed or still collapsing. Labels fade on the same timing. */
@media -moz-pref("sidebar.verticalTabs") {
  :root[fg-autocollapse-tabs] #varanis-tabs-slot {
    display: block;
    position: relative;
    flex: 0 0 var(--fg-tabs-collapsed-width);
    width: var(--fg-tabs-collapsed-width);
    min-width: var(--fg-tabs-collapsed-width);
    z-index: var(--browser-area-z-index-sidebar-expand-on-hover);
  }

  :root[fg-autocollapse-tabs] #vertical-tabs-container {
    display: flex;
    flex-direction: column;
    position: absolute;
    inset-block: 0;
    inset-inline-start: 0;
    inset-inline-end: auto;
    width: var(--fg-tabs-width);
    background-color: var(--fg-tabbar);
    clip-path: inset(
      0 calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width)) 0 0
    );
    transition: clip-path var(--fg-tabs-motion) var(--fg-ease);
    z-index: var(--browser-area-z-index-sidebar-expand-on-hover);
    overflow: hidden;
    align-items: flex-start;
  }

  /* The anchored clip rules carry :has specificity, so the revealed reset
   * needs its own weight. */
  :root[fg-autocollapse-tabs][fg-tabs-revealed] #vertical-tabs-container {
    clip-path: inset(0 0 0 0) !important;
  }

  /* Anchor on the same side the tabs column occupies. The clip hides the
   * far side from that anchor, in the direction the locale reads. */
  :root[fg-autocollapse-tabs][fg-sidebar-end] #vertical-tabs-container,
  :root[fg-autocollapse-tabs][fg-tabs-opposite] #vertical-tabs-container {
    inset-inline-start: auto;
    inset-inline-end: 0;
    clip-path: inset(
      0 0 0 calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width))
    );
  }

  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-sidebar-end] #vertical-tabs-container {
    inset-inline-start: 0;
    inset-inline-end: auto;
    clip-path: inset(
      0 calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width)) 0 0
    );
  }

  :root[fg-autocollapse-tabs]:-moz-locale-dir(rtl) #vertical-tabs-container {
    clip-path: inset(
      0 0 0 calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width))
    );
  }

  :root[fg-autocollapse-tabs][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container,
  :root[fg-autocollapse-tabs][fg-tabs-opposite]:-moz-locale-dir(rtl) #vertical-tabs-container {
    clip-path: inset(
      0 calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width)) 0 0
    );
  }

  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container {
    clip-path: inset(
      0 0 0 calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width))
    );
  }

  /* Inner layout holds the tile width at rest and the final width while
   * revealed or still collapsing. The open state stays through the
   * collapse motion, so the switch lands only at the strip width. */
  :root[fg-autocollapse-tabs] #vertical-tabs-container > #vertical-tabs {
    width: var(--fg-tabs-collapsed-width) !important;
  }

  :root[fg-autocollapse-tabs][fg-tabs-revealed] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-open] #vertical-tabs-container > #vertical-tabs {
    width: var(--fg-tabs-width) !important;
  }

  :root[fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces {
    width: calc(var(--fg-tabs-collapsed-width) - 2 * var(--fg-tabs-margin));
    justify-content: flex-start;
    transition:
      width var(--fg-tabs-motion) var(--fg-ease),
      background-color var(--fg-motion-fast) var(--fg-ease),
      border-color var(--fg-motion-fast) var(--fg-ease);
  }

  :root[fg-autocollapse-tabs][fg-tabs-revealed] #vertical-tabs-container > #varanis-workspaces {
    width: calc(var(--fg-tabs-width) - 2 * var(--fg-tabs-margin));
  }

  /* The workspace name holds its final width while the button grows or
   * shrinks. The button clips it and the glyphs fade, exactly like tab
   * labels, on both sides. */
  :root[fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text {
    flex: none !important;
    max-width: none !important;
    /* Button content box: 1px border and padding at inset plus 1px on
     * both sides, then the 12px chevron and its 8px end margin. */
    width: calc(
      var(--fg-tabs-width) - 2 * var(--fg-tabs-margin) - 2 * (var(--fg-tabs-inset) + 1px) - 2px - 12px - 8px
    ) !important;
  }

  /* Pinned tiles grow and shrink with the clip. Only icons move inside,
   * so the relayout stays off the text path. */
  :root[fg-autocollapse-tabs] #pinned-tabs-container[orient="vertical"] {
    width: var(--fg-tabs-collapsed-width) !important;
    transition: width var(--fg-tabs-motion) var(--fg-ease);
  }

  :root[fg-autocollapse-tabs][fg-tabs-revealed] #pinned-tabs-container[orient="vertical"] {
    width: 100% !important;
  }

  /* End-anchored columns need one extra move. The clip shows the side at
   * the window edge, which is the row end in final layout. Translating the
   * inner row by the hidden width puts the row start at the clip edge at
   * every point. The translate and the clip share timing, so the row
   * start tracks the clip edge through the whole motion. */
  :root[fg-autocollapse-tabs][fg-sidebar-end] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-sidebar-end] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-opposite] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite] #vertical-tabs-container > #varanis-workspaces {
    transform: translateX(
      calc(var(--fg-tabs-width) - var(--fg-tabs-collapsed-width))
    ) !important;
  }

  :root[fg-autocollapse-tabs][fg-sidebar-end] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite] #vertical-tabs-container > #vertical-tabs {
    transition: transform var(--fg-tabs-motion) var(--fg-ease);
  }

  :root[fg-autocollapse-tabs][fg-sidebar-end] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-opposite] #vertical-tabs-container > #varanis-workspaces {
    transition:
      transform var(--fg-tabs-motion) var(--fg-ease),
      width var(--fg-tabs-motion) var(--fg-ease),
      background-color var(--fg-motion-fast) var(--fg-ease),
      border-color var(--fg-motion-fast) var(--fg-ease);
  }

  :root[fg-autocollapse-tabs][fg-tabs-revealed] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-revealed] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-revealed][fg-sidebar-end] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-revealed][fg-sidebar-end] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-tabs-revealed] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-tabs-revealed] #vertical-tabs-container > #varanis-workspaces {
    transform: translateX(0) !important;
  }

  :root[fg-autocollapse-tabs][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-opposite]:-moz-locale-dir(rtl) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite]:-moz-locale-dir(rtl) #vertical-tabs-container > #varanis-workspaces {
    transform: translateX(
      calc(-1 * (var(--fg-tabs-width) - var(--fg-tabs-collapsed-width)))
    ) !important;
  }

  :root[fg-autocollapse-tabs][fg-tabs-revealed]:-moz-locale-dir(rtl) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-revealed]:-moz-locale-dir(rtl) #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-revealed][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-revealed][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-tabs-revealed]:-moz-locale-dir(rtl) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-tabs-revealed]:-moz-locale-dir(rtl) #vertical-tabs-container > #varanis-workspaces {
    transform: translateX(0) !important;
  }

  /* Opposite on the end side puts the column back on the start side. */
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-sidebar-end] #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-sidebar-end] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs][fg-tabs-opposite][fg-sidebar-end]:-moz-locale-dir(rtl) #vertical-tabs-container > #varanis-workspaces {
    transform: none !important;
  }

  /* Pinned, settling and dragging columns snap. Their inner translate
   * snaps with the clip. */
  :root[fg-tabs-settling] #vertical-tabs-container > #vertical-tabs,
  :root[fg-tabs-settling] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-tabs-reveal-pinned] #vertical-tabs-container > #vertical-tabs,
  :root[fg-tabs-reveal-pinned] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-tabs-context-pinned] #vertical-tabs-container > #vertical-tabs,
  :root[fg-tabs-context-pinned] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-tabs-interaction-pinned] #vertical-tabs-container > #vertical-tabs,
  :root[fg-tabs-interaction-pinned] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #vertical-tabs-container > #vertical-tabs,
  :root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #vertical-tabs-container > #varanis-workspaces {
    transition: none !important;
  }

  /* Clicks wait for the open motion, so the menu anchor never moves. */
  :root[fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces {
    pointer-events: none;
  }

  :root[fg-autocollapse-tabs][fg-tabs-open] #vertical-tabs-container > #varanis-workspaces {
    pointer-events: auto;
  }

  /* A native tab drag keeps the column fully open even if a pointer event is
   * lost. Stock sets movingtab for the whole drag, including group creation. */
  :root[fg-autohide-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #vertical-tabs-container,
  :root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #vertical-tabs-container {
    transform: none !important;
    width: var(--fg-tabs-width) !important;
    clip-path: inset(0 0 0 0) !important;
    transition: none !important;
    overflow: visible !important;
  }

  :root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
    transform: none !important;
    transition: none !important;
  }
}

/* DOM fullscreen video hides the top chrome, the tabs column and both edge
 * sensors. The stock rule hides the toolbox and sidebar but not these custom
 * elements. Nothing may be revealed from the top or the sides. */
:root[inDOMFullscreen] #navigator-toolbox,
:root[inDOMFullscreen] #fullscr-toggler,
:root[inDOMFullscreen] #varanis-tabs-sensor,
:root[inDOMFullscreen] #varanis-tabs-slot,
:root[inDOMFullscreen] #vertical-tabs-container {
  display: none !important;
}

/* The urlbar is a top-layer element, so a transform on the toolbox does not
 * carry it. Hide it explicitly when the page is in fullscreen. */
:root[inDOMFullscreen] #urlbar,
:root[inDOMFullscreen] #urlbar-container,
:root[inDOMFullscreen] #searchbar {
  visibility: hidden !important;
  pointer-events: none !important;
}

/* F11 fullscreen makes the top chrome an overlay that auto-hides like the
 * vertical tabs column. The page keeps the full window height. */
:root[inFullscreen]:not([macOSNativeFullscreen]) #fullscr-toggler {
  height: 3px;
}

:root[inFullscreen]:not([macOSNativeFullscreen]) #navigator-toolbox {
  position: fixed;
  inset-inline: 0;
  top: 0;
  margin-top: 0 !important;
  transform: translateY(0);
  transition: transform var(--fg-tabs-motion) var(--fg-ease);
  z-index: calc(var(--browser-area-z-index-sidebar-expand-on-hover) + 1);
  background-color: var(--toolbar-background-color);
}

:root[inFullscreen]:not([macOSNativeFullscreen]) #navigator-toolbox[fg-navbar-hidden] {
  transform: translateY(-100%);
}

/* Keep the urlbar on the same motion as the toolbox. It lives in the top
 * layer, so the toolbox transform does not reach it. */
:root[inFullscreen]:not([macOSNativeFullscreen]) #urlbar {
  transition: transform var(--fg-tabs-motion) var(--fg-ease);
}

:root[inFullscreen]:not([macOSNativeFullscreen]) #navigator-toolbox[fg-navbar-hidden] #urlbar {
  transform: translateY(
    calc(-1 * var(--fg-fullscreen-toolbox-height))
  ) !important;
}

/* The fullscreen layout and the auto-collapse layout use different widths.
 * Snap the tabs surface for one frame so F11 does not animate the column from
 * expanded to collapsed while the window is already back. */
:root[fg-tabs-settling] #vertical-tabs-container,
:root[fg-tabs-settling] #varanis-tabs-slot,
:root[fg-tabs-settling] #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
  transition: none !important;
}

/* F11 hides the main sidebar. The vertical tabs column keeps its own mode. */
:root[inFullscreen]:not([macOSNativeFullscreen]) #sidebar-box,
:root[inFullscreen]:not([macOSNativeFullscreen]) #sidebar-container,
:root[inFullscreen]:not([macOSNativeFullscreen]) #sidebar-splitter,
:root[inFullscreen]:not([macOSNativeFullscreen]) #sidebar-launcher-splitter {
  display: none !important;
}

@media (prefers-reduced-motion: reduce) {
  :root[inFullscreen]:not([macOSNativeFullscreen]) #navigator-toolbox {
    transition: none;
  }
}

/* Rest collapsed state: icons only. These rules hold while neither the
 * revealed nor the open state is present. The open state stays through
 * the collapse motion, so they land only when the clip reaches the strip
 * width. Labels fade over the motion below. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text {
  max-width: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  opacity: 0;
}

/* The workspace chevron keeps the expanded start inset at every width.
 * It never moves inside the button while the button grows or shrinks. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #vertical-tabs-container > #varanis-workspaces {
  justify-content: flex-start;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #vertical-tabs-container > #varanis-workspaces > .varanis-workspace-arrow-box {
  max-width: 12px !important;
  opacity: 1;
}


/* The stock audio button does not fit a 32px collapsed tab. Use the stock
 * small audio overlay instead. */
:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-audio-button {
  display: none !important;
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]):not([crashed]) {
  display: revert !important;
  --audio-overlay-extra-background: transparent;
  background-color: var(--lwt-accent-color);
  -moz-context-properties: fill;
  fill: var(--fg-audio);
  color-scheme: var(--tab-selected-color-scheme);
  border-radius: var(--border-radius-circle);
  background-image: image(var(--audio-overlay-extra-background)), image(var(--toolbox-background-color));
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tabbrowser-tab[selected] .tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]):not([crashed]) {
  background-image:
    image(var(--audio-overlay-extra-background)), image(var(--tab-background-color-selected)),
    image(var(--toolbox-background-color));
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]):not([crashed]):-moz-window-inactive {
  background-image:
    image(var(--audio-overlay-extra-background)), image(var(--toolbox-background-color-inactive));
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tabbrowser-tab[selected] .tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]):not([crashed]):-moz-window-inactive {
  background-image:
    image(var(--audio-overlay-extra-background)), image(var(--tab-background-color-selected)),
    image(var(--toolbox-background-color-inactive));
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]):not([crashed]):hover {
  --audio-overlay-extra-background: var(--button-background-color-ghost-hover);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay:is([soundplaying], [muted], [activemedia-blocked]):not([crashed]):hover:active {
  --audio-overlay-extra-background: var(--button-background-color-ghost-active);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay[soundplaying] {
  list-style-image: url("chrome://browser/skin/tabbrowser/tab-audio-playing-small.svg");
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay[muted] {
  list-style-image: url("chrome://browser/skin/tabbrowser/tab-audio-muted-small.svg");
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]):not([fg-tabs-open]) #tabbrowser-tabs[orient="vertical"] .tab-icon-overlay[activemedia-blocked] {
  list-style-image: url("chrome://browser/skin/tabbrowser/tab-audio-blocked-small.svg");
}

/* Label fade with the clip motion. The revealed state drives opacity on
 * the same timing as the clip, so labels fade in while the bar expands
 * and fade out while it closes. The rest rules above hold them at zero
 * width in the strip. Neither opacity value touches layout. */
:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text {
  opacity: 0;
  transition:
    opacity var(--fg-tabs-motion) var(--fg-ease),
    transform var(--fg-press-up) var(--fg-press-ease);
}

:root[fg-autocollapse-tabs][fg-tabs-revealed] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-autocollapse-tabs][fg-tabs-revealed] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-autocollapse-tabs][fg-tabs-revealed] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-autocollapse-tabs][fg-tabs-revealed] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-autocollapse-tabs][fg-tabs-revealed] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text {
  opacity: 1;
}

/* Visible boxes grow and shrink with the clip. Tab backgrounds, the
 * workspace button, group pills, split wrappers and the pinned grid hold
 * tile widths at rest and final widths when revealed, on the same timing
 * as the clip. Their content holds no text layout except the workspace
 * row and the group names. Group name text fades by color. The folder
 * and chevron keep the accent color at every point. */
:root[fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) > .tab-stack > .tab-background {
  width: calc(var(--fg-tabs-collapsed-width) - 2 * var(--fg-tabs-margin)) !important;
  transition:
    width var(--fg-tabs-motion) var(--fg-ease),
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

:root[fg-autocollapse-tabs][fg-tabs-revealed] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab:not(tab-split-view-wrapper .tabbrowser-tab) > .tab-stack > .tab-background {
  width: calc(100% - 2 * (var(--fg-tabs-margin) - 2px)) !important;
}

:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-group-label-container {
  transition: width var(--fg-tabs-motion) var(--fg-ease);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] .tab-group-label-container {
  width: var(--tab-min-height) !important;
}

:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-group-label {
  transition:
    color var(--fg-tabs-motion) var(--fg-ease),
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] .tab-group-label {
  color: transparent !important;
}

:root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper {
  transition:
    width var(--fg-tabs-motion) var(--fg-ease),
    height var(--fg-tabs-motion) var(--fg-ease),
    padding var(--fg-tabs-motion) var(--fg-ease),
    gap var(--fg-tabs-motion) var(--fg-ease),
    border-radius var(--fg-tabs-motion) var(--fg-ease),
    background-color var(--fg-tabs-motion) var(--fg-ease),
    box-shadow var(--fg-tabs-motion) var(--fg-ease);
}

:root[fg-autocollapse-tabs]:not([fg-tabs-revealed]) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper {
  width: var(--tab-min-height) !important;
}

/* The close box sits at the final width. Its fade runs in the last part
 * of the motion, so it arrives with the clip edge instead of popping in
 * fully visible at the end. */
:root[fg-autocollapse-tabs][fg-tabs-revealed] #tabbrowser-tabs[orient="vertical"] .tab-close-button {
  transition:
    opacity var(--fg-motion-fast) var(--fg-ease) calc(var(--fg-tabs-motion) - var(--fg-motion-fast)),
    transform var(--fg-press-up) var(--fg-press-ease);
}

/* A pinned column snaps to full width. Its labels snap with it, so popups
 * and drags never wait on a fade. Settling snaps the same way. */
:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text,
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text,
:root[fg-tabs-interaction-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-tabs-interaction-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-tabs-interaction-pinned][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-interaction-pinned][fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-interaction-pinned][fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text {
  transition: transform var(--fg-press-up) var(--fg-press-ease);
}

:root[fg-tabs-settling][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
:root[fg-tabs-settling][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
:root[fg-tabs-settling][fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-settling][fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
:root[fg-tabs-settling][fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text {
  transition: none !important;
}

/* The width transitions above snap with the clip in pinned, settling
 * and dragging states. Backgrounds keep their fast color fade. */
:root[fg-tabs-settling] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background,
:root[fg-tabs-reveal-pinned] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background,
:root[fg-tabs-context-pinned] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background,
:root[fg-tabs-interaction-pinned] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background,
:root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background {
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease) !important;
}

:root[fg-tabs-settling] #pinned-tabs-container[orient="vertical"],
:root[fg-tabs-settling] #tabbrowser-tabs[orient="vertical"] .tab-group-label-container,
:root[fg-tabs-settling] #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper,
:root[fg-tabs-reveal-pinned] #pinned-tabs-container[orient="vertical"],
:root[fg-tabs-reveal-pinned] #tabbrowser-tabs[orient="vertical"] .tab-group-label-container,
:root[fg-tabs-reveal-pinned] #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper,
:root[fg-tabs-context-pinned] #pinned-tabs-container[orient="vertical"],
:root[fg-tabs-context-pinned] #tabbrowser-tabs[orient="vertical"] .tab-group-label-container,
:root[fg-tabs-context-pinned] #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper,
:root[fg-tabs-interaction-pinned] #pinned-tabs-container[orient="vertical"],
:root[fg-tabs-interaction-pinned] #tabbrowser-tabs[orient="vertical"] .tab-group-label-container,
:root[fg-tabs-interaction-pinned] #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper,
:root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #pinned-tabs-container[orient="vertical"],
:root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #tabbrowser-tabs[orient="vertical"] .tab-group-label-container,
:root[fg-autocollapse-tabs]:has(#tabbrowser-tabs:is([movingtab], [movingtab-group], [movingtab-addToGroup], [movingtab-ungroup])) #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper {
  transition: none !important;
}

@media (prefers-reduced-motion: reduce) {
  :root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-label-container,
  :root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-close-button,
  :root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] > #vertical-tabs-newtab-button > .toolbarbutton-text,
  :root[fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] > #tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button > .toolbarbutton-text,
  :root[fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces > .toolbarbutton-text,
  :root[fg-autocollapse-tabs] #vertical-tabs-container > #varanis-workspaces,
  :root[fg-autocollapse-tabs] #pinned-tabs-container[orient="vertical"],
  :root[fg-autocollapse-tabs] #tabbrowser-arrowscrollbox[orient="vertical"] .tabbrowser-tab > .tab-stack > .tab-background,
  :root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-group-label-container,
  :root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] .tab-group-label,
  :root[fg-autocollapse-tabs] #tabbrowser-tabs[orient="vertical"] tab-split-view-wrapper {
    transition: none !important;
  }
}

@media (prefers-reduced-motion: reduce) {
  :root[fg-autohide-tabs] #vertical-tabs-container,
  :root[fg-autocollapse-tabs] #vertical-tabs-container,
  :root[fg-autocollapse-tabs] #pinned-tabs-container[orient="vertical"]::part(items-wrapper),
  .tab-group-label,
  .tab-group-label::after,
  #tabbrowser-arrowscrollbox[orient="vertical"] tab-group > .tabbrowser-tab,
  #tabbrowser-tabs[orient="horizontal"] tab-group > .tabbrowser-tab {
    transition: none;
  }
}

/* A workspace popup pins the strip. The column keeps the resting width, so
 * the menu and dialog anchors stay still while the popup is open. The button
 * keeps the same padding as the revealed state, so it never shifts. */
:root[fg-tabs-reveal-pinned][fg-autohide-tabs] #vertical-tabs-container,
:root[fg-tabs-context-pinned][fg-autohide-tabs] #vertical-tabs-container {
  transition: none;
  transform: none;
  width: var(--fg-tabs-width);
}

:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #vertical-tabs-container,
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #vertical-tabs-container {
  transition: none !important;
  width: var(--fg-tabs-width) !important;
}

/* A popup opens at the full width in one step. The pinned grid does the same,
 * so it stays under the menu anchor. */
:root[fg-tabs-reveal-pinned][fg-autocollapse-tabs] #pinned-tabs-container[orient="vertical"]::part(items-wrapper),
:root[fg-tabs-context-pinned][fg-autocollapse-tabs] #pinned-tabs-container[orient="vertical"]::part(items-wrapper) {
  transition: none !important;
}

/* Tabs on the opposite side of the sidebar. Stock writes order inline as
 * 1..N on every child, so the values here sit outside that range and important
 * beats the inline style. Auto-hide only needs the inset flipped. */

/* The column carries the strip surface in every mode now, so the tab fill and
 * border keep the same separation as before. */

:root[fg-tabs-opposite] .tabbrowser-tab:not([selected], [multiselected]) > .tab-stack > .tab-background {
  border-color: var(--fg-tab-border);
}

/* Not on hover, so the stock hover rule still wins. */

:root[fg-tabs-opposite] .tabbrowser-tab:not([selected], [multiselected]):not(:hover) > .tab-stack > .tab-background {
  background-color: var(--fg-tab-bg-opposite);
}

@media -moz-pref("sidebar.verticalTabs") {
  :root[fg-tabs-opposite]:not([lwtheme]) {
    --tab-background-color-hover: var(--fg-tab-bg-opposite-hover);
  }
}

:root[fg-tabs-opposite]:not([fg-sidebar-end]) #varanis-tabs-slot {
  order: 9999 !important;
}

:root[fg-tabs-opposite][fg-sidebar-end] #varanis-tabs-slot {
  order: -1 !important;
}

:root[fg-autohide-tabs][fg-tabs-opposite] #vertical-tabs-container {
  inset-inline-start: auto;
  inset-inline-end: 0;
}

:root[fg-autohide-tabs][fg-tabs-opposite][fg-sidebar-end] #vertical-tabs-container {
  inset-inline-start: 0;
  inset-inline-end: auto;
}

/* Website panels. Header above the panel browser, plus the add popup. The
 * header only shows for saved sites. Built in panels bring their own. */

#sidebar-box > .sidebar-browser-stack {
  flex: 1;
  min-height: 0;
}

#varanis-webpanel-header {
  display: flex;
  align-items: center;
  gap: var(--space-small);
  padding-inline: var(--space-large);
  padding-block: var(--space-small);
  -moz-context-properties: fill;
  fill: currentColor;
}

#varanis-webpanel-header[hidden],
.varanis-webpanel-browser[hidden] {
  display: none;
}

#varanis-webpanel-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 15px;
  font-weight: 600;
}

#varanis-webpanel-header > toolbarbutton {
  appearance: none;
  min-width: 24px;
  min-height: 24px;
  padding: 4px;
  border: 0;
  border-radius: var(--border-radius-medium);
  -moz-context-properties: fill;
  fill: currentColor;
}

#varanis-webpanel-header > toolbarbutton:hover:not([disabled]) {
  background-color: var(--fg-hover);
}

#varanis-webpanel-header > toolbarbutton:hover:active:not([disabled]) {
  background-color: var(--fg-active);
}

#varanis-webpanel-header > toolbarbutton[disabled] {
  opacity: 0.5;
}

#varanis-webpanel-back {
  list-style-image: url("chrome://browser/skin/back.svg");
}

#varanis-webpanel-forward {
  list-style-image: url("chrome://browser/skin/forward.svg");
}

#varanis-webpanel-reload {
  list-style-image: url("chrome://global/skin/icons/reload.svg");
}

#varanis-webpanel-close {
  list-style-image: url("chrome://global/skin/icons/close.svg");
}

/* Pressed feedback. Round icon boxes scale. Menu buttons and tab icons are
 * left out so panels keep their anchor and tab icons stay still. */

@media (prefers-reduced-motion: no-preference) {
  .tab-close-button,
  .button-icon {
    transition: transform var(--fg-press-up) var(--fg-press-ease);
  }

  .toolbarbutton-1:not(#varanis-workspaces, #unified-extensions-button, #PanelUI-menu-button, #downloads-button, #library-button, [type="menu"], [aria-haspopup]) .toolbarbutton-icon {
    transition:
      transform var(--fg-press-up) var(--fg-press-ease),
      background-color var(--fg-motion-fast) var(--fg-ease),
      border-color var(--fg-motion-fast) var(--fg-ease);
  }

  .urlbar-page-action:not([aria-haspopup]) .urlbar-icon {
    transition: transform var(--fg-press-up) var(--fg-press-ease);
  }

  .tab-close-button:active,
  button:active > .button-icon,
  .toolbarbutton-1:active:not([disabled]):not(#varanis-workspaces, #unified-extensions-button, #PanelUI-menu-button, #downloads-button, #library-button, [type="menu"], [aria-haspopup]) .toolbarbutton-icon,
  .urlbar-page-action:active:not([disabled]):not([aria-haspopup]) .urlbar-icon {
    transform: scale(0.9);
    transition-duration: var(--fg-press-down);
    transition-timing-function: var(--fg-press-ease-down);
  }
}

.varanis-webpanel-browser {
  flex: 1;
}

#varanis-webpanel-add-popup,
#varanis-workspace-name-popup,
#varanis-workspace-confirm-popup {
  --panel-padding: 12px;
  --panel-background-color: var(--fg-bg);
  --panel-border-color: var(--fg-border);
}

.fg-webpanel-form {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
  width: 16em;
}

.fg-webpanel-form > label:first-child {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

#varanis-webpanel-url,
#varanis-webpanel-name,
#varanis-workspace-name-input {
  box-sizing: border-box;
  height: 32px;
  min-height: 32px;
  margin: 0;
  padding: 2px 10px;
  border: 1px solid var(--fg-border);
  border-radius: var(--border-radius-medium);
  background-color: var(--fg-bg-3);
  color: var(--fg-text);
}

#varanis-webpanel-url:focus,
#varanis-webpanel-name:focus,
#varanis-workspace-name-input:focus {
  border-color: var(--fg-accent);
  outline: none;
}

#varanis-webpanel-url::placeholder,
#varanis-webpanel-name::placeholder,
#varanis-workspace-name-input::placeholder {
  color: var(--fg-text-dim);
}

/* The stock panel buttons use the native widget colors. Paint them from the
 * palette so the popups match the rest of the browser. Both buttons share the
 * row width, so the pair spans the form. */

.fg-webpanel-form button {
  appearance: none;
  flex: 1 1 0;
  min-width: 0;
  height: 32px;
  margin: 0;
  padding: 0 12px;
  border: 1px solid var(--fg-border);
  border-radius: var(--border-radius-medium);
  background-color: var(--fg-bg-3);
  color: var(--fg-text);
  font: inherit;
  font-weight: 500;
}

.fg-webpanel-form button:not(.primary):hover {
  background-color: var(--fg-hover);
}

.fg-webpanel-form button:not(.primary):active {
  background-color: var(--fg-active);
}

.fg-webpanel-form button.primary {
  border-color: var(--fg-accent);
  background-color: var(--fg-accent);
  color: var(--fg-accent-text);
}

.fg-webpanel-form button.primary:hover {
  border-color: color-mix(in srgb, var(--fg-accent) 85%, black);
  background-color: color-mix(in srgb, var(--fg-accent) 85%, black);
}

.fg-webpanel-form button.primary:active {
  border-color: color-mix(in srgb, var(--fg-accent) 72%, black);
  background-color: color-mix(in srgb, var(--fg-accent) 72%, black);
}

.fg-webpanel-form button:focus-visible {
  outline: 1px solid var(--fg-accent);
  outline-offset: 1px;
}

.fg-webpanel-error {
  margin: 0;
  color: light-dark(#b3261e, #ffb4ab);
}

.fg-webpanel-buttons {
  display: flex;
  flex: 0 0 auto;
  align-items: stretch;
  gap: 8px;
  width: 100%;
  margin: 0;
}

/* Workspace switcher. A tab sized pill in the tab bar, a full width row above
 * the vertical tabs. The fill, border and radius are the background tab set,
 * so the two controls read as one row. */

#varanis-workspaces {
  appearance: none;
  -moz-appearance: none;
  -moz-box-orient: horizontal;
  box-orient: horizontal;
  position: relative;
  align-items: center;
  flex: 0 0 auto;
  box-sizing: border-box;
  width: 150px;
  height: 32px;
  min-height: 32px;
  margin: 4px;
  margin-inline-end: 2px;
  padding: 0 8px;
  border: 1px solid var(--fg-tab-border);
  border-radius: var(--border-radius-medium);
  background-color: var(--fg-tab-bg);
  color: var(--fg-text);
}

#varanis-workspaces:hover {
  background-color: var(--fg-tab-bg-hover);
}

/* Same shift as the background tabs when the strip sits on the other side. */

:root[fg-tabs-opposite] .toolbar-items > #varanis-workspaces {
  background-color: var(--fg-tab-bg-opposite);
}

:root[fg-tabs-opposite] .toolbar-items > #varanis-workspaces:hover {
  background-color: var(--fg-tab-bg-hover);
}

/* The workspaces icon. The label and chevron share the same 8px gap as the
 * tab icon and label. */

/* The switcher shows its label and chevron only. The folder icon is gone. */
#varanis-workspaces > .toolbarbutton-icon {
  display: none !important;
}

#varanis-workspaces > .toolbarbutton-text {
  display: block;
  flex: 1 1 auto;
  min-width: 0;
  max-width: 100%;
  margin: 0;
  padding: 0;
  overflow: hidden;
  contain: inline-size;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-align: start;
}

/* The row itself carries the hover and open fill. Stock also paints the icon
 * and label boxes, which adds inner squares and shifts the glyph on click. */
#varanis-workspaces > .toolbarbutton-icon,
#varanis-workspaces > .toolbarbutton-text,
#varanis-workspaces > .varanis-workspace-arrow-box {
  background-color: transparent !important;
  outline: none !important;
}

/* Chevron. A real image in currentColor, so it follows the text in both
 * modes. The box is ordered after the label. */

#varanis-workspaces > .varanis-workspace-arrow-box {
  order: -1;
  display: flex;
  flex: 0 0 12px;
  justify-content: center;
  align-items: center;
  width: 12px;
  max-width: 12px;
  overflow: hidden;
  margin-inline: 0 8px;
  /* Clicks on the chevron must hit the menu button itself, so the popup
   * opens from any part of the button. */
  pointer-events: none;
}

/* One audio dot style everywhere: 6px, neutral theme color, round. On the workspace
 * button it is a corner badge, so the label and chevron never move. */

#varanis-workspaces .varanis-workspace-audio {
  display: none;
  position: absolute;
  inset-block-start: 4px;
  inset-inline-end: 4px;
  width: 6px;
  height: 6px;
  margin: 0;
  border-radius: 50%;
  background-color: var(--fg-audio);
}

#varanis-workspaces[varanis-audio] .varanis-workspace-audio {
  display: block;
}

#varanis-workspaces .varanis-workspace-arrow {
  width: 12px;
  height: 12px;
  -moz-context-properties: fill;
  fill: currentColor;
  opacity: 0.65;
  list-style-image: url("chrome://global/skin/icons/arrow-down.svg");
}

/* The switcher does not scale on press. The label and chevron stay fixed. */
#varanis-workspaces,
#varanis-workspaces > .toolbarbutton-text,
#varanis-workspaces > .varanis-workspace-arrow-box {
  transform: none !important;
}

#vertical-tabs-container > #varanis-workspaces {
  position: relative;
  display: flex !important;
  align-items: center;
  overflow: hidden;
  contain: layout paint;
  flex: 0 0 auto;
  width: calc(100% - 2 * var(--fg-tabs-margin));
  max-width: none;
  height: 32px;
  min-height: 32px;
  margin-block: var(--fg-tabs-margin) 2px;
  margin-inline: var(--fg-tabs-margin);
  padding-inline: calc(var(--fg-tabs-inset) + 1px);
  border: 1px solid var(--fg-tab-border);
  border-radius: var(--border-radius-medium);
  background-color: var(--fg-tab-bg);
}

#vertical-tabs-container > #varanis-workspaces:hover {
  background-color: var(--fg-tab-bg-hover);
}

/* The workspace list uses the app surfaces, not the GTK menu colors, so it
 * matches the popups that belong to Varanis. */

#varanis-workspace-menu {
  --panel-padding: 4px;
  --panel-background-color: var(--fg-bg);
  --panel-border-color: var(--fg-border);
  --panel-text-color: var(--fg-text);
  /* Script replaces this with the live button width, so the list is exactly
   * as wide as the button in both tab modes. The minimum keeps the menu
   * readable when the button is narrower than its labels. */
  --panel-width: 200px;
  --menuitem-border-radius: 6px;
  --menuitem-padding: 5px 10px;
}

/* Workspace rows have no icon slot. Action items keep one for their icon. */

#varanis-workspace-menu > menuitem.varanis-workspace-item > .menu-icon {
  display: none;
}

#varanis-workspace-menu > menuitem.menuitem-iconic > .menu-icon {
  -moz-context-properties: fill;
  fill: var(--menuitem-icon-fill, currentColor);
}

#varanis-workspace-menu > menuitem {
  min-height: 32px;
}

#varanis-workspace-new {
  --menuitem-icon: url("chrome://global/skin/icons/plus.svg");
}

#varanis-workspace-rename {
  --menuitem-icon: url("chrome://global/skin/icons/edit.svg");
}

#varanis-workspace-delete {
  --menuitem-icon: url("chrome://global/skin/icons/delete.svg");
}

#varanis-workspace-menu > menuitem[_moz-menuactive]:not([disabled]) {
  background-color: var(--fg-hover);
  color: var(--fg-text);
}

#varanis-workspace-menu > menuseparator {
  margin-block: 4px;
}

/* Current workspace: bold text and a check at the end. The accent stays on the
 * check only, because accent text on a menu surface can be too low contrast. */

#varanis-workspace-menu .varanis-workspace-item[checked] {
  font-weight: 600;
}

#varanis-workspace-menu .varanis-workspace-item[checked]::after {
  content: "";
  order: 3;
  flex: 0 0 auto;
  width: 14px;
  height: 14px;
  margin-inline-start: 6px;
  -moz-context-properties: fill;
  fill: var(--fg-accent);
  background-image: url("chrome://global/skin/icons/check.svg");
  background-position: center;
  background-repeat: no-repeat;
  background-size: 14px 14px;
}

/* Audio dot in a row, same size and color as the button and the sidebar. */

#varanis-workspace-menu .varanis-workspace-item[varanis-audio]::before {
  content: "";
  order: 2;
  flex: 0 0 auto;
  width: 6px;
  height: 6px;
  margin-inline-start: 6px;
  border-radius: 50%;
  background-color: var(--fg-audio);
}

/* Sidebar audio dot. Same 6px neutral circle as the workspace button and the
 * website list, so audio reads the same wherever it is shown. */

#sidebar-button {
  position: relative;
}

#sidebar-button[varanis-audio]::after {
  content: "";
  position: absolute;
  inset-block-start: 5px;
  inset-inline-end: 5px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: var(--fg-audio);
  pointer-events: none;
}

/* The unified extensions panel is a plain fade. Stock slides it 70px with the
 * toolbar curve, which reads as a bounce next to the other menus. */
#unified-extensions-panel {
  transition-property: opacity !important;
  transition-duration: var(--fg-motion-fast, 120ms) !important;
  transition-timing-function: var(--fg-ease, ease) !important;
  transform: none !important;
}
"""

QUICK_SITES_CSS = """
/* Quick add list in the sidebar customize panel. */
.varanis-quick-sites {
  margin-inline-start: 24px;
  padding-block: 4px 8px;
}

.varanis-quick-sites-summary {
  padding-block: 4px;
  color: var(--text-color);
  cursor: pointer;
  list-style: none;
}

.varanis-quick-sites-summary::-webkit-details-marker {
  display: none;
}

.varanis-quick-sites-summary::before {
  content: "\\25B8";
  display: inline-block;
  margin-inline-end: 6px;
}

.varanis-quick-sites[open] > .varanis-quick-sites-summary::before {
  content: "\\25BE";
}

.varanis-quick-sites-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-block: 4px 8px;
}

.varanis-quick-gemini-label {
  color: var(--text-color-deemphasized);
}

.varanis-quick-site {
  display: flex;
  align-items: center;
  gap: 8px;
}

.varanis-quick-gemini-account {
  width: 80px;
  height: 28px;
  min-height: 28px;
  box-sizing: border-box;
  margin: 0;
  padding: 3px 6px;
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-small);
  background-color: var(--background-color-box);
  color: var(--text-color);
  font: inherit;
}

.varanis-quick-gemini-account:focus {
  border-color: var(--fg-accent);
  outline: none;
}

.varanis-quick-gemini-account::placeholder {
  color: var(--text-color-deemphasized);
  opacity: 1;
}

.varanis-quick-limit {
  color: var(--color-red-60);
  font-size: var(--font-size-small);
}
"""

SB_MAIN_CSS = """
/* Strip buttons are the same square as a nav bar button. The pad is whatever
 * is left between strip and face, so they stay in step at any density. */

:host {
  --fg-sb-button-pad: calc((var(--fg-navbar-height, var(--tab-min-height))
    - var(--fg-navbar-button-size, 32px)) / 2);
}

.actions-list > moz-button:not(.tools-overflow),
.actions-list > moz-button:not(.tools-overflow):first-of-type,
.actions-list > moz-button:not(.tools-overflow):last-of-type {
  --button-outer-padding-inline: var(--fg-sb-button-pad);
  --button-outer-padding-block: var(--fg-sb-button-pad);
  --button-outer-padding-block-start: var(--fg-sb-button-pad);
  --button-outer-padding-block-end: var(--fg-sb-button-pad);
}

/* Divider above the tool buttons. It was the drag handle for a section that is
 * not resizable here, so remove it. */

#sidebar-tools-and-extensions-splitter {
  display: none !important;
}

/* Website audio dots use the shared neutral token. The stock green token is
 * scoped to direct moz-button children, so override it there. */

.fg-webpanel-list,
.fg-webpanel-list > moz-button {
  --button-attention-dot-color: var(--fg-audio) !important;
  --button-badge-background-color: var(--fg-audio) !important;
  --button-badge-size: 6px;
}

/* Website panels. A divider, one button per saved site, then the add button.
 * The list reuses .actions-list, so the strip padding and hover come free. */

.fg-webpanel-divider {
  align-self: stretch;
  flex-shrink: 0;
  border-top: 1px solid var(--fg-border);
  margin-inline: var(--space-small);
  margin-block: var(--space-xxsmall);
}

/* The tools fill the strip height and the customize button stays at the
 * bottom, below the saved websites. */

.buttons-wrapper {
  flex: 1 1 auto;
  min-height: 0;
}

.buttons-wrapper > .actions-list:not(.bottom-actions):not(.overflow-button) {
  flex: 1 1 auto;
  min-height: 0;
}

.bottom-actions {
  flex-shrink: 0;
}

.wrapper {
  grid-template-rows: 1fr;
}
"""

SB_BOOTSTRAP_JS = """
// Reads the nav bar height, button size and motion tokens off the live page
// and publishes them for the sidebar CSS and animation. Neither metric has a
// token, so ResizeObserver covers density and window changes.
(function () {
  const PANEL_WIDTH_PREF = "varanis.sidebar.width";
  const AUTO_HIDE_PREF = "varanis.sidebar.autoHideTabs";
  const AUTO_COLLAPSE_PREF = "varanis.sidebar.autoCollapseTabs";
  const OPPOSITE_PREF = "varanis.sidebar.tabsOpposite";
  const VERTICAL_TABS_PREF = "sidebar.verticalTabs";
  const { SessionStore } = ChromeUtils.importESModule(
    "resource:///modules/sessionstore/SessionStore.sys.mjs"
  );
  const { ShortcutUtils } = ChromeUtils.importESModule(
    "resource://gre/modules/ShortcutUtils.sys.mjs"
  );
  const SHORTCUTS_PREF = "varanis.shortcuts";
  const LINK_PREVIEW_ID = "varanis-link-preview";
  const REVEAL_DELAY = 100;
  const POINTER_RELEASE_DELAY = 80;
  const COLLAPSE_SETTLE_DELAY = 40;
  const TAB_DROP_TYPE = "application/x-moz-tabbrowser-tab";
  let revealTimer = 0;
  let openTimer = 0;
  let collapseTimer = 0;
  let closeTimer = 0;
  let tabsMotionCache = 0;
  const contextPinOwners = new Set();
  let interactionPinned = false;
  let pointerHeld = false;
  let pointerSerial = 0;
  let draggingTabs = false;
  let dragHover = false;
  let shortcutDefaults = null;
  let shortcutDefaultLabels = null;
  let linkPreview = null;
  let linkPreviewTitleTimer = 0;
  const linkPreviewEscManagers = new Set();
  let tabsRestored = false;
  let pinnedColumns = 0;
  const DEFAULT_BOOKMARKS_PREF = "varanis.migration.defaultBookmarks";
  const STRICT_TRACKING_PREF = "varanis.migration.strictTracking.v2";
  const GPC_PREF = "varanis.migration.globalPrivacyControl";
  const WEBAPP_DESKTOP_PREF = "varanis.migration.webappDesktopEntries.v1";
  const DEVTOOLS_HOST_PREF = "varanis.migration.devtoolsHost.v1";
  const STOCK_DEFAULT_BOOKMARKS = [
    ["Get Help", "https://support.mozilla.org/products/firefox"],
    [
      "Customize Firefox",
      "https://support.mozilla.org/kb/customize-firefox-controls-buttons-and-toolbars",
    ],
    ["Get Involved", "https://www.mozilla.org/contribute/"],
    ["About Us", "https://www.mozilla.org/about/"],
  ];

  // One profile schema drives every migration. Steps are never repeated.
  // Deprecated migration guards are inputs for the first 1.4 run and are
  // removed after the steps complete.
  const SCHEMA_PREF = "varanis.schema";
  const SCHEMA = 2;
  const LEGACY_MIGRATION_PREFS = [
    "varanis.migration.strictTracking",
    STRICT_TRACKING_PREF,
    GPC_PREF,
    DEVTOOLS_HOST_PREF,
    DEFAULT_BOOKMARKS_PREF,
    WEBAPP_DESKTOP_PREF,
  ];

  function profileSchema() {
    try {
      return Services.prefs.getIntPref(SCHEMA_PREF, 0);
    } catch (e) {
      return 0;
    }
  }

  function clearLegacyMigrationPrefs(names = LEGACY_MIGRATION_PREFS) {
    for (const name of names) {
      try {
        Services.prefs.clearUserPref(name);
      } catch (e) {}
    }
  }

  // Move user settings from the former Firegila pref namespace once. The
  // launcher moves the old profile directory before this runs.
  function importRenamedPrefs() {
    const DONE = "varanis.migration.rename.v1";
    try {
      if (Services.prefs.getBoolPref(DONE, false)) {
        return;
      }
      const prefix = "firegila.";
      for (const name of Services.prefs.getChildList(prefix)) {
        if (!Services.prefs.prefHasUserValue(name)) {
          continue;
        }
        if (name === prefix + "version" || name === prefix + "build") {
          continue;
        }
        const target = "varanis." + name.slice(prefix.length);
        if (Services.prefs.prefHasUserValue(target)) {
          continue;
        }
        const type = Services.prefs.getPrefType(name);
        if (type === Services.prefs.PREF_STRING) {
          Services.prefs.setStringPref(
            target,
            Services.prefs.getStringPref(name)
          );
        } else if (type === Services.prefs.PREF_INT) {
          Services.prefs.setIntPref(target, Services.prefs.getIntPref(name));
        } else if (type === Services.prefs.PREF_BOOL) {
          Services.prefs.setBoolPref(target, Services.prefs.getBoolPref(name));
        }
      }
      const oldShortcut =
        "browser.newtabpage.activity-stream.firegilaShortcutsMax";
      const newShortcut =
        "browser.newtabpage.activity-stream.varanisShortcutsMax";
      if (
        Services.prefs.prefHasUserValue(oldShortcut) &&
        !Services.prefs.prefHasUserValue(newShortcut)
      ) {
        Services.prefs.setIntPref(
          newShortcut,
          Services.prefs.getIntPref(oldShortcut, 24)
        );
      }
      Services.prefs.setBoolPref(DONE, true);
    } catch (e) {
      console.error("Varanis: renamed pref import failed", e);
    }
  }

  // Profiles made before the default bookmarks patch still carry the four
  // Mozilla defaults in a "Mozilla Firefox" folder under the bookmarks menu.
  // Existing profiles start on Standard. Move that exact stock value to
  // Strict once, and leave a custom or strict choice alone.
  function migrateStrictTracking() {
    try {
      if (
        Services.prefs.getStringPref(
          "browser.contentblocking.category",
          "standard"
        ) === "standard"
      ) {
        Services.prefs.setStringPref(
          "browser.contentblocking.category",
          "strict"
        );
      }
    } catch (e) {
      console.error("Varanis: strict tracking migration failed", e);
    }
  }

  // Tell sites not to sell or share data. Existing profiles opt in once on
  // upgrade, and the default pref covers every new profile.
  function migrateGlobalPrivacyControl() {
    try {
      Services.prefs.setBoolPref(
        "privacy.globalprivacycontrol.functionality.enabled",
        true
      );
      Services.prefs.setBoolPref("privacy.globalprivacycontrol.enabled", true);
    } catch (e) {
      console.error("Varanis: global privacy control migration failed", e);
    }
  }

  // Existing profiles keep the stock bottom dock after the default changes.
  // Move the exact stock value to the right once, then leave any later choice
  // alone.
  function migrateDevtoolsHost() {
    try {
      if (
        Services.prefs.getStringPref("devtools.toolbox.host", "bottom") ===
        "bottom"
      ) {
        Services.prefs.setStringPref("devtools.toolbox.host", "right");
      }
      if (
        !Services.prefs.prefHasUserValue("devtools.toolbox.previousHost")
      ) {
        Services.prefs.setStringPref("devtools.toolbox.previousHost", "bottom");
      }
    } catch (e) {
      console.error("Varanis: devtools host migration failed", e);
    }
  }

  // Older builds left web app desktop entries in the application menu with
  // no category. Mark them hidden once. The files stay as taskbar identities
  // and icon sources, but no longer appear in the Linux application menu.
  async function migrateWebappDesktopEntries() {
    try {
      let dataHome = Services.env.get("XDG_DATA_HOME");
      if (!dataHome || !PathUtils.isAbsolute(dataHome)) {
        const home = Services.dirsvc.get("Home", Ci.nsIFile);
        dataHome = PathUtils.join(home.path, ".local", "share");
      }
      const dir = PathUtils.join(dataHome, "applications");
      if (!(await IOUtils.exists(dir))) {
        return true;
      }
      for (const path of await IOUtils.getChildren(dir)) {
        if (!path.endsWith(".desktop")) {
          continue;
        }
        let text;
        try {
          text = await IOUtils.readUTF8(path);
        } catch (e) {
          continue;
        }
        if (!text.includes("-taskbar-tab")) {
          continue;
        }
        const lines = text.split("\\n");
        let changed = false;
        const setLine = (key, value) => {
          const pattern = new RegExp(`^${key}=.*$`);
          const index = lines.findIndex(line => pattern.test(line));
          if (index >= 0) {
            if (lines[index] !== `${key}=${value}`) {
              lines[index] = `${key}=${value}`;
              changed = true;
            }
            return;
          }
          const section = lines.findIndex(
            line => line.trim() === "[Desktop Entry]"
          );
          lines.splice(section >= 0 ? section + 1 : 0, 0, `${key}=${value}`);
          changed = true;
        };
        setLine("NoDisplay", "true");
        setLine("Categories", "Network;WebBrowser;");
        if (changed) {
          await IOUtils.writeUTF8(path, lines.join("\\n"));
        }
      }
      return true;
    } catch (e) {
      return false;
    }
  }

  // Remove exactly those once, so upgrades match a fresh install. User
  // bookmarks are left alone, the folder is dropped only when it ends empty.
  async function migrateDefaultBookmarks() {
    try {
      const { PlacesUtils } = ChromeUtils.importESModule(
        "resource://gre/modules/PlacesUtils.sys.mjs"
      );
      const bookmarks = PlacesUtils.bookmarks;

      const children = async guid => {
        const nodes = [];
        await bookmarks.fetch({ parentGuid: guid }, node => nodes.push(node));
        return nodes;
      };

      const stockFolders = [];
      const removeStock = async guid => {
        for (const node of await children(guid)) {
          if (node.type === bookmarks.TYPE_FOLDER) {
            if (node.title === "Mozilla Firefox") {
              stockFolders.push(node.guid);
            }
            if (!(await removeStock(node.guid))) {
              return false;
            }
            continue;
          }
          if (node.type !== bookmarks.TYPE_BOOKMARK || !node.url) {
            continue;
          }
          const stock = STOCK_DEFAULT_BOOKMARKS.some(
            ([title, url]) =>
              node.title === title && node.url.href.startsWith(url)
          );
          if (!stock) {
            continue;
          }
          try {
            await bookmarks.remove(node.guid);
          } catch (e) {
            return false;
          }
        }
        return true;
      };

      for (const guid of [bookmarks.menuGuid, bookmarks.toolbarGuid]) {
        if (!(await removeStock(guid))) {
          return false;
        }
      }
      for (const guid of stockFolders) {
        if ((await children(guid)).length) {
          continue;
        }
        try {
          await bookmarks.remove(guid);
        } catch (e) {
          return false;
        }
      }
      return true;
    } catch (e) {
      return false;
    }
  }

  async function runSchemaMigrations() {
    let version = profileSchema();
    if (version < 1) {
      if (!Services.prefs.getBoolPref(STRICT_TRACKING_PREF, false)) {
        migrateStrictTracking();
      }
      if (!Services.prefs.getBoolPref(GPC_PREF, false)) {
        migrateGlobalPrivacyControl();
      }
      if (!Services.prefs.getBoolPref(DEVTOOLS_HOST_PREF, false)) {
        migrateDevtoolsHost();
      }
      Services.prefs.setIntPref(SCHEMA_PREF, 1);
      clearLegacyMigrationPrefs([
        "varanis.migration.strictTracking",
        STRICT_TRACKING_PREF,
        GPC_PREF,
        DEVTOOLS_HOST_PREF,
      ]);
      version = 1;
    }
    if (version < 2) {
      const bookmarksDone =
        Services.prefs.getBoolPref(DEFAULT_BOOKMARKS_PREF, false) ||
        (await migrateDefaultBookmarks());
      const webappDone =
        Services.prefs.getBoolPref(WEBAPP_DESKTOP_PREF, false) ||
        (await migrateWebappDesktopEntries());
      if (bookmarksDone && webappDone) {
        Services.prefs.setIntPref(SCHEMA_PREF, SCHEMA);
        clearLegacyMigrationPrefs([
          DEFAULT_BOOKMARKS_PREF,
          WEBAPP_DESKTOP_PREF,
        ]);
      }
    }
    if (profileSchema() >= SCHEMA) {
      clearLegacyMigrationPrefs();
    }
  }

  function publishMotion() {
    const computed = getComputedStyle(document.documentElement);
    const read = (name, fallback) =>
      computed.getPropertyValue(name).trim() || fallback;
    window.__fgMotion = {
      duration: parseFloat(read("--fg-motion-panel", "180ms")) || 180,
      easing: read("--fg-ease", "ease"),
    };
  }

  // Stock does not persist the panel width, restore it here. With nothing
  // stored nothing is applied, so the default stays a starting point.
  function persistPanelWidth() {
    const box = document.getElementById("sidebar-box");
    const splitter = document.getElementById("sidebar-splitter");
    if (!box || !splitter) {
      return;
    }
    const stored = Services.prefs.getIntPref(PANEL_WIDTH_PREF, 0);
    if (stored > 0) {
      box.style.setProperty("--fg-panel-width", `${stored}px`);
    }
    // command fires only at the end of a real drag. The transitions change the
    // box width every frame, so watching the box instead would store those.
    // The property is the live value from here on, so the stylesheet falls
    // back to it instead of the default.
    splitter.addEventListener("command", () => {
      const width = Math.round(box.getBoundingClientRect().width);
      if (width > 0) {
        box.style.setProperty("--fg-panel-width", `${width}px`);
        Services.prefs.setIntPref(PANEL_WIDTH_PREF, width);
      }
    });
  }

  function publishNavbarMetrics() {
    const navBar = document.getElementById("nav-bar");
    // The face users see, from a real toolbar button rather than a plain icon.
    const navIcon = [
      "back-button",
      "home-button",
      "stop-reload-button",
      "unified-extensions-button",
      "sidebar-button",
    ]
      .map(id => document.getElementById(id))
      .filter(Boolean)
      .map(button => button.querySelector(".toolbarbutton-icon"))
      .find(icon => icon && icon.getBoundingClientRect().width > 0);
    if (!navBar) {
      return;
    }
    const style = document.documentElement.style;
    let lastHeight = "";
    let lastIconSize = "";
    const sync = () => {
      const height = `${navBar.getBoundingClientRect().height}px`;
      if (height !== lastHeight) {
        lastHeight = height;
        style.setProperty("--fg-navbar-height", height);
      }
      if (navIcon) {
        const iconSize = `${navIcon.getBoundingClientRect().width}px`;
        if (iconSize !== lastIconSize) {
          lastIconSize = iconSize;
          style.setProperty("--fg-navbar-button-size", iconSize);
        }
      }
    };
    sync();
    new ResizeObserver(sync).observe(navBar);
  }
  // The launcher never expands here, so the tab strip would render collapsed
  // icons. Mark it expanded directly while vertical tabs are on, which covers
  // startup and flipping the mode at runtime.
  function syncTabStripExpanded() {
    const tabs = document.getElementById("tabbrowser-tabs");
    if (!tabs) {
      return;
    }
    const vertical = Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false);
    tabs.toggleAttribute("expanded", vertical);
    syncTabsMode();
    if (!vertical) {
      document.documentElement.removeAttribute("fg-tabs-revealed");
      document.documentElement.removeAttribute("fg-tabs-open");
    }
  }

  function start() {
    window.VaranisTabsMotion = { duration: motionDuration };
    importRenamedPrefs();
    publishMotion();
    publishNavbarMetrics();
    persistPanelWidth();
    syncTabStripExpanded();
    captureShortcutDefaults();
    applyShortcuts();
    installShortcutApi();
    Services.prefs.addObserver(SHORTCUTS_PREF, applyShortcuts);
    // user.js lands after the first window in some profiles. Give it time to
    // land before the schema runner reads or writes profile state.
    window.setTimeout(() => {
      runSchemaMigrations();
    }, 1200);
    readTabsWidth();
    watchSidebarHidden();
    watchRevealEnter();
    watchRevealLeave();
    watchEdgeSensor();
    watchFullscreen();
    watchTabsContextMenu();
    watchTabInteraction();
    watchExternalDrag();
    watchTabGroupPanels();
    watchVaranisCommands();
    installLinkPreview();
    watchPinnedTabs();
    watchPinnedColumn();
    Services.prefs.addObserver(VERTICAL_TABS_PREF, syncTabStripExpanded);
  }

  // Auto-hide tabs. The column floats at the window edge, so a reveal is one
  // attribute flip and the stylesheet animates the width. The state is set
  // before the sidebar renders, so the first frame is already collapsed.
  function syncAutoHide() {
    const on =
      Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false) &&
      !inDomFullscreen() &&
      (inBrowserFullscreen() ||
        (Services.prefs.getBoolPref(AUTO_HIDE_PREF, false) &&
          !Services.prefs.getBoolPref(AUTO_COLLAPSE_PREF, false)));
    document.documentElement.toggleAttribute("fg-autohide-tabs", on);
    if (!on) {
      document.documentElement.removeAttribute("fg-tabs-revealed");
      document.documentElement.removeAttribute("fg-tabs-open");
    }
  }

  // Auto-collapse keeps the column in layout at the strip width. The same
  // reveal attribute drives the expansion, so both tabs modes share the
  // pointer handling and only one can be active.
  function syncAutoCollapse() {
    const on =
      Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false) &&
      !inDomFullscreen() &&
      !inBrowserFullscreen() &&
      Services.prefs.getBoolPref(AUTO_COLLAPSE_PREF, false);
    document.documentElement.toggleAttribute("fg-autocollapse-tabs", on);
    if (!on) {
      document.documentElement.removeAttribute("fg-tabs-revealed");
      document.documentElement.removeAttribute("fg-tabs-open");
    }
  }

  // App windows and popups never show a tab column. The window type check
  // also covers chrome-less popups that still load the browser window.
  function isCompactWindow() {
    const root = document.documentElement;
    const chromehidden = (root.getAttribute("chromehidden") || "").trim();
    return (
      root.hasAttribute("taskbartab") ||
      !!chromehidden ||
      root.hasAttribute("popupwindow") ||
      root.getAttribute("windowtype") === "popup"
    );
  }

  function clearTabsPresentation() {
    const root = document.documentElement;
    root.removeAttribute("fg-autohide-tabs");
    root.removeAttribute("fg-autocollapse-tabs");
    root.removeAttribute("fg-tabs-revealed");
    root.removeAttribute("fg-tabs-open");
    root.removeAttribute("fg-tabs-context-pinned");
    root.removeAttribute("fg-tabs-interaction-pinned");
    root.removeAttribute("fg-tabs-reveal-pinned");
    contextPinOwners.clear();
  }

  function syncTabsMode() {
    if (isCompactWindow()) {
      setPointerMoveWatching(false);
      clearTabsPresentation();
      return;
    }
    syncAutoHide();
    syncAutoCollapse();
    setPointerMoveWatching(
      document.documentElement.hasAttribute("fg-autohide-tabs")
    );
  }

  // The column switches sides by attribute. The order and the edge checks read
  // it, so a change also drops a reveal left over from the old side.
  function syncSidebarSide() {
    const strip = document.getElementById("sidebar-container");
    document.documentElement.toggleAttribute(
      "fg-sidebar-end",
      !!strip && strip.hasAttribute("sidebar-positionend")
    );
  }

  function syncTabsSide() {
    syncSidebarSide();
    document.documentElement.toggleAttribute(
      "fg-tabs-opposite",
      Services.prefs.getBoolPref(OPPOSITE_PREF, false)
    );
    setRevealed(false);
  }

  function sidebarOnTheRight() {
    const strip = document.getElementById("sidebar-container");
    return strip ? strip.hasAttribute("sidebar-positionend") : false;
  }

  function tabsOnTheRight() {
    const opposite = document.documentElement.hasAttribute("fg-tabs-opposite");
    return sidebarOnTheRight() !== opposite;
  }

  // The open attribute only lands after the reveal motion. Labels use it to
  // fade in without ever changing layout while the column moves.
  function motionDuration() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return 0;
    }
    if (tabsMotionCache > 0) {
      return tabsMotionCache;
    }
    const duration = parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--fg-tabs-motion"
      )
    );
    if (duration > 0) {
      tabsMotionCache = duration;
    }
    return duration;
  }

  function inDomFullscreen() {
    return document.documentElement.hasAttribute("inDOMFullscreen");
  }

  function inBrowserFullscreen() {
    return (
      document.documentElement.hasAttribute("inFullscreen") &&
      !inDomFullscreen()
    );
  }

  function setRevealed(on) {
    if (isCompactWindow() || (on && inDomFullscreen())) {
      return;
    }
    const root = document.documentElement;
    if (on && root.hasAttribute("fg-tabs-revealed")) {
      return;
    }
    clearTimeout(revealTimer);
    clearTimeout(openTimer);
    clearTimeout(collapseTimer);
    clearTimeout(closeTimer);
    if (
      !on &&
      (root.hasAttribute("fg-tabs-reveal-pinned") ||
        root.hasAttribute("fg-tabs-context-pinned") ||
        root.hasAttribute("fg-tabs-interaction-pinned") ||
        tabStripIsMoving() ||
        dragHover)
    ) {
      return;
    }
    if (!on) {
      root.removeAttribute("fg-tabs-revealed");
      // The open state holds the final inner layout through the collapse
      // motion. It drops when the clip lands, so rest rules take over then.
      const delay = motionDuration();
      if (!delay) {
        root.removeAttribute("fg-tabs-open");
        return;
      }
      closeTimer = window.setTimeout(() => {
        if (!root.hasAttribute("fg-tabs-revealed")) {
          root.removeAttribute("fg-tabs-open");
        }
      }, delay);
      return;
    }
    root.setAttribute("fg-tabs-revealed", "");
    const delay = motionDuration();
    if (!delay) {
      root.setAttribute("fg-tabs-open", "");
      return;
    }
    openTimer = window.setTimeout(() => {
      if (root.hasAttribute("fg-tabs-revealed")) {
        root.setAttribute("fg-tabs-open", "");
      }
    }, delay);
  }

  // Let the pointer settle after a popup closes or a tab is dropped. Hover
  // state arrives a frame late, so checking it immediately made the column
  // close even when the pointer was still inside it.
  function requestCollapse() {
    clearTimeout(collapseTimer);
    collapseTimer = window.setTimeout(() => {
      const tabs = document.getElementById("vertical-tabs-container");
      if (tabs && tabs.matches(":hover")) {
        return;
      }
      pruneContextPins();
      setRevealed(false);
    }, COLLAPSE_SETTLE_DELAY);
  }

  // A context menu keeps the column open even when the pointer leaves it to
  // use the menu. Pins are owned by popup element, so pinning the same popup
  // twice counts once and hiding a popup that never pinned cannot eat the
  // pin of another popup.
  function pruneContextPins() {
    for (const owner of contextPinOwners) {
      if (!owner.isConnected || owner.state === "closed") {
        contextPinOwners.delete(owner);
      }
    }
    if (!contextPinOwners.size) {
      document.documentElement.removeAttribute("fg-tabs-context-pinned");
    }
  }

  function pinContextReveal(owner) {
    if (
      isCompactWindow() ||
      !Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false) ||
      inDomFullscreen()
    ) {
      return;
    }
    pruneContextPins();
    if (owner) {
      contextPinOwners.add(owner);
    }
    const root = document.documentElement;
    root.setAttribute("fg-tabs-context-pinned", "");
    root.setAttribute("fg-tabs-revealed", "");
    root.setAttribute("fg-tabs-open", "");
  }

  function unpinContextReveal(owner) {
    if (owner) {
      contextPinOwners.delete(owner);
    }
    pruneContextPins();
    if (contextPinOwners.size) {
      return;
    }
    const root = document.documentElement;
    root.removeAttribute("fg-tabs-context-pinned");
    requestCollapse();
  }

  // A press in the tabs column, or a tab drag, pins the reveal for the whole
  // gesture. Tab drags leave the column, so mouseleave alone would collapse
  // it mid gesture.
  function pinInteraction() {
    if (
      isCompactWindow() ||
      !Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false) ||
      inDomFullscreen()
    ) {
      return;
    }
    const root = document.documentElement;
    root.setAttribute("fg-tabs-interaction-pinned", "");
    root.setAttribute("fg-tabs-revealed", "");
    root.setAttribute("fg-tabs-open", "");
  }

  function unpinInteraction() {
    const root = document.documentElement;
    root.removeAttribute("fg-tabs-interaction-pinned");
    requestCollapse();
  }

  function tabStripIsMoving() {
    const strip = document.getElementById("tabbrowser-tabs");
    return !!strip && strip.hasAttribute("movingtab");
  }

  function syncInteractionPin() {
    const vertical = Services.prefs.getBoolPref(
      VERTICAL_TABS_PREF,
      false
    );
    const active =
      vertical &&
      (pointerHeld || draggingTabs || dragHover || tabStripIsMoving());
    if (active === interactionPinned) {
      return;
    }
    interactionPinned = active;
    if (active) {
      pinInteraction();
    } else {
      unpinInteraction();
    }
  }

  function holdPointer() {
    pointerSerial++;
    pointerHeld = true;
    syncInteractionPin();
  }

  // Hold the pin briefly after a release. A native tab drag sets movingtab
  // after the press, and a slow drag threshold must not drop the pin before
  // the strip reports the drag.
  function releasePointer() {
    const serial = ++pointerSerial;
    const check = () => {
      if (serial !== pointerSerial) {
        return;
      }
      if (draggingTabs || dragHover || tabStripIsMoving()) {
        window.setTimeout(check, POINTER_RELEASE_DELAY);
        return;
      }
      pointerHeld = false;
      syncInteractionPin();
    };
    window.setTimeout(check, POINTER_RELEASE_DELAY);
  }

  // Cross-window tab drags carry the tab flavor into this window. Reveal the
  // column on entry so a collapsed strip can accept the drop, and keep it
  // open until the drag leaves or the drop settles.
  function isTabDrag(event) {
    return !!event.dataTransfer?.types?.includes(TAB_DROP_TYPE);
  }

  function watchExternalDrag() {
    window.addEventListener(
      "dragenter",
      event => {
        if (
          !isTabDrag(event) ||
          !Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false)
        ) {
          return;
        }
        dragHover = true;
            syncInteractionPin();
        setRevealed(true);
      },
      true
    );

    window.addEventListener(
      "dragover",
      event => {
        if (
          !isTabDrag(event) ||
          !Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false)
        ) {
          return;
        }
        if (!document.documentElement.hasAttribute("fg-tabs-revealed")) {
          setRevealed(true);
        }
      },
      true
    );

    window.addEventListener(
      "dragleave",
      event => {
        if (!isTabDrag(event) || event.relatedTarget) {
          return;
        }
        dragHover = false;
            syncInteractionPin();
      },
      true
    );

    window.addEventListener(
      "drop",
      event => {
        if (!isTabDrag(event)) {
          return;
        }
        dragHover = false;
            releasePointer();
      },
      true
    );

    window.addEventListener(
      "dragend",
      () => {
        dragHover = false;
            syncInteractionPin();
      },
      true
    );

  }

  function watchTabInteraction() {
    const tabs = document.getElementById("vertical-tabs-container");
    const strip = document.getElementById("tabbrowser-tabs");
    if (!tabs) {
      return;
    }
    const inside = event => {
      const node = event.target;
      return node && (node === tabs || tabs.contains(node));
    };
    window.addEventListener(
      "pointerdown",
      event => {
        if (inside(event)) {
          holdPointer();
        }
      },
      true
    );
    window.addEventListener(
      "pointerup",
      () => {
        releasePointer();
      },
      true
    );
    window.addEventListener(
      "pointercancel",
      () => {
        releasePointer();
      },
      true
    );
    window.addEventListener(
      "mouseup",
      () => {
        releasePointer();
      },
      true
    );
    const startDrag = event => {
      if (!inside(event)) {
        return;
      }
      draggingTabs = true;
      holdPointer();
      syncInteractionPin();
    };
    window.addEventListener("dragstart", startDrag, true);
    window.addEventListener("draggesture", startDrag, true);
    window.addEventListener(
      "dragend",
      () => {
        draggingTabs = false;
        pointerHeld = false;
        pointerSerial++;
        syncInteractionPin();
      },
      true
    );
    window.addEventListener(
      "drop",
      event => {
        if (!inside(event)) {
          return;
        }
        draggingTabs = false;
        releasePointer();
      },
      true
    );
    window.addEventListener(
      "blur",
      () => {
        pointerHeld = false;
        draggingTabs = false;
        dragHover = false;
        pointerSerial++;
        syncInteractionPin();
        requestCollapse();
      },
      true
    );
    // Stock marks the strip for the whole tab drag, including the steps that
    // create or move a group. Watching the attribute covers drag paths that
    // do not deliver pointer or drag events to this window.
    if (strip) {
      new MutationObserver(() => syncInteractionPin()).observe(strip, {
        attributes: true,
        attributeFilter: [
          "movingtab",
          "movingtab-group",
          "movingtab-addToGroup",
          "movingtab-ungroup",
        ],
      });
    }
  }

  // The editor lists one row per action. Aliases are stock alternate keys
  // for the same action. Setting a new binding clears them so no old combo
  // stays active, and reset restores them.
  const SHORTCUT_GROUPS = [
    {
      id: "tabs",
      items: [
        ["key_newNavigatorTab", "New tab"],
        ["key_close", "Close tab"],
        ["key_restoreLastClosedTabOrWindowOrSession", "Reopen closed tab"],
        ["key_duplicateTab", "Duplicate tab"],
        ["key_toggleMute", "Mute tab"],
        ["key_addTabSplitView", "Split view"],
        ["key_selectTab1", "Select tab 1"],
        ["key_selectTab2", "Select tab 2"],
        ["key_selectTab3", "Select tab 3"],
        ["key_selectTab4", "Select tab 4"],
        ["key_selectTab5", "Select tab 5"],
        ["key_selectTab6", "Select tab 6"],
        ["key_selectTab7", "Select tab 7"],
        ["key_selectTab8", "Select tab 8"],
        ["key_selectLastTab", "Select last tab"],
      ],
    },
    {
      id: "navigation",
      items: [
        ["focusURLBar", "Focus address bar", ["focusURLBar2"]],
        ["key_search", "Focus search", ["key_search2"]],
        ["goBackKb", "Back", ["goBackKb2"]],
        ["goForwardKb", "Forward", ["goForwardKb2"]],
        ["key_reload", "Reload", ["key_reload2"]],
        [
          "key_reload_skip_cache",
          "Reload without cache",
          ["key_reload_skip_cache2"],
        ],
        ["key_stop", "Stop loading"],
        ["goHome", "Home"],
        ["key_gotoHistory", "History sidebar"],
        ["showAllHistoryKb", "History library"],
        ["manBookmarkKb", "Bookmarks library"],
        ["viewBookmarksSidebarKb", "Bookmarks sidebar"],
        ["key_undoCloseWindow", "Reopen closed window"],
      ],
    },
    {
      id: "page",
      items: [
        ["addBookmarkAsKb", "Bookmark this page"],
        ["bookmarkAllTabsKb", "Bookmark all tabs"],
        ["key_find", "Find"],
        ["key_findAgain", "Find again", ["key_findAgain2"]],
        ["key_findPrevious", "Find previous", ["key_findPrevious2"]],
        ["key_varanisCopyPageLink", "Copy page link"],
        [
          "key_fullZoomEnlarge",
          "Zoom in",
          ["key_fullZoomEnlarge2", "key_fullZoomEnlarge3"],
        ],
        [
          "key_fullZoomReduce",
          "Zoom out",
          ["key_fullZoomReduce2", "key_fullZoomReduce3"],
        ],
        ["key_fullZoomReset", "Reset zoom", ["key_fullZoomReset2"]],
        ["key_toggleReaderMode", "Reader view"],
        [
          "key_togglePictureInPicture",
          "Picture in picture",
          ["key_togglePictureInPicture2"],
        ],
        ["key_savePage", "Save page"],
        ["printKb", "Print"],
        ["key_viewSource", "View page source"],
        ["key_viewInfo", "Page info"],
        ["key_enterFullScreen", "Full screen"],
        ["key_screenshot", "Screenshot"],
      ],
    },
    {
      id: "tools",
      items: [
        ["key_openDownloads", "Downloads"],
        ["key_openAddons", "Add-ons"],
        ["key_aboutProcesses", "Task manager"],
        ["key_privatebrowsing", "Private window"],
        ["key_sanitize", "Clear browsing data"],
        ["openFileKb", "Open file"],
      ],
    },
    {
      id: "window",
      items: [
        ["key_newNavigator", "New window"],
        ["key_closeWindow", "Close window"],
        ["key_quitApplication", "Quit"],
      ],
    },
    {
      id: "editing",
      items: [
        ["key_undo", "Undo"],
        ["key_redo", "Redo"],
        ["key_cut", "Cut"],
        ["key_copy", "Copy"],
        ["key_paste", "Paste"],
        ["key_delete", "Delete"],
        ["key_selectAll", "Select all"],
      ],
    },
  ];

  // Some stock keys have no command attribute but are still handled by the
  // browser command set. Anything else without a command is dead.
  const HANDLED_KEYS = new Set([
    "goHome",
    "bookmarkAllTabsKb",
    "viewBookmarksSidebarKb",
    "key_gotoHistory",
    "key_selectTab1",
    "key_selectTab2",
    "key_selectTab3",
    "key_selectTab4",
    "key_selectTab5",
    "key_selectTab6",
    "key_selectTab7",
    "key_selectTab8",
    "key_selectLastTab",
    "key_undo",
    "key_redo",
    "key_cut",
    "key_copy",
    "key_paste",
    "key_selectAll",
  ]);

  const SHORTCUT_KEYS = new Map();
  const SHORTCUT_LABELS = new Map();
  for (const group of SHORTCUT_GROUPS) {
    for (const [id, label, aliases = []] of group.items) {
      SHORTCUT_KEYS.set(id, { label, category: group.id, aliases });
      SHORTCUT_LABELS.set(id, label);
      for (const alias of aliases) {
        SHORTCUT_LABELS.set(alias, label);
      }
    }
  }

  function isWorkingKey(key) {
    return !!key.getAttribute("command") || HANDLED_KEYS.has(key.id);
  }

  function shortcutBinding(key) {
    return {
      key: key.getAttribute("key") || "",
      keycode: key.getAttribute("keycode") || "",
      modifiers: key.getAttribute("modifiers") || "",
    };
  }

  function setShortcutBinding(key, binding) {
    key.removeAttribute("key");
    key.removeAttribute("keycode");
    if (binding.keycode) {
      key.setAttribute("keycode", binding.keycode);
    } else if (binding.key) {
      key.setAttribute("key", binding.key);
    }
    if (binding.modifiers) {
      key.setAttribute("modifiers", binding.modifiers);
    } else {
      key.removeAttribute("modifiers");
    }
  }

  function captureShortcutDefaults() {
    shortcutDefaults = new Map();
    shortcutDefaultLabels = new Map();
    const wanted = new Set();
    for (const [id, entry] of SHORTCUT_KEYS) {
      wanted.add(id);
      for (const alias of entry.aliases) {
        wanted.add(alias);
      }
    }
    for (const id of Object.keys(readShortcuts())) {
      wanted.add(id);
    }
    for (const id of wanted) {
      const key = document.getElementById(id);
      if (!key) {
        continue;
      }
      shortcutDefaults.set(id, shortcutBinding(key));
      try {
        shortcutDefaultLabels.set(id, ShortcutUtils.prettifyShortcut(key));
      } catch (e) {}
    }
  }

  function readShortcuts() {
    try {
      return (
        JSON.parse(Services.prefs.getStringPref(SHORTCUTS_PREF, "{}")) || {}
      );
    } catch (e) {
      return {};
    }
  }

  function writeShortcuts(map) {
    Services.prefs.setStringPref(SHORTCUTS_PREF, JSON.stringify(map));
  }

  function shortcutEntries() {
    const list = [];
    for (const [id, entry] of SHORTCUT_KEYS) {
      const key = document.getElementById(id);
      if (!key || !isWorkingKey(key)) {
        continue;
      }
      let shortcut = "";
      try {
        shortcut = ShortcutUtils.prettifyShortcut(key);
      } catch (e) {}
      list.push({
        id,
        label: entry.label,
        category: entry.category,
        shortcut,
        defaultShortcut: shortcutDefaultLabels?.get(id) || "",
        ...shortcutBinding(key),
      });
    }
    return list;
  }

  function bindingMatches(key, binding) {
    const current = shortcutBinding(key);
    return (
      current.key === (binding.key || "") &&
      current.keycode === (binding.keycode || "") &&
      current.modifiers === (binding.modifiers || "")
    );
  }

  function applyShortcuts() {
    if (!shortcutDefaults) {
      captureShortcutDefaults();
    }
    const map = readShortcuts();
    for (const [id, def] of shortcutDefaults) {
      const key = document.getElementById(id);
      if (!key) {
        continue;
      }
      if (!bindingMatches(key, def)) {
        setShortcutBinding(key, def);
      }
      if (map[id] && !bindingMatches(key, map[id])) {
        setShortcutBinding(key, map[id]);
      }
    }
  }

  function duplicateShortcut(id, binding) {
    const keyset = document.getElementById("mainKeyset");
    if (!keyset || (!binding.key && !binding.keycode)) {
      return "";
    }
    const excluded = new Set([
      id,
      ...(SHORTCUT_KEYS.get(id)?.aliases || []),
    ]);
    const combo = `${(binding.modifiers || "").toLowerCase()}|${(
      binding.keycode ||
      binding.key ||
      ""
    ).toLowerCase()}`;
    for (const key of keyset.querySelectorAll("key")) {
      if (excluded.has(key.id)) {
        continue;
      }
      const current = shortcutBinding(key);
      if (!current.key && !current.keycode) {
        continue;
      }
      const other = `${(current.modifiers || "").toLowerCase()}|${(
        current.keycode ||
        current.key ||
        ""
      ).toLowerCase()}`;
      if (other === combo) {
        return key.id;
      }
    }
    return "";
  }

  function installShortcutApi() {
    window.VaranisShortcuts = {
      async entries() {
        return shortcutEntries();
      },
      categories() {
        return SHORTCUT_GROUPS.map(group => group.id);
      },
      set(id, binding) {
        const entry = SHORTCUT_KEYS.get(id);
        const map = readShortcuts();
        map[id] = binding;
        if (entry) {
          for (const alias of entry.aliases) {
            map[alias] = { key: "", keycode: "", modifiers: "" };
          }
        }
        writeShortcuts(map);
        applyShortcuts();
        const key = document.getElementById(id);
        const duplicate = duplicateShortcut(id, binding);
        return {
          shortcut: key ? ShortcutUtils.prettifyShortcut(key) : "",
          duplicate,
          duplicateLabel: duplicate
            ? SHORTCUT_LABELS.get(duplicate) || duplicate
            : "",
        };
      },
      reset(id) {
        const entry = SHORTCUT_KEYS.get(id);
        const map = readShortcuts();
        delete map[id];
        if (entry) {
          for (const alias of entry.aliases) {
            delete map[alias];
          }
        }
        writeShortcuts(map);
        applyShortcuts();
        const key = document.getElementById(id);
        return {
          shortcut: key ? ShortcutUtils.prettifyShortcut(key) : "",
        };
      },
      resetAll() {
        writeShortcuts({});
        applyShortcuts();
      },
    };
  }

  function stopLinkPreviewTitleTimer() {
    if (linkPreviewTitleTimer) {
      window.clearInterval(linkPreviewTitleTimer);
      linkPreviewTitleTimer = 0;
    }
  }

  function startLinkPreviewTitleTimer() {
    stopLinkPreviewTitleTimer();
    if (updateLinkPreviewTitle()) {
      return;
    }
    linkPreviewTitleTimer = window.setInterval(() => {
      if (updateLinkPreviewTitle()) {
        stopLinkPreviewTitleTimer();
      }
    }, 500);
  }

  function updateLinkPreviewTitle() {
    if (!linkPreview) {
      return false;
    }
    let title = "";
    try {
      title = linkPreview.browser.contentTitle || "";
    } catch (e) {}
    if (title) {
      linkPreview.titleLabel.textContent = title;
      return true;
    }
    try {
      title = linkPreview.browser.currentURI?.host || "";
    } catch (e) {
      title = "";
    }
    if (title) {
      linkPreview.titleLabel.textContent = title;
    }
    return false;
  }

  function linkPreviewElement() {
    if (linkPreview) {
      return linkPreview;
    }
    const overlay = document.createXULElement("vbox");
    overlay.id = LINK_PREVIEW_ID;
    overlay.className = "varanis-link-preview-overlay";
    overlay.hidden = true;

    const card = document.createXULElement("vbox");
    card.className = "varanis-link-preview-body";

    const header = document.createXULElement("hbox");
    header.className = "varanis-link-preview-header";

    const title = document.createXULElement("label");
    title.className = "varanis-link-preview-title";
    title.setAttribute("crop", "end");
    title.setAttribute("flex", "1");

    const open = document.createXULElement("toolbarbutton");
    open.className =
      "varanis-link-preview-button varanis-link-preview-open";
    open.setAttribute("data-l10n-id", "varanis-link-preview-open");
    open.addEventListener("command", () => {
      const target =
        linkPreview?.browser?.currentURI?.spec || linkPreview?.targetUrl;
      if (target) {
        window.openTrustedLinkIn(target, "tab", { inBackground: false });
      }
      hideLinkPreview();
    });

    const close = document.createXULElement("toolbarbutton");
    close.className =
      "varanis-link-preview-button varanis-link-preview-close";
    close.setAttribute("data-l10n-id", "varanis-link-preview-close");
    close.addEventListener("command", hideLinkPreview);

    header.append(title, open, close);

    const browser = document.createXULElement("browser");
    browser.className = "varanis-link-preview-browser";
    const attributes = {
      type: "content",
      remote: "true",
      maychangeremoteness: "true",
      messagemanagergroup: "browsers",
      nodefaultsrc: "true",
      manualactiveness: "true",
      autoscroll: "false",
      disablehistory: "false",
      transparent: "true",
      contextmenu: "contentAreaContextMenu",
      tooltip: "aHTMLTooltip",
    };
    for (const [name, value] of Object.entries(attributes)) {
      browser.setAttribute(name, value);
    }
    browser.permanentKey = new (Cu.getGlobalForObject(Services).Object)();
    browser.style.setProperty("background-color", "var(--fg-bg)", "important");
    browser.style.setProperty("background-image", "none", "important");
    browser.addEventListener("DOMTitleChanged", updateLinkPreviewTitle);
    browser.addEventListener("pageshow", () => {
      updateLinkPreviewTitle();
      installLinkPreviewEsc();
    });

    const wrap = document.createXULElement("vbox");
    wrap.className = "varanis-link-preview-browser-wrap";
    wrap.append(browser);

    card.append(header, wrap);
    overlay.append(card);
    const host = window.gBrowser?.tabbox || document.documentElement;
    host.append(overlay);
    overlay.addEventListener("click", event => {
      if (event.target === overlay) {
        hideLinkPreview();
      }
    });

    linkPreview = {
      overlay,
      body: card,
      titleLabel: title,
      browser,
      targetUrl: "",
      closing: false,
      hideTimer: 0,
      escWatch: 0,
      token: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
    };
    return linkPreview;
  }

  function installLinkPreviewEsc() {
    if (!linkPreview) {
      return false;
    }
    let mm;
    try {
      mm = linkPreview.browser.messageManager;
    } catch (e) {
      return false;
    }
    if (!mm) {
      return false;
    }
    if (!linkPreviewEscManagers.has(mm)) {
      linkPreviewEscManagers.add(mm);
      mm.addMessageListener("VaranisPreview:Close", message => {
        if (linkPreview && message.data?.token === linkPreview.token) {
          hideLinkPreview();
        }
      });
    }
    const token = JSON.stringify(linkPreview.token);
    const script = `
      if (!content.__varanisPreviewEsc) {
        content.__varanisPreviewEsc = true;
        addEventListener("keydown", event => {
          if (event.key === "Escape") {
            sendAsyncMessage("VaranisPreview:Close", { token: ${token} });
          }
        }, true);
      }
    `;
    try {
      mm.loadFrameScript(
        "data:text/javascript," + encodeURIComponent(script),
        false
      );
    } catch (e) {
      return false;
    }
    return true;
  }

  function startLinkPreviewEscWatch() {
    if (!linkPreview) {
      return;
    }
    stopLinkPreviewEscWatch();
    linkPreview.escWatch = window.setInterval(() => {
      if (installLinkPreviewEsc()) {
        stopLinkPreviewEscWatch();
      }
    }, 500);
  }

  function stopLinkPreviewEscWatch() {
    if (linkPreview?.escWatch) {
      window.clearInterval(linkPreview.escWatch);
      linkPreview.escWatch = 0;
    }
  }

  function openLinkPreview(rawUrl, data) {
    const text = String(rawUrl || "").trim();
    if (!text || /^(javascript|chrome|resource):/i.test(text)) {
      return false;
    }
    const current = window.gBrowser?.selectedBrowser;
    if (!current) {
      return false;
    }
    let uri;
    try {
      uri = Services.io.newURI(text);
    } catch (e) {
      return false;
    }
    const preview = linkPreviewElement();
    const rect = window.gBrowser.tabbox.getBoundingClientRect();
    const width = Math.max(
      480,
      Math.min(1100, Math.round(rect.width * 0.8))
    );
    const height = Math.max(
      320,
      Math.min(800, Math.round(rect.height * 0.8))
    );
    preview.body.style.width = `${width}px`;
    preview.body.style.height = `${height}px`;
    preview.targetUrl = text;
    let host = "";
    try {
      host = uri.host || "";
    } catch (e) {}
    preview.titleLabel.textContent = host || "Preview";
    const userContextId = current.getAttribute("usercontextid");
    if (userContextId) {
      preview.browser.setAttribute("usercontextid", userContextId);
    } else {
      preview.browser.removeAttribute("usercontextid");
    }
    let triggeringPrincipal = data?.triggeringPrincipal;
    if (!triggeringPrincipal) {
      try {
        triggeringPrincipal = current.contentPrincipal;
      } catch (e) {}
    }
    if (!triggeringPrincipal) {
      triggeringPrincipal =
        Services.scriptSecurityManager.createNullPrincipal({});
    }
    try {
      preview.browser.loadURI(uri, { triggeringPrincipal });
    } catch (e) {
      return false;
    }
    if (preview.hideTimer) {
      window.clearTimeout(preview.hideTimer);
      preview.hideTimer = 0;
    }
    const wasOpen = !preview.overlay.hidden && !preview.closing;
    preview.closing = false;
    preview.body.classList.remove("varanis-preview-closing");
    preview.overlay.hidden = false;
    if (!wasOpen) {
      preview.body.classList.remove("varanis-preview-open");
      preview.body.getBoundingClientRect();
      window.requestAnimationFrame(() => {
        if (linkPreview) {
          linkPreview.body.classList.add("varanis-preview-open");
        }
      });
    } else {
      preview.body.classList.add("varanis-preview-open");
    }
    startLinkPreviewTitleTimer();
    installLinkPreviewEsc();
    startLinkPreviewEscWatch();
    window.setTimeout(installLinkPreviewEsc, 400);
    try {
      preview.browser.focus();
    } catch (e) {}
    return true;
  }

  function hideLinkPreview() {
    if (!linkPreview || linkPreview.overlay.hidden) {
      return;
    }
    if (linkPreview.closing) {
      return;
    }
    linkPreview.closing = true;
    stopLinkPreviewTitleTimer();
    stopLinkPreviewEscWatch();
    linkPreview.body.classList.remove("varanis-preview-open");
    linkPreview.body.classList.add("varanis-preview-closing");
    linkPreview.hideTimer = window.setTimeout(() => {
      if (!linkPreview) {
        return;
      }
      linkPreview.hideTimer = 0;
      linkPreview.overlay.hidden = true;
      linkPreview.body.classList.remove("varanis-preview-closing");
      linkPreview.body.classList.remove("varanis-preview-open");
      try {
        linkPreview.browser.stop();
      } catch (e) {}
      try {
        linkPreview.browser.loadURI(Services.io.newURI("about:blank"), {
          triggeringPrincipal:
            Services.scriptSecurityManager.getSystemPrincipal(),
        });
      } catch (e) {}
      linkPreview.targetUrl = "";
      linkPreview.closing = false;
    }, 160);
  }

  function previewContextURL() {
    return (
      window.gContextMenu?.linkURL ||
      window.gContextMenu?.mediaURL ||
      ""
    );
  }

  function installLinkPreviewContextMenu() {
    const menu = document.getElementById("contentAreaContextMenu");
    if (!menu || document.getElementById("varanis-context-open-preview")) {
      return;
    }
    const item = document.createXULElement("menuitem");
    item.id = "varanis-context-open-preview";
    item.setAttribute("data-l10n-id", "varanis-context-open-preview");
    item.addEventListener("command", () => {
      const url = previewContextURL();
      if (url) {
        openLinkPreview(url);
      }
    });
    menu.addEventListener("popupshowing", () => {
      item.hidden = !previewContextURL();
    });
    const anchor = document.getElementById("context-openlinkintab");
    if (anchor) {
      anchor.after(item);
    } else {
      menu.append(item);
    }
  }

  function installLinkPreview() {
    window.VaranisPreviewLink = {
      open: openLinkPreview,
      hide: hideLinkPreview,
    };
    installLinkPreviewContextMenu();
    window.addEventListener(
      "keydown",
      event => {
        if (
          event.key !== "Escape" ||
          !linkPreview ||
          linkPreview.overlay.hidden
        ) {
          return;
        }
        event.preventDefault();
        event.stopPropagation();
        hideLinkPreview();
      },
      true
    );
    window.gBrowser?.tabContainer?.addEventListener(
      "TabSelect",
      hideLinkPreview
    );
    window.addEventListener("resize", hideLinkPreview);
  }

  function copyPageLink() {
    const uri = window.gBrowser?.currentURI?.spec;
    if (!uri) {
      return;
    }
    try {
      Cc["@mozilla.org/widget/clipboardhelper;1"]
        .getService(Ci.nsIClipboardHelper)
        .copyString(uri);
    } catch (e) {}
  }

  function toggleSplitView() {
    const gb = window.gBrowser;
    const tab = gb?.selectedTab;
    if (!gb || !tab) {
      return;
    }
    if (tab.splitview) {
      tab.splitview.unsplitTabs("keyboard_shortcut");
      return;
    }
    if (tab.hidden || tab.pinned) {
      return;
    }
    const newTab = gb.addTrustedTab("about:opentabs");
    gb.addTabSplitView([tab, newTab], {
      insertBefore: tab,
      trigger: "keyboard_shortcut",
    });
    gb.selectedTab = newTab;
  }

  function watchVaranisCommands() {
    document
      .getElementById("varanis-cmd-copy-page-link")
      ?.addEventListener("command", copyPageLink);
    document
      .getElementById("varanis-cmd-toggle-split-view")
      ?.addEventListener("command", toggleSplitView);
  }

  // The tab group editor and preview panels can stay open after the pointer
  // leaves the column. Keep the column open while either panel is visible.
  function watchTabGroupPanels() {
    const pinIfVertical = owner => {
      if (Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false)) {
        pinContextReveal(owner);
      }
    };
    const preview = document.getElementById("tabgroup-preview-panel");
    if (preview) {
      preview.addEventListener("popupshowing", () => pinIfVertical(preview));
      preview.addEventListener("popuphidden", () =>
        unpinContextReveal(preview)
      );
    }
    const editor = document.getElementById("tab-group-editor");
    const panel =
      editor?.querySelector("panel") ||
      editor?.shadowRoot?.querySelector("panel");
    if (panel) {
      panel.addEventListener("popupshowing", () => pinIfVertical(panel));
      panel.addEventListener("popuphidden", () => unpinContextReveal(panel));
    }
  }

  // Cached so the pointer handler never forces a layout. The width is a fixed
  // token, the same one the stylesheet uses.
  let tabsWidth;

  function readTabsWidth() {
    tabsWidth = parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--fg-tabs-width"
      )
    );
  }

  let pointerMoveWatching = false;

  function setPointerMoveWatching(on) {
    if (on === pointerMoveWatching) {
      return;
    }
    pointerMoveWatching = on;
    if (on) {
      window.addEventListener("mousemove", onPointerMove);
    } else {
      window.removeEventListener("mousemove", onPointerMove);
    }
  }

  function onPointerMove(event) {
    if (isCompactWindow()) {
      return;
    }
    const root = document.documentElement;
    if (
      !root.hasAttribute("fg-autohide-tabs") ||
      !root.hasAttribute("fg-tabs-revealed") ||
      root.hasAttribute("fg-tabs-interaction-pinned") ||
      tabStripIsMoving()
    ) {
      return;
    }
    const target = event.originalTarget || event.target;
    if (target?.ownerDocument && target.ownerDocument !== document) {
      return;
    }
    if (!Number.isFinite(tabsWidth)) {
      readTabsWidth();
    }
    const x = pointerX(event);
    const onRight = tabsOnTheRight();
    const past = onRight ? x < window.innerWidth - tabsWidth : x > tabsWidth;
    if (past) {
      setRevealed(false);
    }
  }

  // Screen coordinates are global, so they are the same no matter which
  // document produced the event. Stock sidebar panels are chrome pages and
  // report mousemove with panel relative clientX, which made the old edge
  // test fire at the strip. Normalize against the window origin instead.
  function pointerX(event) {
    const inner = window.mozInnerScreenX;
    if (typeof inner === "number" && Number.isFinite(event.screenX)) {
      return event.screenX - inner;
    }
    return event.clientX;
  }

  // The edge sensor is the only reveal trigger. It is a chrome element in the
  // outer 3px of the window, so events from an open sidebar panel cannot
  // reach it.
  function watchEdgeSensor() {
    if (isCompactWindow()) {
      return;
    }
    const sensor = document.getElementById("varanis-tabs-sensor");
    if (!sensor) {
      return;
    }
    sensor.addEventListener("mousemove", () => {
      const root = document.documentElement;
      if (
        isCompactWindow() ||
        !root.hasAttribute("fg-autohide-tabs") ||
        root.hasAttribute("fg-tabs-settling") ||
        inDomFullscreen()
      ) {
        return;
      }
      setRevealed(true);
    });
  }

  // Hiding the sidebar clears the reveal, so showing it again starts collapsed.
  function watchSidebarHidden() {
    const strip = document.getElementById("sidebar-container");
    if (!strip) {
      return;
    }
    new MutationObserver(() => {
      if (strip.hidden) {
        setRevealed(false);
      }
    }).observe(strip, { attributes: true, attributeFilter: ["hidden"] });
    new MutationObserver(() => {
      syncSidebarSide();
      setRevealed(false);
    }).observe(strip, {
      attributes: true,
      attributeFilter: ["sidebar-positionend"],
    });
  }

  // Entering the collapsed column expands it. The column is in layout at the
  // strip width, so the pointer can reach the icons directly, without an edge
  // sensor.
  function watchRevealEnter() {
    const tabs = document.getElementById("vertical-tabs-container");
    if (!tabs) {
      return;
    }
    tabs.addEventListener("mouseenter", () => {
      const root = document.documentElement;
      if (
        isCompactWindow() ||
        !root.hasAttribute("fg-autocollapse-tabs") ||
        root.hasAttribute("fg-tabs-settling") ||
        inDomFullscreen()
      ) {
        return;
      }
      clearTimeout(revealTimer);
      revealTimer = window.setTimeout(() => {
        if (
          tabs.matches(":hover") &&
          !root.hasAttribute("fg-tabs-settling")
        ) {
          setRevealed(true);
        }
      }, REVEAL_DELAY);
    });
  }

  // Leaving the column hides it. A content document does not report mousemove
  // to this window, so the edge sensor alone would leave the column open while
  // the pointer sits in the page or in an open panel.
  function watchRevealLeave() {
    const tabs = document.getElementById("vertical-tabs-container");
    if (tabs) {
      tabs.addEventListener("mouseleave", () => {
        clearTimeout(revealTimer);
        requestCollapse();
      });
    }
  }

  // Fullscreen changes the reveal rules. F11 keeps the tabs column available
  // through the auto-hide edge. A DOM fullscreen video hides it completely.
  function clearTabsReveal() {
    clearTimeout(revealTimer);
    clearTimeout(openTimer);
    clearTimeout(collapseTimer);
    clearTimeout(closeTimer);
    contextPinOwners.clear();
    interactionPinned = false;
    pointerHeld = false;
    draggingTabs = false;
    dragHover = false;
    pointerSerial++;
    const root = document.documentElement;
    root.removeAttribute("fg-tabs-context-pinned");
    root.removeAttribute("fg-tabs-interaction-pinned");
    root.removeAttribute("fg-tabs-reveal-pinned");
    root.removeAttribute("fg-tabs-revealed");
    root.removeAttribute("fg-tabs-open");
  }

  function watchFullscreen() {
    const root = document.documentElement;
    let last = inBrowserFullscreen();
    let settleTimer = 0;
    const update = () => {
      const browser = inBrowserFullscreen();
      if (browser !== last) {
        last = browser;
        // Snap the tabs column to its new width before the next frame. The
        // fullscreen layout and the collapsed layout use different widths, so
        // a normal transition showed the expanded column for a moment when F11
        // was released. Settling also blocks a reveal from the pointer that
        // happens to sit where the column reappears.
        root.setAttribute("fg-tabs-settling", "");
        clearTimeout(settleTimer);
        syncTabsMode();
        clearTabsReveal();
        root.getBoundingClientRect();
        settleTimer = window.setTimeout(() => {
          root.removeAttribute("fg-tabs-settling");
        }, 250);
      } else {
        syncTabsMode();
        clearTabsReveal();
      }
      if (typeof FullScreen === "undefined") {
        return;
      }
      if (inBrowserFullscreen()) {
        FullScreen.hideNavToolbox(true);
      } else if (!inDomFullscreen()) {
        FullScreen.showNavToolbox(false);
      }
    };
    new MutationObserver(update).observe(root, {
      attributes: true,
      attributeFilter: ["inDOMFullscreen", "inFullscreen"],
    });
    update();
  }

  // New tabs have no page to pin. The menu item is disabled and any pin from a
  // drag or another path is undone immediately.
  function emptyTab(tab) {
    const browser = tab?.linkedBrowser;
    const uri = browser?.currentURI;
    if (!uri) {
      return true;
    }
    // A page that is still loading can report about:blank as its current
    // URI. Leave that pin alone until the page settles.
    if (tab.hasAttribute("busy")) {
      return false;
    }
    const spec = uri.spec;
    return (
      spec === "about:newtab" ||
      spec === "about:home" ||
      spec === "about:blank" ||
      spec === "about:privatebrowsing"
    );
  }

  function watchPinnedTabs() {
    const gb = window.gBrowser;
    if (!gb?.tabContainer) {
      return;
    }
    // Restored pinned tabs are pinned before their page is loaded, so their
    // current URI can still be about:blank. Only guard pins after restore.
    SessionStore.promiseAllWindowsRestored.then(
      () => {
        tabsRestored = true;
      },
      () => {
        tabsRestored = true;
      }
    );
    gb.tabContainer.addEventListener("TabPinned", event => {
      if (!tabsRestored) {
        return;
      }
      const tab = event.target;
      if (emptyTab(tab)) {
        try {
          gb.unpinTab(tab);
        } catch (e) {}
      }
    });
  }

  // The collapsed strip shows one pinned column. Slide the grid to the
  // selected tab's column without changing its row or order.
  function syncPinnedColumn() {
    const pinned = document.getElementById("pinned-tabs-container");
    const gb = window.gBrowser;
    if (!pinned || !gb) {
      return;
    }
    let index = -1;
    let count = 0;
    for (const node of pinned.children) {
      if (node.localName !== "tab") {
        continue;
      }
      if (node === gb.selectedTab) {
        index = count;
        break;
      }
      count++;
    }
    const column =
      index >= 0 && pinnedColumns > 0 ? index % pinnedColumns : 0;
    const value = String(column);
    if (pinned.style.getPropertyValue("--fg-pinned-column") !== value) {
      pinned.style.setProperty("--fg-pinned-column", value);
    }
  }

  function watchPinnedColumn() {
    const gb = window.gBrowser;
    if (!gb?.tabContainer) {
      return;
    }
    pinnedColumns = parseInt(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--fg-pinned-columns"
      ),
      10
    );
    syncPinnedColumn();
    for (const type of ["TabSelect", "TabPinned", "TabUnpinned", "TabMove"]) {
      gb.tabContainer.addEventListener(type, syncPinnedColumn);
    }
  }

  // The sidebar menu on the tabs column background and the tab menu. Both
  // pin the column open while the menu is visible, so leaving the bar to use
  // the menu does not collapse it.
  function watchTabsContextMenu() {
    const container = document.getElementById("vertical-tabs-container");
    if (!container) {
      return;
    }

    const tabMenu = document.getElementById("tabContextMenu");
    const menuTab = () => {
      const node = tabMenu?.triggerNode;
      const tab = node?.closest?.("tab") || window.gBrowser?.selectedTab;
      return tab && container.contains(tab) ? tab : null;
    };

    if (tabMenu) {
      tabMenu.addEventListener("popupshowing", () => {
        if (menuTab() || container.matches(":hover")) {
          pinContextReveal(tabMenu);
        }
      });

      tabMenu.addEventListener("popupshown", () => {
        const tab = menuTab();
        const empty = !tab || emptyTab(tab);
        for (const id of ["context_pinTab", "context_pinSelectedTabs"]) {
          const item = document.getElementById(id);
          if (item) {
            item.disabled = empty;
          }
        }
      });

      tabMenu.addEventListener(
        "command",
        event => {
          const id = event.target?.id;
          if (id !== "context_pinTab" && id !== "context_pinSelectedTabs") {
            return;
          }
          const selected = window.gBrowser?.selectedTabs || [];
          const blocked =
            id === "context_pinTab"
              ? emptyTab(menuTab() || window.gBrowser?.selectedTab)
              : selected.some(emptyTab);
          if (blocked) {
            event.preventDefault();
            event.stopPropagation();
          }
        },
        true
      );

      tabMenu.addEventListener("popuphidden", () =>
        unpinContextReveal(tabMenu)
      );
    }

    const sidebarMenu = document.getElementById("sidebar-context-menu");
    container.addEventListener("contextmenu", event => {
      let node = event.explicitOriginalTarget || event.target;
      while (node && node !== container) {
        if (
          node.classList?.contains("tabbrowser-tab") ||
          node.id === "vertical-tabs-newtab-button" ||
          node.id === "tabs-newtab-button"
        ) {
          return;
        }
        node = node.parentNode;
      }
      const main = document.querySelector("sidebar-main");
      if (
        !main ||
        !sidebarMenu ||
        typeof main.updateSidebarContextMenuItems !== "function"
      ) {
        return;
      }
      event.preventDefault();
      main.updateSidebarContextMenuItems();
      pinContextReveal(sidebarMenu);
      sidebarMenu.addEventListener(
        "popuphidden",
        () => unpinContextReveal(sidebarMenu),
        { once: true }
      );
      sidebarMenu.openPopupAtScreen(event.screenX, event.screenY, true);
    });
  }

  syncTabsMode();
  syncTabsSide();
  readTabsWidth();
  Services.prefs.addObserver(AUTO_HIDE_PREF, syncTabsMode);
  Services.prefs.addObserver(AUTO_COLLAPSE_PREF, syncTabsMode);
  Services.prefs.addObserver(OPPOSITE_PREF, syncTabsSide);

  if (document.readyState === "complete") {
    start();
  } else {
    window.addEventListener("load", start, { once: true });
  }
})();
"""


SB_ANIM_JS = """
// Sidebar transitions animate widths, so the page reflows every frame. Stock
// pins elements and translates them, which slides and then jumps.
// Timing comes from window.__fgMotion, the same tokens the CSS uses.
(function () {
  const stockAnimateSidebarContainer =
    SidebarController._animateSidebarContainer;

  function snapshot(el) {
    return el.getBoundingClientRect().width;
  }

  // Holds the element in layout while it animates. Display is set even when it
  // is not hidden yet, because stock flips hidden right after calling us and
  // the toggle would otherwise drop it to display none for a frame.
  function hold(el) {
    el.style.display = "flex";
    el.style.minWidth = "0";
    el.style.maxWidth = "none";
    el.style.overflow = "clip";
    el.style.contain = "layout paint";
  }

  function release(el) {
    el.style.display = "";
    el.style.width = "";
    el.style.minWidth = "";
    el.style.maxWidth = "";
    el.style.overflow = "";
    el.style.contain = "";
  }

  // The panel content is held at its resting width so it is revealed, not
  // squashed. Splitter drags still reflow, this only runs during transitions.
  function holdContent(box, width) {
    if (!box) {
      return;
    }
    for (const el of box.children) {
      el.style.minInlineSize = `${width}px`;
    }
  }

  function releaseContent(box) {
    if (!box) {
      return;
    }
    for (const el of box.children) {
      el.style.minInlineSize = "";
      el.style.opacity = "";
    }
  }

  async function runTransition(ctrl) {
    const tabbox = document.getElementById("tabbrowser-tabbox");
    const tabs = document.getElementById("vertical-tabs-container");
    const elements = [ctrl.sidebarContainer, tabs, ctrl._box, ctrl._splitter].filter(
      Boolean
    );

    // These four carry the attribute stock CSS hangs its own transitions off.
    const marked = [
      ctrl.sidebarContainer,
      ctrl.sidebarMain,
      ctrl._box,
      tabbox,
    ];
    const mark = on => {
      for (const el of marked) {
        el?.toggleAttribute("sidebar-ongoing-animations", on);
      }
    };

    const clear = () => {
      elements.forEach(release);
      releaseContent(ctrl._box);
      releaseContent(tabs);
      mark(false);
    };

    // Read the visual truth first, while any running transition still applies.
    // A quick second toggle then starts from where the eye is, not from a
    // stylesheet value, so reversals do not jump.
    const from = elements.map(snapshot);

    // Whatever is still running is stale. Drop it now that its geometry
    // is captured.
    ctrl._ongoingAnimations.forEach(a => a.cancel());
    ctrl._ongoingAnimations = [];
    clear();

    // Freeze everything at its pre-toggle width. The content freezes with the
    // box, or it snaps by the splitter width on the first frame.
    for (let i = 0; i < elements.length; ++i) {
      hold(elements[i]);
      elements[i].style.width = `${from[i]}px`;
      if (elements[i] === ctrl._box) {
        holdContent(ctrl._box, from[i]);
      }
      if (elements[i] === tabs && tabs) {
        holdContent(tabs, from[i]);
      }
    }

    // One microtask lets stock's toggles land. The destination widths are CSS
    // driven, so a forced layout reads them with no need to wait on lit, and
    // the animation starts on the next frame instead of after the render.
    await Promise.resolve();

    // The pin has to come off before reading the destination. A hidden box
    // still measures at its old width, so from and to come out equal and
    // there is nothing to animate. No paint happens in between.
    elements.forEach(release);
    releaseContent(ctrl._box);
    releaseContent(tabs);
    const to = elements.map(snapshot);

    // Geometry is settled. From here a call is a new transition.
    ctrl._fgReading = false;

    // Nothing changes, so there is nothing to animate. Skip the markers too,
    // so a no-op call leaves no trace on the page.
    if (from.every((width, i) => width === to[i])) {
      return;
    }

    const motion = window.__fgMotion || {};
    const options = {
      duration: motion.duration ?? 180,
      easing: motion.easing ?? "ease",
      fill: "both",
    };

    const animations = [];
    for (let i = 0; i < elements.length; ++i) {
      if (from[i] === to[i]) {
        continue;
      }
      hold(elements[i]);
      if (elements[i] === ctrl._box) {
        holdContent(ctrl._box, Math.max(from[i], to[i]));
        // Fade the content with the box, so text is never cut mid-word at
        // full opacity. The border lives on the box itself and stays visible.
        // Start is read live, so a reversal mid-fade continues from there.
        const end = to[i] === 0 ? 0 : 1;
        for (const child of ctrl._box.children) {
          if (!child.getClientRects().length) {
            continue;
          }
          const start = parseFloat(getComputedStyle(child).opacity) || 0;
          if (start !== end) {
            animations.push(
              child.animate([{ opacity: start }, { opacity: end }], options)
            );
          }
        }
      }
      if (elements[i] === tabs && tabs) {
        holdContent(tabs, Math.max(from[i], to[i]));
        // No border to preserve here, so the column itself fades.
        const end = to[i] === 0 ? 0 : 1;
        const start = parseFloat(getComputedStyle(tabs).opacity) || 0;
        if (start !== end) {
          animations.push(
            tabs.animate([{ opacity: start }, { opacity: end }], options)
          );
        }
      }
      animations.push(
        elements[i].animate(
          [{ width: `${from[i]}px` }, { width: `${to[i]}px` }],
          options
        )
      );
    }
    ctrl._ongoingAnimations = animations;

    mark(true);

    await Promise.allSettled(animations.map(a => a.finished));

    if (ctrl._ongoingAnimations === animations) {
      ctrl._ongoingAnimations = [];
      clear();
    }
    // Release before cancel, so each element falls back to its stylesheet
    // width. A finished animation with fill both would otherwise pin the
    // value it stopped at.
    animations.forEach(a => a.cancel());
  }

  SidebarController._animateSidebarContainer = function () {
    // show() and hide() call back in during the same tick. Fold those calls
    // into the running transition and hand back the same promise.
    if (this._fgReading) {
      return this._fgDone || Promise.resolve();
    }
    // Expand on hover floats over the page without changing layout, so stock
    // still handles it.
    if (document.documentElement.hasAttribute("sidebar-expand-on-hover")) {
      return stockAnimateSidebarContainer.call(this);
    }

    this._fgReading = true;
    const done = runTransition(this);
    this._fgDone = done;
    const settle = () => {
      this._fgReading = false;
      if (this._fgDone === done) {
        this._fgDone = null;
      }
    };
    done.then(settle, settle);
    return done;
  };
})();
"""


# Website panels. Saved sites get a strip button and their own content browser
# next to the stock sidebar browser. The strip block is rendered by
# sidebar-main through window.VaranisWebPanels.
SB_WEBPANELS_JS = """
(function () {
  const ENABLED_PREF = "varanis.sidebar.webPanelsEnabled";
  const PANELS_PREF = "varanis.sidebar.webPanels";
  const MAX_PANELS = 8;
  const MAX_URL = 2048;
  const MAX_LABEL = 60;
  const MAX_ICON = 2048;
  const HEAD_LIMIT = 262144;
  const PANEL_PREFIX = "fg-panel-";
  const PANEL_ID_RE =
    /^fg-panel-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

  const icons = new Map();
  const triedIcons = new Set();
  const browsers = new Map();
  const audioPanels = new Set();
  const l10n = new Localization(["browser/sidebar.ftl"], true);
  let panels = [];
  let shownId = null;
  let contextId = null;
  let addTooltip = "";
  let wired = false;
  let navTimer = null;
  let hideTimer = null;
  let addAnchor = null;

  function controller() {
    return window.SidebarController;
  }

  function prefEnabled() {
    return Services.prefs.getBoolPref(ENABLED_PREF, false);
  }

  function message(id) {
    try {
      return l10n.formatValueSync(id) || "";
    } catch (e) {
      return "";
    }
  }

  function cleanLabel(raw) {
    return String(raw || "")
      .replace(/[\\u0000-\\u001f\\u007f]+/g, " ")
      .replace(/\\s+/g, " ")
      .trim()
      .slice(0, MAX_LABEL);
  }

  function hostLabel(url) {
    try {
      return new URL(url).hostname.replace(/^www\\./, "");
    } catch (e) {
      return url;
    }
  }

  // Accepts http and https only. A missing scheme is read as https.
  function normalize(raw) {
    let value = String(raw || "").trim();
    if (!value || value.length > MAX_URL) {
      return null;
    }
    if (!/^[a-z][a-z0-9+.-]*:/i.test(value)) {
      value = "https://" + value;
    }
    let url;
    try {
      url = new URL(value);
    } catch (e) {
      return null;
    }
    if (url.protocol !== "http:" && url.protocol !== "https:") {
      return null;
    }
    if (!url.hostname || url.username || url.password) {
      return null;
    }
    return { url: url.href, label: hostLabel(url.href) };
  }

  function readPanels() {
    let raw;
    try {
      raw = JSON.parse(Services.prefs.getStringPref(PANELS_PREF, "[]"));
    } catch (e) {
      return [];
    }
    if (!Array.isArray(raw)) {
      return [];
    }
    const list = [];
    const seen = new Set();
    const ids = new Set();
    for (const entry of raw) {
      const normalized = normalize(entry?.url);
      if (
        !normalized ||
        seen.has(normalized.url) ||
        list.length >= MAX_PANELS
      ) {
        continue;
      }
      seen.add(normalized.url);
      let id = entry.id;
      if (
        typeof id !== "string" ||
        !PANEL_ID_RE.test(id) ||
        ids.has(id)
      ) {
        id = PANEL_PREFIX + crypto.randomUUID();
      }
      ids.add(id);
      list.push({
        id,
        url: normalized.url,
        label: cleanLabel(entry.label) || normalized.label,
        icon: isIconUrl(entry.icon) ? entry.icon : "",
      });
    }
    return list;
  }

  function writePanels(list) {
    Services.prefs.setStringPref(PANELS_PREF, JSON.stringify(list));
  }

  function panelById(id) {
    return panels.find(panel => panel.id === id) || null;
  }

  function isIconUrl(value) {
    if (typeof value !== "string" || value.length > MAX_ICON) {
      return false;
    }
    return /^https?:\\/\\//i.test(value) || /^data:image\\//i.test(value);
  }

  function iconFor(panel) {
    return icons.get(panel.id) || panel.icon || `page-icon:${panel.url}`;
  }

  function actions() {
    return panels.map(panel => ({
      view: panel.id,
      tooltiptext: panel.label,
      iconUrl: iconFor(panel),
      attention: audioPanels.has(panel.id),
      webPanel: true,
    }));
  }

  // Rebuilds the controller entries from the pref. A panel that lost its
  // record, or the whole feature going off, closes the open panel.
  function applyPrefs() {
    const list = readPanels();
    const map = controller().sidebars;
    for (const [id, sidebar] of map) {
      if (sidebar.webPanel) {
        map.delete(id);
      }
    }
    panels = list;
    if (prefEnabled()) {
      for (const panel of panels) {
        map.set(panel.id, {
          webPanel: true,
          name: panel.id,
          label: panel.label,
          title: panel.label,
          url: "about:blank",
          iconUrl: iconFor(panel),
        });
      }
    }
    const current = controller().currentID;
    if (current && !map.has(current)) {
      controller().hide({ dismissPanel: true });
    }
    const keep = new Set(prefEnabled() ? panels.map(panel => panel.id) : []);
    for (const [id, browser] of browsers) {
      if (!keep.has(id)) {
        browser.remove();
        browsers.delete(id);
        audioPanels.delete(id);
      }
    }
    for (const id of icons.keys()) {
      if (!keep.has(id)) {
        icons.delete(id);
      }
    }
    for (const id of triedIcons) {
      if (!keep.has(id)) {
        triedIcons.delete(id);
      }
    }
    updateSidebarAudio();
    window.dispatchEvent(new CustomEvent("SidebarItemChanged"));
  }

  function updateSidebarAudio() {
    const button = document.getElementById("sidebar-button");
    if (button) {
      button.toggleAttribute("varanis-audio", audioPanels.size > 0);
    }
  }

  function setPanelAudio(id, on) {
    if (audioPanels.has(id) === on) {
      return;
    }
    if (on) {
      audioPanels.add(id);
    } else {
      audioPanels.delete(id);
    }
    updateSidebarAudio();
    window.dispatchEvent(new CustomEvent("SidebarItemChanged"));
  }

  function elements() {
    return {
      box: document.getElementById("sidebar-box"),
      header: document.getElementById("varanis-webpanel-header"),
      title: document.getElementById("varanis-webpanel-title"),
      back: document.getElementById("varanis-webpanel-back"),
      forward: document.getElementById("varanis-webpanel-forward"),
      reload: document.getElementById("varanis-webpanel-reload"),
      close: document.getElementById("varanis-webpanel-close"),
      stack: document.querySelector(".sidebar-browser-stack"),
      stock: document.getElementById("sidebar"),
    };
  }

  function activeBrowser() {
    return shownId ? browsers.get(shownId) || null : null;
  }

  // One content browser per panel, created on first open and kept loaded after
  // that. Closing the panel only hides it, so state, history and scroll stay.
  function browserFor(panel) {
    const existing = browsers.get(panel.id);
    if (existing) {
      return existing;
    }
    const stack = elements().stack;
    if (!stack) {
      return null;
    }
    const browser = document.createXULElement("browser");
    browser.className = "varanis-webpanel-browser";
    browser.setAttribute("type", "content");
    browser.setAttribute("remote", "true");
    browser.setAttribute("remoteType", "web");
    browser.setAttribute("maychangeremoteness", "true");
    browser.setAttribute("disablefullscreen", "true");
    browser.setAttribute("tooltip", "aHTMLTooltip");
    browser.setAttribute("context", "contentAreaContextMenu");
    browser.hidden = true;
    browser.addEventListener("load", onBrowserLoad, true);
    browser.addEventListener("pageshow", onBrowserLoad, true);
    browser.addEventListener("DOMAudioPlaybackStarted", () =>
      setPanelAudio(panel.id, true)
    );
    browser.addEventListener("DOMAudioPlaybackStopped", () =>
      setPanelAudio(panel.id, false)
    );
    stack.appendChild(browser);
    browsers.set(panel.id, browser);
    return browser;
  }

  function updateNav() {
    const el = elements();
    const browser = activeBrowser();
    if (!browser) {
      return;
    }
    let back = false;
    let forward = false;
    try {
      back = !!browser.canGoBack;
      forward = !!browser.canGoForward;
    } catch (e) {
      // No history yet.
    }
    if (el.back.disabled !== !back) {
      el.back.disabled = !back;
    }
    if (el.forward.disabled !== !forward) {
      el.forward.disabled = !forward;
    }
  }

  // A non tab content browser does not report load or progress to this
  // window, so the nav state is sampled while a panel is visible. Two
  // property reads, no layout.
  function startNavTimer() {
    if (navTimer) {
      return;
    }
    navTimer = setInterval(updateNav, 500);
  }

  function stopNavTimer() {
    if (navTimer) {
      clearInterval(navTimer);
      navTimer = null;
    }
  }

  function imageLoads(url) {
    return new Promise(resolve => {
      const img = new Image();
      const timer = setTimeout(() => resolve(false), 5000);
      img.onload = () => {
        clearTimeout(timer);
        resolve(img.naturalWidth > 0);
      };
      img.onerror = () => {
        clearTimeout(timer);
        resolve(false);
      };
      img.src = url;
    });
  }

  async function readHead(response, limit) {
    if (!response.body) {
      return (await response.text()).slice(0, limit);
    }
    const reader = response.body.getReader();
    const chunks = [];
    let size = 0;
    while (size < limit) {
      const { done, value } = await reader.read();
      if (done) {
        break;
      }
      chunks.push(value);
      size += value.length;
    }
    reader.cancel().catch(() => {});
    const all = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) {
      all.set(chunk, offset);
      offset += chunk.length;
    }
    return new TextDecoder().decode(all);
  }

  function storeIcon(id, icon) {
    icons.set(id, icon);
    const list = readPanels();
    const record = list.find(panel => panel.id === id);
    if (record) {
      record.icon = icon;
      writePanels(list);
    }
    const sidebar = controller().sidebars.get(id);
    if (sidebar) {
      sidebar.iconUrl = icon;
    }
    window.dispatchEvent(new CustomEvent("SidebarItemChanged"));
  }

  // The sidebar browser is not a tab, so the page favicon never reaches
  // Places. Read the page head, then probe the declared icons and
  // /favicon.ico. The first one that loads is kept with the record.
  async function discoverIcon(panel) {
    const id = panel.id;
    if (triedIcons.has(id) || icons.has(id) || panel.icon) {
      return;
    }
    triedIcons.add(id);
    const candidates = [];
    try {
      const response = await fetch(panel.url, {
        credentials: "omit",
        referrerPolicy: "no-referrer",
        redirect: "follow",
      });
      if (response.ok) {
        const html = await readHead(response, HEAD_LIMIT);
        for (const tag of html.match(/<link\\b[^>]*>/gi) || []) {
          if (!/\\brel\\s*=\\s*["']?[^"'>]*icon/i.test(tag)) {
            continue;
          }
          const href =
            tag.match(/\\bhref\\s*=\\s*["']([^"']+)["']/i)?.[1] ||
            tag.match(/\\bhref\\s*=\\s*([^\\s>]+)/i)?.[1];
          if (!href) {
            continue;
          }
          try {
            const absolute = new URL(href, panel.url);
            if (isIconUrl(absolute.href)) {
              candidates.push(absolute.href);
            }
          } catch (e) {
            // Skip a bad href.
          }
          if (candidates.length >= 3) {
            break;
          }
        }
      }
    } catch (e) {
      // Offline or blocked. The default icon stays.
    }
    try {
      candidates.push(new URL("/favicon.ico", panel.url).href);
    } catch (e) {
      return;
    }
    for (const candidate of candidates.slice(0, 4)) {
      if (!isIconUrl(candidate)) {
        continue;
      }
      if (await imageLoads(candidate)) {
        if (panelById(id)) {
          storeIcon(id, candidate);
        }
        return;
      }
    }
  }

  function showPanelChrome(panel) {
    const el = elements();
    shownId = panel.id;
    el.header.hidden = false;
    el.stock.hidden = true;
    for (const [id, browser] of browsers) {
      browser.hidden = id !== panel.id;
    }
    const browser = browserFor(panel);
    if (browser) {
      browser.hidden = false;
      if (browser.getAttribute("src") !== panel.url) {
        browser.setAttribute("src", panel.url);
      }
    }
    el.title.textContent = panel.label;
    el.title.setAttribute("tooltiptext", panel.label);
    updateNav();
    startNavTimer();
    discoverIcon(panel);
  }

  function swapToStock() {
    const el = elements();
    for (const browser of browsers.values()) {
      browser.hidden = true;
    }
    if (el.header) {
      el.header.hidden = true;
    }
    if (el.stock) {
      el.stock.hidden = false;
    }
  }

  function cancelDeferredSwap() {
    if (hideTimer) {
      clearTimeout(hideTimer);
      hideTimer = null;
    }
  }

  // Keep the web panel on screen until the box has finished closing, then show
  // the stock browser. Swapping at the start of the transition flashes the old
  // panel while the box is still shrinking.
  function hidePanelChrome(defer) {
    shownId = null;
    stopNavTimer();
    const box = elements().box;
    if (!defer || !box || box.hidden) {
      cancelDeferredSwap();
      swapToStock();
      return;
    }
    if (hideTimer) {
      return;
    }
    const motion = window.__fgMotion || {};
    hideTimer = setTimeout(() => {
      hideTimer = null;
      if (!shownId && elements().box?.hidden) {
        swapToStock();
      }
    }, (motion.duration ?? 180) + 40);
  }

  function onSidebarShow(event) {
    cancelDeferredSwap();
    const id = event.detail?.viewId;
    const panel = prefEnabled() && id ? panelById(id) : null;
    if (panel) {
      showPanelChrome(panel);
    } else {
      hidePanelChrome(false);
    }
  }

  function onBrowserLoad(event) {
    if (!shownId || event.target !== activeBrowser()) {
      return;
    }
    updateNav();
  }

  function addElements() {
    return {
      panel: document.getElementById("varanis-webpanel-add-popup"),
      url: document.getElementById("varanis-webpanel-url"),
      name: document.getElementById("varanis-webpanel-name"),
      error: document.getElementById("varanis-webpanel-error"),
      ok: document.getElementById("varanis-webpanel-ok"),
      cancel: document.getElementById("varanis-webpanel-cancel"),
    };
  }

  function showError(id) {
    const el = addElements();
    el.error.textContent = message(id);
    el.error.hidden = false;
  }

  function closeAdd() {
    const el = addElements();
    if (!el.panel) {
      return;
    }
    // Drop focus before hiding. Otherwise focus returns to the add button and
    // the Enter keyup can activate it again, which reopens this popup.
    const active = document.activeElement;
    if (active && el.panel.contains(active)) {
      active.blur();
    }
    if (el.panel.state !== "closed") {
      el.panel.hidePopup();
    }
  }

  // The plus button tooltip would sit over the popup. Drop it while the popup
  // is open and put it back after.
  function clearAnchorTooltip(anchor) {
    addAnchor = anchor;
    const inner = anchor.shadowRoot?.querySelector("#main-button");
    if (inner) {
      inner.removeAttribute("title");
    }
    for (const tip of document.querySelectorAll("tooltip")) {
      if (tip.state && tip.state !== "closed") {
        tip.hidePopup();
      }
    }
  }

  function restoreAnchorTooltip() {
    const inner = addAnchor?.shadowRoot?.querySelector("#main-button");
    if (inner && addTooltip) {
      inner.setAttribute("title", addTooltip);
    }
    addAnchor = null;
  }

  // The current page, when it is a normal web page. Used to prefill the add
  // form, so adding the site the user is on takes one click.
  function currentPageUrl() {
    const uri = window.gBrowser?.currentURI;
    if (!uri || (!uri.schemeIs("http") && !uri.schemeIs("https"))) {
      return "";
    }
    return uri.spec;
  }

  function openAdd(anchor) {
    const el = addElements();
    if (!el.panel || !anchor) {
      return;
    }
    if (el.panel.state === "open" || el.panel.state === "showing") {
      el.url.focus();
      return;
    }
    el.url.value = currentPageUrl();
    el.name.value = "";
    el.error.hidden = true;
    el.error.textContent = "";
    const start = controller()._positionStart;
    el.panel.hidden = false;
    clearAnchorTooltip(anchor);
    el.panel.openPopup(
      anchor,
      start ? "rightcenter leftcenter" : "leftcenter rightcenter",
      start ? 8 : -8,
      0
    );
    el.panel.addEventListener(
      "popupshown",
      () => {
        el.url.focus();
        if (el.url.value) {
          el.url.select();
        }
      },
      { once: true }
    );
  }

  function submitAdd() {
    const el = addElements();
    const normalized = normalize(el.url.value);
    if (!normalized) {
      showError("varanis-webpanel-error-invalid");
      return;
    }
    const list = readPanels();
    const existing = list.find(panel => panel.url === normalized.url);
    if (existing) {
      closeAdd();
      controller().show(existing.id);
      return;
    }
    if (list.length >= MAX_PANELS) {
      showError("varanis-webpanel-error-limit");
      return;
    }
    const panel = {
      id: PANEL_PREFIX + crypto.randomUUID(),
      url: normalized.url,
      label: cleanLabel(el.name.value) || normalized.label,
      icon: "",
    };
    writePanels([...list, panel]);
    applyPrefs();
    closeAdd();
    controller().show(panel.id);
  }

  function onContextMenu(event) {
    const button = event.target?.closest?.("moz-button[view]");
    if (!button) {
      return;
    }
    const id = button.getAttribute("view");
    if (!panels.some(panel => panel.id === id)) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    contextId = id;
    const reload = document.getElementById("varanis-webpanel-menu-reload");
    reload.disabled = !(controller().isOpen && controller().currentID === id);
    document
      .getElementById("varanis-webpanel-menu")
      .openPopupAtScreen(event.screenX, event.screenY, true);
  }

  function reloadPanel() {
    if (!contextId) {
      return;
    }
    if (controller().isOpen && controller().currentID === contextId) {
      activeBrowser()?.reload();
    } else {
      controller().show(contextId);
    }
  }

  function openPanelTab() {
    const panel = contextId ? panelById(contextId) : null;
    if (!panel) {
      return;
    }
    if (typeof window.openTrustedLinkIn === "function") {
      window.openTrustedLinkIn(panel.url, "tab");
    } else {
      const principal = Services.scriptSecurityManager.getSystemPrincipal();
      window.gBrowser.addTab(panel.url, { triggeringPrincipal: principal });
    }
  }

  function removePanel() {
    if (!contextId) {
      return;
    }
    const id = contextId;
    contextId = null;
    writePanels(readPanels().filter(panel => panel.id !== id));
    applyPrefs();
  }

  function wire() {
    if (wired) {
      return true;
    }
    const el = elements();
    if (!el.box || !el.header || !el.stock || !el.stack) {
      return false;
    }
    el.box.addEventListener("sidebar-show", onSidebarShow);
    el.box.addEventListener("sidebar-hide", () => hidePanelChrome(true));
    el.back.addEventListener("command", () => activeBrowser()?.goBack());
    el.forward.addEventListener("command", () => activeBrowser()?.goForward());
    el.reload.addEventListener("command", () => activeBrowser()?.reload());
    el.close.addEventListener("command", () => controller().hide());

    const add = addElements();
    add.ok.addEventListener("command", submitAdd);
    add.cancel.addEventListener("command", closeAdd);
    add.panel.addEventListener("popuphidden", () => {
      add.panel.hidden = true;
      restoreAnchorTooltip();
    });
    add.url.addEventListener("keydown", event => {
      if (event.key === "Enter") {
        event.preventDefault();
        event.stopPropagation();
        submitAdd();
      }
    });
    add.name.addEventListener("keydown", event => {
      if (event.key === "Enter") {
        event.preventDefault();
        event.stopPropagation();
        submitAdd();
      }
    });

    document
      .getElementById("varanis-webpanel-menu-reload")
      .addEventListener("command", reloadPanel);
    document
      .getElementById("varanis-webpanel-menu-open-tab")
      .addEventListener("command", openPanelTab);
    document
      .getElementById("varanis-webpanel-menu-remove")
      .addEventListener("command", removePanel);

    Services.prefs.addObserver(ENABLED_PREF, applyPrefs);
    Services.prefs.addObserver(PANELS_PREF, applyPrefs);
    window.addEventListener("unload", () => {
      Services.prefs.removeObserver(ENABLED_PREF, applyPrefs);
      Services.prefs.removeObserver(PANELS_PREF, applyPrefs);
    });
    wired = true;
    return true;
  }

  function quickToggle(url, label) {
    const normalized = normalize(url);
    if (!normalized) {
      return null;
    }
    const list = readPanels();
    const existing = list.findIndex(panel => panel.url === normalized.url);
    if (existing >= 0) {
      writePanels(list.filter((_, index) => index !== existing));
      applyPrefs();
      return false;
    }
    if (list.length >= MAX_PANELS) {
      return null;
    }
    writePanels([
      ...list,
      {
        id: PANEL_PREFIX + crypto.randomUUID(),
        url: normalized.url,
        label: cleanLabel(label) || normalized.label,
        icon: "",
      },
    ]);
    applyPrefs();
    return true;
  }

  function quickUrls() {
    return readPanels().map(panel => panel.url);
  }

  window.VaranisWebPanels = {
    get enabled() {
      return prefEnabled();
    },
    get actions() {
      return actions();
    },
    get addTooltip() {
      return addTooltip;
    },
    openAdd,
    onContextMenu,
    quickToggle,
    quickUrls,
  };

  function start() {
    panels = readPanels();
    addTooltip = message("varanis-webpanel-add-tooltip");
    if (!wire()) {
      window.addEventListener(
        "load",
        () => {
          wire();
          applyPrefs();
        },
        { once: true }
      );
    }
    applyPrefs();
  }

  if (window.SidebarController?.promiseInitialized) {
    window.SidebarController.promiseInitialized.then(start, start);
  } else {
    window.addEventListener("load", start, { once: true });
  }
})();
"""


# Workspaces. One switcher in the tab bar, tabs of the inactive workspaces are
# hidden with the native tab hiding API, membership is kept per tab with
# SessionStore custom values so it survives a restart.
SB_WORKSPACES_JS = """
(function () {
  const ENABLED_PREF = "varanis.workspaces.enabled";
  const SCROLL_PREF = "varanis.workspaces.scrollSwitch";
  const LIST_PREF = "varanis.workspaces.list";
  const DISCARD_PREF = "varanis.workspaces.discardHidden";
  const DISCARD_DELAY_PREF = "varanis.workspaces.discardDelaySec";
  const VERTICAL_TABS_PREF = "sidebar.verticalTabs";
  const TAB_VALUE = "varanis.workspace";
  const LEGACY_TAB_VALUE = "firegila.workspace";
  const HIDDEN_SOURCE = "varanis-workspace";
  const MAX_WORKSPACES = 12;
  const MAX_NAME = 24;
  const SCROLL_DELAY = 160;
  const COLLAPSE_SETTLE_DELAY = 40;
  const MENU_MIN_WIDTH = 200;
  const MENU_MAX_WIDTH = 260;
  const DEFAULT_DISCARD_DELAY = 60;

  const { SessionStore } = ChromeUtils.importESModule(
    "resource:///modules/sessionstore/SessionStore.sys.mjs"
  );
  const l10n = new Localization(["browser/sidebar.ftl"], true);

  let workspaces = [];
  let activeId = null;
  let nameMode = "new";
  let lastScroll = 0;
  let started = false;
  let restoreComplete = false;
  let reconcileTimer = 0;
  let discardTimer = 0;
  const revealPinOwners = new Set();
  const lastTab = new Map();

  function tabsBrowser() {
    return window.gBrowser;
  }

  // Keep the tabs column expanded while one of its popups is open. The
  // pointer leaves the column to use the menu, so without this the column
  // collapses and the next popup anchors to a moved button. Pins are owned
  // by popup element, so a repeated pin of the same popup counts once.
  function pruneRevealPins() {
    for (const owner of revealPinOwners) {
      if (!owner.isConnected || owner.state === "closed") {
        revealPinOwners.delete(owner);
      }
    }
    if (!revealPinOwners.size) {
      document.documentElement.removeAttribute("fg-tabs-reveal-pinned");
    }
  }

  function pinReveal(owner) {
    if (!Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false)) {
      return;
    }
    pruneRevealPins();
    if (owner) {
      revealPinOwners.add(owner);
    }
    const root = document.documentElement;
    root.setAttribute("fg-tabs-reveal-pinned", "");
    root.setAttribute("fg-tabs-revealed", "");
    root.setAttribute("fg-tabs-open", "");
    // Flush the snapped layout before a popup reads the anchor box.
    const button = document.getElementById("varanis-workspaces");
    if (button) {
      button.getBoundingClientRect();
    }
  }

  function unpinReveal(owner) {
    if (owner) {
      revealPinOwners.delete(owner);
    }
    pruneRevealPins();
    if (revealPinOwners.size) {
      return;
    }
    const root = document.documentElement;
    root.removeAttribute("fg-tabs-reveal-pinned");
    window.setTimeout(() => {
      const tabs = document.getElementById("vertical-tabs-container");
      if (tabs && tabs.matches(":hover")) {
        return;
      }
      if (
        root.hasAttribute("fg-tabs-context-pinned") ||
        root.hasAttribute("fg-tabs-interaction-pinned")
      ) {
        return;
      }
      const strip = document.getElementById("tabbrowser-tabs");
      if (strip && strip.hasAttribute("movingtab")) {
        return;
      }
      root.removeAttribute("fg-tabs-revealed");
      // Hold the open state through the collapse motion, as the main
      // reveal path does. Inner layout switches at the strip width.
      const motion = window.VaranisTabsMotion?.duration?.() ?? 0;
      window.setTimeout(() => {
        if (!root.hasAttribute("fg-tabs-revealed")) {
          root.removeAttribute("fg-tabs-open");
        }
      }, motion);
    }, COLLAPSE_SETTLE_DELAY);
  }

  // Use the resting width, not the animating one. In vertical tabs the
  // button is the column width minus its fixed inline margins.
  function workspaceMenuWidth(button) {
    const vertical = Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false);
    let width = Math.round(button.getBoundingClientRect().width);
    if (vertical) {
      const rootStyle = getComputedStyle(document.documentElement);
      const tabsWidth = parseFloat(
        rootStyle.getPropertyValue("--fg-tabs-width")
      );
      const margin = parseFloat(
        rootStyle.getPropertyValue("--fg-tabs-margin")
      );
      width = Math.round(tabsWidth - 2 * margin);
    }
    return Math.max(MENU_MIN_WIDTH, Math.min(MENU_MAX_WIDTH, width));
  }

  function message(id, args) {
    try {
      const value = args
        ? l10n.formatValueSync(id, args)
        : l10n.formatValueSync(id);
      return value || "";
    } catch (e) {
      return "";
    }
  }

  function cleanName(raw) {
    return String(raw || "")
      .replace(/[\\u0000-\\u001f\\u007f]+/g, " ")
      .replace(/\\s+/g, " ")
      .trim()
      .slice(0, MAX_NAME);
  }

  function readList() {
    let raw;
    try {
      raw = JSON.parse(Services.prefs.getStringPref(LIST_PREF, "[]"));
    } catch (e) {
      raw = [];
    }
    const list = [];
    const ids = new Set();
    const names = new Set();
    for (const entry of Array.isArray(raw) ? raw : []) {
      const name = cleanName(entry?.name);
      if (!name || names.has(name.toLowerCase())) {
        continue;
      }
      let id = entry?.id;
      if (
        typeof id !== "string" ||
        !/^ws-[a-z0-9-]+$/.test(id) ||
        ids.has(id)
      ) {
        id = "ws-" + crypto.randomUUID();
      }
      ids.add(id);
      names.add(name.toLowerCase());
      list.push({ id, name });
      if (list.length >= MAX_WORKSPACES) {
        break;
      }
    }
    if (!list.length) {
      list.push({ id: "ws-default", name: "Default" });
    }
    return list;
  }

  function writeList(list) {
    Services.prefs.setStringPref(LIST_PREF, JSON.stringify(list));
  }

  function enabled() {
    return Services.prefs.getBoolPref(ENABLED_PREF, true);
  }

  function workspace(id) {
    return workspaces.find(item => item.id === id) || null;
  }

  function active() {
    return workspace(activeId) || workspaces[0] || null;
  }

  function assignTab(tab, id) {
    if (!tab || !workspace(id)) {
      return;
    }
    tab.setAttribute(TAB_VALUE, id);
    SessionStore.setCustomTabValue(tab, TAB_VALUE, id);
  }

  function rawTabWorkspace(tab) {
    if (!tab) {
      return "";
    }
    for (const name of [TAB_VALUE, LEGACY_TAB_VALUE]) {
      const id = tab.getAttribute(name);
      if (workspace(id)) {
        if (name !== TAB_VALUE) {
          assignTab(tab, id);
        }
        return id;
      }
      const saved = SessionStore.getCustomTabValue(tab, name);
      if (workspace(saved)) {
        assignTab(tab, saved);
        return saved;
      }
    }
    return "";
  }

  function tabWorkspace(tab) {
    return rawTabWorkspace(tab);
  }

  function groupWorkspace(group) {
    for (const tab of group?.tabs || []) {
      const id = rawTabWorkspace(tab);
      if (workspace(id)) {
        return id;
      }
    }
    return "";
  }

  function assignGroup(group, id) {
    for (const tab of group?.tabs || []) {
      if (rawTabWorkspace(tab) !== id) {
        assignTab(tab, id);
      }
    }
  }

  function claimUnknown() {
    if (!activeId) {
      return;
    }
    for (const tab of tabsBrowser().tabs) {
      if (tab.closing) {
        continue;
      }
      if (!rawTabWorkspace(tab)) {
        assignTab(tab, activeId);
      }
    }
  }

  function tabsIn(id) {
    return Array.from(tabsBrowser().tabs).filter(
      tab => !tab.closing && rawTabWorkspace(tab) === id
    );
  }

  function hiddenByOther(tab) {
    const hiddenBy = SessionStore.getCustomTabValue(tab, "hiddenBy");
    return !!hiddenBy && hiddenBy !== HIDDEN_SOURCE;
  }

  function canShow(tab) {
    return !hiddenByOther(tab) && !tab.group?.collapsed;
  }

  function canHide(tab) {
    return (
      !tab.closing &&
      !tab.pinned &&
      !tab.selected &&
      !tab.group?.collapsed &&
      !hiddenByOther(tab)
    );
  }

  function hideOthers(id) {
    const gb = tabsBrowser();
    for (const tab of gb.tabs) {
      if (tab.closing || tab.hidden) {
        continue;
      }
      if (rawTabWorkspace(tab) === id) {
        continue;
      }
      if (!canHide(tab)) {
        continue;
      }
      gb.hideTab(tab, HIDDEN_SOURCE);
    }
    syncGroups();
  }

  // Native group labels are separate elements in the tab strip. Hide the ones
  // that belong to an inactive workspace, or they would float above the tabs
  // of the active one.
  function syncGroups() {
    for (const group of document.querySelectorAll("tab-group")) {
      const id = groupWorkspace(group);
      const show = !enabled() || !id || id === activeId;
      group.style.display = show ? "" : "none";
    }
  }

  // Run one pass over the restored tabs and groups. Tab hiding and group
  // state arrive in a few asynchronous steps, so the same pass runs once the
  // restore settles and again on every tab or group change.
  function reconcile() {
    if (!started || !restoreComplete) {
      return;
    }
    if (!enabled() || !activeId) {
      syncGroups();
      syncUI();
      return;
    }
    if (!workspace(activeId)) {
      activeId = workspaces[0].id;
    }
    const gb = tabsBrowser();
    for (const tab of gb.tabs) {
      if (tab.closing) {
        continue;
      }
      if (!rawTabWorkspace(tab)) {
        assignTab(tab, activeId);
      }
    }
    // A group belongs to one workspace. An existing group keeps its
    // workspace, and every tab that joins it follows. A new group takes the
    // workspace of its selected tab, or of its first tab.
    for (const group of document.querySelectorAll("tab-group")) {
      let id = groupWorkspace(group);
      if (!workspace(id) && group.tabs.includes(gb.selectedTab)) {
        id = rawTabWorkspace(gb.selectedTab);
      }
      if (!workspace(id)) {
        id = activeId;
      }
      assignGroup(group, id);
    }
    const selected = gb.selectedTab;
    const selectedId = rawTabWorkspace(selected);
    if (workspace(selectedId) && !selected?.pinned) {
      activeId = selectedId;
    }
    for (const tab of gb.tabs) {
      if (tab.closing) {
        continue;
      }
      if (rawTabWorkspace(tab) === activeId) {
        if (tab.hidden && canShow(tab)) {
          gb.showTab(tab);
        }
      } else if (canHide(tab)) {
        gb.hideTab(tab, HIDDEN_SOURCE);
      }
    }
    syncGroups();
    syncUI();
  }

  function queueReconcile() {
    if (!restoreComplete || reconcileTimer) {
      return;
    }
    reconcileTimer = window.setTimeout(() => {
      reconcileTimer = 0;
      reconcile();
    }, 0);
  }

  function rememberLast() {
    const tab = tabsBrowser().selectedTab;
    const id = tab ? rawTabWorkspace(tab) : "";
    if (workspace(id)) {
      lastTab.set(id, tab);
    }
  }

  // Inactive workspaces keep their pages alive until the user comes back.
  // Discard those pages after a grace period so a large set of hidden tabs
  // stops using memory and CPU. SessionStore keeps the tab state, so a
  // discarded tab reloads when selected. Audible and pinned tabs stay live.
  function discardHiddenTabs() {
    if (!Services.prefs.getBoolPref(DISCARD_PREF, true)) {
      return;
    }
    const gb = tabsBrowser();
    for (const tab of gb.tabs) {
      if (tab.closing || !tab.hidden || tab.pinned || tab.selected) {
        continue;
      }
      if (hiddenByOther(tab) || tabHasAudio(tab)) {
        continue;
      }
      if (tab.hasAttribute("busy")) {
        continue;
      }
      if (rawTabWorkspace(tab) === activeId) {
        continue;
      }
      try {
        gb.discardBrowser(tab, true);
      } catch (e) {}
    }
  }

  function scheduleDiscard() {
    clearTimeout(discardTimer);
    if (!Services.prefs.getBoolPref(DISCARD_PREF, true)) {
      return;
    }
    const seconds = Services.prefs.getIntPref(
      DISCARD_DELAY_PREF,
      DEFAULT_DISCARD_DELAY
    );
    discardTimer = window.setTimeout(
      discardHiddenTabs,
      Math.max(0, seconds) * 1000
    );
  }

  function switchTo(id) {
    if (!enabled() || !workspace(id) || id === activeId) {
      syncUI();
      return;
    }
    const gb = tabsBrowser();
    if (restoreComplete) {
      claimUnknown();
    }
    activeId = id;
    const tabs = tabsIn(id);
    for (const tab of tabs) {
      if (tab.hidden && canShow(tab)) {
        gb.showTab(tab);
      }
    }
    const remembered = lastTab.get(id);
    const visible = tabs.filter(tab => canShow(tab));
    if (!tabs.length) {
      const fresh = gb.addTab("about:newtab", {
        triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal(),
      });
      assignTab(fresh, id);
      visible.push(fresh);
    }
    const pick =
      (remembered && !remembered.closing && visible.includes(remembered)
        ? remembered
        : null) ||
      visible[0] ||
      tabs[0];
    if (pick) {
      gb.selectedTab = pick;
    }
    hideOthers(id);
    scheduleDiscard();
    rememberLast();
    queueReconcile();
    syncUI();
  }

  function tabHasAudio(tab) {
    return tab.hasAttribute("soundplaying") && !tab.hasAttribute("muted");
  }

  function workspaceHasAudio(id) {
    return Array.from(tabsBrowser().tabs).some(
      tab => !tab.closing && tabWorkspace(tab) === id && tabHasAudio(tab)
    );
  }

  function otherWorkspaceAudio() {
    return workspaces.some(
      item => item.id !== activeId && workspaceHasAudio(item.id)
    );
  }

  function syncUI() {
    const button = document.getElementById("varanis-workspaces");
    const current = active();
    if (!button || !current) {
      return;
    }
    button.hidden = !enabled();
    button.setAttribute("label", current.name);
    button.setAttribute("tooltiptext", current.name);
    button.toggleAttribute("varanis-audio", otherWorkspaceAudio());
  }

  function buildMenu() {
    const menu = document.getElementById("varanis-workspace-menu");
    const separator = document.getElementById("varanis-workspace-separator");
    if (!menu || !separator) {
      return;
    }
    for (const node of menu.querySelectorAll(".varanis-workspace-item")) {
      node.remove();
    }
    for (const item of workspaces) {
      const menuitem = document.createXULElement("menuitem");
      menuitem.className = "varanis-workspace-item";
      menuitem.setAttribute("type", "radio");
      menuitem.setAttribute("name", "varanis-workspace");
      menuitem.setAttribute("label", item.name);
      menuitem.setAttribute("value", item.id);
      menuitem.toggleAttribute(
        "varanis-audio",
        workspaceHasAudio(item.id)
      );
      menuitem.checked = item.id === activeId;
      // The property does not reflect to the attribute here, and the menu CSS
      // selects on the attribute, so set both.
      menuitem.toggleAttribute("checked", item.id === activeId);
      menuitem.addEventListener("command", () => switchTo(item.id));
      menu.insertBefore(menuitem, separator);
    }
    const remove = document.getElementById("varanis-workspace-delete");
    if (remove) {
      remove.disabled = workspaces.length <= 1;
    }
  }

  function placeSwitcher() {
    const button = document.getElementById("varanis-workspaces");
    if (!button) {
      return;
    }
    const vertical = Services.prefs.getBoolPref(VERTICAL_TABS_PREF, false);
    if (vertical) {
      const container = document.getElementById("vertical-tabs-container");
      const tabs = document.getElementById("vertical-tabs");
      if (container && button.parentNode !== container) {
        container.insertBefore(button, tabs || container.firstChild);
      }
    } else {
      const items = document.querySelector("#TabsToolbar .toolbar-items");
      const target = document.getElementById("TabsToolbar-customization-target");
      if (items && button.parentNode !== items) {
        items.insertBefore(button, target || items.firstChild);
      }
    }
  }

  function nameElements() {
    return {
      panel: document.getElementById("varanis-workspace-name-popup"),
      heading: document.getElementById("varanis-workspace-name-heading"),
      input: document.getElementById("varanis-workspace-name-input"),
      error: document.getElementById("varanis-workspace-name-error"),
      cancel: document.getElementById("varanis-workspace-name-cancel"),
      ok: document.getElementById("varanis-workspace-name-ok"),
    };
  }

  function confirmElements() {
    return {
      panel: document.getElementById("varanis-workspace-confirm-popup"),
      text: document.getElementById("varanis-workspace-confirm-text"),
      cancel: document.getElementById("varanis-workspace-confirm-cancel"),
      ok: document.getElementById("varanis-workspace-confirm-ok"),
    };
  }

  function showNameError(id) {
    const el = nameElements();
    el.error.textContent = message(id);
    el.error.hidden = false;
  }

  function openNamePanel(mode) {
    nameMode = mode;
    const el = nameElements();
    const current = active();
    el.heading.textContent = message(
      mode === "new"
        ? "varanis-workspace-new-heading"
        : "varanis-workspace-rename-heading"
    );
    el.input.value = mode === "rename" && current ? current.name : "";
    el.error.hidden = true;
    el.error.textContent = "";
    el.panel.hidden = false;
    pinReveal(el.panel);
    el.panel.addEventListener(
      "popuphidden",
      () => unpinReveal(el.panel),
      { once: true }
    );
    el.panel.openPopup(
      document.getElementById("varanis-workspaces"),
      "bottomleft topleft",
      0,
      4
    );
    el.panel.addEventListener(
      "popupshown",
      () => {
        el.input.focus();
        el.input.select();
      },
      { once: true }
    );
  }

  function closeNamePanel() {
    const el = nameElements();
    if (el.panel && el.panel.state !== "closed") {
      el.panel.hidePopup();
    }
  }

  function saveName() {
    const el = nameElements();
    const value = cleanName(el.input.value);
    if (!value) {
      showNameError("varanis-workspace-name-empty");
      return;
    }
    const current = active();
    const keepId = nameMode === "rename" && current ? current.id : null;
    if (
      workspaces.some(
        item => item.id !== keepId && item.name.toLowerCase() === value.toLowerCase()
      )
    ) {
      showNameError("varanis-workspace-name-taken");
      return;
    }
    if (nameMode === "new") {
      if (workspaces.length >= MAX_WORKSPACES) {
        showNameError("varanis-workspace-limit");
        return;
      }
      const item = { id: "ws-" + crypto.randomUUID(), name: value };
      workspaces.push(item);
      writeList(workspaces);
      closeNamePanel();
      switchTo(item.id);
      return;
    }
    if (current) {
      current.name = value;
      writeList(workspaces);
      closeNamePanel();
      syncUI();
    }
  }

  function openDeletePanel() {
    const current = active();
    if (!current || workspaces.length <= 1) {
      return;
    }
    const el = confirmElements();
    el.text.textContent = message("varanis-workspace-delete-text", {
      name: current.name,
      count: tabsIn(current.id).length,
    });
    el.panel.hidden = false;
    pinReveal(el.panel);
    el.panel.addEventListener(
      "popuphidden",
      () => unpinReveal(el.panel),
      { once: true }
    );
    el.panel.openPopup(
      document.getElementById("varanis-workspaces"),
      "bottomleft topleft",
      0,
      4
    );
  }

  function closeDeletePanel() {
    const el = confirmElements();
    if (el.panel && el.panel.state !== "closed") {
      el.panel.hidePopup();
    }
  }

  function deleteWorkspace() {
    const current = active();
    if (!current || workspaces.length <= 1) {
      return;
    }
    const tabs = tabsIn(current.id);
    const other = workspaces.find(item => item.id !== current.id);
    closeDeletePanel();
    switchTo(other.id);
    for (const tab of tabs) {
      if (!tab.closing) {
        tabsBrowser().removeTab(tab);
      }
    }
    workspaces = workspaces.filter(item => item.id !== current.id);
    writeList(workspaces);
    syncUI();
  }

  function onTabOpen(event) {
    if (!enabled()) {
      return;
    }
    const tab = event.target;
    const saved = rawTabWorkspace(tab);
    if (workspace(saved)) {
      // A tab adopted from another window can belong to a workspace that is
      // not active here. Follow it when it arrives selected, so a cross-window
      // drag never lands in a hidden workspace.
      if (tab.selected && saved !== activeId) {
        activeId = saved;
        if (restoreComplete) {
          hideOthers(saved);
        }
        syncUI();
      }
    } else if (restoreComplete && activeId) {
      assignTab(tab, activeId);
    }
    queueReconcile();
  }

  function onTabRestored(event) {
    const tab = event.target;
    const saved = rawTabWorkspace(tab);
    if (workspace(saved)) {
      tab.setAttribute(TAB_VALUE, saved);
    } else if (activeId) {
      assignTab(tab, activeId);
    }
    if (!enabled() || !activeId) {
      return;
    }
    // The restore pass owns hiding. Doing it per tab left groups half hidden
    // because group nodes and custom values arrive in a later step.
    queueReconcile();
    syncUI();
  }

  function onTabShow(event) {
    if (!enabled() || !activeId || !restoreComplete) {
      return;
    }
    const tab = event.target;
    if (rawTabWorkspace(tab) === activeId) {
      return;
    }
    if (!canHide(tab)) {
      return;
    }
    tabsBrowser().hideTab(tab, HIDDEN_SOURCE);
  }

  function onTabSelect() {
    if (!enabled() || !activeId) {
      return;
    }
    const tab = tabsBrowser().selectedTab;
    const id = rawTabWorkspace(tab);
    if (workspace(id) && !tab.pinned && id !== activeId) {
      activeId = id;
      if (restoreComplete) {
        for (const other of tabsIn(id)) {
          if (other.hidden && canShow(other)) {
            tabsBrowser().showTab(other);
          }
        }
        hideOthers(id);
        syncUI();
      }
    }
    rememberLast();
    queueReconcile();
  }

  function onTabGrouped(event) {
    if (!enabled() || !activeId || !restoreComplete) {
      queueReconcile();
      return;
    }
    const group = event.target;
    const tab = event.detail;
    if (!group || group.localName != "tab-group") {
      queueReconcile();
      return;
    }
    const gb = tabsBrowser();
    // A tab joining an existing group moves into the group workspace. A new
    // group takes the workspace of the selected tab, or of the first tab.
    let id = "";
    for (const other of group.tabs) {
      if (other === tab) {
        continue;
      }
      id = rawTabWorkspace(other);
      if (workspace(id)) {
        break;
      }
    }
    if (!workspace(id) && group.tabs.includes(gb.selectedTab)) {
      id = rawTabWorkspace(gb.selectedTab);
    }
    if (!workspace(id) && tab) {
      id = rawTabWorkspace(tab);
    }
    if (!workspace(id)) {
      id = activeId;
    }
    assignGroup(group, id);
    queueReconcile();
  }

  function onGroupChanged() {
    queueReconcile();
  }

  function onTabClose(event) {
    for (const [id, tab] of lastTab) {
      if (tab === event.target) {
        lastTab.delete(id);
      }
    }
    queueReconcile();
    syncUI();
  }

  function onTabAttr(event) {
    const changed = event.detail?.changed || [];
    if (changed.includes("soundplaying") || changed.includes("muted")) {
      syncUI();
    }
  }

  function onWheel(event) {
    if (!enabled() || workspaces.length < 2) {
      return;
    }
    if (!Services.prefs.getBoolPref(SCROLL_PREF, true)) {
      return;
    }
    event.preventDefault();
    const now = Date.now();
    if (now - lastScroll < SCROLL_DELAY) {
      return;
    }
    lastScroll = now;
    const index = workspaces.findIndex(item => item.id === activeId);
    const step = event.deltaY > 0 ? 1 : -1;
    const next = workspaces[(index + step + workspaces.length) % workspaces.length];
    switchTo(next.id);
  }

  function wire() {
    const gb = tabsBrowser();
    const button = document.getElementById("varanis-workspaces");
    if (!gb || !button) {
      return;
    }
    // The stock label flexes to the button width through this attribute.
    // Auto-collapse holds the final width in CSS instead. Other modes
    // keep the flex behavior from the stylesheet rule for this label.
    button.querySelector(".toolbarbutton-text")?.removeAttribute("flex");
    const container = gb.tabContainer;
    container.addEventListener("TabOpen", onTabOpen);
    container.addEventListener("TabClose", onTabClose);
    container.addEventListener("TabSelect", onTabSelect);
    container.addEventListener("TabShow", onTabShow);
    container.addEventListener("TabAttrModified", onTabAttr);
    window.addEventListener("SSTabRestored", onTabRestored);
    window.addEventListener("TabGrouped", onTabGrouped);
    window.addEventListener("TabUngrouped", onGroupChanged);
    window.addEventListener("TabGroupCollapse", onGroupChanged);
    window.addEventListener("TabGroupExpand", onGroupChanged);
    button.addEventListener("wheel", onWheel, { passive: false });

    const menu = document.getElementById("varanis-workspace-menu");
    menu.addEventListener("popupshowing", () => {
      pinReveal(menu);
      menu.style.setProperty(
        "--panel-width",
        `${workspaceMenuWidth(button)}px`
      );
      buildMenu();
    });
    menu.addEventListener("popuphidden", () => unpinReveal(menu));
    window.addEventListener("blur", () => unpinReveal(null));
    document
      .getElementById("varanis-workspace-new")
      .addEventListener("command", () => openNamePanel("new"));
    document
      .getElementById("varanis-workspace-rename")
      .addEventListener("command", () => openNamePanel("rename"));
    document
      .getElementById("varanis-workspace-delete")
      .addEventListener("command", openDeletePanel);

    const name = nameElements();
    name.ok.addEventListener("command", saveName);
    name.cancel.addEventListener("command", closeNamePanel);
    name.input.addEventListener("keydown", event => {
      if (event.key === "Enter") {
        event.preventDefault();
        event.stopPropagation();
        saveName();
      }
    });
    name.panel.addEventListener("popuphidden", () => {
      name.panel.hidden = true;
    });

    const confirm = confirmElements();
    confirm.ok.addEventListener("command", deleteWorkspace);
    confirm.cancel.addEventListener("command", closeDeletePanel);
    confirm.panel.addEventListener("popuphidden", () => {
      confirm.panel.hidden = true;
    });

    Services.prefs.addObserver(ENABLED_PREF, onPrefsChanged);
    Services.prefs.addObserver(LIST_PREF, onPrefsChanged);
    Services.prefs.addObserver(VERTICAL_TABS_PREF, placeSwitcher);
    window.addEventListener("unload", () => {
      Services.prefs.removeObserver(ENABLED_PREF, onPrefsChanged);
      Services.prefs.removeObserver(LIST_PREF, onPrefsChanged);
      Services.prefs.removeObserver(VERTICAL_TABS_PREF, placeSwitcher);
    });
  }

  function onPrefsChanged() {
    workspaces = readList();
    if (!workspace(activeId)) {
      activeId = workspaces[0].id;
    }
    const valid = new Set(workspaces.map(item => item.id));
    for (const tab of tabsBrowser().tabs) {
      if (tab.closing) {
        continue;
      }
      const id = rawTabWorkspace(tab);
      if (id && !valid.has(id)) {
        assignTab(tab, activeId);
      }
    }
    if (enabled()) {
      if (restoreComplete) {
        reconcile();
      }
    } else {
      for (const tab of tabsBrowser().tabs) {
        if (
          tab.hidden &&
          SessionStore.getCustomTabValue(tab, "hiddenBy") === HIDDEN_SOURCE
        ) {
          tabsBrowser().showTab(tab);
        }
      }
      syncGroups();
    }
    syncUI();
  }

  function start() {
    if (started) {
      return;
    }
    started = true;
    workspaces = readList();
    const selected = tabsBrowser().selectedTab;
    const saved = selected ? rawTabWorkspace(selected) : "";
    activeId = workspace(saved) ? saved : workspaces[0].id;
    placeSwitcher();
    wire();
    syncUI();
    SessionStore.promiseAllWindowsRestored.then(restoreDone, restoreDone);
  }

  function restoreDone() {
    restoreComplete = true;
    if (enabled()) {
      const selected = tabsBrowser().selectedTab;
      const saved = selected ? rawTabWorkspace(selected) : "";
      if (workspace(saved)) {
        activeId = saved;
      }
      claimUnknown();
      reconcile();
      // Group nodes and saved custom values can attach a frame after the
      // window restore promise. Run the pass again once the tree is settled.
      window.setTimeout(reconcile, 250);
      window.setTimeout(reconcile, 1000);
      return;
    }
    for (const tab of tabsBrowser().tabs) {
      if (
        tab.hidden &&
        SessionStore.getCustomTabValue(tab, "hiddenBy") === HIDDEN_SOURCE
      ) {
        tabsBrowser().showTab(tab);
      }
    }
    syncGroups();
    syncUI();
  }

  if (document.readyState === "complete") {
    start();
  } else {
    window.addEventListener("load", start, { once: true });
  }
})();
"""


# Pressed design system buttons shrink their icon, not the button box. The
# stylesheet lives in the moz-button shadow root, so the img is reachable here.
MOZ_BUTTON_PRESS_CSS = """
/* Icon stays on the optical center. Some SVG boxes carry uneven padding. */
.button-background img {
  display: block;
  flex: none;
  margin: 0;
  vertical-align: middle;
}

/* Hover, press and selected fills fade in step with the chrome. */
.button-background {
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

@media (prefers-reduced-motion: no-preference) {
  .button-background img {
    transition: transform var(--fg-press-up, 220ms)
      var(--fg-press-ease, cubic-bezier(0.2, 0, 0, 1));
  }

  #main-button:active .button-background img {
    transform: scale(0.9);
    transition-duration: var(--fg-press-down, 90ms);
    transition-timing-function: var(
      --fg-press-ease-down,
      cubic-bezier(0.3, 0, 0.2, 1)
    );
  }
}
"""


patch_jar(BUILD / "omni.ja", MAIN_EDITS, sweep=True,
          appends=[(TOKENS_SHARED, GLOBAL_OVERRIDE_CSS),
                   (GLOBAL_SHARED, GLOBAL_OVERRIDE_CSS),
                   ("chrome/toolkit/content/global/elements/moz-input-text.css", WIDGET_CSS),
                   ("chrome/toolkit/content/global/elements/moz-select.css", WIDGET_CSS),
                   ("chrome/toolkit/content/global/elements/moz-button.css", MOZ_BUTTON_PRESS_CSS),
                   ("chrome/toolkit/content/global/megalist/megalist.css", MEGALIST_CSS)])
# Both newtab stylesheets get the same four blocks. The dialog rules land in
# both because classic and nova each ship their own copy of the modal.
NEWTAB_PATTERN_SVG = (ROOT / "assets" / "newtab-pattern.svg").read_text(
    encoding="utf-8"
)


def newtab_pattern_url(color):
    return "data:image/svg+xml," + quote(
        NEWTAB_PATTERN_SVG.replace("#e0e0e0", color), safe=""
    )


NEWTAB_PATTERN_CSS = f"""
/* Topography background on the plain new tab. The line color follows the
 * theme divider, and the page background follows the theme surface. */
:root {{
  --fg-newtab-pattern: url("{newtab_pattern_url("#e0e0e0")}");
}}
@media (prefers-color-scheme: dark) {{
  :root {{
    --fg-newtab-pattern: url("{newtab_pattern_url("#2f2f2f")}");
  }}
}}
body:not(.lightWallpaper):not(.darkWallpaper) {{
  background-color: var(--fg-bg);
  background-image: var(--fg-newtab-pattern);
  background-size: 600px 600px;
  background-position: 0 0;
  background-repeat: repeat;
}}
"""


NEWTAB_CSS_FILES = [
    "chrome/browser/builtin-addons/newtab/data/css/activity-stream.css",
    "chrome/browser/builtin-addons/newtab/data/css/nova/activity-stream.css",
]
NEWTAB_CSS = (
    NEWTAB_PALETTE_CSS
    + NEWTAB_BUTTONS_CSS
    + NEWTAB_DIALOG_CSS
    + NEWTAB_TWEAKS_CSS
    + NEWTAB_PATTERN_CSS
)

# The full-color badge logo shows unchanged on dark surfaces.
# Donation and contribute links point to the Mozilla Foundation, so they stay hidden.
ABOUT_DIALOG_LOGO_CSS = """
@media not ((prefers-contrast) and (prefers-color-scheme: light)) {
  #leftBox {
    background-image: url("chrome://branding/content/about-logo-accent.svg");
    -moz-context-properties: fill;
    fill: var(--fg-accent);
  }
}

#contributeDesc {
  display: none;
}
"""


# One fixed private palette. Private windows are always dark violet.
PRIVATE = {'bg': '#18131f', 'bg2': '#1e1827', 'bg3': '#261e32', 'bg4': '#30263f', 'tabbar': '#15101c', 'navbar': '#211a2b', 'hover': '#322845', 'active': '#3d3153', 'border': '#443658', 'divider': '#30273e', 'text': '#f2ecfb', 'text_dim': '#b7a8ca', 'accent': '#6e46d8', 'accent_text': '#ffffff'}

PRIVATE_WINDOW_MANIFEST = """{
  "manifest_version": 2,
  "browser_specific_settings": {
    "gecko": {
      "id": "firefox-privatewindow@mozilla.org"
    }
  },
  "name": "Varanis Private Window",
  "description": "Varanis always-dark private window theme",
  "author": "Varanis",
  "version": "1.0.0",
  "theme": {
    "colors": {
      "frame": "#15101c",
      "frame_inactive": "#1e1827",
      "tab_background_text": "#f2ecfb",
      "tab_line": "transparent",
      "tab_selected": "#261e32",
      "tab_text": "#f2ecfb",
      "tab_loading": "#6e46d8",
      "tab_background_separator": "#443658",
      "toolbar": "#211a2b",
      "toolbar_text": "#f2ecfb",
      "toolbar_bottom_separator": "#443658",
      "toolbar_top_separator": "#443658",
      "toolbar_vertical_separator": "#443658",
      "toolbar_field": "#261e32",
      "toolbar_field_focus": "#1e1827",
      "toolbar_field_text": "#f2ecfb",
      "toolbar_field_text_focus": "#f2ecfb",
      "toolbar_field_border": "#443658",
      "toolbar_field_border_focus": "#6e46d8",
      "toolbar_field_separator": "#30273e",
      "toolbar_field_highlight": "rgba(110, 70, 216, 0.35)",
      "toolbar_field_highlight_text": "#f2ecfb",
      "popup": "#1e1827",
      "popup_text": "#f2ecfb",
      "popup_border": "#443658",
      "popup_highlight": "rgba(110, 70, 216, 0.3)",
      "popup_highlight_text": "#f2ecfb",
      "icons": "#b7a8ca",
      "icons_attention": "#6e46d8",
      "button_background_hover": "#322845",
      "button_background_active": "#3d3153",
      "sidebar": "#1e1827",
      "sidebar_text": "#f2ecfb",
      "sidebar_border": "#443658",
      "sidebar_highlight": "#3d3153",
      "sidebar_highlight_text": "#f2ecfb",
      "ntp_background": "#18131f",
      "ntp_text": "#f2ecfb"
    },
    "properties": {
      "color_scheme": "dark"
    }
  },
  "dark_theme": {
    "colors": {
      "frame": "#15101c",
      "frame_inactive": "#1e1827",
      "tab_background_text": "#f2ecfb",
      "tab_line": "transparent",
      "tab_selected": "#261e32",
      "tab_text": "#f2ecfb",
      "tab_loading": "#6e46d8",
      "tab_background_separator": "#443658",
      "toolbar": "#211a2b",
      "toolbar_text": "#f2ecfb",
      "toolbar_bottom_separator": "#443658",
      "toolbar_top_separator": "#443658",
      "toolbar_vertical_separator": "#443658",
      "toolbar_field": "#261e32",
      "toolbar_field_focus": "#1e1827",
      "toolbar_field_text": "#f2ecfb",
      "toolbar_field_text_focus": "#f2ecfb",
      "toolbar_field_border": "#443658",
      "toolbar_field_border_focus": "#6e46d8",
      "toolbar_field_separator": "#30273e",
      "toolbar_field_highlight": "rgba(110, 70, 216, 0.35)",
      "toolbar_field_highlight_text": "#f2ecfb",
      "popup": "#1e1827",
      "popup_text": "#f2ecfb",
      "popup_border": "#443658",
      "popup_highlight": "rgba(110, 70, 216, 0.3)",
      "popup_highlight_text": "#f2ecfb",
      "icons": "#b7a8ca",
      "icons_attention": "#6e46d8",
      "button_background_hover": "#322845",
      "button_background_active": "#3d3153",
      "sidebar": "#1e1827",
      "sidebar_text": "#f2ecfb",
      "sidebar_border": "#443658",
      "sidebar_highlight": "#3d3153",
      "sidebar_highlight_text": "#f2ecfb",
      "ntp_background": "#18131f",
      "ntp_text": "#f2ecfb"
    },
    "properties": {
      "color_scheme": "dark"
    }
  }
}"""

PRIVATE_CHROME_CSS = """
@media not (forced-colors) {
  :root[privatebrowsingmode="temporary"] {
    color-scheme: dark !important;
    --fg-accent: #6e46d8;
    --fg-accent-text: #ffffff;
    --fg-bg: #18131f;
    --fg-bg-2: #1e1827;
    --fg-bg-3: #261e32;
    --fg-bg-4: #30263f;
    --fg-tabbar: #15101c;
    --fg-navbar: #211a2b;
    --fg-hover: #322845;
    --fg-active: #3d3153;
    --fg-border: #443658;
    --fg-divider: #30273e;
    --fg-separator: #30273e;
    --fg-text: #f2ecfb;
    --fg-text-dim: #b7a8ca;
    --fg-audio: #b7a8ca;
    --fg-tab-bg: #1e1827;
    --fg-tab-bg-hover: #322845;
    --fg-tab-bg-opposite: #261e32;
    --fg-tab-bg-opposite-hover: #3d3153;
    --fg-tab-border: #443658;
    --tab-background-color-selected: #261e32;
    --tab-background-color-hover: #322845;
    --fg-split-base: #1e1827;
    --fg-split-track: #15101c;
    --fg-split-border: #443658;
    --text-color: #f2ecfb;
    --text-color-deemphasized: #b7a8ca;
    --text-color-disabled: #7f7392;
    --text-color-accent-primary-selected: #ffffff;
    --color-accent-primary: #6e46d8;
    --color-accent-primary-hover: color-mix(in srgb, black 12%, #6e46d8);
    --color-accent-primary-active: color-mix(in srgb, black 25%, #6e46d8);
    --color-accent-primary-selected: color-mix(in srgb, black 25%, #6e46d8);
    --color-accent-attention: #6e46d8;
    --button-text-color-primary: #ffffff;
    --link-color: color-mix(in srgb, #6e46d8 55%, #f2ecfb);
    --link-color-hover: color-mix(in srgb, #6e46d8 40%, #f2ecfb);
    --link-color-active: color-mix(in srgb, #6e46d8 70%, #f2ecfb);
    --button-text-color: #f2ecfb;
    --input-text-background-color: #261e32;
    --input-text-color: #f2ecfb;
    --input-text-border: 1px solid #443658;
    --input-text-background-color-disabled: #1e1827;
    --input-text-color-disabled: #7f7392;
    --toolbar-field-text-color: #f2ecfb;
    --toolbar-field-text-color-focus: #f2ecfb;
    --toolbar-text-color: #f2ecfb;
    --toolbox-text-color: #f2ecfb;
    --toolbox-text-color-inactive: #8d7fa1;
    --toolbarbutton-icon-fill: #f2ecfb;
    --toolbarbutton-icon-fill-attention: #6e46d8;
    --toolbarbutton-icon-fill-attention-text: #ffffff;
    --panel-background-color: #1e1827;
    --panel-border-color: #443658;
    --panel-text-color: #f2ecfb;
    --background-color-canvas: #18131f;
    --background-color-information: #261e32;
    --background-color-dimmed: #30263f;
    --background-color-dimmed-further: #3d3153;
    --background-color-list-item-hover: #322845;
    --sidebar-background-color: #1e1827;
    --sidebar-border-color: #443658;
    --sidebar-text-color: #f2ecfb;
    --table-header-text-color: #f2ecfb;
    --table-row-background-color-alternate: #1e1827;
    --toolbox-background-color: #15101c;
    --toolbox-background-color-inactive: #15101c;
    --toolbar-background-color: #211a2b;
    --toolbar-field-background-color-focus: #261e32;
    --button-background-color: #261e32;
    --button-background-color-hover: #322845;
    --button-background-color-active: #3d3153;
    --button-background-color-ghost-hover: #322845;
    --button-background-color-ghost-active: #3d3153;
    --button-background-color-selected: #3d3153;
    --button-background-color-primary: #6e46d8;
    --toolbarbutton-background-color-hover: #322845;
    --toolbarbutton-background-color-active: #3d3153;
    --button-background-color-toolbar-hover: #322845;
    --button-background-color-toolbar-active: #3d3153;
    --urlbarview-background-color-hover: #322845;
    --urlbarview-background-color-selected: #3d3153;
    --urlbarview-text-color-selected: #f2ecfb;
    --border-color-interactive: #5a4973;
    --border-color-deemphasized: #30273e;
    --card-border-color: #443658;
    --border-color: #443658;
    --in-content-page-background: #18131f;
    --in-content-page-color: #f2ecfb;
    --in-content-box-background: #261e32;
    --in-content-box-background-odd: #1e1827;
    --in-content-box-border-color: #443658;
    --in-content-border-color: #443658;
    --in-content-text-color: #f2ecfb;
    --in-content-deemphasized-text: #b7a8ca;
    --tabpanel-background-color: #18131f !important;
    accent-color: #6e46d8;
  }

  :root[privatebrowsingmode="temporary"],
  :root[privatebrowsingmode="temporary"] #navigator-toolbox,
  :root[privatebrowsingmode="temporary"] #nav-bar,
  :root[privatebrowsingmode="temporary"] toolbar,
  :root[privatebrowsingmode="temporary"] panel,
  :root[privatebrowsingmode="temporary"] menupopup {
    color-scheme: dark !important;
  }

  :root[privatebrowsingmode="temporary"],
  :root[privatebrowsingmode="temporary"] body {
    background-color: #15101c !important;
    background-image: none !important;
  }

  :root[privatebrowsingmode="temporary"] #browser,
  :root[privatebrowsingmode="temporary"] #tabbrowser-tabpanels {
    background-color: #18131f !important;
    background-image: none !important;
  }
}
"""

PRIVATE_PAGE_CSS = """
@media not (forced-colors) {
  html.private {
    color-scheme: dark !important;
    --fg-accent: #6e46d8;
    --fg-accent-text: #ffffff;
    --background-color-canvas: #18131f;
    --in-content-page-background: #18131f;
    --in-content-page-color: #f2ecfb;
    --in-content-box-background: #1e1827;
    --in-content-box-border-color: #443658;
    --in-content-text-color: #f2ecfb;
    --in-content-deemphasized-text: #b7a8ca;
    --text-color: #f2ecfb;
    --text-color-deemphasized: #b7a8ca;
    --link-color: color-mix(in srgb, #6e46d8 55%, #f2ecfb);
    --link-color-hover: color-mix(in srgb, #6e46d8 40%, #f2ecfb);
    --link-color-active: color-mix(in srgb, #6e46d8 70%, #f2ecfb);
    --in-content-banner-background: #1e1827;
    --in-content-banner-text-color: #f2ecfb;
    background: #18131f !important;
    background-image: none !important;
    color: #f2ecfb !important;
  }

  html.private body {
    background: transparent !important;
    color: #f2ecfb;
  }

  html.private body::before {
    display: none !important;
    content: none !important;
    background: none !important;
  }

  html.private content-search-handoff-ui {
    --content-search-handoff-ui-background-color: #261e32;
    --content-search-handoff-ui-color: #f2ecfb;
    --content-search-handoff-ui-fill: #b7a8ca;
    --content-search-handoff-ui-caret-color: #f2ecfb;
    --content-search-handoff-ui-unfocused-border-color: #443658;
    --content-search-handoff-ui-fakefocus-border-color: #6e46d8;
    --content-search-handoff-ui-fakefocus-box-shadow-inner: #6e46d8;
    --content-search-handoff-ui-fakefocus-box-shadow-outer: color-mix(in srgb, #6e46d8 35%, transparent);
  }

  html.private .logo-and-wordmark {
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
  }

  html.private .logo-and-wordmark .logo {
    width: 150px !important;
    height: 150px !important;
    background-size: 150px 150px !important;
    fill: #6e46d8 !important;
  }

  html.private .logo-and-wordmark .wordmark {
    display: none !important;
  }

  html.private .nova-tagline {
    color: #b7a8ca !important;
  }

  html.private .info-border {
    background: #1e1827 !important;
    border: 1px solid #443658 !important;
    box-shadow: none !important;
  }

  html.private .info {
    background: transparent !important;
    box-shadow: none !important;
    color: #f2ecfb !important;
  }

  html.private .info #info-title {
    color: #f2ecfb !important;
  }

  html.private .info :is(p, #info-body) {
    color: #b7a8ca !important;
  }

  html.private a,
  html.private .text-link,
  html.private #private-browsing-myths:link {
    color: color-mix(in srgb, #6e46d8 55%, #f2ecfb) !important;
  }

  html.private a:hover,
  html.private .text-link:hover,
  html.private #private-browsing-myths:link:hover {
    color: color-mix(in srgb, #6e46d8 40%, #f2ecfb) !important;
  }

  html.private .search-banner,
  html.private .promo,
  html.private .promo-visible,
  html.private .promo.below-search.promo-visible {
    background: #1e1827 !important;
    color: #f2ecfb !important;
  }

  html.private .promo {
    border-color: #443658 !important;
  }
}
"""

PRIVATE_SIDEBAR_CSS = """
@media not (forced-colors) {
  :root[varanis-private] {
    color-scheme: dark !important;
    --fg-accent: #6e46d8;
    --fg-accent-text: #ffffff;
    --fg-bg: #18131f;
    --fg-bg-2: #1e1827;
    --fg-bg-3: #261e32;
    --fg-bg-4: #30263f;
    --fg-tabbar: #15101c;
    --fg-navbar: #211a2b;
    --fg-hover: #322845;
    --fg-active: #3d3153;
    --fg-border: #443658;
    --fg-divider: #30273e;
    --fg-separator: #30273e;
    --fg-text: #f2ecfb;
    --fg-text-dim: #b7a8ca;
    --card-background-color: #261e32;
    --card-border-color: #443658;
    --sidebar-box-background: #261e32;
    --sidebar-box-border-color: #443658;
    --sidebar-background-color: #18131f;
    --sidebar-border-color: #443658;
    --sidebar-text-color: #f2ecfb;
    --text-color: #f2ecfb;
    --text-color-deemphasized: #b7a8ca;
    --text-color-disabled: #7f7392;
    --color-accent-primary: #6e46d8;
    --color-accent-primary-hover: color-mix(in srgb, black 12%, #6e46d8);
    --color-accent-primary-active: color-mix(in srgb, black 25%, #6e46d8);
    --color-accent-primary-selected: color-mix(in srgb, black 25%, #6e46d8);
    --color-accent-attention: #6e46d8;
    --button-background-color: #261e32;
    --button-background-color-hover: #322845;
    --button-background-color-active: #3d3153;
    --button-background-color-primary: #6e46d8;
    --button-text-color-primary: #ffffff;
    --button-text-color: #f2ecfb;
    --input-text-background-color: #261e32;
    --input-text-color: #f2ecfb;
    --input-text-border: 1px solid #443658;
    --background-color-canvas: #18131f;
    --background-color-box-info: #261e32;
    --in-content-page-background: #18131f;
    --in-content-page-color: #f2ecfb;
    --in-content-box-background: #261e32;
    --in-content-box-border-color: #443658;
    --in-content-text-color: #f2ecfb;
    --in-content-deemphasized-text: #b7a8ca;
    --panel-background-color: #1e1827;
    --panel-border-color: #443658;
    --panel-text-color: #f2ecfb;
    --link-color: color-mix(in srgb, #6e46d8 55%, #f2ecfb);
    --link-color-hover: color-mix(in srgb, #6e46d8 40%, #f2ecfb);
    --link-color-active: color-mix(in srgb, #6e46d8 70%, #f2ecfb);
    --focus-outline-color: #6e46d8;
  }

  :root[varanis-private],
  :root[varanis-private] body {
    background-color: #18131f !important;
    background-image: none !important;
    color: #f2ecfb !important;
  }

  :root[varanis-private] :is(moz-card, .nested-card, .card, .sidebar-panel, .search-container) {
    border-color: #443658 !important;
  }

  :root[varanis-private] moz-input-search,
  :root[varanis-private] input[type="search"] {
    --input-text-background-color: #261e32;
    --input-text-color: #f2ecfb;
    --input-text-border: 1px solid #443658;
  }
}
"""

PRIVATE_LOGO_CSS = """
/* Private browsing logo is the full-color badge. */
.logo {
  background-image: url("chrome://branding/content/about-logo-accent.svg") !important;
  -moz-context-properties: fill;
  fill: var(--fg-accent);
}
"""

PROFILE_SELECTOR_LOGO_CSS = ""

OPENTABS_PRIVATE_CSS = """
/* The split picker loads sidebar.css, which already carries the private
 * palette. Keep its page background in step with the sticky header so the
 * picker reads as one surface. */
@media not (forced-colors) {
  :root[varanis-private] {
    --fg-bg-2: #18131f;
    background: #18131f !important;
  }
}
"""

PAGE_NAV_LOGO_CSS = """
/* Settings, policies and other page navigation use the in-app logo. */
.logo {
  background-image: url("chrome://branding/content/about-logo-accent.svg") !important;
  -moz-context-properties: fill;
  fill: var(--fg-accent);
}

@media (prefers-color-scheme: dark) {
  .logo {
    fill: var(--fg-accent);
  }
}

:host-context([lwtheme-brighttext]) .logo {
  fill: var(--fg-accent);
}
"""

# Default bookmarks ship Mozilla links that surface in the urlbar and add
# noise. An empty folder keeps new profiles clean, added bookmarks still
# suggest and sync normally.
DEFAULT_BOOKMARKS = """<!-- This Source Code Form is subject to the terms of the Mozilla Public
   - License, v. 2.0. If a copy of the MPL was not distributed with this
   - file, You can obtain one at http://mozilla.org/MPL/2.0/. -->
<!DOCTYPE NETSCAPE-Bookmark-file-1>
<html>
<head>
    <meta charset="UTF-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';">
    <link rel="localization" href="branding/brand.ftl"/>
    <link rel="localization" href="browser/profile/default-bookmarks.ftl"/>
    <title data-l10n-id="default-bookmarks-title">default-bookmarks-title</title>
</head>
<body>
<h1 data-l10n-id="default-bookmarks-heading">default-bookmarks-heading</h1>

<dl><p>
</dl>
</body>
</html>
"""

VARANIS_SHORTCUTS_MJS = r"""/* Varanis shortcut editor. Lists working browser shortcuts and stores
 * overrides in varanis.shortcuts. */
import { SettingGroupManager } from "chrome://browser/content/preferences/config/SettingGroupManager.mjs";

const NAMED_KEYS = {
  ArrowLeft: "VK_LEFT",
  ArrowRight: "VK_RIGHT",
  ArrowUp: "VK_UP",
  ArrowDown: "VK_DOWN",
  Home: "VK_HOME",
  End: "VK_END",
  PageUp: "VK_PAGE_UP",
  PageDown: "VK_PAGE_DOWN",
  Insert: "VK_INSERT",
  Delete: "VK_DELETE",
  Backspace: "VK_BACK",
  Enter: "VK_RETURN",
  Escape: "VK_ESCAPE",
  Tab: "VK_TAB",
};

const IGNORED_KEYS = new Set([
  "Control",
  "Shift",
  "Alt",
  "Meta",
  "OS",
  "AltGraph",
  "CapsLock",
]);

function browserWindow() {
  return Services.wm.getMostRecentWindow("navigator:browser");
}

function captureBinding(event) {
  if (IGNORED_KEYS.has(event.key)) {
    return null;
  }
  const modifiers = [];
  if (event.ctrlKey) {
    modifiers.push("accel");
  }
  if (event.metaKey) {
    modifiers.push("meta");
  }
  if (event.shiftKey) {
    modifiers.push("shift");
  }
  if (event.altKey) {
    modifiers.push("alt");
  }
  const mods = modifiers.join(",");
  if (event.key === " ") {
    return { keycode: "VK_SPACE", modifiers: mods };
  }
  if (event.key.length === 1) {
    return { key: event.key.toUpperCase(), modifiers: mods };
  }
  if (/^F\d{1,2}$/.test(event.key)) {
    return { keycode: "VK_" + event.key.toUpperCase(), modifiers: mods };
  }
  if (NAMED_KEYS[event.key]) {
    return { keycode: NAMED_KEYS[event.key], modifiers: mods };
  }
  return { key: event.key, modifiers: mods };
}

// Split "Ctrl+Shift+L" into keycaps. A trailing plus stays with the key
// before it, so "Ctrl++" reads as one cap instead of three empty ones.
function shortcutParts(shortcut) {
  if (!shortcut) {
    return [];
  }
  const parts = [];
  for (const part of shortcut.split("+")) {
    if (part === "" && parts.length) {
      parts[parts.length - 1] += "+";
    } else {
      parts.push(part);
    }
  }
  return parts;
}

class VaranisShortcutsList extends HTMLElement {
  connectedCallback() {
    if (this._started) {
      return;
    }
    this._started = true;
    this.classList.add("varanis-shortcuts");
    this.build();
  }

  async message(id) {
    try {
      return await document.l10n.formatValue(id);
    } catch (e) {
      return "";
    }
  }

  async build() {
    const win = browserWindow();
    this.replaceChildren();
    const status = document.createElement("p");
    status.className = "varanis-shortcuts-status";
    this.append(status);

    if (!win?.VaranisShortcuts) {
      status.textContent = await this.message("varanis-shortcuts-no-window");
      return;
    }

    status.textContent = await this.message("varanis-shortcuts-loading");
    const entries = await win.VaranisShortcuts.entries();
    status.remove();

    const empty = await this.message("varanis-shortcuts-empty");
    const pressText = await this.message("varanis-shortcuts-press");
    const resetLabel = await this.message("varanis-shortcuts-reset");
    const duplicateText = await this.message("varanis-shortcuts-duplicate");
    const categoryLabels = {
      tabs: await this.message("varanis-shortcuts-category-tabs"),
      navigation: await this.message("varanis-shortcuts-category-navigation"),
      page: await this.message("varanis-shortcuts-category-page"),
      tools: await this.message("varanis-shortcuts-category-tools"),
      window: await this.message("varanis-shortcuts-category-window"),
      editing: await this.message("varanis-shortcuts-category-editing"),
    };

    const description = document.createElement("p");
    description.className = "varanis-shortcuts-description";
    description.textContent = await this.message(
      "varanis-shortcuts-description"
    );
    this.append(description);

    const toolbar = document.createElement("div");
    toolbar.className = "varanis-shortcuts-toolbar";

    const filter = document.createElement("input");
    filter.type = "search";
    filter.className = "varanis-shortcuts-filter";
    filter.autocomplete = "off";
    filter.spellcheck = false;
    filter.setAttribute("data-l10n-id", "varanis-shortcuts-filter");
    filter.setAttribute("data-l10n-attrs", "placeholder");

    const count = document.createElement("span");
    count.className = "varanis-shortcuts-count";
    count.setAttribute("aria-live", "polite");

    const resetAll = document.createElement("button");
    resetAll.type = "button";
    resetAll.className = "varanis-shortcuts-reset-all";
    resetAll.textContent = await this.message("varanis-shortcuts-reset-all");

    toolbar.append(filter, count, resetAll);
    this.append(toolbar);

    const list = document.createElement("div");
    list.className = "varanis-shortcuts-list";
    const noResults = document.createElement("p");
    noResults.className = "varanis-shortcuts-empty";
    noResults.textContent = await this.message("varanis-shortcuts-no-results");
    noResults.hidden = true;

    const categories = win.VaranisShortcuts.categories();
    const sections = [];
    const rows = [];

    const updateResetAll = () => {
      resetAll.hidden = !rows.some(
        ({ state, entry }) =>
          (state.shortcut || "") !== (entry.defaultShortcut || "")
      );
    };

    for (const category of categories) {
      const groupEntries = entries
        .filter(entry => entry.category === category)
        .sort((a, b) => a.label.localeCompare(b.label));
      if (!groupEntries.length) {
        continue;
      }

      const section = document.createElement("section");
      section.className = "varanis-shortcuts-group";
      const heading = document.createElement("h3");
      heading.className = "varanis-shortcuts-group-title";
      heading.textContent = categoryLabels[category];
      section.append(heading);

      for (const entry of groupEntries) {
        const state = {
          shortcut: entry.shortcut || "",
          duplicate: "",
          duplicateLabel: "",
        };
        const row = document.createElement("div");
        row.className = "varanis-shortcut-row";

        const label = document.createElement("span");
        label.className = "varanis-shortcut-label";
        label.textContent = entry.label;

        const keys = document.createElement("span");
        keys.className = "varanis-shortcut-keys";
        const button = document.createElement("button");
        button.type = "button";
        button.className = "varanis-shortcut-key";
        button.setAttribute("aria-label", entry.label);

        const note = document.createElement("span");
        note.className = "varanis-shortcut-note";
        note.hidden = true;

        const reset = document.createElement("button");
        reset.type = "button";
        reset.className = "varanis-shortcut-reset";
        reset.textContent = resetLabel;
        reset.setAttribute("aria-label", `${resetLabel} ${entry.label}`);

        const modified = () =>
          (state.shortcut || "") !== (entry.defaultShortcut || "");

        const render = () => {
          button.dataset.shortcut = state.shortcut || "";
          button.replaceChildren();
          button.classList.toggle("empty", !state.shortcut);
          button.classList.toggle("duplicate", !!state.duplicate);
          if (state.shortcut) {
            for (const part of shortcutParts(state.shortcut)) {
              const cap = document.createElement("kbd");
              cap.textContent = part;
              button.append(cap);
            }
          } else {
            button.textContent = empty;
          }
          if (state.duplicate) {
            note.textContent = state.duplicateLabel
              ? `${duplicateText} ${state.duplicateLabel}`
              : duplicateText;
            note.hidden = false;
          } else {
            note.hidden = true;
          }
          reset.hidden = !modified();
          updateResetAll();
        };

        reset.addEventListener("click", () => {
          const result = win.VaranisShortcuts.reset(entry.id);
          state.shortcut = result.shortcut || "";
          state.duplicate = "";
          state.duplicateLabel = "";
          render();
        });

        const startCapture = () => {
          if (this._capturing) {
            return;
          }
          this._capturing = true;
          button.dataset.recording = "true";
          button.replaceChildren(document.createTextNode(pressText));
          note.hidden = true;

          const finish = (commit, binding) => {
            document.removeEventListener("keydown", onKey, true);
            document.removeEventListener("pointerdown", onPointer, true);
            this._capturing = false;
            button.dataset.recording = "false";
            if (!commit) {
              render();
              return;
            }
            const result = win.VaranisShortcuts.set(entry.id, binding);
            state.shortcut = result.shortcut || "";
            state.duplicate = result.duplicate || "";
            state.duplicateLabel = result.duplicateLabel || "";
            render();
          };

          const onKey = event => {
            if (event.key === "Escape") {
              event.preventDefault();
              event.stopPropagation();
              finish(false);
              return;
            }
            if (
              (event.key === "Backspace" || event.key === "Delete") &&
              !event.ctrlKey &&
              !event.altKey &&
              !event.metaKey &&
              !event.shiftKey
            ) {
              event.preventDefault();
              event.stopPropagation();
              finish(true, { key: "", keycode: "", modifiers: "" });
              return;
            }
            if (
              event.key === "Tab" &&
              !event.ctrlKey &&
              !event.altKey &&
              !event.metaKey
            ) {
              finish(false);
              return;
            }
            const binding = captureBinding(event);
            if (!binding) {
              return;
            }
            event.preventDefault();
            event.stopPropagation();
            finish(true, binding);
          };

          const onPointer = event => {
            if (!button.contains(event.target)) {
              finish(false);
            }
          };

          document.addEventListener("keydown", onKey, true);
          document.addEventListener("pointerdown", onPointer, true);
        };

        button.addEventListener("click", startCapture);

        keys.append(button);
        row.append(label, keys, reset, note);
        section.append(row);
        rows.push({ row, state, entry });
        render();
      }

      sections.push(section);
      list.append(section);
    }

    this.append(list, noResults);

    const applyFilter = () => {
      const query = (filter.value || "").trim().toLowerCase();
      let visibleRows = 0;
      for (const section of sections) {
        let sectionVisible = false;
        for (const row of section.querySelectorAll(".varanis-shortcut-row")) {
          const label =
            row.querySelector(".varanis-shortcut-label")?.textContent || "";
          const keys =
            row.querySelector(".varanis-shortcut-key")?.dataset.shortcut || "";
          const match =
            !query || `${label} ${keys}`.toLowerCase().includes(query);
          row.hidden = !match;
          sectionVisible = sectionVisible || match;
          if (match) {
            visibleRows++;
          }
        }
        section.hidden = !sectionVisible;
      }
      noResults.hidden = visibleRows > 0;
      count.textContent = `${visibleRows} / ${rows.length}`;
    };

    filter.addEventListener("input", applyFilter);
    resetAll.addEventListener("click", () => {
      win.VaranisShortcuts.resetAll();
      this.build();
    });

    applyFilter();
  }
}

customElements.define("varanis-shortcuts-list", VaranisShortcutsList);

SettingGroupManager.registerGroups({
  varanisShortcuts: {
    l10nId: "varanis-shortcuts-heading",
    headingLevel: 2,
    items: [],
  },
});

function mountShortcutList() {
  const pane = [...document.querySelectorAll("setting-pane")].find(
    p => p.name === "paneShortcuts"
  );
  if (!pane) {
    return false;
  }
  if (!pane.querySelector("varanis-shortcuts-list")) {
    const list = document.createElement("varanis-shortcuts-list");
    pane.append(list);
  }
  return true;
}

if (!mountShortcutList()) {
  const observer = new MutationObserver(() => {
    if (mountShortcutList()) {
      observer.disconnect();
    }
  });
  observer.observe(document.documentElement, { childList: true, subtree: true });
}

"""

VARANIS_SHORTCUTS_CSS = """
/* The new tab page has its own customization. The legacy Home content
 * section only shows the sponsor message in this build. */
#homeContentsGroup {
  display: none !important;
}

/* Recommendations are disabled by policy. Keep the rows out of the page. */
#cfrRecommendations,
#cfrRecommendations-features,
[groupid="recommendations"] {
  display: none !important;
}

.varanis-shortcuts {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 760px;
  margin-block: 4px 12px;
}

.varanis-shortcuts-description,
.varanis-shortcuts-status {
  margin: 0;
  color: var(--text-color-deemphasized);
}

.varanis-shortcuts-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-block: 2px 4px;
}

.varanis-shortcuts-filter {
  flex: 1 1 18em;
  min-width: 12em;
}

.varanis-shortcuts-count {
  flex: 0 0 auto;
  color: var(--text-color-deemphasized);
  font-size: 0.9em;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.varanis-shortcuts-reset-all {
  flex: 0 0 auto;
  appearance: none;
  padding: 5px 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-small);
  background: var(--button-background-color);
  color: var(--text-color);
  font: inherit;
  cursor: pointer;
}

.varanis-shortcuts-reset-all:hover {
  background: var(--button-background-color-hover);
}

.varanis-shortcuts-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.varanis-shortcuts-group {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.varanis-shortcuts-group-title {
  margin: 0 0 4px;
  color: var(--text-color);
  font-size: 1em;
  font-weight: 600;
}

.varanis-shortcut-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  align-items: center;
  gap: 12px;
  min-height: 34px;
  padding-block: 4px;
  border-bottom: 1px solid var(--border-color);
}

.varanis-shortcuts-group .varanis-shortcut-row:last-child {
  border-bottom: 0;
}

.varanis-shortcut-label {
  min-width: 0;
  overflow: hidden;
  color: var(--text-color);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.varanis-shortcut-keys {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 5px;
  flex-wrap: wrap;
}

.varanis-shortcut-key {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  box-sizing: border-box;
  min-inline-size: 8.5em;
  padding: 4px 8px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background-color: var(--background-color-box);
  color: var(--text-color);
  font: inherit;
  font-size: 0.92em;
  cursor: pointer;
  transition:
    background-color var(--fg-motion-fast) var(--fg-ease),
    border-color var(--fg-motion-fast) var(--fg-ease);
}

.varanis-shortcut-key:hover {
  background-color: var(--button-background-color-hover);
}

.varanis-shortcut-key:focus-visible {
  outline: 2px solid var(--focus-outline-color);
  outline-offset: 1px;
}

.varanis-shortcut-key[data-recording="true"] {
  border-color: var(--focus-outline-color);
  background-color: var(--button-background-color-active);
}

.varanis-shortcut-key.empty {
  color: var(--text-color-deemphasized);
}

.varanis-shortcut-key.duplicate {
  border-color: var(--text-color-error);
}

.varanis-shortcut-key kbd {
  padding: 1px 4px;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  background-color: var(--background-color-canvas);
  font: inherit;
  font-size: 0.95em;
  font-weight: 500;
}

.varanis-shortcut-note {
  grid-column: 1 / -1;
  margin: -2px 0 4px;
  color: var(--text-color-error);
  font-size: 0.9em;
}

.varanis-shortcut-note[hidden] {
  display: none;
}

.varanis-shortcut-reset {
  appearance: none;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--link-color);
  font: inherit;
  cursor: pointer;
}

.varanis-shortcut-reset:hover {
  text-decoration: underline;
}

.varanis-shortcut-reset[hidden] {
  display: none;
}

.varanis-shortcuts-reset-all[hidden] {
  display: none;
}

.varanis-shortcuts-empty {
  margin: 8px 0;
  color: var(--text-color-deemphasized);
}
"""

SB_BOOKMARKS_JS = """
// Bookmarks. One visible Bookmarks folder, one flat Shortcuts folder, and
// the New Tab pinned cache kept in step with the Shortcuts folder.
(function () {
  const CONTAINER_PREF = "varanis.bookmarks.container";
  const BOOKMARKS_PREF = "varanis.bookmarks.folder";
  const SHORTCUTS_PREF = "varanis.bookmarks.shortcuts";
  const MIGRATION_PREF = "varanis.migration.bookmarks.v1";
  const PINNED_PREF = "browser.newtabpage.pinned";
  const SHORTCUTS_CHANGED = "varanis-shortcuts-changed";
  const BOOKMARKS_TITLE = "Bookmarks";
  const SHORTCUTS_TITLE = "Shortcuts";
  const CONTAINER_TITLE = "Varanis Bookmarks";
  const { PlacesUtils } = ChromeUtils.importESModule(
    "resource://gre/modules/PlacesUtils.sys.mjs"
  );
  let bookmarksGuid = "";
  let shortcutsGuid = "";
  let syncing = false;
  let readyResolve;
  const ready = new Promise(resolve => {
    readyResolve = resolve;
  });

  function setPref(name, value) {
    if (Services.prefs.getStringPref(name, "") !== value) {
      Services.prefs.setStringPref(name, value);
    }
  }

  function pinnedEntries() {
    try {
      const value = JSON.parse(
        Services.prefs.getStringPref(PINNED_PREF, "[]")
      );
      return Array.isArray(value) ? value : [];
    } catch (e) {
      return [];
    }
  }

  function wantedEntries() {
    const out = [];
    const seen = new Set();
    for (const item of pinnedEntries()) {
      if (!item || !item.url || seen.has(item.url)) {
        continue;
      }
      seen.add(item.url);
      out.push({
        url: item.url,
        title: item.label || item.title || item.url,
      });
    }
    return out;
  }

  async function folderChildren(guid) {
    const tree = await PlacesUtils.promiseBookmarksTree(guid);
    return (tree?.children || []).map(node => ({
      guid: node.guid,
      title: node.title,
      type:
        node.type === PlacesUtils.TYPE_X_MOZ_PLACE_CONTAINER
          ? PlacesUtils.bookmarks.TYPE_FOLDER
          : PlacesUtils.bookmarks.TYPE_BOOKMARK,
      url: node.uri ? Services.io.newURI(node.uri) : null,
    }));
  }

  async function folderBookmarks(guid) {
    return (await folderChildren(guid)).filter(
      node =>
        node.type === PlacesUtils.bookmarks.TYPE_BOOKMARK && node.url
    );
  }

  async function ensureFolder(parentGuid, title) {
    const found = (await folderChildren(parentGuid)).find(
      node =>
        node.type === PlacesUtils.bookmarks.TYPE_FOLDER &&
        node.title === title
    );
    if (found) {
      return found;
    }
    return PlacesUtils.bookmarks.insert({
      parentGuid,
      type: PlacesUtils.bookmarks.TYPE_FOLDER,
      title,
      index: PlacesUtils.bookmarks.DEFAULT_INDEX,
    });
  }

  async function moveChildren(fromGuid, toGuid, skipGuid) {
    for (const node of await folderChildren(fromGuid)) {
      if (skipGuid && node.guid === skipGuid) {
        continue;
      }
      try {
        await PlacesUtils.bookmarks.moveToFolder(
          [node.guid],
          toGuid,
          PlacesUtils.bookmarks.DEFAULT_INDEX
        );
      } catch (e) {}
    }
  }

  async function migrate(containerGuid) {
    if (Services.prefs.getBoolPref(MIGRATION_PREF, false)) {
      return;
    }
    const bookmarks = PlacesUtils.bookmarks;
    await moveChildren(bookmarks.toolbarGuid, bookmarksGuid);
    await moveChildren(bookmarks.menuGuid, bookmarksGuid);
    await moveChildren(bookmarks.unfiledGuid, bookmarksGuid, containerGuid);
    await moveChildren(bookmarks.mobileGuid, bookmarksGuid);
    for (const node of await folderChildren(shortcutsGuid)) {
      if (node.type === bookmarks.TYPE_FOLDER) {
        await bookmarks
          .moveToFolder([node.guid], bookmarksGuid, bookmarks.DEFAULT_INDEX)
          .catch(() => {});
      }
    }
    const existing = new Set(
      (await folderBookmarks(shortcutsGuid)).map(node => node.url.spec)
    );
    for (const item of wantedEntries()) {
      if (existing.has(item.url)) {
        continue;
      }
      try {
        await bookmarks.insert({
          parentGuid: shortcutsGuid,
          type: bookmarks.TYPE_BOOKMARK,
          title: item.title,
          url: Services.io.newURI(item.url),
          index: bookmarks.DEFAULT_INDEX,
        });
        existing.add(item.url);
      } catch (e) {}
    }
    Services.prefs.setBoolPref(MIGRATION_PREF, true);
  }

  async function prefFromFolder() {
    if (syncing) {
      return;
    }
    const entries = (await folderBookmarks(shortcutsGuid)).map(node => ({
      url: node.url.spec,
      label: node.title || node.url.spec,
      title: node.title || node.url.spec,
    }));
    const next = JSON.stringify(entries);
    if (Services.prefs.getStringPref(PINNED_PREF, "[]") === next) {
      return;
    }
    syncing = true;
    try {
      Services.prefs.setStringPref(PINNED_PREF, next);
      Services.obs.notifyObservers(null, SHORTCUTS_CHANGED);
    } finally {
      syncing = false;
    }
  }

  async function folderFromPref() {
    if (syncing) {
      return;
    }
    const wanted = wantedEntries();
    const bookmarks = PlacesUtils.bookmarks;
    const current = await folderBookmarks(shortcutsGuid);
    const wantedUrls = new Set(wanted.map(item => item.url));
    for (const node of current) {
      if (!wantedUrls.has(node.url.spec)) {
        await bookmarks.remove(node.guid).catch(() => {});
      }
    }
    const byUrl = new Map(current.map(node => [node.url.spec, node]));
    for (const item of wanted) {
      const node = byUrl.get(item.url);
      if (!node) {
        try {
          await bookmarks.insert({
            parentGuid: shortcutsGuid,
            type: bookmarks.TYPE_BOOKMARK,
            title: item.title,
            url: Services.io.newURI(item.url),
            index: bookmarks.DEFAULT_INDEX,
          });
        } catch (e) {}
      } else if ((node.title || "") !== item.title) {
        await bookmarks
          .update({ guid: node.guid, title: item.title })
          .catch(() => {});
      }
    }
    const after = await folderBookmarks(shortcutsGuid);
    const finalByUrl = new Map(after.map(node => [node.url.spec, node]));
    for (let index = 0; index < wanted.length; index++) {
      const node = finalByUrl.get(wanted[index].url);
      if (node) {
        await bookmarks
          .moveToFolder([node.guid], shortcutsGuid, index)
          .catch(() => {});
      }
    }
  }

  let folderTimer = 0;
  let prefTimer = 0;
  const folderEvent = () => {
    clearTimeout(folderTimer);
    folderTimer = setTimeout(() => {
      prefFromFolder().catch(console.error);
    }, 80);
  };
  const prefEvent = () => {
    clearTimeout(prefTimer);
    prefTimer = setTimeout(() => {
      folderFromPref().catch(console.error);
    }, 80);
  };
  const placesEvents = events => {
    for (const event of events) {
      if (
        (event.type === "bookmark-added" ||
          event.type === "bookmark-moved") &&
        event.parentGuid === shortcutsGuid &&
        event.itemType === PlacesUtils.bookmarks.TYPE_FOLDER
      ) {
        PlacesUtils.bookmarks
          .moveToFolder(
            [event.guid],
            bookmarksGuid,
            PlacesUtils.bookmarks.DEFAULT_INDEX
          )
          .catch(console.error);
      }
    }
    folderEvent();
  };

  async function init() {
    const container = await ensureFolder(
      PlacesUtils.bookmarks.unfiledGuid,
      CONTAINER_TITLE
    );
    const bookmarks = await ensureFolder(container.guid, BOOKMARKS_TITLE);
    const shortcuts = await ensureFolder(container.guid, SHORTCUTS_TITLE);
    bookmarksGuid = bookmarks.guid;
    shortcutsGuid = shortcuts.guid;
    setPref(CONTAINER_PREF, container.guid);
    setPref(BOOKMARKS_PREF, bookmarksGuid);
    setPref(SHORTCUTS_PREF, shortcutsGuid);
    await migrate(container.guid);
    await prefFromFolder();
    PlacesUtils.observers.addListener(
      [
        "bookmark-added",
        "bookmark-removed",
        "bookmark-moved",
        "bookmark-title-changed",
        "bookmark-url-changed",
      ],
      placesEvents
    );
    Services.prefs.addObserver(PINNED_PREF, prefEvent);
    readyResolve();
  }

  window.VaranisBookmarks = {
    ready,
    get bookmarksGuid() {
      return bookmarksGuid;
    },
    get shortcutsGuid() {
      return shortcutsGuid;
    },
    async openFolder(which) {
      await ready;
      PlacesCommandHook.showPlacesOrganizer(
        which === "shortcuts" ? shortcutsGuid : bookmarksGuid
      );
    },
  };

  document.addEventListener(
    "command",
    event => {
      if (event.target.id === "panelMenu_bookmarksFolder") {
        window.VaranisBookmarks.openFolder("bookmarks");
      } else if (event.target.id === "panelMenu_shortcutsFolder") {
        window.VaranisBookmarks.openFolder("shortcuts");
      } else if (event.target.id === "varanisBookmarksMenuFolder") {
        window.VaranisBookmarks.openFolder("bookmarks");
      } else if (event.target.id === "varanisShortcutsMenuFolder") {
        window.VaranisBookmarks.openFolder("shortcuts");
      }
    },
    true
  );

  function startBookmarks() {
    init().catch(error => {
      console.error("Varanis bookmarks:", error);
      readyResolve();
    });
  }

  if (document.readyState === "complete") {
    window.setTimeout(startBookmarks, 1000);
  } else {
    window.addEventListener(
      "load",
      () => window.setTimeout(startBookmarks, 1000),
      { once: true }
    );
  }
})();
"""

VARANIS_APP_JS = """
// Varanis app window install entry.
window.VaranisInstallApp = async function () {
  const { TaskbarTabs } = ChromeUtils.importESModule(
    "resource:///modules/taskbartabs/TaskbarTabs.sys.mjs"
  );
  try {
    await TaskbarTabs.moveTabIntoTaskbarTab(gBrowser.selectedTab);
  } catch (e) {
    console.error("Varanis: app window install failed", e);
  }
};

window.addEventListener("load", () => {
  const command = document.getElementById("varanis-install-app");
  const button = document.getElementById("taskbar-tabs-button");
  const popup = document.getElementById("appMenu-popup");
  if (!command) {
    return;
  }
  command.addEventListener("command", () => {
    window.VaranisInstallApp();
  });
  const update = () => {
    const item = document.getElementById("appMenu-install-app");
    if (!item) {
      return;
    }
    item.hidden =
      document.documentElement.hasAttribute("taskbartab") ||
      !button ||
      button.hidden;
  };
  // The app menu view is a template until the panel opens.
  popup?.addEventListener("popupshowing", () => window.setTimeout(update, 50));
  popup?.addEventListener("popupshown", update);
  update();
});

// Sidebar pages are separate documents. Mark their root in private windows so
// they use the private palette.
window.addEventListener("load", () => {
  const sidebar = document.getElementById("sidebar");
  if (!sidebar) {
    return;
  }
  const markPrivateSidebar = () => {
    let doc = null;
    try {
      doc = sidebar.contentDocument;
    } catch (e) {
      return;
    }
    const root = doc?.documentElement;
    if (!root) {
      return;
    }
    if (document.documentElement.hasAttribute("privatebrowsingmode")) {
      root.setAttribute("varanis-private", "");
    } else {
      root.removeAttribute("varanis-private");
    }
  };
  sidebar.addEventListener("load", markPrivateSidebar, true);
  markPrivateSidebar();
});
"""

VARANIS_TABDRAG_JS = r"""
// Varanis tab drag.
// Native DnD stays as the transport. This controller owns the drag image,
// the placeholder, hit testing, group targets and window drops.
(function () {
  const XHTML = "http://www.w3.org/1999/xhtml";
  const TAB_DROP_TYPE = "application/x-moz-tabbrowser-tab";
  const EDGE_SCROLL = 26;
  const SCROLL_STEP = 18;
  const GROUP_CENTER = 0.25;
  const GROUP_DWELL = 500;
  const GROUP_MOVE = 3;
  const GROUP_LEAVE = 14;
  const STABLE_COUNT = 2;
  const TOOLBAR_DROP_TARGETS =
    "#personal-bookmarks, #home-button, #downloads-button, #bookmarks-menu-button, #bookmarks-toolbar";

  function isTabDrag(event) {
    const types = event.dataTransfer?.types;
    return !!types && Array.from(types).includes(TAB_DROP_TYPE);
  }

  function isExternalDrag(event) {
    const types = event.dataTransfer?.types;
    if (!types) {
      return false;
    }
    const list = Array.from(types);
    return (
      !list.includes(TAB_DROP_TYPE) &&
      (list.includes("text/uri-list") ||
        list.includes("text/plain") ||
        list.includes("text/x-moz-url"))
    );
  }

  function draggedElement(event) {
    const dt = event.dataTransfer;
    if (!dt) {
      return null;
    }
    try {
      return dt.mozGetDataAt(TAB_DROP_TYPE, 0);
    } catch (e) {
      return null;
    }
  }

  function dragSourceWindow(element) {
    return element?.documentGlobal || element?.ownerDocument?.defaultView || null;
  }

  function isTab(element) {
    return element?.localName === "tab";
  }

  function isGroupLabel(element) {
    return !!element && element.classList?.contains("tab-group-label");
  }

  function isSplitView(element) {
    return element?.localName === "tab-split-view-wrapper";
  }

  function isDragElement(element) {
    return isTab(element) || isGroupLabel(element) || isSplitView(element);
  }

  function movingElementsFor(element) {
    const data = element?._dragData;
    const list = data?.movingTabs || [element];
    return Array.from(list).filter(Boolean);
  }

  function primaryTabFor(element) {
    if (isTab(element)) {
      return element;
    }
    if (isGroupLabel(element)) {
      const group = element.group;
      return group?.tabs?.find(tab => tab.selected) || group?.tabs?.[0] || null;
    }
    if (isSplitView(element)) {
      return element.tabs?.find(tab => tab.selected) || element.tabs?.[0] || null;
    }
    return null;
  }

  function groupForElement(element) {
    return element?.group || element?.closest?.("tab-group") || null;
  }

  function groupForElements(elements) {
    const groups = new Set();
    for (const element of elements) {
      const group = groupForElement(element);
      if (group) {
        groups.add(group);
      }
    }
    return groups.size === 1 ? [...groups][0] : null;
  }

  function visualTabFor(element) {
    if (isTab(element)) {
      return element;
    }
    if (isSplitView(element)) {
      return element.tabs?.find(tab => tab.selected) || element.tabs?.[0] || null;
    }
    return null;
  }

  function backgroundRectFor(element) {
    if (isGroupLabel(element)) {
      return element.getBoundingClientRect();
    }
    const tab = visualTabFor(element);
    if (tab) {
      const background = tab.querySelector(".tab-background");
      if (background) {
        return background.getBoundingClientRect();
      }
    }
    return element.getBoundingClientRect();
  }

  function resetGroupDragState(element) {
    if (!isGroupLabel(element)) {
      return;
    }
    const group = element.group;
    if (!group) {
      return;
    }
    const win = element.documentGlobal || element.ownerDocument?.defaultView;
    const container = win?.gBrowser?.tabContainer;
    try {
      container?.tabDragAndDrop?._setIsDraggingTabGroup(group, false);
    } catch (e) {}
    try {
      if (element._dragData?.expandGroupOnDrop) {
        group.collapsed = false;
      }
    } catch (e) {}
  }

  function dragServiceActive() {
    try {
      const service = Cc["@mozilla.org/widget/dragservice;1"].getService(
        Ci.nsIDragService
      );
      return !!service.getCurrentSession();
    } catch (e) {
      return true;
    }
  }

  class VaranisTabDragController {
    constructor(win) {
      this.win = win;
      this.doc = win.document;
      this.root = this.doc.documentElement;
      this.active = false;
      this.mode = "";
      this.testMode = false;
      this.tab = null;
      this.movingElements = [];
      this.movingCount = 0;
      this.primaryTab = null;
      this.movingGroup = null;
      this.movingPinned = false;
      this.hasPinned = false;
      this.block = false;
      this.placeholderFull = false;
      this.groupDragLabel = null;
      this.splitDrag = false;
      this.sourceIndexes = [];
      this.dragImageRect = null;
      this.dragImageBgRect = null;
      this.dragImageWidth = 0;
      this.dragImageHeight = 0;
      this.dragSize = 0;
      this.dt = null;
      this.sourceWindow = null;
      this.vertical = false;
      this.grid = false;
      this.pinned = false;
      this.sourceIndex = -1;
      this.elements = [];
      this.items = [];
      this.shifts = new Map();
      this.insertIndex = 0;
      this.pendingIndex = null;
      this.pendingCount = 0;
      this.groupCandidate = null;
      this.groupEl = null;
      this.groupActive = false;
      this.groupDwellTimer = 0;
      this.groupDwellItem = null;
      this.groupDwellX = 0;
      this.groupDwellY = 0;
      this.groupCueX = 0;
      this.groupCueY = 0;
      this.scrollTimer = 0;
      this.watchTimer = 0;
      this.placeholder = null;
      this.spacer = null;
      this.spacerSize = 0;
      this.dragImage = null;
      this.nativeDragImage = null;
      this.shield = null;
      this.morph = null;
      this.hint = null;
      this.hostRect = null;
      this.dropZone = "center";
      this.splitPartner = null;
      this.shieldRectCache = null;
      this.pointerX = 0;
      this.pointerY = 0;
      this.dragRect = null;
      this.dragBgRect = null;
      this.dragSize = 0;
      this.detachPending = false;
      this.handled = false;
      this.external = false;
      this.canceling = false;
      this.cancelTimer = 0;
      this.placeholderTimer = 0;
      this.spacerRemoveTimer = 0;

      this.onDragStart = this.onDragStart.bind(this);
      this.onDragEnd = this.onDragEnd.bind(this);
      this.onWindowDragEnter = this.onWindowDragEnter.bind(this);
      this.onWindowDragOver = this.onWindowDragOver.bind(this);
      this.onWindowDragLeave = this.onWindowDragLeave.bind(this);
      this.onWindowDrop = this.onWindowDrop.bind(this);
      this.onDocumentDrop = this.onDocumentDrop.bind(this);
      this.onShieldDragOver = this.onShieldDragOver.bind(this);
      this.onShieldDragLeave = this.onShieldDragLeave.bind(this);
      this.onShieldDrop = this.onShieldDrop.bind(this);
      this.onScroll = this.onScroll.bind(this);
      this.onResize = this.onResize.bind(this);

      this.tabContainer().addEventListener("dragstart", this.onDragStart);
      win.addEventListener("dragend", this.onDragEnd, true);
      win.addEventListener("dragenter", this.onWindowDragEnter, true);
      win.addEventListener("dragover", this.onWindowDragOver, true);
      win.addEventListener("dragleave", this.onWindowDragLeave, true);
      win.addEventListener("drop", this.onWindowDrop, true);
      this.doc.addEventListener("drop", this.onDocumentDrop, true);
      win.addEventListener("resize", this.onResize);
      this.tabContainer().arrowScrollbox.addEventListener(
        "scroll",
        this.onScroll,
        true
      );
    }

    tabContainer() {
      return this.win.gBrowser.tabContainer;
    }

    onDragStart(event) {
      if (!isTabDrag(event) || this.root.hasAttribute("taskbartab")) {
        return;
      }
      const element = draggedElement(event);
      if (!isDragElement(element) || !element._dragData) {
        return;
      }
      const moving = movingElementsFor(element);
      if (!moving.length || !moving.every(isDragElement)) {
        return;
      }
      if (this.active) {
        this.cleanup();
      }
      try {
        this.startMove(element, event, moving);
      } catch (e) {
        console.error("Varanis tab drag:", e);
        this.cleanup();
      }
    }

    startMove(element, event, moving) {
      this.active = true;
      this.mode = "move";
      this.dragSize = 0;
      this.tab = element;
      this.movingElements = moving;
      this.movingCount = moving.length;
      this.primaryTab = primaryTabFor(element);
      this.splitPartner = null;
      if (moving.length === 1 && isTab(moving[0])) {
        const gb = this.win.gBrowser;
        const selected = gb.selectedTab;
        if (selected && selected !== moving[0] && !selected.closing) {
          this.splitPartner = selected;
        } else {
          const tabs = gb.tabs;
          const at = tabs.indexOf(moving[0]);
          this.splitPartner =
            tabs.slice(at + 1).find(tab => !tab.closing) ||
            tabs
              .slice(0, at)
              .reverse()
              .find(tab => !tab.closing) ||
            null;
        }
      }
      this.movingGroup = groupForElements(moving);
      this.movingPinned =
        moving.length > 0 &&
        moving.every(item => isTab(item) && item.pinned);
      this.hasPinned = moving.some(item => isTab(item) && item.pinned);
      if (this.hasPinned && !this.movingPinned) {
        this.cleanup();
        return false;
      }
      this.pinned = this.movingPinned;
      this.groupDragLabel = isGroupLabel(element) ? element : null;
      this.splitDrag = isSplitView(element);
      this.dt = event.dataTransfer;
      try {
        this.dt.effectAllowed = "move";
      } catch (e) {}
      this.sourceWindow = this.win;
      this.tabContainerCache = this.tabContainer();
      this.vertical = this.tabContainerCache.verticalMode;
      if (this.groupDragLabel) {
        const group = this.groupDragLabel.group;
        if (group && !group.collapsed) {
          if (this.groupDragLabel._dragData) {
            this.groupDragLabel._dragData.expandGroupOnDrop = true;
          }
          group.collapsed = true;
        }
        try {
          this.tabContainerCache.tabDragAndDrop?._setIsDraggingTabGroup(
            group,
            true
          );
        } catch (e) {}
      }
      this.elements = Array.from(this.tabContainerCache.dragAndDropElements);
      moving.sort(
        (a, b) => this.elements.indexOf(a) - this.elements.indexOf(b)
      );
      const indexes = moving.map(item => this.elements.indexOf(item));
      if (indexes.some(index => index < 0)) {
        this.cleanup();
        return false;
      }
      const first = Math.min(...indexes);
      const last = Math.max(...indexes);
      if (last - first + 1 !== moving.length) {
        this.cleanup();
        return false;
      }
      this.sourceIndexes = indexes;
      this.sourceIndex = first;
      this.grid =
        this.movingPinned &&
        moving.length === 1 &&
        isTab(element) &&
        this.tabContainerCache.isContainerVerticalPinnedGrid(element);
      this.block =
        moving.length > 1 || isGroupLabel(element) || isSplitView(element);
      this.placeholderFull = this.block;
      this.shifts = new Map();
      this.insertIndex = this.sourceIndex;
      this.pendingIndex = this.sourceIndex;
      this.pendingCount = 0;
      this.groupCandidate = null;
      this.groupEl = null;
      this.groupActive = false;
      this.groupDwellItem = null;
      this.groupDwellX = 0;
      this.groupDwellY = 0;
      this.groupCueX = 0;
      this.groupCueY = 0;
      this.gridTarget = null;
      this.detachPending = false;
      this.handled = false;
      this.setDragAttributes();
      this.tabContainerElement().getBoundingClientRect();
      this.buildGeometry();
      if (element._dragData) {
        element._dragData.offsetX = this.dragImageRect.width / 2;
        element._dragData.offsetY = this.dragImageRect.height / 2;
      }
      this.createPlaceholder();
      this.createShield();
      this.createDragImage();
      for (const item of moving) {
        item.style.visibility = "hidden";
        item.setAttribute("fg-tab-dragging", "");
      }
      this.setPointer(event);
      this.updateVisuals(this.inStrip(this.pointerX, this.pointerY));
      this.watch();
      return true;
    }

    startTarget(element, event, external = false) {
      this.active = true;
      this.mode = "target";
      this.dragSize = 0;
      this.external = external;
      this.canceling = false;
      this.tab = element;
      this.movingElements = element
        ? movingElementsFor(element).filter(isDragElement)
        : [];
      this.movingCount = this.movingElements.length;
      this.primaryTab = element ? primaryTabFor(element) : null;
      this.splitPartner = null;
      if (
        this.movingElements.length === 1 &&
        isTab(this.movingElements[0]) &&
        this.win.gBrowser.selectedTab &&
        !this.win.gBrowser.selectedTab.closing
      ) {
        this.splitPartner = this.win.gBrowser.selectedTab;
      }
      this.movingGroup = element
        ? groupForElements(this.movingElements)
        : null;
      this.movingPinned =
        !external &&
        this.movingElements.length > 0 &&
        this.movingElements.every(item => isTab(item) && item.pinned);
      this.pinned = this.movingPinned;
      this.groupDragLabel = null;
      this.splitDrag = element ? isSplitView(element) : false;
      this.dt = event.dataTransfer;
      this.sourceWindow = element ? dragSourceWindow(element) : null;
      this.tabContainerCache = this.tabContainer();
      this.vertical = this.tabContainerCache.verticalMode;
      this.grid = false;
      this.elements = Array.from(
        this.tabContainerCache.dragAndDropElements
      ).filter(element => {
        const rect = element.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
      });
      this.sourceIndex = -1;
      this.block = external
        ? false
        : this.movingCount > 1 ||
          isGroupLabel(element) ||
          isSplitView(element);
      this.placeholderFull = external ? true : this.block;
      this.shifts = new Map();
      this.insertIndex = external ? this.win.gBrowser.pinnedTabCount : 0;
      this.pendingIndex = null;
      this.pendingCount = 0;
      this.groupCandidate = null;
      this.groupEl = null;
      this.groupActive = false;
      this.groupDwellItem = null;
      this.groupDwellX = 0;
      this.groupDwellY = 0;
      this.groupCueX = 0;
      this.groupCueY = 0;
      this.gridTarget = null;
      this.detachPending = false;
      this.handled = false;
      if (external) {
        const container = this.tabContainerElement();
        container.setAttribute("fg-custom-tab-drag", "");
        this.root.setAttribute("fg-custom-tab-drag", "");
      } else {
        this.setDragAttributes();
      }
      this.root.setAttribute("fg-target-drag", "");
      if (external) {
        this.root.setAttribute("fg-external-tab-drag", "");
      }
      this.tabContainerElement().getBoundingClientRect();
      this.buildGeometry();
      this.createPlaceholder();
      if (!external) {
        this.createShield();
      }
      this.setPointer(event);
      if (!external) {
        this.createTargetDragImage();
      }
      this.updateVisuals(this.inStrip(this.pointerX, this.pointerY));
      this.watch();
    }

    startExternal(event) {
      if (this.active) {
        this.cleanup();
      }
      this.startTarget(null, event, true);
    }

    onExternalDragOver(event) {
      if (this.canceling) {
        this.resumeDrag();
      }
      if (!this.active || !this.external) {
        if (this.active) {
          this.cleanup();
        }
        this.startExternal(event);
      }
      this.setPointer(event);
      if (!this.inStrip(this.pointerX, this.pointerY)) {
        this.updateVisuals(false);
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      try {
        event.dataTransfer.dropEffect = "copy";
      } catch (e) {}
      this.updateVisuals(true);
    }

    commitExternalDrop(event) {
      if (!this.active || !this.external) {
        return;
      }
      if (this.placeholder?.hidden) {
        this.cleanup();
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      try {
        event.dataTransfer.dropEffect = "copy";
      } catch (e) {}

      const types = Array.from(event.dataTransfer.types || []);
      const plainOnly =
        !types.includes("text/uri-list") &&
        !types.includes("text/x-moz-url") &&
        !event.dataTransfer.files.length;
      let links = [];
      if (!plainOnly) {
        try {
          links = Services.droppedLinkHandler.dropLinks(event, true);
        } catch (e) {}
      }
      let urls = links
        .map(link => link.url)
        .filter(url => typeof url === "string" && url.length);
      let searchText = "";
      if (!urls.length) {
        const raw = (
          event.dataTransfer.getData("text/uri-list") ||
          event.dataTransfer.getData("text/plain") ||
          ""
        )
          .replace(/\s+/g, " ")
          .trim();
        if (raw && !/^\s*(javascript|data):/i.test(raw)) {
          const flags =
            Ci.nsIURIFixup.FIXUP_FLAG_FIX_SCHEME_TYPOS |
            Ci.nsIURIFixup.FIXUP_FLAG_ALLOW_KEYWORD_LOOKUP;
          let info = null;
          try {
            info = Services.uriFixup.getFixupURIInfo(raw, flags);
          } catch (e) {}
          if (info?.fixedURI && !info.keywordProviderId) {
            urls = [info.fixedURI.spec];
          } else {
            searchText = raw;
          }
        }
      }
      if (!urls.length && searchText) {
        urls = [searchText];
      }
      if (!urls.length) {
        this.cleanup();
        return;
      }
      let inBackground = Services.prefs.getBoolPref(
        "browser.tabs.loadInBackground"
      );
      if (event.shiftKey) {
        inBackground = !inBackground;
      }
      const gb = this.win.gBrowser;
      const stockElements = Array.from(gb.tabContainer.dragAndDropElements);
      const target = this.items[this.insertIndex]?.element || null;
      const lastVisible = this.items.at(-1)?.element || null;
      let index = target
        ? stockElements.indexOf(target)
        : lastVisible
          ? stockElements.indexOf(lastVisible) + 1
          : stockElements.length;
      if (index < 0) {
        index = stockElements.length;
      }
      if (index < gb.pinnedTabCount) {
        index = gb.pinnedTabCount;
      }
      const nextItem = stockElements[index];
      const tabGroup = isTab(nextItem) && nextItem.group;
      const userContextId =
        gb.selectedTab?.getAttribute("usercontextid") || 0;
      let policyContainer;
      let triggeringPrincipal;
      try {
        policyContainer =
          Services.droppedLinkHandler.getPolicyContainer(event);
        triggeringPrincipal =
          Services.droppedLinkHandler.getTriggeringPrincipal(event);
      } catch (e) {}
      if (!triggeringPrincipal) {
        triggeringPrincipal =
          Services.scriptSecurityManager.getSystemPrincipal();
      }
      this.cleanup();
      (async () => {
        if (
          urls.length >=
          Services.prefs.getIntPref("browser.tabs.maxOpenBeforeWarn")
        ) {
          const answer =
            await gb.OpenInTabsUtils.promiseConfirmOpenInTabs(
              urls.length,
              this.win
            );
          if (!answer) {
            return;
          }
        }
        gb.loadTabs(urls, {
          inBackground,
          replace: false,
          allowThirdPartyFixup: true,
          elementIndex: index,
          tabGroup: tabGroup || null,
          userContextId,
          triggeringPrincipal,
          policyContainer,
        });
      })();
    }

    tabContainerElement() {
      return this.tabContainerCache || this.tabContainer();
    }

    dragElement() {
      return this.tab;
    }

    shiftElement(element) {
      if (isGroupLabel(element)) {
        return element.closest(".tab-group-label-container") || element;
      }
      return element;
    }

    targetSlotCount() {
      let count = 0;
      for (const element of this.movingElements) {
        count += isSplitView(element) ? Math.max(1, element.tabs?.length || 1) : 1;
      }
      return Math.max(1, count || this.movingCount);
    }

    buildGeometry() {
      const vertical = this.vertical;
      const items = this.elements.map((element, index) => {
        const shiftEl = this.shiftElement(element);
        const shift = this.shifts.get(shiftEl) || 0;
        const rect = element.getBoundingClientRect();
        const start = (vertical ? rect.top : rect.left) - shift;
        return {
          element,
          shiftEl,
          index,
          rect,
          start,
          size: vertical ? rect.height : rect.width,
          centerX: rect.left + rect.width / 2,
          centerY: rect.top + rect.height / 2,
        };
      });
      this.items = items;
      const host = this.vertical
        ? this.doc.getElementById("vertical-tabs-container")
        : this.doc.getElementById("TabsToolbar");
      this.hostRect = (host || this.tabContainerElement()).getBoundingClientRect();
      const primaryRect = this.tab ? this.tab.getBoundingClientRect() : null;
      const first = this.movingElements[0] || this.tab;

      if (this.mode === "move") {
        this.dragRect = primaryRect;
        this.dragBgRect =
          isSplitView(this.tab) || isGroupLabel(this.tab)
            ? primaryRect
            : backgroundRectFor(first);
        this.dragImageRect = primaryRect;
        this.dragImageBgRect =
          isSplitView(this.tab) || isGroupLabel(this.tab)
            ? primaryRect
            : backgroundRectFor(first);
        this.dragSize = this.movingElements.reduce((total, element) => {
          const rect = element.getBoundingClientRect();
          return total + (vertical ? rect.height : rect.width);
        }, 0);
      } else {
        // A cross-window drop takes the geometry from this window. Source
        // tabs can be a different size when one window has fewer tabs, so
        // the source width must never reach the destination placeholder.
        const pinnedCount = this.win.gBrowser.pinnedTabCount;
        const tabs = items.filter(item => isTab(item.element));
        const matches = item =>
          this.pinned ? item.index < pinnedCount : item.index >= pinnedCount;
        const sample =
          tabs.find(
            item =>
              matches(item) &&
              !item.element.selected &&
              !item.element.multiselected
          ) ||
          tabs.find(matches) ||
          tabs[0];
        const scrollBox = this.tabContainerCache.arrowScrollbox.getBoundingClientRect();
        const fallbackSize = vertical ? 34 : Math.min(160, scrollBox.width);
        const fallbackRect = {
          left: scrollBox.left,
          top: scrollBox.top,
          width: vertical ? scrollBox.width : fallbackSize,
          height: vertical ? fallbackSize : scrollBox.height,
        };
        const sampleRect = sample ? sample.rect : primaryRect || fallbackRect;
        const sampleBackground = sample
          ? sample.element.querySelector(".tab-background")
          : null;
        const sampleBgRect = sampleBackground
          ? sampleBackground.getBoundingClientRect()
          : sampleRect;
        this.dragRect = sampleRect;
        this.dragBgRect = sampleBgRect;
        this.dragImageRect = sampleRect;
        this.dragImageBgRect = sampleBgRect;
        const sampleSize = vertical ? sampleRect.height : sampleRect.width;
        this.dragSize = sampleSize * this.targetSlotCount();
      }
      if (!this.dragSize) {
        this.dragSize = vertical ? 34 : 160;
      }
    }

    createPlaceholder() {
      if (this.placeholder) {
        return;
      }
      const placeholder = this.doc.createElementNS(XHTML, "div");
      placeholder.id = "varanis-tab-drop-placeholder";
      placeholder.setAttribute("aria-hidden", "true");
      placeholder.hidden = true;
      this.root.appendChild(placeholder);
      this.placeholder = placeholder;
    }

    createDragImage() {
      if (this.dragImage || this.mode !== "move") {
        return;
      }
      const rect =
        this.dragImageRect ||
        this.dragRect ||
        this.tab.getBoundingClientRect();
      if (isSplitView(this.tab)) {
        this.createSplitDragImage(rect);
        return;
      }
      const bgRect = this.dragImageBgRect || rect;
      const visual = visualTabFor(this.tab);
      const background = visual?.querySelector?.(".tab-background");
      const bgStyle = getComputedStyle(background || visual || this.tab);
      const colorStyle = getComputedStyle(visual || this.tab);
      const image = this.doc.createElementNS(XHTML, "div");
      image.className = "varanis-tab-drag-image";
      image.setAttribute("aria-hidden", "true");
      image.style.width = `${Math.round(rect.width)}px`;
      image.style.height = `${Math.round(rect.height)}px`;
      this.dragImageWidth = Math.round(rect.width);
      this.dragImageHeight = Math.round(rect.height);

      const surface = this.doc.createElementNS(XHTML, "div");
      surface.className = "varanis-tab-drag-surface";
      if (isGroupLabel(this.tab)) {
        surface.classList.add("varanis-tab-drag-group");
        if (parseFloat(getComputedStyle(this.tab).fontSize) === 0) {
          surface.dataset.collapsed = "";
        }
      }
      surface.style.left = `${Math.round(bgRect.left - rect.left)}px`;
      surface.style.top = `${Math.round(bgRect.top - rect.top)}px`;
      surface.style.width = `${Math.round(bgRect.width)}px`;
      surface.style.height = `${Math.round(bgRect.height)}px`;
      surface.style.backgroundColor = bgStyle.backgroundColor;
      surface.style.borderColor =
        visual?.selected || this.tab.selected
          ? "var(--tab-border-color-accent, var(--fg-accent))"
          : bgStyle.borderColor;
      surface.style.color = colorStyle.color;

      if (visual) {
        const sourceIcon =
          visual.querySelector(".tab-icon-image") || visual;
        const sourceStyle = getComputedStyle(sourceIcon);
        const icon = this.doc.createElementNS(XHTML, "span");
        icon.className = "varanis-tab-drag-icon";
        const image = sourceStyle.listStyleImage;
        if (image && image !== "none") {
          icon.style.backgroundImage = image;
        } else {
          icon.style.backgroundImage = `url(${
            visual.getAttribute("image") ||
            this.win.gBrowser.getIcon(visual) ||
            "chrome://branding/content/favicon.svg"
          })`;
        }
        icon.style.fill = sourceStyle.color;
        if (sourceStyle.filter && sourceStyle.filter !== "none") {
          icon.style.filter = sourceStyle.filter;
        }
        surface.appendChild(icon);
      }

      const label = this.doc.createElementNS(XHTML, "span");
      label.className = "varanis-tab-drag-label";
      if (visual) {
        label.textContent = visual.getAttribute("label") || "";
      } else if (isGroupLabel(this.tab)) {
        label.textContent =
          this.tab.getAttribute("label") ||
          this.tab.label ||
          this.tab.group?.label ||
          "";
      } else {
        label.textContent = "";
      }
      surface.appendChild(label);

      if (this.movingCount === 1 && this.pinned) {
        label.remove();
        surface.style.paddingInline = "0";
        surface.style.justifyContent = "center";
      } else {
        const count =
          this.movingCount > 1
            ? `+${this.movingCount - 1}`
            : isSplitView(this.tab)
              ? String(this.tab.tabs.length)
              : "";
        if (count) {
          const badge = this.doc.createElementNS(XHTML, "span");
          badge.className = "varanis-tab-drag-badge";
          badge.textContent = count;
          surface.appendChild(badge);
        }
      }

      image.appendChild(surface);
      this.finishDragImage(image);
    }

    createSplitDragImage(rect) {
      const wrapper = this.tab;
      const image = this.doc.createElementNS(XHTML, "div");
      image.className = "varanis-tab-drag-image";
      image.setAttribute("aria-hidden", "true");
      image.style.width = `${Math.round(rect.width)}px`;
      image.style.height = `${Math.round(rect.height)}px`;
      this.dragImageWidth = Math.round(rect.width);
      this.dragImageHeight = Math.round(rect.height);

      const surface = this.doc.createElementNS(XHTML, "div");
      surface.className = "varanis-tab-drag-split";
      surface.dataset.orient = this.vertical ? "vertical" : "horizontal";

      for (const tab of wrapper.tabs || []) {
        const pane = this.doc.createElementNS(XHTML, "div");
        pane.className = "varanis-tab-drag-split-pane";
        if (tab.selected) {
          pane.setAttribute("selected", "");
        }
        const sourceIcon = tab.querySelector(".tab-icon-image") || tab;
        const sourceStyle = getComputedStyle(sourceIcon);
        const icon = this.doc.createElementNS(XHTML, "span");
        icon.className = "varanis-tab-drag-icon";
        const styleImage = sourceStyle.listStyleImage;
        if (styleImage && styleImage !== "none") {
          icon.style.backgroundImage = styleImage;
        } else {
          icon.style.backgroundImage = `url(${
            tab.getAttribute("image") ||
            this.win.gBrowser.getIcon(tab) ||
            "chrome://branding/content/favicon.svg"
          })`;
        }
        icon.style.fill = getComputedStyle(tab).color;
        if (sourceStyle.filter && sourceStyle.filter !== "none") {
          icon.style.filter = sourceStyle.filter;
        }
        pane.appendChild(icon);

        const label = this.doc.createElementNS(XHTML, "span");
        label.className = "varanis-tab-drag-label";
        label.textContent = tab.getAttribute("label") || "";
        pane.appendChild(label);
        surface.appendChild(pane);
      }
      image.appendChild(surface);
      this.finishDragImage(image);
    }

    finishDragImage(image) {
      this.root.appendChild(image);
      this.dragImage = image;

      // A fully transparent native image is ignored and Firefox falls back
      // to the generic document icon. Use a 1px near transparent surface so
      // the native image is accepted and none of its pixels are visible.
      const native = this.doc.createElementNS(XHTML, "div");
      native.style.position = "fixed";
      native.style.left = "0";
      native.style.top = "0";
      native.style.width = "1px";
      native.style.height = "1px";
      native.style.backgroundColor = "rgba(0, 0, 0, 0.01)";
      native.style.pointerEvents = "none";
      native.style.zIndex = "-1";
      native.setAttribute("aria-hidden", "true");
      this.root.appendChild(native);
      this.nativeDragImage = native;
      try {
        this.dt.setDragImage(native, 0, 0);
      } catch (e) {
        console.error("Varanis tab drag image:", e);
      }
    }

    positionDragImage(overStrip = null) {
      if (!this.dragImage) {
        return;
      }
      const width =
        this.dragImageWidth ||
        this.dragImageRect?.width ||
        this.dragImage.offsetWidth;
      const height =
        this.dragImageHeight ||
        this.dragImageRect?.height ||
        this.dragImage.offsetHeight;
      const snap =
        this.mode === "move" &&
        (overStrip ?? this.inStrip(this.pointerX, this.pointerY));
      let left;
      let top;
      if (snap) {
        const hostRect =
          this.hostRect ||
          (this.vertical
            ? this.doc
                .getElementById("vertical-tabs-container")
                ?.getBoundingClientRect()
            : this.doc.getElementById("TabsToolbar")?.getBoundingClientRect());
        if (!hostRect) {
          return;
        }
        if (this.vertical) {
          left = hostRect.left + Math.max(0, (hostRect.width - width) / 2);
          top = this.pointerY - height / 2;
          top = Math.max(hostRect.top, Math.min(hostRect.bottom - height, top));
        } else {
          left = this.pointerX - width / 2;
          left = Math.max(hostRect.left, Math.min(hostRect.right - width, left));
          top = hostRect.top + Math.max(0, (hostRect.height - height) / 2);
        }
      } else {
        left = this.pointerX - width / 2;
        top = this.pointerY - height / 2;
        left = Math.max(0, Math.min(this.win.innerWidth - width, left));
        top = Math.max(0, Math.min(this.win.innerHeight - height, top));
      }
      this.dragImage.style.left = `${left}px`;
      this.dragImage.style.top = `${top}px`;
      this.dragImage.style.visibility = "visible";
    }

    createTargetDragImage() {
      if (this.mode !== "target" || this.dragImage) {
        return;
      }
      const source = this.sourceWindow?.VaranisTabDrag?.dragImage;
      if (!source) {
        return;
      }
      const image = source.cloneNode(true);
      image.style.visibility = "hidden";
      image.setAttribute("aria-hidden", "true");
      this.dragImageWidth =
        parseFloat(image.style.width) || this.dragImageRect?.width || 0;
      this.dragImageHeight =
        parseFloat(image.style.height) || this.dragImageRect?.height || 0;
      this.root.appendChild(image);
      this.dragImage = image;
      this.positionDragImage();
    }

    createShield() {
      if (this.shield) {
        return;
      }
      const rect = this.shieldRect();
      if (!rect) {
        return;
      }
      this.shieldRectCache = rect;
      const shield = this.doc.createElementNS(XHTML, "div");
      shield.id = "varanis-tab-drag-shield";
      shield.setAttribute("aria-hidden", "true");
      shield.style.left = `${rect.left}px`;
      shield.style.top = `${rect.top}px`;
      shield.style.width = `${rect.width}px`;
      shield.style.height = `${rect.height}px`;
      shield.setAttribute("fg-zone", "center");
      const morph = this.doc.createElementNS(XHTML, "div");
      morph.className = "varanis-tab-drag-morph";
      const hint = this.doc.createElementNS(XHTML, "div");
      hint.className = "varanis-tab-drag-hint";
      hint.hidden = true;
      hint.textContent = this.zoneHintText("center");
      morph.appendChild(hint);
      shield.appendChild(morph);
      shield.addEventListener("dragover", this.onShieldDragOver, true);
      shield.addEventListener("dragleave", this.onShieldDragLeave, true);
      shield.addEventListener("drop", this.onShieldDrop, true);
      this.root.appendChild(shield);
      this.shield = shield;
      this.morph = morph;
      this.hint = hint;
      this.positionZone("center");
    }

    shieldRect() {
      const box = this.doc.getElementById("tabbrowser-tabbox");
      const target = box || this.doc.getElementById("appcontent");
      if (!target) {
        return null;
      }
      const rect = target.getBoundingClientRect();
      if (!this.vertical) {
        return rect;
      }
      const column = this.doc
        .getElementById("vertical-tabs-container")
        ?.getBoundingClientRect();
      if (!column || !column.width) {
        return rect;
      }
      const middle = this.win.innerWidth / 2;
      if (column.left < middle) {
        const left = Math.max(rect.left, column.right);
        return {
          left,
          top: rect.top,
          width: Math.max(0, rect.right - left),
          height: rect.height,
        };
      }
      const right = Math.min(rect.right, column.left);
      return {
        left: rect.left,
        top: rect.top,
        width: Math.max(0, right - rect.left),
        height: rect.height,
      };
    }

    refreshShield() {
      if (!this.shield) {
        return;
      }
      const rect = this.shieldRect();
      if (!rect) {
        return;
      }
      this.shieldRectCache = rect;
      this.shield.style.left = `${rect.left}px`;
      this.shield.style.top = `${rect.top}px`;
      this.shield.style.width = `${rect.width}px`;
      this.shield.style.height = `${rect.height}px`;
      this.positionZone(this.dropZone);
    }

    splitCandidates(dragged) {
      const gb = this.win.gBrowser;
      return gb.visibleTabs.filter(tab => {
        if (!tab || tab.closing || tab === dragged) {
          return false;
        }
        if (tab.pinned || tab.splitview) {
          return false;
        }
        return tab.linkedBrowser?.currentURI?.spec !== "about:opentabs";
      });
    }

    canSplitDrop() {
      if (!this.active || this.groupActive) {
        return false;
      }
      if (
        this.movingElements.length !== 1 ||
        !isTab(this.movingElements[0])
      ) {
        return false;
      }
      const dragged = this.movingElements[0];
      if (dragged.pinned) {
        return false;
      }
      return this.splitCandidates(dragged).length > 0;
    }

    zoneBox(zone, rect) {
      const gap = 12;
      const width = Math.max(0, rect.width - gap * 2);
      const height = Math.max(0, rect.height - gap * 2);
      if (zone === "left") {
        return {
          left: rect.left + gap,
          top: rect.top + gap,
          width: Math.max(0, rect.width * 0.38 - gap),
          height: rect.height - gap * 2,
        };
      }
      if (zone === "right") {
        return {
          left: rect.left + rect.width * 0.62 + gap * 0.5,
          top: rect.top + gap,
          width: Math.max(0, rect.width * 0.38 - gap * 1.5),
          height: rect.height - gap * 2,
        };
      }
      const cardWidth = Math.min(720, Math.max(280, rect.width * 0.62));
      const cardHeight = Math.min(480, Math.max(170, rect.height * 0.5));
      return {
        left: rect.left + (rect.width - cardWidth) / 2,
        top: rect.top + (rect.height - cardHeight) / 2,
        width: cardWidth,
        height: cardHeight,
      };
    }

    positionZone(zone) {
      if (!this.morph) {
        return;
      }
      const rect = this.shieldRectCache || this.shieldRect();
      if (!rect) {
        return;
      }
      const box = this.zoneBox(zone || "center", rect);
      this.morph.style.left = `${box.left - rect.left}px`;
      this.morph.style.top = `${box.top - rect.top}px`;
      this.morph.style.width = `${box.width}px`;
      this.morph.style.height = `${box.height}px`;
    }

    zoneAtPointer() {
      const rect = this.shieldRectCache || this.shieldRect();
      if (!rect || rect.width <= 0) {
        return "center";
      }
      if (!this.canSplitDrop()) {
        return "center";
      }
      const center = this.zoneBox("center", rect);
      if (
        this.pointerX >= center.left &&
        this.pointerX <= center.left + center.width &&
        this.pointerY >= center.top &&
        this.pointerY <= center.top + center.height
      ) {
        return "center";
      }
      return this.pointerX < rect.left + rect.width / 2 ? "left" : "right";
    }

    zoneHintText(zone) {
      if (zone === "left") {
        return "Drop to split left";
      }
      if (zone === "right") {
        return "Drop to split right";
      }
      return this.mode === "target"
        ? "Drop to this window"
        : "Drop for new window";
    }

    updateDropZone() {
      const zone = this.zoneAtPointer();
      if (zone === this.dropZone) {
        return;
      }
      this.dropZone = zone;
      if (this.shield) {
        this.shield.setAttribute("fg-zone", zone);
      }
      if (this.hint) {
        this.hint.textContent = this.zoneHintText(zone);
      }
      this.positionZone(zone);
    }

    setDragAttributes() {
      const container = this.tabContainerElement();
      container.setAttribute("movingtab", "");
      container.setAttribute("fg-custom-tab-drag", "");
      this.win.gNavToolbox?.setAttribute("movingtab", "");
      this.root.setAttribute("fg-custom-tab-drag", "");
      const indicator = container.querySelector(".tab-drop-indicator");
      if (indicator) {
        indicator.hidden = true;
      }
    }

    clearDragAttributes() {
      const container = this.tabContainerElement();
      container.removeAttribute("movingtab");
      container.removeAttribute("fg-custom-tab-drag");
      container.removeAttribute("movingtab-group");
      this.win.gNavToolbox?.removeAttribute("movingtab");
      this.root.removeAttribute("fg-custom-tab-drag");
      this.root.removeAttribute("fg-target-drag");
    }

    setPointer(event) {
      const screenX = Number.isFinite(event.screenX)
        ? event.screenX
        : event.clientX + (this.win.mozInnerScreenX || 0);
      const screenY = Number.isFinite(event.screenY)
        ? event.screenY
        : event.clientY + (this.win.mozInnerScreenY || 0);
      this.pointerX = screenX - (this.win.mozInnerScreenX || 0);
      this.pointerY = screenY - (this.win.mozInnerScreenY || 0);
    }

    inStrip(x, y) {
      let rect = this.hostRect;
      if (!rect) {
        const container = this.tabContainerElement();
        const host = this.vertical
          ? this.doc.getElementById("vertical-tabs-container")
          : this.doc.getElementById("TabsToolbar");
        rect = (host || container).getBoundingClientRect();
        this.hostRect = rect;
      }
      return (
        x >= rect.left &&
        x <= rect.right &&
        y >= rect.top &&
        y <= rect.bottom
      );
    }

    inToolbarDropTarget(event) {
      const target = event.target;
      if (!target || !target.closest) {
        return false;
      }
      return !!target.closest(TOOLBAR_DROP_TARGETS);
    }

    onWindowDragEnter(event) {
      if (this.root.hasAttribute("taskbartab")) {
        return;
      }
      if (this.canceling) {
        this.resumeDrag();
      }
      if (isExternalDrag(event)) {
        this.onExternalDragOver(event);
        return;
      }
      if (!isTabDrag(event)) {
        return;
      }
      if (!this.active) {
        const element = draggedElement(event);
        if (
          !isDragElement(element) ||
          !element._dragData ||
          dragSourceWindow(element) === this.win ||
          this.inToolbarDropTarget(event)
        ) {
          return;
        }
        const tabContainer = this.tabContainer();
        const effect = tabContainer.tabDragAndDrop?.getDropEffectForTabDrag(
          event
        );
        if (effect === "none") {
          return;
        }
        try {
          this.startTarget(element, event);
        } catch (e) {
          console.error("Varanis tab drag:", e);
          this.cleanup();
          return;
        }
      }
      this.onWindowDragOver(event);
    }

    onWindowDragOver(event) {
      if (this.canceling) {
        this.resumeDrag();
      }
      if (isExternalDrag(event)) {
        this.onExternalDragOver(event);
        return;
      }
      if (!isTabDrag(event)) {
        return;
      }
      if (!this.active) {
        this.onWindowDragEnter(event);
        return;
      }
      if (event.target === this.shield) {
        return;
      }
      if (this.inToolbarDropTarget(event)) {
        this.hideHint();
        this.clearGroupCandidate();
        if (this.groupActive) {
          this.clearGroupTarget();
        }
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      event.dataTransfer.dropEffect = "move";
      this.setPointer(event);
      if (this.inStrip(this.pointerX, this.pointerY)) {
        this.hideHint();
        this.updateVisuals(true);
        return;
      }
      this.updateDropZone();
      this.showHint();
      this.updateVisuals(false);
    }

    onWindowDragLeave(event) {
      if (event.relatedTarget) {
        return;
      }
      if (!isTabDrag(event) && !this.external) {
        return;
      }
      if (this.dragImage) {
        this.dragImage.style.visibility = "hidden";
      }
      if (this.mode === "target" && this.active) {
        this.hideHint();
        this.cancelDrag();
        return;
      }
      if (this.active) {
        this.hideHint();
        this.clearGroupCandidate();
        if (this.groupActive) {
          this.clearGroupTarget();
        }
      }
    }

    onDocumentDrop(event) {
      if (!this.active || !this.tab?._dragData) {
        return;
      }
      if (this.inToolbarDropTarget(event)) {
        this.tab._dragData.varanisHandled = true;
        this.handled = true;
        this.win.setTimeout(() => {
          if (this.active) {
            this.cleanup();
          }
        }, 0);
      }
    }

    onWindowDrop(event) {
      if (this.external) {
        this.commitExternalDrop(event);
        return;
      }
      if (!this.active || !isTabDrag(event)) {
        return;
      }
      if (event.target === this.shield) {
        return;
      }
      if (this.inToolbarDropTarget(event)) {
        this.hideHint();
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      event.dataTransfer.dropEffect = "move";
      this.setPointer(event);
      if (this.mode === "target") {
        this.commitTargetDrop();
        return;
      }
      if (this.inStrip(this.pointerX, this.pointerY)) {
        this.commitMove();
        return;
      }
      this.updateDropZone();
      if (this.dropZone !== "center") {
        this.commitSplitDrop();
      } else {
        this.prepareDetach();
      }
    }

    onShieldDragOver(event) {
      if (!this.active || !isTabDrag(event)) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      event.dataTransfer.dropEffect = "move";
      this.setPointer(event);
      this.updateDropZone();
      this.showHint();
      this.updateVisuals(false);
    }

    onShieldDragLeave(event) {
      if (!this.active || event.relatedTarget) {
        return;
      }
      this.hideHint();
    }

    onShieldDrop(event) {
      if (!this.active || !isTabDrag(event)) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      event.dataTransfer.dropEffect = "move";
      this.setPointer(event);
      if (this.mode === "target") {
        this.commitTargetDrop();
        return;
      }
      this.updateDropZone();
      if (this.dropZone !== "center") {
        this.commitSplitDrop();
      } else {
        this.prepareDetach();
      }
    }

    onDragEnd() {
      if (!this.active || this.detachPending) {
        this.detachPending = false;
        return;
      }
      this.cleanup();
    }

    refreshDragLayout() {
      this.buildGeometry();
      if (this.mode === "target" && this.ensureTargetSpacer()) {
        this.buildGeometry();
      }
      this.applyLayout(this.insertIndex);
      if (this.grid) {
        this.positionGridPlaceholder();
      } else {
        this.positionPlaceholder(this.insertIndex);
      }
    }

    onScroll() {
      if (!this.active || this.groupActive) {
        return;
      }
      this.refreshDragLayout();
    }

    onResize() {
      this.refreshShield();
      if (this.active && !this.groupActive) {
        this.refreshDragLayout();
      }
    }

    showHint() {
      if (this.hint?.hidden) {
        this.hint.hidden = false;
      }
      if (this.shield && !this.shield.hasAttribute("fg-active")) {
        this.shield.setAttribute("fg-active", "");
      }
    }

    hideHint() {
      if (this.hint && !this.hint.hidden) {
        this.hint.hidden = true;
      }
      if (this.shield?.hasAttribute("fg-active")) {
        this.shield.removeAttribute("fg-active");
      }
      if (this.dropZone !== "center") {
        this.dropZone = "center";
        this.shield?.setAttribute("fg-zone", "center");
        if (this.hint) {
          this.hint.textContent = this.zoneHintText("center");
        }
        this.positionZone("center");
      }
    }

    others() {
      return this.items.filter(
        item => !this.movingElements.includes(item.element)
      );
    }

    sourceCompactIndex() {
      return this.mode === "move" ? this.sourceIndex : null;
    }

    compressedStart(item, compactIndex) {
      const source = this.sourceCompactIndex();
      let start = item.start;
      if (source !== null && compactIndex >= source) {
        start -= this.dragSize;
      }
      return start;
    }

    groupMovedSince(x, y) {
      return Math.hypot(this.pointerX - x, this.pointerY - y) > GROUP_MOVE;
    }

    clearGroupDwell() {
      if (this.groupDwellTimer) {
        this.win.clearTimeout(this.groupDwellTimer);
        this.groupDwellTimer = 0;
      }
      this.groupDwellItem = null;
    }

    startGroupDwell(item) {
      this.clearGroupDwell();
      this.groupDwellItem = item;
      this.groupDwellX = this.pointerX;
      this.groupDwellY = this.pointerY;
      this.groupDwellTimer = this.win.setTimeout(() => {
        this.groupDwellTimer = 0;
        if (
          !this.active ||
          this.groupActive ||
          this.groupDwellItem !== item ||
          !item.element.isConnected
        ) {
          return;
        }
        this.groupDwellItem = null;
        this.groupCandidate = item;
        this.groupActive = true;
        this.groupEl = item.element;
        this.groupCueX = this.pointerX;
        this.groupCueY = this.pointerY;
        item.element.setAttribute("fg-group-candidate", "");
        this.clearDropGap();
      }, GROUP_DWELL);
    }

    updateGroupState(overStrip) {
      if (
        this.mode === "target" ||
        !overStrip ||
        this.grid ||
        this.pinned
      ) {
        this.clearGroupDwell();
        this.clearGroupCandidate();
        if (this.groupActive) {
          this.clearGroupTarget();
        }
        return false;
      }
      if (this.groupActive) {
        if (
          this.groupPointerLeft() ||
          this.groupMovedSince(this.groupCueX, this.groupCueY)
        ) {
          this.clearGroupTarget();
          this.clearGroupDwell();
        } else {
          this.clearDropGap();
          return true;
        }
      }
      let candidate = null;
      let haveCandidate = false;
      if (this.groupCandidate) {
        if (this.groupMovedSince(this.groupCueX, this.groupCueY)) {
          this.clearGroupCandidate();
        } else {
          candidate = this.findGroupCandidate();
          haveCandidate = true;
          if (candidate !== this.groupCandidate) {
            this.clearGroupCandidate();
          } else {
            this.clearDropGap();
            return true;
          }
        }
      }
      if (!haveCandidate) {
        candidate = this.findGroupCandidate();
      }
      if (!candidate) {
        this.clearGroupDwell();
        this.clearGroupCandidate();
        return false;
      }
      if (
        this.groupDwellItem !== candidate ||
        this.groupMovedSince(this.groupDwellX, this.groupDwellY)
      ) {
        this.startGroupDwell(candidate);
      }
      return false;
    }

    updateVisuals(overStrip) {
      if (!this.active || this.canceling) {
        return;
      }
      this.positionDragImage(overStrip);
      if (!overStrip) {
        this.clearGroupDwell();
        this.clearGroupCandidate();
        if (this.groupActive) {
          this.clearGroupTarget();
        }
        this.hidePlaceholderAnimated();
        this.clearShifts();
        if (this.mode === "target") {
          if (this.spacer) {
            this.spacer.classList.add("fg-spacer-out");
            this.setTargetSpacer(0);
            if (!this.spacerRemoveTimer) {
              this.spacerRemoveTimer = this.win.setTimeout(() => {
                this.spacerRemoveTimer = 0;
                this.removeTargetSpacer();
              }, 80);
            }
          }
        } else {
          this.removeTargetSpacer();
        }
        return;
      }
      if (this.updateGroupState(overStrip)) {
        return;
      }
      if (this.mode === "target") {
        let spacerChanged = false;
        for (let pass = 0; pass < 3; pass++) {
          if (!this.ensureTargetSpacer()) {
            break;
          }
          spacerChanged = true;
          this.buildGeometry();
        }
        if (spacerChanged) {
          this.resetShiftsForMeasure();
          this.buildGeometry();
        }
      } else {
        this.removeTargetSpacer();
      }
      const index = this.computeInsertIndex();
      if (index === null) {
        return;
      }
      this.insertIndex = index;
      if (this.grid) {
        this.hidePlaceholder();
        this.clearShifts();
        return;
      }
      if (this.mode === "target") {
        this.applyLayout(index);
        this.showPlaceholderAt(index);
        this.ensurePlaceholderVisible(index);
      } else {
        this.hidePlaceholder();
        this.applyLayout(index);
      }
      this.ensureAutoScroll();
    }

    computeInsertIndex() {
      const others = this.others();
      if (this.grid) {
        return this.computeGridIndex(others);
      }
      const vertical = this.vertical;
      const coordinate = vertical ? this.pointerY : this.pointerX;
      const source = this.sourceCompactIndex();
      let next = others.length;
      for (let i = 0; i < others.length; i++) {
        const item = others[i];
        const shift = this.shifts.get(item.shiftEl) || 0;
        const start = item.start + shift;
        const middle = start + item.size / 2;
        if (coordinate < middle) {
          next = i;
          break;
        }
      }
      const pinnedOthers = others.filter(item => item.index < this.win.gBrowser.pinnedTabCount).length;
      if (this.pinned) {
        if (this.pointerBeyondPinned()) {
          next = pinnedOthers;
        } else {
          next = Math.max(0, Math.min(next, pinnedOthers));
        }
      } else {
        next = Math.max(next, pinnedOthers);
      }
      if (this.pendingIndex === null) {
        this.pendingIndex = next;
        this.pendingCount = STABLE_COUNT;
      } else if (next !== this.pendingIndex) {
        this.pendingIndex = next;
        this.pendingCount = 0;
        return this.insertIndex;
      }
      if (this.pendingIndex !== this.insertIndex) {
        this.pendingCount++;
        if (this.pendingCount < STABLE_COUNT) {
          return this.insertIndex;
        }
      }
      this.pendingCount = 0;
      return this.pendingIndex;
    }

    computeGridIndex(others) {
      const pinned = others.filter(
        item => item.index < this.win.gBrowser.pinnedTabCount
      );
      if (!pinned.length) {
        return 0;
      }
      let best = pinned[0];
      let bestDistance = Infinity;
      for (const item of pinned) {
        const dx = this.pointerX - item.centerX;
        const dy = this.pointerY - item.centerY;
        const distance = dx * dx + dy * dy;
        if (distance < bestDistance) {
          bestDistance = distance;
          best = item;
        }
      }
      this.gridTarget = best;
      const after = this.pointerX > best.centerX;
      const next = best.index + (after ? 1 : 0);
      if (this.pendingIndex === null) {
        this.pendingIndex = next;
        this.pendingCount = STABLE_COUNT;
      } else if (next !== this.pendingIndex) {
        this.pendingIndex = next;
        this.pendingCount = 0;
        return this.insertIndex;
      }
      if (this.pendingIndex !== this.insertIndex) {
        this.pendingCount++;
        if (this.pendingCount < STABLE_COUNT) {
          return this.insertIndex;
        }
      }
      this.pendingCount = 0;
      return this.pendingIndex;
    }

    pointerBeyondPinned() {
      const pinned = this.items.filter(
        item => item.index < this.win.gBrowser.pinnedTabCount
      );
      if (!pinned.length) {
        return false;
      }
      const last = pinned[pinned.length - 1];
      return this.vertical
        ? this.pointerY > last.rect.bottom + 8
        : this.pointerX > last.rect.right + 8;
    }

    ensureTargetSpacer() {
      if (this.mode !== "target" || this.grid || this.pinned) {
        return false;
      }
      const parent = this.tabContainerCache.arrowScrollbox;
      if (!parent) {
        return false;
      }
      let changed = false;
      let created = false;
      if (!this.spacer) {
        const spacer = this.doc.createElementNS(XHTML, "div");
        spacer.className = "varanis-tab-drag-spacer";
        spacer.setAttribute("aria-hidden", "true");
        spacer.style.flex = "0 0 0px";
        spacer.style.width = "0px";
        spacer.style.height = "0px";
        this.spacer = spacer;
        changed = true;
        created = true;
      }
      const before = parent.querySelector(
        ":scope > #tabbrowser-arrowscrollbox-periphery"
      );
      if (this.spacer.parentNode !== parent || this.spacer.nextSibling !== before) {
        parent.insertBefore(this.spacer, before);
        changed = true;
      }
      if (this.spacerRemoveTimer) {
        this.win.clearTimeout(this.spacerRemoveTimer);
        this.spacerRemoveTimer = 0;
      }
      this.spacer.classList.remove("fg-spacer-out");
      if (created) {
        this.spacer.getBoundingClientRect();
      }
      if (this.spacerSize !== this.dragSize) {
        this.setTargetSpacer(this.dragSize);
        changed = true;
      }
      return changed;
    }

    setTargetSpacer(size) {
      if (!this.spacer) {
        return;
      }
      this.spacerSize = size;
      this.spacer.style.flex = `0 0 ${size}px`;
      if (this.vertical) {
        this.spacer.style.width = "100%";
        this.spacer.style.height = `${size}px`;
      } else {
        this.spacer.style.width = `${size}px`;
        this.spacer.style.height = "100%";
      }
    }

    removeTargetSpacer() {
      if (this.spacerRemoveTimer) {
        this.win.clearTimeout(this.spacerRemoveTimer);
        this.spacerRemoveTimer = 0;
      }
      if (!this.spacer) {
        return false;
      }
      this.spacer.classList.remove("fg-spacer-out");
      this.spacer.remove();
      this.spacer = null;
      this.spacerSize = 0;
      return true;
    }

    applyLayout(index) {
      const others = this.others();
      const source = this.sourceCompactIndex();
      const vertical = this.vertical;
      const size = this.dragSize;
      for (let i = 0; i < others.length; i++) {
        const item = others[i];
        let start = item.start;
        if (source !== null && i >= source) {
          start -= size;
        }
        if (i >= index) {
          start += size;
        }
        const shift = start - item.start;
        const element = item.shiftEl;
        const old = this.shifts.get(element) || 0;
        if (shift === old) {
          continue;
        }
        element.style.transform = vertical
          ? `translate3d(0, ${shift}px, 0)`
          : `translate3d(${shift}px, 0, 0)`;
        this.shifts.set(element, shift);
      }
    }

    resetShiftsForMeasure() {
      if (!this.shifts.size) {
        return;
      }
      for (const element of this.shifts.keys()) {
        element.style.transform = "";
      }
      this.shifts.clear();
      this.tabContainerElement().getBoundingClientRect();
    }

    clearShifts() {
      if (!this.shifts.size) {
        return;
      }
      for (const element of this.shifts.keys()) {
        element.style.transform = "translate3d(0, 0, 0)";
      }
      this.shifts.clear();
    }

    placeholderGapStart(index) {
      const others = this.others();
      if (index < others.length) {
        return this.compressedStart(others[index], index);
      }
      if (!others.length) {
        if (!this.dragRect) {
          return 0;
        }
        return this.vertical ? this.dragRect.top : this.dragRect.left;
      }
      const last = others[others.length - 1];
      const lastStart = this.compressedStart(last, others.length - 1);
      return lastStart + last.size;
    }

    positionPlaceholder(index) {
      if (!this.placeholder) {
        return;
      }
      const gap = this.placeholderGapStart(index);
      const bg = this.dragBgRect || this.dragRect;
      const vertical = this.vertical;
      if (vertical) {
        const along = this.placeholderFull ? this.dragSize : bg.height;
        const top = gap + Math.max(0, (this.dragSize - along) / 2);
        this.placeholder.style.left = `${bg.left}px`;
        this.placeholder.style.top = `${top}px`;
        this.placeholder.style.width = `${Math.max(0, bg.width)}px`;
        this.placeholder.style.height = `${Math.max(24, along)}px`;
      } else {
        const along = this.placeholderFull ? this.dragSize : bg.width;
        const left = gap + Math.max(0, (this.dragSize - along) / 2);
        this.placeholder.style.left = `${left}px`;
        this.placeholder.style.top = `${bg.top}px`;
        this.placeholder.style.width = `${Math.max(24, along)}px`;
        this.placeholder.style.height = `${Math.max(24, bg.height)}px`;
      }
    }

    ensurePlaceholderVisible(index) {
      if (!this.placeholder || this.placeholder.hidden) {
        return;
      }
      const box = this.tabContainerCache.arrowScrollbox.getBoundingClientRect();
      const bg = this.dragBgRect || this.dragRect;
      if (!bg) {
        return;
      }
      const vertical = this.vertical;
      const gap = this.placeholderGapStart(index);
      const along = this.placeholderFull
        ? this.dragSize
        : vertical
          ? bg.height
          : bg.width;
      const start = gap + Math.max(0, (this.dragSize - along) / 2);
      let delta = 0;
      if (vertical) {
        if (start < box.top) {
          delta = start - box.top;
        } else if (start + along > box.bottom) {
          delta = start + along - box.bottom;
        }
      } else if (start < box.left) {
        delta = start - box.left;
      } else if (start + along > box.right) {
        delta = start + along - box.right;
      }
      if (delta) {
        this.tabContainerCache.arrowScrollbox.scrollByPixels(delta);
      }
    }

    positionGridPlaceholder() {
      if (!this.placeholder) {
        return;
      }
      const item = this.gridTarget;
      if (!item) {
        this.hidePlaceholder();
        return;
      }
      const rect = item.rect;
      this.placeholder.style.left = `${rect.left + 3}px`;
      this.placeholder.style.top = `${rect.top + 3}px`;
      this.placeholder.style.width = `${Math.max(0, rect.width - 6)}px`;
      this.placeholder.style.height = `${Math.max(0, rect.height - 6)}px`;
      this.showPlaceholder();
    }

    showPlaceholder() {
      if (this.placeholder) {
        this.placeholder.hidden = false;
      }
    }

    showPlaceholderAt(index) {
      if (!this.placeholder) {
        return;
      }
      if (this.placeholderTimer) {
        this.win.clearTimeout(this.placeholderTimer);
        this.placeholderTimer = 0;
      }
      this.placeholder.classList.remove("fg-placeholder-out");
      const wasHidden = this.placeholder.hidden;
      if (wasHidden) {
        this.placeholder.classList.add("fg-no-transition");
      }
      this.positionPlaceholder(index);
      this.placeholder.hidden = false;
      if (wasHidden) {
        this.placeholder.getBoundingClientRect();
        this.placeholder.classList.remove("fg-no-transition");
      }
    }

    hidePlaceholder() {
      if (this.placeholderTimer) {
        this.win.clearTimeout(this.placeholderTimer);
        this.placeholderTimer = 0;
      }
      if (this.placeholder) {
        this.placeholder.classList.remove("fg-placeholder-out");
        this.placeholder.hidden = true;
      }
    }

    hidePlaceholderAnimated() {
      if (!this.placeholder || this.placeholder.hidden) {
        return;
      }
      if (this.placeholderTimer) {
        this.win.clearTimeout(this.placeholderTimer);
      }
      this.placeholder.classList.add("fg-placeholder-out");
      this.placeholderTimer = this.win.setTimeout(() => {
        this.placeholderTimer = 0;
        if (!this.placeholder) {
          return;
        }
        this.placeholder.hidden = true;
        this.placeholder.classList.remove("fg-placeholder-out");
      }, 80);
    }

    cancelDrag() {
      if (!this.active || this.canceling) {
        return;
      }
      this.canceling = true;
      this.hidePlaceholderAnimated();
      this.clearShifts();
      if (this.mode === "target") {
        if (this.spacer) {
          this.spacer.classList.add("fg-spacer-out");
          this.setTargetSpacer(0);
        }
      } else {
        this.removeTargetSpacer();
      }
      if (this.cancelTimer) {
        this.win.clearTimeout(this.cancelTimer);
      }
      this.cancelTimer = this.win.setTimeout(() => {
        this.cancelTimer = 0;
        if (this.active) {
          this.cleanup();
        }
      }, 80);
    }

    resumeDrag() {
      if (!this.canceling) {
        return;
      }
      this.canceling = false;
      if (this.cancelTimer) {
        this.win.clearTimeout(this.cancelTimer);
        this.cancelTimer = 0;
      }
    }

    findGroupCandidate() {
      if (this.grid || this.pinned || isGroupLabel(this.tab)) {
        return null;
      }
      const vertical = this.vertical;
      for (const item of this.others()) {
        if (item.index < this.win.gBrowser.pinnedTabCount) {
          continue;
        }
        const element = item.element;
        if (!isTab(element) && !isGroupLabel(element)) {
          continue;
        }
        if (this.movingGroup && groupForElement(element) === this.movingGroup) {
          continue;
        }
        if (isTab(element) && element.group?.collapsed) {
          continue;
        }
        // Hit test against the layout slot, not the transient gap shift.
        // Otherwise the target runs away from the pointer while the source
        // gap compacts and the dwell cue never starts.
        const itemRect = item.rect;
        let left, right, top, bottom, width, height;
        if (vertical) {
          left = itemRect.left;
          right = itemRect.right;
          top = item.start;
          bottom = item.start + item.size;
          width = itemRect.width;
          height = item.size;
        } else {
          left = item.start;
          right = item.start + item.size;
          top = itemRect.top;
          bottom = itemRect.bottom;
          width = item.size;
          height = itemRect.height;
        }
        if (
          !width ||
          !height ||
          this.pointerX < left ||
          this.pointerX > right ||
          this.pointerY < top ||
          this.pointerY > bottom
        ) {
          continue;
        }
        const start = vertical ? top : left;
        const size = vertical ? height : width;
        const ratio =
          ((vertical ? this.pointerY : this.pointerX) - start) / size;
        if (ratio < GROUP_CENTER || ratio > 1 - GROUP_CENTER) {
          continue;
        }
        return item;
      }
      return null;
    }

    clearDropGap() {
      this.hidePlaceholder();
      this.clearShifts();
    }

    groupPointerLeft() {
      if (!this.groupEl) {
        return true;
      }
      const rect = this.groupEl.getBoundingClientRect();
      return (
        this.pointerX < rect.left - GROUP_LEAVE ||
        this.pointerX > rect.right + GROUP_LEAVE ||
        this.pointerY < rect.top - GROUP_LEAVE ||
        this.pointerY > rect.bottom + GROUP_LEAVE
      );
    }

    clearGroupCandidate() {
      this.clearGroupDwell();
      if (this.groupCandidate && !this.groupActive) {
        this.groupCandidate.element.removeAttribute("fg-group-candidate");
        this.groupCandidate = null;
      }
    }

    clearGroupTarget() {
      this.clearGroupDwell();
      if (this.groupCandidate) {
        this.groupCandidate.element.removeAttribute("fg-group-candidate");
        this.groupCandidate = null;
      }
      if (this.groupEl) {
        this.groupEl.removeAttribute("dragover-groupTarget");
      }
      this.tabContainerElement().removeAttribute("movingtab-group");
      this.groupEl = null;
      this.groupActive = false;
    }

    ensureAutoScroll() {
      if (this.scrollTimer) {
        return;
      }
      this.tickAutoScroll();
    }

    tickAutoScroll() {
      this.scrollTimer = 0;
      if (
        !this.active ||
        this.groupActive ||
        this.groupCandidate ||
        !this.inStrip(this.pointerX, this.pointerY)
      ) {
        return;
      }
      const box = this.tabContainerElement().arrowScrollbox;
      if (!box.hasAttribute("overflowing")) {
        return;
      }
      const rect = box.getBoundingClientRect();
      let delta = 0;
      if (this.vertical) {
        if (this.pointerY < rect.top + EDGE_SCROLL) {
          delta = -SCROLL_STEP;
        } else if (this.pointerY > rect.bottom - EDGE_SCROLL) {
          delta = SCROLL_STEP;
        }
      } else if (this.pointerX < rect.left + EDGE_SCROLL) {
        delta = -SCROLL_STEP;
      } else if (this.pointerX > rect.right - EDGE_SCROLL) {
        delta = SCROLL_STEP;
      }
      if (!delta) {
        this.placeholder?.classList.remove("fg-no-transition");
        return;
      }
      this.placeholder?.classList.add("fg-no-transition");
      box.scrollByPixels(delta);
      this.scrollTimer = this.win.requestAnimationFrame(() => {
        this.buildGeometry();
        if (!this.grid) {
          this.applyLayout(this.insertIndex);
          this.positionPlaceholder(this.insertIndex);
        } else {
          this.positionGridPlaceholder();
        }
        this.tickAutoScroll();
      });
    }

    watch() {
      if (this.watchTimer) {
        return;
      }
      this.watchTimer = this.win.setInterval(() => {
        if (!this.active || this.testMode) {
          return;
        }
        if (!dragServiceActive()) {
          if (this.mode === "target") {
            this.cancelDrag();
          } else {
            this.cleanup();
          }
        }
      }, 300);
    }

    captureSettle() {
      const before = new Map();
      for (const item of this.items) {
        const element = item.element;
        if (!element?.isConnected) {
          continue;
        }
        const rect = element.getBoundingClientRect();
        if (!rect.width && !rect.height) {
          continue;
        }
        before.set(element, rect);
      }
      if (this.tab?.isConnected) {
        const source =
          this.dragImage?.getBoundingClientRect() ||
          this.tab.getBoundingClientRect();
        before.set(this.tab, source);
      }
      return { before, primary: this.tab, vertical: this.vertical };
    }

    settle(snapshot) {
      if (
        !snapshot ||
        this.win.gReduceMotion ||
        this.win.matchMedia("(prefers-reduced-motion: reduce)").matches
      ) {
        return;
      }
      const duration = snapshot.vertical ? 100 : 140;
      for (const [element, beforeRect] of snapshot.before) {
        if (!element.isConnected) {
          continue;
        }
        const after = element.getBoundingClientRect();
        const dx =
          beforeRect.left +
          beforeRect.width / 2 -
          (after.left + after.width / 2);
        const dy =
          beforeRect.top +
          beforeRect.height / 2 -
          (after.top + after.height / 2);
        if (Math.abs(dx) < 1 && Math.abs(dy) < 1) {
          continue;
        }
        element.animate(
          [
            { transform: `translate(${dx}px, ${dy}px)` },
            { transform: "translate(0, 0)" },
          ],
          {
            duration,
            easing: "cubic-bezier(0.2, 0, 0, 1)",
            fill: "none",
          }
        );
      }
    }

    stripMovePlacement(others, index, moving) {
      const movingGroupLabels = moving.every(item => isGroupLabel(item));
      let target = null;
      let before = false;
      if (index < others.length) {
        target = others[index].element;
        before = true;
        // A tab dropped after its own group, just before the next group
        // label, stays in its group instead of landing before the next
        // group as an ungrouped tab.
        if (
          !movingGroupLabels &&
          isGroupLabel(target) &&
          this.movingGroup &&
          index > 0 &&
          groupForElement(others[index - 1].element) === this.movingGroup
        ) {
          target = others[index - 1].element;
          before = false;
        }
      } else if (others.length) {
        target = others[others.length - 1].element;
        // Dropping after another group's last tab lands after the group
        // as an ungrouped tab. The stock move APIs join a group when the
        // target is one of its tabs.
        if (!movingGroupLabels) {
          const lastGroup = groupForElement(target);
          if (lastGroup && lastGroup !== this.movingGroup) {
            target = lastGroup;
          }
        }
      }
      return { target, before };
    }

    commitMove() {
      if (!this.active || this.mode !== "move") {
        return;
      }
      if (this.groupActive) {
        this.commitGroup();
        return;
      }
      if (this.grid) {
        this.commitGrid();
        return;
      }
      const others = this.others();
      const index = this.insertIndex;
      const moving = this.movingElements;
      const gb = this.win.gBrowser;
      const snapshot = this.captureSettle();
      const singleTab =
        moving.length === 1 && isTab(moving[0]) ? moving[0] : null;
      let unpin = false;
      if (singleTab?.pinned && this.pointerBeyondPinned()) {
        unpin = true;
      }
      if (unpin) {
        gb.unpinTab(singleTab);
        const firstUnpinned = gb.tabs.find(
          candidate =>
            !candidate.pinned && candidate !== singleTab && !candidate.closing
        );
        if (firstUnpinned) {
          gb.moveTabsBefore([singleTab], firstUnpinned);
        }
      } else if (this.movingPinned) {
        const pinnedOthers = others.filter(
          item => item.index < gb.pinnedTabCount
        );
        if (index < pinnedOthers.length) {
          gb.moveTabsBefore(moving, pinnedOthers[index].element);
        } else if (pinnedOthers.length) {
          gb.moveTabsAfter(moving, pinnedOthers[pinnedOthers.length - 1].element);
        }
      } else {
        const { target, before } = this.stripMovePlacement(
          others,
          index,
          moving
        );
        if (target) {
          if (before) {
            gb.moveTabsBefore(moving, target);
          } else {
            gb.moveTabsAfter(moving, target);
          }
        }
      }
      this.finishHandled(snapshot);
    }

    commitGrid() {
      const tab = this.tab;
      const gb = this.win.gBrowser;
      const snapshot = this.captureSettle();
      const target = this.items.find(
        item => item.index === this.insertIndex
      );
      if (target) {
        gb.moveTabTo(tab, { elementIndex: target.index });
      } else {
        const lastPinned = this.items.filter(
          item => item.index < gb.pinnedTabCount
        ).at(-1);
        if (lastPinned) {
          gb.moveTabsAfter([tab], lastPinned.element);
        }
      }
      this.finishHandled(snapshot);
    }

    commitGroup() {
      if (!this.active || !this.groupEl || isGroupLabel(this.tab)) {
        this.finishHandled();
        return;
      }
      const snapshot = this.captureSettle();
      const moving = this.movingElements;
      const target = this.groupEl;
      const gb = this.win.gBrowser;
      if (isGroupLabel(target)) {
        target.group.addTabs(moving);
      } else if (target.group) {
        target.group.addTabs(moving);
      } else {
        const rect = target.getBoundingClientRect();
        const before = this.vertical
          ? this.pointerY < rect.top + rect.height / 2
          : this.pointerX < rect.left + rect.width / 2;
        gb.addTabGroup(before ? [...moving, target] : [target, ...moving], {
          insertBefore: target,
          isUserTriggered: true,
          color: gb.tabGroupMenu.nextUnusedColor,
          telemetryUserCreateSource: "drag",
        });
      }
      this.finishHandled(snapshot);
    }

    finishHandled(snapshot = null) {
      this.handled = true;
      if (this.tab?._dragData) {
        this.tab._dragData.varanisHandled = true;
      }
      this.cleanup();
      this.settle(snapshot);
    }

    prepareDetach() {
      if (!this.active || this.mode !== "move") {
        return;
      }
      if (this.tab?._dragData) {
        this.tab._dragData.varanisDetach = true;
      }
      this.detachPending = true;
      this.cleanup();
    }

    openSplitPicker(dragged, side) {
      if (!dragged || !dragged.isConnected || dragged.closing) {
        return;
      }
      const gb = this.win.gBrowser;
      const picker = gb.addTrustedTab("about:opentabs");
      if (!picker) {
        return;
      }
      picker.setAttribute("varanis-split-picker", "");
      const pair = side === "left" ? [dragged, picker] : [picker, dragged];
      try {
        const view = gb.addTabSplitView(pair, {
          insertBefore: dragged,
          trigger: "menu_add",
        });
        if (!view) {
          gb.removeTab(picker);
          return;
        }
        gb.selectedTab = picker;
      } catch (e) {
        console.error("Varanis tab drag split:", e);
        try {
          gb.removeTab(picker);
        } catch (err) {}
      }
    }

    commitSplitDrop() {
      if (!this.active || this.mode !== "move" || !this.canSplitDrop()) {
        this.prepareDetach();
        return;
      }
      const dragged = this.movingElements[0];
      const side = this.dropZone;
      const snapshot = this.captureSettle();
      dragged.style.visibility = "";
      dragged.removeAttribute("fg-tab-dragging");
      resetGroupDragState(dragged);
      this.finishHandled(snapshot);
      this.openSplitPicker(dragged, side);
    }

    commitTargetDrop() {
      if (!this.active || this.mode !== "target") {
        return;
      }
      if (this.inStrip(this.pointerX, this.pointerY)) {
        this.dropZone = "center";
      } else {
        this.updateDropZone();
      }
      const primary = this.tab;
      const moving = this.movingElements.slice();
      for (const item of moving) {
        item.style.visibility = "";
        item.removeAttribute("fg-tab-dragging");
      }
      resetGroupDragState(primary);
      const gb = this.win.gBrowser;
      const others = this.others();
      let target = null;
      let splitTab = null;
      let splitSide = "center";
      if (this.insertIndex < others.length) {
        target = others[this.insertIndex].element;
      }
      if (isGroupLabel(primary)) {
        try {
          gb.adoptTabGroup(
            primary.group,
            target
              ? { elementIndex: target.elementIndex }
              : { elementIndex: gb.tabs.length }
          );
        } catch (e) {
          console.error("Varanis tab drag adopt group:", e);
        }
      } else {
        let index = target ? target.elementIndex : gb.tabs.length;
        const adopted = [];
        for (const item of moving) {
          try {
            if (isTab(item)) {
              const newTab = gb.adoptTab(item, {
                elementIndex: index,
                selectTab: item === this.primaryTab,
              });
              if (newTab) {
                adopted.push(newTab);
                index++;
              }
            } else if (isSplitView(item)) {
              const newView = gb.adoptSplitView(item, {
                elementIndex: index,
                selectTab: true,
              });
              if (newView) {
                adopted.push(newView);
                index++;
              }
            }
          } catch (e) {
            console.error("Varanis tab drag adopt:", e);
          }
        }
        if (adopted.length && this.groupActive && this.groupEl) {
          if (isGroupLabel(this.groupEl)) {
            this.groupEl.group.addTabs(adopted);
          } else if (this.groupEl.group) {
            this.groupEl.group.addTabs(adopted);
          } else {
            const rect = this.groupEl.getBoundingClientRect();
            const before = this.vertical
              ? this.pointerY < rect.top + rect.height / 2
              : this.pointerX < rect.left + rect.width / 2;
            gb.addTabGroup(
              before
                ? [...adopted, this.groupEl]
                : [this.groupEl, ...adopted],
              {
                insertBefore: this.groupEl,
                isUserTriggered: true,
                color: gb.tabGroupMenu.nextUnusedColor,
                telemetryUserCreateSource: "drag",
              }
            );
          }
        }
        if (
          !this.groupActive &&
          this.dropZone !== "center" &&
          adopted.length === 1 &&
          isTab(adopted[0]) &&
          this.splitCandidates(adopted[0]).length > 0
        ) {
          splitTab = adopted[0];
          splitSide = this.dropZone;
        }
      }
      if (primary._dragData) {
        primary._dragData.varanisHandled = true;
      }
      this.win.focus();
      this.finishHandled();
      if (splitTab) {
        this.openSplitPicker(splitTab, splitSide);
      }
    }

    cleanup() {
      this.root.removeAttribute("fg-target-drag");
      this.root.removeAttribute("fg-external-tab-drag");
      if (!this.active && !this.placeholder && !this.shield && !this.dragImage) {
        return;
      }
      const targetMode = this.mode === "target";
      if (this.cancelTimer) {
        this.win.clearTimeout(this.cancelTimer);
        this.cancelTimer = 0;
      }
      if (this.placeholderTimer) {
        this.win.clearTimeout(this.placeholderTimer);
        this.placeholderTimer = 0;
      }
      if (this.spacerRemoveTimer) {
        this.win.clearTimeout(this.spacerRemoveTimer);
        this.spacerRemoveTimer = 0;
      }
      this.canceling = false;
      this.external = false;
      this.clearGroupDwell();
      if (this.scrollTimer) {
        this.win.cancelAnimationFrame(this.scrollTimer);
        this.scrollTimer = 0;
      }
      if (this.watchTimer) {
        this.win.clearInterval(this.watchTimer);
        this.watchTimer = 0;
      }
      if (this.groupEl) {
        this.groupEl.removeAttribute("dragover-groupTarget");
        this.groupEl = null;
      }
      for (const element of this.doc.querySelectorAll(
        "[dragover-groupTarget], [fg-group-candidate]"
      )) {
        element.removeAttribute("dragover-groupTarget");
        element.removeAttribute("fg-group-candidate");
      }
      this.groupActive = false;
      this.groupCandidate = null;
      const container = this.tabContainerElement();
      if (container) {
        container.removeAttribute("movingtab-group");
        container.removeAttribute("movingtab");
        container.removeAttribute("fg-custom-tab-drag");
        for (const element of container.querySelectorAll(
          ".tabbrowser-tab, .tab-group-label-container, tab-split-view-wrapper"
        )) {
          element.style.transform = "";
        }
      }
      for (const element of this.shifts.keys()) {
        element.style.transform = "";
      }
      this.shifts.clear();
      this.win.gNavToolbox?.removeAttribute("movingtab");
      this.root.removeAttribute("fg-custom-tab-drag");
      if (!targetMode) {
        for (const item of this.movingElements) {
          item.style.visibility = "";
          item.removeAttribute("fg-tab-dragging");
        }
        resetGroupDragState(this.groupDragLabel);
      }
      this.removeTargetSpacer();
      if (this.placeholder) {
        this.placeholder.remove();
        this.placeholder = null;
      }
      if (this.shield) {
        this.shield.remove();
        this.shield = null;
        this.morph = null;
        this.hint = null;
      }
      this.shieldRectCache = null;
      this.hostRect = null;
      this.dropZone = "center";
      this.splitPartner = null;
      if (this.dragImage) {
        this.dragImage.remove();
        this.dragImage = null;
      }
      if (this.nativeDragImage) {
        this.nativeDragImage.remove();
        this.nativeDragImage = null;
      }
      this.active = false;
      this.mode = "";
      this.tab = null;
      this.movingElements = [];
      this.movingCount = 0;
      this.primaryTab = null;
      this.movingGroup = null;
      this.movingPinned = false;
      this.hasPinned = false;
      this.block = false;
      this.placeholderFull = false;
      this.groupDragLabel = null;
      this.splitDrag = false;
      this.sourceIndexes = [];
      this.dragImageRect = null;
      this.dragImageBgRect = null;
      this.dragImageWidth = 0;
      this.dragImageHeight = 0;
      this.dt = null;
      this.sourceWindow = null;
      this.elements = [];
      this.items = [];
      this.insertIndex = 0;
      this.pendingIndex = null;
      this.pendingCount = 0;
      this.gridTarget = null;
      this.detachPending = false;
      this.handled = false;
      this.external = false;
      this.canceling = false;
      this.cancelTimer = 0;
      this.placeholderTimer = 0;
      this.spacerRemoveTimer = 0;
    }
  }

  function isSplitPickerTab(tab) {
    if (!tab) {
      return false;
    }
    if (tab.hasAttribute("varanis-split-picker")) {
      return true;
    }
    return tab.linkedBrowser?.currentURI?.spec === "about:opentabs";
  }

  // A split view that still shows the native tab picker has only one real
  // tab. Closing either side must end the split at once, with no empty slot.
  function cleanupSplitPicker(wrapper) {
    if (!wrapper || !wrapper.isConnected) {
      return;
    }
    const tabs = Array.from(wrapper.children).filter(child =>
      child.matches?.("tab")
    );
    if (!tabs.length) {
      wrapper.remove();
      return;
    }
    const picker = tabs.find(isSplitPickerTab);
    if (!picker || tabs.length > 1) {
      return;
    }
    const remaining = tabs[0];
    const gb = wrapper.documentGlobal?.gBrowser || window.gBrowser;
    if (remaining === picker) {
      try {
        gb.removeTab(remaining);
      } catch (e) {
        remaining.remove();
      }
    } else {
      try {
        wrapper.unsplitTabs("tab_close");
      } catch (e) {}
      if (remaining.isConnected && remaining.parentNode === wrapper) {
        try {
          wrapper.parentNode.insertBefore(remaining, wrapper.nextSibling);
        } catch (e) {}
      }
    }
    if (wrapper.isConnected && !wrapper.querySelector("tab")) {
      wrapper.remove();
    }
  }

  function watchSplitPickers() {
    const gb = window.gBrowser;
    const container = gb?.tabContainer;
    if (!container) {
      return;
    }
    const root = document.documentElement;
    let createdTimer = 0;
    let removedTimer = 0;
    container.addEventListener("SplitViewCreated", () => {
      for (const wrapper of container.querySelectorAll(
        "tab-split-view-wrapper"
      )) {
        if (wrapper.varanisPickerObserver) {
          continue;
        }
        const observer = new window.MutationObserver(() => {
          cleanupSplitPicker(wrapper);
        });
        observer.observe(wrapper, { childList: true });
        wrapper.varanisPickerObserver = observer;
      }
      root.removeAttribute("fg-split-removed");
      root.setAttribute("fg-split-created", "");
      window.clearTimeout(createdTimer);
      createdTimer = window.setTimeout(() => {
        root.removeAttribute("fg-split-created");
      }, 260);
    });
    container.addEventListener("SplitViewRemoved", () => {
      root.removeAttribute("fg-split-created");
      root.setAttribute("fg-split-removed", "");
      window.clearTimeout(removedTimer);
      removedTimer = window.setTimeout(() => {
        root.removeAttribute("fg-split-removed");
      }, 260);
    });
  }

  window.addEventListener(
    "load",
    () => {
      if (!window.VaranisTabDrag) {
        window.VaranisTabDrag = new VaranisTabDragController(window);
      }
      watchSplitPickers();
    },
    { once: true }
  );
})();

"""

BOOKMARK_CONTEXT_CSS = """
#placesContext_cut,
#placesContext_copy,
#placesContext_paste_group,
#placesContext_paste,
#placesContext_new\\:separator {
  display: none !important;
}
"""

BOOKMARK_MENU_HIDE_CSS = """
#bookmarksToolbarFolderMenu,
#menu_unsortedBookmarks,
#menu_mobileBookmarks,
#bookmarksToolbarSeparator,
#PersonalToolbar {
  display: none !important;
}
"""


BOOKMARK_UI_CSS = """
/* Folder creation stays in the library. The save panel only picks a folder. */
#editBookmarkPanel #editBMPanel_newFolderBox {
  display: none !important;
}

/* Keep the selected folder highlight, but not the dotted focus ring. */
treechildren::-moz-tree-row(selected, current, focus),
treechildren::-moz-tree-row(current, focus) {
  outline: none !important;
}
"""


CLEAN_UI_CSS = """
/* Removed features. No visible entry point remains. */
#sidebar-switcher-tabs,
#sync-tabs-menuitem,
#allTabsMenu-syncedTabs,
#menu_openFirefoxView,
#BMB_viewBookmarksToolbar,
#BMB_bookmarksToolbar,
#BMB_unsortedBookmarks,
#bookmarksToolbarFolderMenu,
#bookmarksToolbarSeparator,
#PersonalToolbar,
[toolbarId="PersonalToolbar"],
#toggle_PersonalToolbar,
#show-other-bookmarks_PersonalToolbar,
#context_reopenInContainer,
#context-openlinkincontainertab,
#context-openlinkinusercontext-menu,
#sidebar-history-context-menu-container-tab,
#sidebar-bookmarks-context-open-in-container-tab,
#sidebar-synced-tabs-context-menu-container-tab,
[id="placesContext_open:newcontainertab"],
#menu_newUserContext,
#urlbarView-context-menu-open-in-container-tab,
#PanelUI-fxa-menu-services,
#PanelUI-fxa-cta-menu,
#PanelUI-fxa-remotetabs-deck,
#PanelUI-remote-tabs-separator,
#syncEngineBookmarks,
#syncEngineTabs,
.sync-engine-bookmarks,
.sync-engine-tabs {
  display: none !important;
}
"""

COMPACT_APP_CSS = """
/* App windows and popups keep one clean chrome. No tab strip, tabs column,
 * sidebar or edge sensor, even when auto-collapse is enabled. */
:root:is(
  [taskbartab],
  [chromehidden~="toolbar"],
  [popupwindow],
  [windowtype="popup"],
  [chromehidden]:not([chromehidden=""])
) :is(
  #TabsToolbar,
  #tabbrowser-tabs,
  #vertical-tabs-container,
  #varanis-tabs-sensor,
  #varanis-tabs-slot,
  #sidebar-container,
  #sidebar-box,
  #sidebar-splitter,
  #sidebar-main,
  #sidebar-button,
  #taskbar-tabs-button
) {
  display: none !important;
}

:root[taskbartab] :is(
  #ublock0_raymondhill_net-browser-action,
  .unified-extensions-item,
  #unified-extensions-button
) {
  display: none !important;
}

/* Site windows and popups have no themed frame around the page. */
:root:is(
  [taskbartab],
  [chromehidden~="toolbar"],
  [popupwindow],
  [windowtype="popup"],
  [chromehidden]:not([chromehidden=""])
) .browserContainer {
  border: 0 !important;
}

/* Varanis compact app window. Taskbar Tabs hides the tab strip. Keep the
 * identity chip and the app action, hide the URL text until Ctrl+L. The title
 * is centered over the whole nav bar, not over the free space after the
 * identity chip. */
:root[taskbartab][varanis-compact-app] #urlbar-container,
:root[taskbartab][varanis-compact-app] #urlbar {
  --urlbar-container-min-width: 0;
  min-width: 0;
}

:root[taskbartab][varanis-compact-app] #nav-bar,
:root[taskbartab][varanis-compact-app] #navigator-toolbox {
  min-height: 40px;
}

:root[taskbartab][varanis-compact-app] #nav-bar {
  padding-inline: 8px;
  gap: 8px;
}

:root[taskbartab][varanis-compact-app] #nav-bar-customization-target {
  gap: 8px;
}

:root[taskbartab][varanis-compact-app] #urlbar-container {
  flex: 0 0 auto;
  box-sizing: border-box;
  width: 32px;
  max-width: 32px;
  height: 32px;
  padding: 0 !important;
  margin: 0 !important;
  align-self: center;
}

:root[taskbartab][varanis-compact-app] #urlbar {
  box-sizing: border-box;
  width: 32px;
  min-height: 32px;
  height: 32px;
  justify-content: center;
  padding: 0 !important;
}

:root[taskbartab][varanis-compact-app] #remote-control-box,
:root[taskbartab][varanis-compact-app] #page-action-buttons {
  display: none !important;
}

/* The compact address bar shows one clean shield chip. The trust icon is the
 * site identity on this ESR base. The identity and permission boxes are empty
 * in compact mode, and the permission sliders would add a second icon to the
 * 40px app bar. Permissions stay in the identity popup. */
:root[taskbartab][varanis-compact-app] #identity-box,
:root[taskbartab][varanis-compact-app] #identity-icon-box,
:root[taskbartab][varanis-compact-app] #identity-permission-box,
:root[taskbartab][varanis-compact-app] #tracking-protection-icon-container,
:root[taskbartab][varanis-compact-app] #notification-popup-box {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] #trust-icon-container {
  box-sizing: border-box;
  width: 32px;
  height: 32px;
  min-width: 32px;
  padding: 0 !important;
  margin: 0 0 0 -2px !important;
  justify-content: center;
  align-items: center;
  border: 0 !important;
  border-radius: var(--border-radius-medium) !important;
  background: transparent !important;
  box-shadow: none !important;
}

:root[taskbartab][varanis-compact-app] #trust-icon-container:hover {
  background-color: color-mix(in srgb, currentColor 14%, transparent) !important;
}

:root[taskbartab][varanis-compact-app] #trust-icon-container:active {
  background-color: color-mix(in srgb, currentColor 22%, transparent) !important;
}

:root[taskbartab][varanis-compact-app] #trust-icon-container:focus-visible {
  outline: 2px solid var(--fg-accent);
  outline-offset: -2px;
}

:root[taskbartab][varanis-compact-app] #trust-label {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] #varanis-app-toolbar-space {
  flex: 1 1 auto;
  min-width: 0;
}

:root[taskbartab][varanis-compact-app][varanis-urlbar="open"] #varanis-app-toolbar-space {
  display: none;
}

:root[taskbartab][varanis-compact-app] #customizableui-special-spring1 {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] #customizableui-special-spring2 {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] #downloads-button,
:root[taskbartab][varanis-compact-app] #ublock0_raymondhill_net-browser-action,
:root[taskbartab][varanis-compact-app] #unified-extensions-button {
  margin-inline-start: auto;
}

:root[taskbartab][varanis-compact-app]:not([varanis-urlbar="open"]) #urlbar,
:root[taskbartab][varanis-compact-app]:not([varanis-urlbar="open"]) #urlbar-background {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}

:root[taskbartab][varanis-compact-app] #unified-extensions-button {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] .titlebar-spacer[type="post-tabs"] {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] #urlbar-input,
:root[taskbartab][varanis-compact-app] #urlbar-go-button,
:root[taskbartab][varanis-compact-app] #urlbar-searchmode-switcher,
:root[taskbartab][varanis-compact-app] #page-action-buttons > :not(#taskbar-tabs-button) {
  display: none !important;
}

:root[taskbartab][varanis-compact-app] #home-button,
:root[taskbartab][varanis-compact-app] #sidebar-button,
:root[taskbartab][varanis-compact-app] #save-page-button,
:root[taskbartab][varanis-compact-app] #print-button,
:root[taskbartab][varanis-compact-app] #find-button,
:root[taskbartab][varanis-compact-app] #zoom-controls,
:root[taskbartab][varanis-compact-app] #edit-controls,
:root[taskbartab][varanis-compact-app] #characterencoding-button,
:root[taskbartab][varanis-compact-app] #email-link-button,
:root[taskbartab][varanis-compact-app] #screenshot-button,
:root[taskbartab][varanis-compact-app] #fullscreen-button,
:root[taskbartab][varanis-compact-app] #nav-bar-overflow-button {
  display: none !important;
}

:root[taskbartab][varanis-compact-app][varanis-urlbar="open"] #urlbar-container {
  flex: 1 1 auto;
  max-width: none;
}

:root[taskbartab][varanis-compact-app][varanis-urlbar="open"] #urlbar-input,
:root[taskbartab][varanis-compact-app][varanis-urlbar="open"] #urlbar-go-button,
:root[taskbartab][varanis-compact-app][varanis-urlbar="open"] #urlbar-searchmode-switcher,
:root[taskbartab][varanis-compact-app][varanis-urlbar="open"] #page-action-buttons > :not(#taskbar-tabs-button) {
  display: revert !important;
}
"""

ROOT_EDITS = {
    "chrome/toolkit/content/global/elements/findbar.js": [
        ('<hbox anonid="findbar-textbox-wrapper" align="stretch">',
         '<hbox anonid="findbar-textbox-wrapper" align="center">'),
    ],
    "moz-src/browser/components/places/PlacesUIUtils.sys.mjs": [
        ("""export var PlacesUIUtils = {
""",
         """function isVaranisRoot(guid) {
  return (
    !!guid &&
    (guid === Services.prefs.getStringPref("varanis.bookmarks.folder", "") ||
      guid === Services.prefs.getStringPref("varanis.bookmarks.shortcuts", ""))
  );
}

export var PlacesUIUtils = {
"""),
        ("""  canUserRemove(aNode) {
    let parentNode = aNode.parent;
""",
         """  canUserRemove(aNode) {
    if (isVaranisRoot(aNode.bookmarkGuid)) {
      return false;
    }
    let parentNode = aNode.parent;
"""),
        ("""function canMoveUnwrappedNode(unwrappedNode) {
  if (
    (unwrappedNode.concreteGuid &&
      lazy.PlacesUtils.isRootItem(unwrappedNode.concreteGuid)) ||
    (unwrappedNode.guid && lazy.PlacesUtils.isRootItem(unwrappedNode.guid))
  ) {
    return false;
  }
""",
         """function canMoveUnwrappedNode(unwrappedNode) {
  if (
    isVaranisRoot(unwrappedNode.concreteGuid) ||
    isVaranisRoot(unwrappedNode.guid)
  ) {
    return false;
  }
  if (
    (unwrappedNode.concreteGuid &&
      lazy.PlacesUtils.isRootItem(unwrappedNode.concreteGuid)) ||
    (unwrappedNode.guid && lazy.PlacesUtils.isRootItem(unwrappedNode.guid))
  ) {
    return false;
  }
"""),
        ("""function getTransactionsForTransferItems(
  items,
  insertionIndex,
  insertionParentGuid,
  doMove
) {
  let canMove = true;
  for (let item of items) {
    if (!PlacesUIUtils.SUPPORTED_FLAVORS.includes(item.type)) {
""",
         """function getTransactionsForTransferItems(
  items,
  insertionIndex,
  insertionParentGuid,
  doMove
) {
  let canMove = true;
  for (let item of items) {
    if (isVaranisRoot(item.itemGuid)) {
      return [];
    }
    if (!PlacesUIUtils.SUPPORTED_FLAVORS.includes(item.type)) {
"""),
    ],
}

patch_jar(BUILD / "browser/omni.ja", BROWSER_EDITS, REMOVE_DIRS_BROWSER, ART_SVG_BROWSER, sweep=True,
          appends=[(f, NEWTAB_CSS) for f in NEWTAB_CSS_FILES] + [
                   # The stock browser defaults file loads after the app level
                   # defaults/pref files, so stock wins on any pref both set.
                   # Appending our defaults here makes the intended value
                   # final. customize.sh writes the file before this runs.
                   ("defaults/preferences/firefox.js", "\n" + VARANIS_PREFS),
                   ("chrome/browser/skin/classic/browser/tabbrowser/tab.tokens.css", TAB_CSS),
                   ("chrome/browser/skin/classic/browser/tabbrowser/tabs.css", TAB_GROUP_CSS),
                   ("chrome/browser/content/browser/sidebar/sidebar.css", SIDEBAR_PAGE_CSS),
                   ("chrome/browser/skin/classic/browser/tabbrowser/content-area.css", CONTENT_AREA_CSS),
                   ("chrome/browser/content/browser/tabbrowser/opentabs.css", OPENTABS_PRIVATE_CSS),
                   ("chrome/browser/skin/classic/browser/sidebar.css", SB_CHROME_CSS),
                   ("chrome/browser/content/browser/aboutDialog.css", ABOUT_DIALOG_LOGO_CSS),
                   ("chrome/browser/content/browser/profiles/profile-selector.css", PROFILE_SELECTOR_LOGO_CSS),
                   ("chrome/browser/skin/classic/browser/privatebrowsing/aboutPrivateBrowsing.css", PRIVATE_LOGO_CSS),
                   ("chrome/browser/skin/classic/browser/privatebrowsing/aboutPrivateBrowsing.css", PRIVATE_PAGE_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", PRIVATE_CHROME_CSS),
                   ("chrome/browser/content/browser/sidebar/sidebar.css", PRIVATE_SIDEBAR_CSS),
                   ("localization/en-US/browser/browserContext.ftl", "\nvaranis-context-copy-page-link =\n  .label = Copy Page Link\n  .accesskey = L\nvaranis-context-open-preview =\n  .label = Open in preview\n  .accesskey = P\n"),
                   ("localization/en-US/browser/appmenu.ftl", "\nappmenuitem-install-app =\n    .label = Install this site as an app\n"),
                   ("localization/en-US/browser/browser.ftl", "\nvaranis-bookmarks-folder =\n    .label = Bookmarks\nvaranis-shortcuts-folder =\n    .label = Shortcuts\nvaranis-link-preview-open =\n    .tooltiptext = Open in a new tab\n    .aria-label = Open in a new tab\nvaranis-link-preview-close =\n    .tooltiptext = Close\n    .aria-label = Close\n"),
                   ("localization/en-US/browser/newtab/newtab.ftl", "\nnewtab-menu-delete-shortcut = Delete shortcut\n"),
                   ("localization/en-US/browser/preferences/preferences.ftl", "\nvaranis-shortcuts-section = Shortcuts\n    .heading = Shortcuts\nvaranis-shortcuts-heading = Keyboard shortcuts\nvaranis-shortcuts-description = Click a shortcut and press a new combination. Backspace clears it. Changes are stored per profile.\nvaranis-shortcuts-reset = Reset\nvaranis-shortcuts-reset-all = Reset all shortcuts\nvaranis-shortcuts-empty = No shortcut\nvaranis-shortcuts-press = Press shortcut\nvaranis-shortcuts-duplicate = Already used by:\nvaranis-shortcuts-loading = Loading shortcuts...\nvaranis-shortcuts-no-window = Open a browser window to edit shortcuts.\nvaranis-shortcuts-filter =\n    .placeholder = Search shortcuts\nvaranis-shortcuts-category-tabs = Tabs\nvaranis-shortcuts-category-navigation = Navigation\nvaranis-shortcuts-category-page = Page\nvaranis-shortcuts-category-tools = Tools\nvaranis-shortcuts-category-window = Window\nvaranis-shortcuts-category-editing = Editing\nvaranis-shortcuts-no-results = No shortcuts match.\nperformance-allow-vaapi =\n    .label = Use hardware video decoding (VA-API)\n    .description = Requires a supported GPU driver. Restart required.\nvaranis-data-kept =\n    .message = Varanis keeps cookies, history, tabs and passwords. Nothing is cleared on exit.\n"),
                   ("chrome/browser/content/browser/browser.js", VARANIS_APP_JS),
                   ("chrome/browser/content/browser/browser.js", VARANIS_TABDRAG_JS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", LINK_PREVIEW_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", FINDBAR_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", URLBAR_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", COMPACT_APP_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", CLEAN_UI_CSS),
                   ("chrome/browser/skin/classic/browser/preferences/preferences.css", CLEAN_UI_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", BOOKMARK_CONTEXT_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", BOOKMARK_MENU_HIDE_CSS),
                   ("chrome/browser/skin/classic/browser/browser-shared.css", BOOKMARK_UI_CSS),
                   ("chrome/browser/content/browser/places/places.css", BOOKMARK_UI_CSS),
                   ("chrome/browser/skin/classic/browser/places/sidebar.css", BOOKMARK_UI_CSS),
                   ("chrome/browser/content/browser/places/places.css", BOOKMARK_CONTEXT_CSS),
                   ("chrome/browser/content/browser/sidebar/sidebar-main.css", SB_MAIN_CSS),
                   ("chrome/browser/content/browser/sidebar/sidebar-customize.css", QUICK_SITES_CSS),
                   ("chrome/browser/skin/classic/browser/preferences/preferences.css", VARANIS_SHORTCUTS_CSS),
                   ("chrome/browser/content/browser/sidebar/browser-sidebar.js", SB_BOOTSTRAP_JS),
                   ("chrome/browser/content/browser/sidebar/browser-sidebar.js", SB_ANIM_JS),
                   ("chrome/browser/content/browser/sidebar/browser-sidebar.js", SB_WEBPANELS_JS),
                   ("chrome/browser/content/browser/sidebar/browser-sidebar.js", SB_WORKSPACES_JS),
                   ("chrome/browser/content/browser/sidebar/browser-sidebar.js", SB_BOOKMARKS_JS)],
          overwrites=[("chrome/browser/content/browser/default-bookmarks.html", DEFAULT_BOOKMARKS),
                      ("chrome/browser/content/browser/preferences/config/varanis-shortcuts.mjs", VARANIS_SHORTCUTS_MJS),
                      ("chrome/browser/content/builtin-themes/privatewindow/manifest.json", PRIVATE_WINDOW_MANIFEST),
])

patch_jar(
    BUILD / "omni.ja",
    ROOT_EDITS,
    appends=[
        (
            "chrome/toolkit/content/global/elements/moz-page-nav.css",
            PAGE_NAV_LOGO_CSS,
        ),
    ],
)
