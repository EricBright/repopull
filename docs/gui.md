# Desktop GUI

`repopull` has an optional PySide6 interface. It reads the same `config.toml`,
the same repositories, and the same `logs/latest.json` as the CLI. A run from
either is visible to the other.

![The repopull library](previews/gui-library.webp)

## Run it

From the project folder:

```bash
./bin/repopull-gui
```

The launcher uses the system `python3` when `PySide6` is importable; otherwise
it lets `uv` provide PySide6 for that run. You can also run
`PYTHONPATH=src python3 -m repopull.gui`.

It runs natively on Wayland and X11; the platform choice is left to Qt.
`--hidden` starts it in the system tray without showing the window; that is
what the autostart entry uses.

On first run there is **no watched folder**. Open **Settings** and choose one;
the library then fills. Nothing is hard-coded into the app. The initial scan
and its root-state identity check run in a background worker, so a slow or
missing mount does not freeze the window; the empty view says it is scanning
until the result arrives. A normal start first waits out **Startup delay**
(10–30 s, default 10), so a freshly logged-in system finishes settling before
the first scan; during it the empty view says "Starting up — the watched folder
will be scanned in N s…".

If the watched folder now resolves to a different filesystem, the library
explains the mismatch and offers **Repair saved root state**. The confirmation
shows the saved and current filesystem identities; repairing replaces only the
saved identity and does not touch the repositories. If the saved state or the
mounted disk changes while the confirmation is open, repair refuses and asks
for a refresh instead of writing the stale identity. A reboot that changes only
an unstable device number is accepted by the filesystem UUID, so the prompt
should not appear for that case once the state file has a UUID.

The last visited page, sidebar filter, and detail repository are remembered in
`ui-state.json` next to `config.toml`. On launch the filter and page are
restored; a detail page is restored only if that repository is still present.

## What it does

- **Sidebar**: All / Behind / Skipped / Errors with live counts, Settings, a
  **Watched folder** link that opens Settings and focuses the folder field,
  **Last check** and **Next check** lines, the running version, and the mark
  beside the wordmark. All of this text shares one column with the navigation
  labels; the pills keep their inset. The full path lives in Settings and in the
  link's tooltip. **Last check** is the last completed run (a sync also counts);
  **Next check** is clickable and opens the Refresh settings section;
  it shows `off`, `paused`, `when visible`, `after resume`, `after this run`,
  `none included`, or the scheduled wall-clock time. It is an estimate and does
  not tick.

- **Library**: one row per repository with its branch, a fixed-width state chip,
  and a subtitle carrying the number or reason. The chip says what is true
  (`Behind`, `Up to date`, `Skipped`, `Error`) or which bulk action is held
  (`No checks`, `No sync`, `No checks/sync`); numbers live in the subtitle so
  long counts cannot overflow the chip. Behind counts use the chip's orange.
  **Rows update as each repository is checked**, not only when the whole sweep
  finishes. Search matches the label or a display name. Returning from a detail
  page keeps the list's scroll position; changing the filter or search starts
  at the top. One
  mouse-wheel notch moves one row and eases over a short glide, while
  fine-grained touchpad motion stays immediate. Dragging the scrollbar or
  using the keyboard stops a glide.

  After a sync that moved commits, the chip is `Up to date` and the subtitle
  reads `main · 17 commits pulled at last sync`. That is history, not a claim
  that the remote has not moved since; the next check replaces it. A force sync
  shows `hard reset to upstream at last sync` instead of a pulled count.

- **Display names**: a repository can carry a local display name in the library.
  Set or clear it with **Display name…** on the detail page. The canonical
  label and path stay visible in the detail view and tooltip, and all
  operations, holds, reports, logs and CLI selectors still use the canonical
  label. Names are stored in `aliases.json` beside `config.toml`, keyed by
  absolute repository path; they survive a refresh or remount at the same path
  but do not follow a moved or renamed repository. Stale entries are kept until
  explicitly removed in Settings → Storage; the canonical library order is
  unchanged.

