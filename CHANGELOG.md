# Changelog

## 2.5

- Updated the Firefox ESR base to 153.9.0.
- Enabled VA-API hardware video decoding by default. Firefox keeps software decoding as fallback.
- Increased canvas, Skia font and image decode caches for smoother heavy pages.
- Tab icons stay centered in the collapsed tabs strip. A collapsed split tab shows one icon: the selected tab, or the first tab when neither is selected.
- Website favicons render smoothly at the tab icon size, including SVG favicons. Favicons use smooth scaling and request 18px icons.
- The split tab picker shows every tab icon, including SVG favicons.
- Split view creation and closing animate in the page area and in the tab strip. Closing one split tab removes it cleanly and returns the remaining tab to a normal tab.
- Split tabs transition with the tabs bar as it opens and closes.
- The tab drag ghost matches the tab icon, label and spacing with no shift or shrink.
- Dragging a split tab shows both split tabs in the drag ghost, matching the tab bar card.
- Split tabs no longer flash a white border while the tabs bar opens.
- The split tab picker uses the private dark violet theme in private windows.
- Updated the circle badge artwork.
- Tab icons stay fixed in place during auto-collapse open and close motion.
- The group drag ghost keeps the folder icon, chevron, centered text and bold weight of the group label.

## 2.4

- Desktop, window and in-app icons now use the new circle badge artwork. All sizes come from one high-resolution PNG source.
- Window overview, taskbar and switcher icons now resolve through the desktop entry on Wayland and X11. The launcher reports the lowercase app id that matches `varanis.desktop`.
- Media player identity now reads Varanis with the varanis desktop entry. Volume controls, media widgets and notifications name Varanis and show its icon.
- Private windows always use the fixed dark violet theme, including private pages, sidebar pages and popups. Theme settings are hidden in private preferences.
- Dragging a tab over a window now shows three drop zones. Left and right split the tab with the selected tab. Center keeps the new window drop.
- Fixed auto-collapse tabs staying open after context menus, workspace panels and canceled drags.
- The split view picker now uses the flat page background instead of the stock gradient. In the collapsed tabs strip, an active split view shows only the selected tab.
- Split view panes now fill the same content area as a normal tab. Both panes keep the bottom border, and the selected pane uses the accent border.
- Context menus no longer show stacked dividers from hidden items. Menu dividers use the flat separator color.
- The workspace button now sits closer to the first tab in the horizontal strip.
- Service strings now name their operator. Crash reports, telemetry, search suggestions and account sign in say Mozilla where Mozilla runs the service. Product strings still say Varanis.

## 2.3

- Desktop and window icons now use the transparent artwork with a dark outline. They read on light and dark panels.
- Internal page icons adapt inside the SVG itself. They stay correct on light and dark surfaces, including prompts.
- Dragging a tab keeps its icon color in dark mode.
- The sidebar customize panel can quickly add ChatGPT, DeepSeek, Gemini, Claude, Grok, Qwen, Kimi and Z.ai. Gemini takes an optional account number.
- Desktop volume controls show Varanis. Audio streams carry the Varanis name and icon, and package hooks refresh desktop caches on install and upgrade.
- The window reports itself as Varanis to the desktop. Icons associate correctly on X11 and Wayland.
- Auto-collapse now opens with a clip instead of resizing the column. Labels fade on the same timing, box widths animate smoothly, and tab labels and the workspace name hold their final width during the motion.
- Fixed group tab layout and dragging across vertical and horizontal tabs. Collapsed groups keep split views hidden, reordering within a group keeps its tabs together, end-of-strip drops ungroup cleanly, and closing a grouped tab fills its row. Cross-window drops clean up the reserved slot. The new window and move here drop overlay is clearer.

## 2.2

- Moved the Find in page bar to the top of the content area. The bar keeps its stock size, surface and row.
- Widened the Find in page field, added a centered search icon, inset match arrows and one aligned row.
- Moved the match count next to the field so the options read in one row.
- Pressing Ctrl+F again closes the Find in page bar.
- Kept the address bar text in place when search terms persist after a search.
- Loading tabs now use the system accent color. Loading dots stay light in dark mode.
- The search mode chip uses theme surface colors in light and dark mode.
- Hardened build and test tooling. Per test Marionette port, patch edit counts, reproducible package dates, verified downloads, version and changelog checks before commit, and new findbar and color checks. Palette and motion tokens are now generated from one list each.
- Fixed auto-hide tabs not collapsing when the pointer left the column. The tabs width is now read again after load.
- Reduced repeated chrome work. Cached reveal motion, navbar metrics and pinned column values are written only on change. Pointer handling runs only in auto-hide mode, shortcut defaults are captured only for listed keys, and preview timers stop once their job is done.
- Existing DevTools previous dock choices survive the one time host migration.
- Anchored the new tab background pattern to the corner. It no longer swims while the sidebar resizes the page.

