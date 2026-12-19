# Changelog

All notable changes to this project are documented here. Versions follow [Semantic Versioning](https://semver.org/).

## [1.0.4] — 2026-12-19

### Fixed
- **The mouse froze or stuttered right after Windows started.** Every mouse event in Windows passes through
  Misbaha's side-button capture, so attaching it while the PC (and Misbaha) were still busy starting could hold
  the pointer up. Misbaha now attaches only after its window is up, and when started with Windows it lets
  sign-in finish first (about 15 seconds). The start-with-Windows entry now carries `--autostart` for this;
  it is updated automatically the next time Misbaha starts.
- **The widget shifted a little when clicked.** A click turned into a drag after only 4 px of movement, and the
  drag was calculated in Qt's scaled coordinates, which round differently on monitors with different Windows
  scaling. Now a press only becomes a drag after a clear movement (8 px from where it went down), and on Windows
  the widget is dragged and restored in exact physical pixels.
- **Two monitors: the widget lost its place after a restart.** When the second screen came up late after sign-in,
  the widget waited on the main screen - and closing Misbaha then saved that fallback spot as its position.
  It now returns to its spot as soon as that screen appears, and the position is only saved when you drag it.

- **Two monitors: drawn in one place, clicked in another.** When a second screen woke up after Misbaha started, or
  a screen's scaling changed, the widget's window could keep the old scaling. After any screen change Misbaha now
  re-fits the widget, and gives it a fresh window if its size no longer matches the screen's scaling.
- **A lost button-up could leave the widget "mid-drag"** (it then stopped dimming and returning to its spot).
  Misbaha now asks Windows whether the button is really still held, and ends the drag if not.

### Added
- `error.log` notes the screens (size, position, scaling) at start and after every change, and short hangs
  (3.5 s or more), to make any remaining problem easy to diagnose.

## [1.0.3] — 2026-12-07

### Fixed
- **Deleted Windows accounts stayed tied to Misbaha.** After *Restart as administrator* with a different admin
  account, the elevated copy kept using the first account's data folder and could register a start-with-Windows
  entry in the admin's account pointing into the first account's Downloads. When that account was deleted,
  the admin kept a startup entry for it and Windows could not fully remove the profile while Misbaha used it.
  Now:
  - the elevated copy always uses its own account's data (no `--data-dir` link between accounts);
  - start-with-Windows is never written by an elevated copy, nor for a program inside another user's profile;
  - at every start, a start-with-Windows entry pointing at a missing program or another user's profile is removed;
  - `crash.log` is only opened while a freeze report is written, so no file stays locked.

## [1.0.2] — 2026-11-30

### Changed
- Default wird for new users is now a full 15-dhikr daily wird: salawat 100, istighfar (several forms), tahmid, tasbih, tahlil, after-prayer tasbih 33/33/34, hawqala, hasbiyallah, sayyid al-istighfar and more. Existing users keep their own wird. The *Full daily wird* preset in the library loads the same 15 adhkar.
- README screenshots refreshed in the default royal blue theme.

## [1.0.1] — 2026-11-30

### Changed — new defaults (existing users keep their own settings)
- Theme: royal blue with a gold accent; opacity 100%; auto-dim when idle (to 50% after 10 s).
- Count +1 shortcut: `Ctrl+Alt+Space` (next dhikr stays `Ctrl+Alt+PgDn`).
- Quiet hours 23:00–06:00 on; a notification when each goal is reached.
- Start with Windows on — offered as a pre-ticked box on the welcome card, never written silently.

### Fixed
- `crash.log` no longer records harmless Windows/Qt notices (such as code `0x8001010D`) as "fatal exceptions"; it now holds only the freeze detector's reports.

## [1.0.0] — 2026-11-26

First public open-source release. It consolidates the private builds 1.0 – 1.6 into a reviewed, stable codebase.
Existing `%APPDATA%\Misbaha\state.json` files from those builds are loaded automatically (settings, wird, counters and history are kept).

### Input capture — rewritten
- **No more pynput.** The mouse hook is a native `WH_MOUSE_LL` hook on a dedicated high-priority thread with a minimal callback: mouse moves are passed on at once, so the cursor never lags and Windows no longer drops the hook under load.
- **Keyboard shortcuts use `RegisterHotKey`** instead of a global keyboard hook: zero typing overhead, nothing typed is ever seen, layout-independent, and they work over elevated (administrator) apps. Conflicts with other programs are reported by name.
- **No stuck buttons:** a swallowed button-down always swallows its matching button-up (even if you pause in between).
- **New bindable inputs:** middle (wheel) button and wheel tilt left / right (off by default; tilt auto-repeat is throttled).
- **Watchdog fixed:** builds ≤ 1.6 compared a 30 s cursor window with a 25 s event window, so they restarted a healthy hook many times a day (`hook restarted by watchdog (alive=True, stale=True)`). The new check compares the same 2 s window twice in a row, reinstalls instantly without a capture gap, and recognises elevated foreground apps (shows a one-time hint instead of restarting).
- Re-installs capture automatically after sleep / resume.
- *Restart as administrator* menu item.

### Overlay, transparency and click-through
- Click-through is toggled with native window styles — no window re-creation, flicker or lost top-most.
- **Hold Ctrl over the widget** to use it while click-through is on.
- Opacity is painted by the widget instead of layered-window opacity (fixes black/invisible widget glitches after display changes).
- Top-most is only re-asserted when it was actually lost or when you count, so the widget no longer jumps over other apps' menus.
- Optional: hide over full-screen apps (videos, slideshows); maximised windows such as Revit are not affected.
- Widget is brought back on-screen when a monitor is unplugged or resolution changes.

### Performance and stability
- Saving runs on a background thread (company PCs often keep `%APPDATA%` on a network share), atomically, with retries and a daily `state.json.bak`. A corrupt file is quarantined and the backup is used.
- Every setting is type- and range-checked on load.
- Animation timer runs only while something animates; idle-dim check runs only when enabled; font list is cached.
- Freeze detector writes all thread stacks to `crash.log` if the UI thread ever stops responding; native crashes are logged via `faulthandler`; logs rotate at 512 KB.
- Reminders are skipped while you are away from the PC or a full-screen app is in front.
- Spin boxes, sliders and combo boxes in dialogs ignore the mouse wheel unless focused (no accidental goal changes while scrolling).

### Settings
- Shortcut recorder: click the field and press the keys.
- New tabs: *Counting* and *Widget*; *System* shows live capture status and opens the data folder.
- Portable mode: a `misbaha-data` folder next to the exe keeps all data there.

### Pre-release audit fixes
- Single-instance pipe is restricted to the current Windows user.
- Dhikr text is escaped in tooltips; user text is always shown as plain text.
- *Restart as administrator* asks first, explains the safer alternative and keeps the same data folder even under another admin account (`--data-dir`).
- State files over 20 MB are refused (backup used); stale temp files from an interrupted save are cleaned at start-up.
- Clicking the tray icon always shows the widget; hiding is a menu choice and says how to bring it back.
- *Undo reset* in the menu for 30 s after *Reset current dhikr*.
- Accessibility: hint text 5.3:1, Ivory theme accent 5.6:1, idle opacity at least 50%, screen-reader name and description on the widget.
- Per-dhikr goal notification off by default (the widget flash marks each goal).
- Compact state file, saved at most every 3 s while counting; slow animations run at 15 fps.
- Mini mode: the opacity label no longer covers the number.
- Each bundled font now ships with its own OFL copyright notice.
- CI: actions pinned to commit SHAs, least-privilege permissions, hash-locked build dependencies, SHA-256 published with each release, Dependabot; `SECURITY.md` added.

### Completing the audit
- **Update notice (notify-only):** once a day, checks the GitHub releases API of the repository the build came from, validates the answer (no drafts or pre-releases, strictly newer, release page on that repository only, no redirects, size-capped) and offers to open the download page. Never downloads or installs. Toggle and *Check now* in Settings → System.
- **Welcome / button test:** first run (and menu → *Test mouse buttons*) shows live which side buttons reach Misbaha, the keyboard shortcuts, and what to do if nothing is detected.
- **Edit custom adhkar** in the library; the id, history and wird position are kept.
- About box, README and SECURITY.md describe the update check honestly.
- Fixed: "Help & tips" showed as "Help _tips" (Qt read `&` as a shortcut marker).
- Optional code signing in CI (Azure Artifact Signing), dormant until configured — see `docs/SIGNING.md`.
- New screenshots of the current interface.
- Mouse hook stays in Python by decision: measured at 0.18 µs per event, a native DLL would add an untestable, system-wide failure mode for no visible gain.

### Project
- Split into a package (`misbaha/`), headless unit tests, GitHub Actions build, MIT license.

## Private builds (before open-sourcing)

- **1.6** — auto-dim when idle, Ctrl + wheel opacity, opacity menu, left-click action setting, wheel counting off by default, help & about dialogs, second launch shows the running widget, watchdog back-off.
- **1.2** — English interface and Latin digits by default.
- **1.1** — themes and custom colours, click-through, hook watchdog, keep-on-top, immediate auto-advance, layout-independent default shortcut, pause releases the side buttons, state validation, error log, and 21 other fixes.
- **1.0** — first version.