- **Clone…** in the library header asks for a repository URL and a new folder
  name, shows the exact destination, and clones in the background with Cancel.
  The status bar tracks git's phases (`Receiving objects 42% (1,234/5,678)`) on
  one 0–100 scale, so it never jumps back when git moves to the next phase.
  Existing folders are never overwritten. Private remotes need an SSH agent or
  a credential helper because repopull never prompts. A clone that a crash or a
  power cut killed leaves a `.repopull-clone-*` folder behind; the next scan
  removes one that is a day old, since no clone runs that long.
- **Banner**: "N repositories can be updated" with a **Sync these** button.
  When some behind repositories are held out of Sync all, the banner reads
  "N can be updated · M held" and the button updates only the N. The count
  follows each repository's saved outcome, not one run's report, so updating a
  single repository from its detail page leaves the banner up for the rest and
  the count drops as each one finishes. The same memory survives a restart:
  `logs/latest.json` holds the merged last result per repository, and it is
  discarded when the watched folder changes so one library's results never
  describe another's repositories.
- **Refresh status** fetches and reports without changing any working tree.
- **Sync all** rechecks every remote, then fast-forwards what is behind. This is
  the correct full sweep: a remote may have moved since the last report.
- **Sync these** (the banner button) is the fast path: it updates only the
  repositories the **last check** found behind. Up-to-date repositories are not
  contacted at all. Refresh status first if the last check is old.
- **Detail page** (click a row): path, branch, upstream, ahead/behind, working
  tree, Git LFS, submodules, remote URL, and the last result. **Open folder**
  opens the repository in the desktop's default file manager (Dolphin on KDE);
  it uses the same Qt desktop-open call as the Git LFS help link and does not
  spawn a shell. **Display name…** changes only the name shown in the library.
- **Bulk actions** on the detail page: two switches, off by default, hold the
  repository out of **Refresh status** and/or **Sync all**. The same holds apply
  to automatic checks, the tray refresh, **Sync these**, and CLI/menu bulk runs.
  An explicit **Sync this repo**, **Force sync…**, or CLI `--only` selection
  ignores the holds because it targets the repository directly.
- **Force sync…** on the detail page resets one repository after a confirmation.

### When the watched folder is not there yet

At login the window can start before a removable disk is mounted, so the first
scan may find the watched folder missing or not readable yet: a mount in
progress reports permission denied rather than not found. Either way the folder
is "not usable yet", which is expected, not a reason to forget it: the library
says so — an unreadable folder reads "`…` isn't accessible yet — the disk may
still be mounting" — and repopull probes it every 5 s for up to 10 minutes,
then scans as soon as it can. The message shows the wait, the reason is written
to stderr (the journal, under `app-repopull@autostart.service`), and the wait
stops on the first successful scan. **Try again** runs the scan immediately
instead of waiting for the next probe; it is offered for any failed scan, not
only a missing folder. A scan that completes successfully replaces the wait or
failure message with `Watched folder ready.`; a message from a different
action, such as a settings save, is left in place.

Giving up is deliberate: a path that never appears or never becomes readable,
or a folder that exists but holds no repositories, is a real problem and stays
on screen until you fix it.

The same wait covers a disk that disappears while the window is running, which
a loose USB plug or a driver hiccup can do without any process noticing. A
sweep that finds the watched folder gone or unreadable stops at once instead of
reporting every repository as broken: the rest are marked
`not attempted: watched folder disappeared`, the status bar says the folder is
missing, and the probe runs until it comes back. A resume after suspend checks
the folder too, because a disk can go away while the machine is asleep. Until
the disk returns, that sweep's report replaces the previous one, so the rows
say what actually happened instead of repeating a stale "Up to date".

### Bulk-action holds

The two switches on a repository's page are stored immediately in `config.toml`
as exact relative labels (`exclude_from_refresh`, `exclude_from_sync`); they are
not kept in `ui-state.json`, and the CLI reads the same lists.

- **No checks** (excluded from Refresh status) also excludes the repository from
  automatic checks and the tray refresh. Its saved report row is stale, so it
  shows no count and is left out of the Behind/Skipped/Errors totals and views.
- **No sync** (excluded from Sync all) still receives status checks, so its
  behind count stays fresh and remains in the Behind totals. The banner counts
  it as held rather than actionable.