## 2.1

- Added a link address hint on hover. The destination shows in a floating pill at the bottom left, with a short fade and reduced-motion support.
- Added page link previews. Shift+Click a link or use Open in preview in the context menu to open a fixed, centered preview overlay with open-in-new-tab and close buttons. Esc closes it from the header or the page. The current tab stays in place. The card scales in and out and the loading surface uses the Varanis palette.
- Unified tab, link and text drops on the tab bar. All three use the same target slot, placeholder and tab motion. Canceling a drag animates the spacer out instead of snapping the tabs wider.
- Fixed vertical tab group animation so collapse and expand use the group transition.
- Removed the Split view and New window drop buttons and their code.
- Reworked Settings > Shortcuts. It lists only working shortcuts, adds search, keycaps, clear and conflict feedback, and stores changes per profile.
- Removed the dead List all tabs shortcut and its stale menu reference.
- Split view is one toggle on Ctrl+Alt+S.
- Duplicate tab is on Ctrl+Shift+D. Bookmark all tabs moves to Ctrl+Alt+B.
- Picture in picture is on Ctrl+Alt+P.
- Updated the Firefox ESR base to 153.8.0.
- Added a project Ruff config and fixed the Python diagnostics.
- Added a fast check mode with selectable tests and a timing summary.
- Added cache and tool state to .gitignore.

## 2.0

- Renamed the browser to Varanis. The package is now `varanis`.
- Added the snake badge logo. The SVG is the only source.
- Installed a scalable SVG icon plus fixed PNG sizes.
- Used artwork-only in-app logos tinted with the system accent, with black or white fallback by theme.
- Moved the default profile to `~/.varanis`. A first launch moves `~/.firegila` when the new path does not exist.
- Imported old `firegila.*` prefs once and kept old workspace tab values.
- Kept the Firegila 1.x tags, releases, packages and changelog entries as they are.
- Firegila 1.x is retired from the package repository. Its old releases remain on the GitHub releases page.
- Updated the bundled uBlock Origin extension to 1.77.4.
- Vertical tabs animate when opening and closing.
- Links and selected text dropped on the tab bar use the placeholder and insert at the gap. Text opens a search.
- Dropped tabs settle into their final slot with a short motion.
- Placeholder previews glide between insertion slots.
- The Settings page logo follows the system accent color.

## 1.5

- Fixed the launcher so the default profile receives the one-time startup cache refresh.
- The cache refresh and profile schema migration now run on normal desktop launches.
- Explicit profiles, profile manager launches and same-version launches keep their existing behavior.
- Removed the weather widget and its New Tab controls.
- Tabs now load on demand, and hidden workspace tabs are discarded after a grace period.
- New Tab shortcuts use one 24 or 48 limit, with 3, 6 or 8 columns by width. The add tile hides at the limit.
- Taskbar apps and popups no longer show tabs, tab bars or a content frame.
- Taskbar apps use back, reload, forward, a centered identity chip with hover feedback, and no extension button.
- Fullscreen entry and exit keep the tabs column collapsed without an expand animation.

## 1.4

- Added a profile schema migration so browser updates refresh profile state without a reinstall.
- The launcher clears only the startup cache once when the installed product version changes.
- Consolidated one-time profile migrations under `firegila.schema`.
- Removed deprecated `firegila.migration.*` guard prefs after their steps complete.
- User preferences, extensions, cookies, history, passwords, bookmarks, tabs and workspaces stay untouched.
- Fresh profiles and profiles already on the current schema take no migration action.

## 1.3

- Reworked tab dragging for horizontal, vertical, pinned, group, split and multi-selected tabs.
- Added one placeholder and row motion, group targets, cross-window drops and tab list drops.
- Fixed cross-window placeholder width when source and destination tab strips use different tab sizes.
- Cross-window drops reserve a destination slot, shrink the row and keep the placeholder inside the tab strip.
- The placeholder hides while the pointer is over the page and no longer covers the window controls.
- Fixed placeholder alignment when the tab strip is compressed or scrolled.
- Hid tabs inside an expanded group while its label is dragged.
- Local tab reorders glide without a placeholder. The placeholder is only used for cross-window drops.
- Holding a tab being reordered over another tab for half a second shows one solid accent group cue. Moving restores the row.
- Group creation stays local to one window. Cross-window drops only move the tab.
- Local tab drags keep the drag ghost in the tab bar. Cross-window drags keep the tab ghost at the cursor.
- Removed the extra active tab width. Every tab keeps the same width.
- Removed the hairline under the fixed New Tab row in an overflowing vertical strip.
- Sync now keeps passwords, history, addons, addresses and settings and locks bookmarks, tabs and the pinned list off.
- Removed Bookmarks Toolbar, Synced Tabs, Firefox View, container and promo entries from the visible UI.
- Improved session restore of workspaces, groups and windows. App windows use one top bar and hidden tabs.
- Shared motion tokens across the chrome, sidebar, tabs column and New Tab customize panel.
- Gave every nav bar button the same button box and 4px face margin.
- Removed the leading titlebar spacer on Linux when window controls are on the right.
- Added icons to the workspace New, Rename and Delete menu items.
- Updated the bundled uBlock Origin extension to 1.77.0.
- F12 opens Developer Tools docked on the right, with a one-time migration for existing profiles.
- Moved release packages to dist and added package archive and clean tree checks.