- **No checks/sync** combines both and behaves like No checks for totals.
- Holds affect only bulk actions. Opening the repository and pressing **Sync this
  repo** or **Force sync…** still works, as does an explicit `--only` selection
  in the CLI.

A repository held from checks stays visible under **All** with its gray policy
chip; after a fresh launch it can show `No checks` even without a stored result.

### Settings

Settings has its own section rail beside the settings content. Switching sections
keeps any draft edits, and the whole page fits without scrolling at the default
window size.

| Section | Controls |
|---|---|
| **Watching** | Watched folder with Browse and Check, search depth, ignore globs |
| **Refresh** | Tray switch, automatic status refresh switch, pause-while-hidden switch, interval |
| **Startup** | Launch at login, open hidden in the tray, startup delay |
| **Network** | Delay between fetches, fetch timeout, other git timeout |
| **Updates** | Submodules, LFS skip policy, LFS status and Help |
| **Storage** | Config file, logs directory, log retention, aliases file and cleanup |

The footer button reads **Saved** when there is nothing to write and
**Save unsaved settings** when deferred edits exist. It turns amber for unsaved
changes and red after a failed save; **Reset to defaults** restores the shipped
values in the form first. Refresh uses switches, and the interval field says
**Applies and saves immediately**. Saving any other change rewrites
`config.toml` and drops hand-written comments.

The logs path is resolved at runtime from `$XDG_CONFIG_HOME` (or `~/.config`).
**Keep run logs** sets `log_retention_days`; `0` keeps every run log.
**Keep running in the system tray** is close-to-tray; the tray icon is visible
whenever the app runs, and its switch controls whether closing hides to it.
Normal minimize stays in the taskbar. **Check folder** also scans in the
background.

**Refresh status automatically** is status-only, off by default, has a 5-minute
hard floor, and shows an orange warning below 15 minutes. The countdown runs
from the last completed check; showing the window or changing the interval does
not restart it. That check is read back from `logs/latest.json` at launch, so a
restart resumes the countdown instead of starting a fresh interval: a login
after a long gap runs one check within a minute, and a login minutes after a
check waits only the remainder. With no completed check on record, the first
check is due at once. A check that is due but cannot start — every repository is
held out of status refresh, or the log directory refuses a run — is retried
after a full interval rather than on every tick. The sidebar, Refresh section,
and tray tooltip show the next scheduled check.
A manual status or sync resets the next automatic run. On Linux, when automatic
refresh is on, a wake from suspend is detected and the app waits 60 seconds for
the desktop and network to settle before running one status check; missed
intervals are not queued. If a run was in flight, that run finishes first. Two
consecutive network-level fetch failures stop that sweep and mark the remaining
repositories "not attempted";
automatic retries are 2, 5, 15, 30, and 60 minutes, so a reconnect is noticed
quickly without repeatedly timing out every repository.

**Pause while hidden** is opt-in. It stops automatic checks when the window is
closed to the tray or minimized, so a background repopull does not wake a
spinning hard disk. Manual runs still work. When the window returns, one check
runs if the interval is due. In-flight runs are not cancelled.

With background mode on, the symbolic tray menu offers Open, Refresh status now,
Pause/Resume automatic refresh, Check for updates…, and Quit. Quit cancels the current git command,
waits for the worker to unwind, and releases the locks. A cancelled git command
can leave that repository with a lock or partial checkout; the next run reports
it rather than forcing a repair. A second GUI launch does not start another
window: it asks the running one to come forward and exits. That matters when
the first launch is hidden in the tray, where a dialog would be the only thing
the user ever saw.

**Startup** holds two switches and the startup delay. The switches are saved
nowhere in `config.toml`: the entry is the
state. **Launch at login** writes `repopull.desktop` to
`$XDG_CONFIG_HOME/autostart` (usually `~/.config/autostart`) and removes it when
switched off; **Open hidden in the tray** adds `--hidden` to its `Exec` line.
That hidden launch waits up to ten seconds for a tray host before it falls back
to showing the window.
Because the file is the only record, disabling the entry in the desktop's own
autostart panel shows up here as off, and repopull never resurrects it. The
command written is the running AppImage (`$APPIMAGE`), the checkout launcher,
the installed `repopull-gui`, or `python -m repopull.gui`, in that order;
nothing inside a mounted AppDir is used, because it is gone by the next login.
When no stable command exists the switches explain why instead of writing a
broken entry. If the recorded program disappears, the entry is repaired on the
next launch, keeping its hidden flag; a working entry is never repointed just
because a different build was launched. Paths with spaces, quotes, `$`, `%`, or
newlines are quoted and escaped as the Desktop Entry spec requires.

**Startup delay** is an ordinary Settings field: **Save unsaved settings**
writes it to `startup_delay_s` (10–30 s, default 10, never off). It holds back
the first scan — and anything scheduled to run with it — from the moment the
app starts, so a freshly booted system gets time to settle before repopull
asks the disk for anything. The empty view says how long is left. Manual
actions stay available while it waits; what waits is the automatic work.

**Startup** also holds the update check: **Check now** asks GitHub for the newest
release in the background and the note under it reports "latest" or the newer
version with an **Open release page** button. Nothing is downloaded or
installed. The check needs no `config.toml`, and the tray entry opens this
section before running it.

The **Git LFS** row shows whether `git-lfs` is installed and enabled; **Help…**
explains what LFS is and shows the install command for the detected distribution
plus `git lfs install`. Nothing is installed or run automatically. Until LFS is
installed and enabled, the status is rechecked when Settings is shown, when the
window becomes active with Settings open, and after a run. Once it is ready,
repopull stops rechecking it for that session; **Check again** forces a fresh
read, and the next launch checks once. There is no background filesystem
watcher. The same help appears on a repository's page when LFS is why it cannot
sync.

The window/taskbar icon and the sidebar mark are documented in
[branding.md](branding.md).

![Git LFS help](previews/gui-lfs-help.png)

![Settings, with the Refresh section selected](previews/gui-settings.png)

## Safety

The GUI calls the same `status_report` and `sync_report` functions as the CLI. It
never pushes, commits, or cleans. A normal run skips dirty and diverged
repositories; Force sync is the only destructive path and asks first. Updates
are refused if the repository path no longer resolves inside the watched root.
The GUI holds the same `logs/.lock` as the CLI, so two runs cannot overlap.

## Limitations

- No desktop notifications.
- No per-repository selection for a normal sync; use Sync all, or Force sync one.
- Saving general settings rewrites `config.toml` and drops hand-written
  comments; background and refresh changes use a targeted writer that preserves
  them.
- General settings are not autosaved. Quitting with unsaved changes discards
  them; the footer button reads **Save unsaved settings** while any are pending.
  Refresh switches and the interval save immediately.
- The window is dark-only.
- Keyboard navigation is basic.
- Autostart is a per-user XDG entry, not a systemd unit. repopull starts once at
  login; if it exits later it stays down until you launch it again.
- Nothing checks for a newer repopull on its own: the check runs when you ask
  for it, from the window or the tray.
- `--hidden` waits briefly (up to ten seconds) for a tray host, then falls back
  to showing the window because a windowless, tray-less process could not be
  reached at all. If the tray host appears later, its icon is still added but
  the window is not hidden again.

## Window lifetime

The window and its background task are separate. Closing while a run is active
cancels the task, ignores the close, and quits after the task reports; the
window stays alive until then. Worker signals are connected to the window and
auto-disconnect when it is destroyed, so a finished task cannot keep a deleted
window alive. Dialogs are modal and parented to the window, except the
"already running" warning, which now appears only when the running instance
does not answer on the channel (an older build, or one that is wedged);
otherwise the second launch simply raises the window.

`make soak-qt` creates and destroys the real window 100 times and fails if a
Python wrapper, C++ object, or child widget survives. `tests/test_gui.py` covers
close-while-running, task collectability, and signal ownership.

## Tests

`make test` runs the GUI tests offscreen (`QT_QPA_PLATFORM=offscreen`) and skips
them when PySide6 is absent.
For the full documentation index, see [README.md](../README.md#documentation-index).