## 1.2

- Fixed the workspaces startup error and the saved workspace restore.
- Added a one-time Strict tracking protection migration and marked Strict as the default in settings.
- Enabled DRM by default through the stock General checkbox.
- Added Linux app windows with compact chrome, no page title, grouped toolbar controls, branded desktop entries, StartupWMClass and a menu entry.
- Added F11 fullscreen overlays with a hidden sidebar, a toolbar and URL bar over the page, and auto-hide vertical tabs until exit.
- Disabled the top and edge reveals during page fullscreen video.
- Added two bookmark folders, Bookmarks and Shortcuts, with a one-time migration and a flat Shortcuts list.
- Moved New Tab shortcuts to the Shortcuts folder, kept the folder and pinned entries in sync, simplified the shortcut menu and removed the pin badge.
- Removed the old bookmark roots, the Bookmarks Toolbar and the cut, copy, paste and add separator bookmark items.
- Locked the Bookmarks and Shortcuts roots against rename, delete and move.
- Fixed duplicate separators and the Shortcuts New Folder entry in bookmark context menus.
- Listed Bookmarks subfolders in the save panel folder picker, hid New Folder there and removed the dotted focus ring from folder trees.
- Made the weather widget opt-in and removed its fixed width.
- Reworked the Shortcuts page with categories, a filter, clearer names and compact reset controls.
- Switched Settings to the classic layout so every pane is complete.
- Added cookie banner rejection, audible autoplay blocking, payment autofill off, local translations on and TLS 0-RTT off.
- Added an opt-in VA-API row under Performance.
- Added the v2 clear-on-shutdown categories and a persistence guard.
- Fixed the distribution version shown in Settings.
- Fixed the README ESR version note.

## 1.1

- Updated the Firefox ESR base to 153.7.0.
- Fixed Arch package dependencies.
- Switched RPM dependencies to shared-library capabilities.
- Added shared package metadata for deb, rpm, Arch, AppImage and tarball.
- Added desktop search keywords.
- Reworked tab groups with folder labels, grouped tab tint, state chevrons and smooth expand and collapse.
- Removed the tab group overflow count and the pinned drop section.
- Fixed vertical tab drag, split view layout, cross-window drops and cleanup after every drag.
- Added Split view and New window drop targets.
- Added a vertical drop indicator that matches the horizontal pin.
- Added a Shortcuts page under Settings for every main browser shortcut.
- Added Copy Page Link to the page context menu and Ctrl+Shift+L.
- Switched audio indicators to the neutral shared token.
- Made Strict tracking protection and Global Privacy Control the defaults.

## 0.1.3

- Added release metadata.

## 0.1.2

- Restored open tabs and neutral tab borders.
- Bumped the product version.
- Added auto-collapse tabs and the four-column pinned grid.
- Kept the active pin visible while the grid slides.
- Added the New Tab topography pattern.
- Faded hover and selected fills across the chrome and New Tab.
- Kept pinned tabs across restarts.

## 0.1.1

- Updated the Firefox ESR base to 153.6.0.
- Removed the four stock Mozilla default bookmarks once from older profiles.
- Added the New Tab wallpaper grid, removal fallback and button polish.
- Documented the layout, builds and releases.
- Required approval before release packaging.

## 0.1.0

- Initial release based on Firefox ESR, Linux x86_64, binary repackage.
- Added Firegila branding, icons, desktop entry and launcher.
- Added the neutral theme, custom sidebar, vertical tabs, workspaces, auto-hide tabs and web panels.
- Added manual New Tab shortcuts, fluid search and grid, custom wallpapers and the weather widget.
- Disabled telemetry, VPN, Pocket and sponsored content. Cookies, history and passwords are kept.
- Bundled uBlock Origin.
- Added deb, rpm, Arch, AppImage and tarball packages.
