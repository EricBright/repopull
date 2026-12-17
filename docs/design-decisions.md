# Design decisions

Short records of the choices that shape `repopull`, and why they were made.

## 1. Pull-only, by construction

**Context:** The user owns none of the watched repositories and contributes to
none of them.

**Decision:** The tool has no push, commit, branch, tag, or PR code path at all.
It fetches and moves branches forward. `git clean` is never invoked.

**Consequences:** The tool is safe to run unattended. Force sync can still discard
local state, so it is always explicit and confirmed.

## 2. Python 3.11+, standard library only

**Context:** The user wants something easy to update and maintain, with type
annotations.

**Decision:** One typed Python package, no runtime dependencies. `mypy --strict`
is the only development dependency.

**Consequences:** No virtualenv to manage, no supply-chain surface, and the code
runs with the system `python3`. The trade-off is a text UI rather than a GUI,
which matches the "run it in a terminal" requirement.

## 3. Skip dirty repositories by default

**Context:** One watched repo (`egui`) currently has a modified tracked file, and
the user never edits these copies.

**Decision:** A normal sync skips any repo with tracked modifications and reports
it. Force sync resets it.

**Consequences:** A sync can never silently destroy a file. The cost is that a
dirty repo stays stale until the user looks at it or forces it. Untracked files
are ignored entirely, because build artefacts are normal and must survive.

## 4. Fast-forward by default; hard reset only on force

**Context:** Local commits are "incidental", but silently rewriting history is a
sharp edge.

**Decision:** Normal sync uses `git merge --ff-only`. Diverged repos are skipped
with a reason. Force sync uses `git reset --hard` on explicitly selected repos
after a typed confirmation.

**Consequences:** The default is non-destructive; the destructive path exists and
is one menu choice away. A force-pushed remote leaves a stale copy until the user
chooses force, which is the intended safety trade-off.

## 5. Sequential fetches with a delay

**Context:** Dozens of repositories on a shared network. The user asked not to
hammer GitHub.

**Decision:** One fetch at a time, `0.5 s` default pause, no retries within a
sweep, and per-command timeouts. A failure is recorded and the sweep continues.
(Automatic status refresh later got its own retry ladder in decision 26.)

**Consequences:** A full run is slower than a parallel one but predictable and
polite. The delay and timeouts are configurable.

## 6. Skip LFS repos when Git LFS is not ready

**Context:** `egui` tracks PNGs through LFS. A checkout without LFS writes pointer
text into the working tree, and having the binary on `PATH` is not enough:
`git lfs install` must also write the `filter.lfs.*` configuration.

**Decision:** Detect `filter=lfs` in tracked `.gitattributes`; require both the
`git-lfs` binary and the effective LFS filters. Otherwise skip the update and
report which of the two is missing.

**Consequences:** The repo is stale but intact. The GUI offers a read-only
**Git LFS** help dialog with the install command for the detected distribution
and `git lfs install`; it never installs or runs anything. Installing and
enabling LFS makes the repo syncable with no config change. This is better than a
"successful" pull that silently replaces images with 130-byte pointers.

## 7. Update submodules after a successful pull

**Context:** `VoiceStudio` declares a submodule (`omnivoice-gallery`).

**Decision:** When `.gitmodules` exists and `update_submodules` is true, run
`git submodule update --init --recursive` after the branch update. A failure is a
warning on an otherwise updated row.

**Consequences:** Watched repositories are complete mirrors, not just top-level
checkouts. The extra network calls are bounded and configurable.

## 8. Discover at depth 1–2

**Context:** `LEAP 71/` is a container folder holding four repositories, and its
name contains U+202F (a narrow no-break space).

**Decision:** Walk to `max_depth` (default 2), treat `.git` (file or directory) as
a repository marker, never descend into a repository, and handle paths with
`pathlib` rather than string manipulation.

**Consequences:** All repos are found, including the nested LEAP ones. The
depth is configurable if the layout changes.

## 9. Never `git clean`

**Context:** Watched repos accumulate build outputs and caches.

**Decision:** Untracked files are never deleted.

**Consequences:** Force sync reclaims tracked state but leaves build artefacts.
This is the conservative choice for a backup disk.

## 10. One run at a time

**Context:** A menu, a manual command, and a future timer can overlap.

**Decision:** `flock` on `logs/.lock`; a second run exits 2 with a clear message.

**Consequences:** No interleaved fetches or half-written reports. The lock is
released automatically when the process exits. Root-state writes are atomic and
last-writer-wins; they do not participate in this lock except `repair-root`,
which takes it as a mutating command.

## 11. Counts-only brief

**Context:** Dozens of repos produce a lot of output.

**Decision:** One row per repo with status, commit count, and a short reason;
totals; an "Attention" list for skips and errors. No commit subjects or diffs.

**Consequences:** The brief is scannable in seconds. Users who need detail read
the log or the repo. `--json` provides the same data for scripts.

## 12. Report empty clones, do not repair them

**Context:** An empty clone (AniCraft at the time; later deleted) has no commits,
no refs, no objects — an interrupted clone.

**Decision:** Detect an unborn HEAD and report `empty repository: no commits
(incomplete clone?)`.

**Consequences:** The user gets a clear, actionable message instead of a cryptic
`rev-parse` failure. Repair (re-clone or fetch + reset) is left to the user,
because it is a one-off structural fix, not a sync.

## 13. Global flags parsed separately

**Context:** `argparse` subparsers reset inherited defaults, so `status --verbose`
would either fail or silently clobber a pre-command `--verbose`.

**Decision:** Parse global options with a separate `parse_known_args` pass, then
parse the command from the remainder.

**Consequences:** `--root`, `--config`, `--json`, `--verbose`, and `--no-color`
work on either side of the subcommand, with no duplicated defaults.

## 14. The GUI is a thin optional layer

**Context:** The user wanted a desktop interface after seeing AppGlider's.

**Decision:** PySide6 lives in `src/repopull/gui/` and calls the same
`status_report()` / `sync_report()` functions as the CLI. The core stays
standard-library only; PySide6 is an optional extra (`repopull[gui]`).

**Consequences:** The CLI and GUI cannot drift apart, and the GUI can be omitted.
The cost is a large optional dependency and a Qt-typed module that needs a scoped
mypy override because PySide6 ships no `py.typed` marker.

## 15. AppImage config lives outside the image

**Context:** An AppImage is a read-only squashfs mount, so `config.toml` and logs
cannot live inside it.

**Decision:** `AppRun` sets `REPOPULL_HOME` to
`${XDG_CONFIG_HOME:-$HOME/.config}/repopull`, copies a bundled default
`config.toml` on first run, and keeps logs there. `REPOPULL_HOME` overrides the
location.

**Consequences:** Settings and logs survive an image replacement, and the same
config is used by the CLI. A new install has no watched folder and asks for one.

## 16. A repository's row appears as soon as it is decided

**Context:** The first GUI fetched every remote before classifying any of them,
so all chips changed at once at the end of the sweep.

**Decision:** `status_report()` and `sync_report()` process one repository
end-to-end (fetch, re-inspect, classify, apply) and call an optional `on_row`
callback immediately. The GUI updates that row in place.

**Consequences:** The window is useful during a 60-second sweep instead of only
after it. The final `Report` and the logs are unchanged.

## 17. `latest.json` is a per-repository snapshot

**Context:** "Sync this repo" runs one repository and returns a one-row report.
Replacing `latest.json` with it made every other status chip disappear, both
immediately and on the next launch.

**Decision:** `write_log()` merges a run's rows into the previous
`latest.json` by label. The timestamped log remains exactly that run.

**Consequences:** A partial sync updates one row and preserves the rest. Stale
labels from a removed repository can remain in the snapshot; the GUI ignores
labels it did not discover.

## 18. No watched folder is baked into the app

**Context:** Publishing the AppImage would otherwise ship the developer's
`/run/media/...` path to every user.

**Decision:** `Config.root` is optional. The AppImage ships
`packaging/default-config.toml`, which has no root. The GUI shows "No watched
folder configured" and Settings asks for one; the CLI prints the same advice and
accepts `--root`.

**Consequences:** The build is portable. A first run has no repositories until
the user chooses a folder, which is the correct trade-off for a shared image.
The development `config.toml` keeps this machine's path for convenience.

## 19. Two sync paths: recheck all, or trust the last check

**Context:** "Sync all" contacts every remote, including repositories the last
check marked up-to-date. The user asked whether that rechecking can be avoided.

**Decision:** Keep `Sync all` as the correct full sweep. Add a fast path —
**Sync these** in the GUI banner and `sync --behind` in the CLI — that selects
only rows the last report marked behind. Both are labelled "from the last check".

**Consequences:** A full sweep is the safe default; a remote may have moved since
the last report. The fast path skips up-to-date repositories entirely, but it can
miss a change that happened after the last check. Refresh status first when in
doubt. The banner counts each repository's saved outcome rather than the last
run's report, so a single-repository sync cannot take the fast path away from the
repositories it did not touch: the count always equals what the button would do.

## 20. Semantic version bumps, not a hidden build counter

**Context:** Several rebuilds kept the same `0.1.0` name, so an installed copy
could not tell builds apart.

**Decision:** The version lives in `pyproject.toml` and
`src/repopull/__init__.py`. `make bump` increments it (patch by default;
`PART=minor` or `PART=major`), and `make release` runs the checks, bumps the
patch, and rebuilds. The AppImage name carries the version. `CHANGELOG.md` records
user-visible changes.

**Consequences:** Each release has a distinct, meaningful identity. A local
rebuild of the same version is still possible with `make appimage`; bump before
publishing.

## 21. Branches at every icon size

**Context:** The first icon pass used a branchless blue/white caption at 16–24
px. It was legible, but it dropped the Convergence branches, and the sidebar
read as a download/tray icon rather than the chosen mark.

**Decision:** Keep B1t's branches at every size. 32–512 px use the standard mark;
16–24 px use an optical B1t cut with thicker, lighter branches and a slightly
larger mark. The sidebar uses the full mark at 28 px. There is no branchless
caption.

**Consequences:** The small icon is softer than the caption but recognizably the
same mark, so the brand stays consistent. The 16 px icon is the compromise: it
keeps the branches at the cost of some clarity. Assets and regeneration are in
[branding.md](branding.md).
## 22. Retention by age, not run count

**Context:** Every status or sync writes a timestamped run log. Without a policy,
`logs/` grows forever. A run-count cap would keep stale logs for a light user and
erase useful history for a busy one.

**Decision:** Keep run logs for `log_retention_days` (default 30; `0` keeps
forever). Prune timestamped logs after a successful write. Only
`YYYYMMDD-HHMMSS-<mode>.log` is eligible; `latest.log`, `latest.json`, `.lock`,
unrelated files, and symlinks are never touched.

**Consequences:** Old run logs expire by default; the setting can disable it and
is exposed in the GUI's Storage section. The latest snapshot and lock survive, so
the GUI and a running sync are unaffected. See
[configuration.md](configuration.md#log-retention).

## 23. Automatic refresh is status-only and floor-limited

**Context:** A resident app could fetch the watched repositories indefinitely.
That is a load on third-party servers and could overlap a manual status or sync.

**Decision:** `auto_refresh_s` is off by default (`0`). When enabled it is
status-only, never syncs, never overlaps another run, and resets after any
manual run. The hard floor is 300 s, the GUI presets 900 s, and the GUI warns in
orange below 900 s. Failures back off exponentially to one hour; jitter prevents
lockstep fetches.

**Consequences:** The default is respectful and quiet. Users who want freshness
opt in and cannot accidentally choose a sub-5-minute cadence. A CLI run holding
the lock simply postpones the next auto attempt. See
[configuration.md](configuration.md#automatic-refresh).

## 24. Close-to-tray is opt-in and quits gracefully

**Context:** Automatic refresh only helps if the app can outlive its window. A
process that quits immediately on close cannot keep a schedule; a process that
never quits needs a reliable exit and a visible control.

**Decision:** `background_mode = false` by default. The symbolic tray icon is
created whenever the app runs and the tray is available; `background_mode`
controls only whether closing hides to it. The tray has Open, Refresh status
now, Pause/Resume automatic refresh, and Quit. Quit cancels the active git
command, waits for the worker to unwind, releases the locks, and then exits.
A cancelled git command can leave the current repository locked or partially
checked out; the next run reports it rather than forcing a repair. The GUI is
single-instance. With background mode off, closing quits.

**Consequences:** No surprise resident process on first run. Normal minimize
stays in the taskbar; only close goes to the tray. The user always has an
explicit Quit path. See [gui.md](gui.md).

## 25. A suspend resumes with one settled status check

**Context:** A laptop may sleep for hours. The scheduler must not queue every
missed interval, must not start while the network is still coming back, and must
not treat a wall-clock jump as elapsed work. CPU load and network throughput are
tempting readiness signals, but both can be idle while the link is unusable, and
waiting for "calm" can be indefinite.

**Decision:** On Linux, detect a suspend by comparing `CLOCK_BOOTTIME` with
`CLOCK_MONOTONIC`; the difference is the time spent suspended. A gap of 5 s or
more is a resume; platforms without `CLOCK_BOOTTIME` simply skip the gate. When
automatic refresh is on, cancel the pending timer, wait a fixed 60 s settle
period, then run one status check. An in-flight run finishes first. We do not
gate on CPU load, Wi-Fi traffic, or NetworkManager state: a fixed grace is simple
and deterministic, and the normal fetch timeout plus failure backoff covers a
network that is still down.

**Consequences:** A wake produces one resume check, not a catch-up sweep. The
check lands about 60–90 s after wake (30 s poll plus 60 s grace), and it may still
fail if the network is not back; the usual backoff applies. The trade-off is a
short stale window instead of a burst of fetches.

## 26. Network failures stop the sweep and use a short retry ladder

**Context:** A long Wi-Fi drop or a blackholed connection can make every
repository pay its own fetch timeout. Retrying only at the normal 15-minute (or
longer) interval also leaves a restored connection idle for too long.

**Decision:** Classify DNS, connection, proxy, reset, and timeout failures as
network outages. Stop the sweep after two consecutive failures (one bad remote
should not starve the rest); mark the remaining repositories "not attempted:
network unavailable". Automatic retries use 2, 5, 15, 30, and 60 minutes, with
jitter, and a successful run returns to the normal interval. Manual runs still work and reset the ladder. The fetch timeout still
bounds a single attempt.

**Consequences:** A long outage costs two failed fetches, not one timeout per
repository, and a reconnect is normally picked up within two minutes. A very
long outage settles at one attempt per hour. A single bad repository is
recorded but does not stop the others; two in a row stop the sweep, and the
next retry rechecks them. A manual run is always available. See [configuration.md](configuration.md#automatic-refresh).

## 27. Git hooks and fsmonitor are disabled

**Context:** A watched repository's local `.git` metadata is trusted by Git.
Hooks and a configured `fsmonitor` can execute commands during fetch, merge, or
status. A mirror should not run third-party hooks just to update a checkout.

**Decision:** Every git call uses `-c core.hooksPath=/dev/null` and
`-c core.fsmonitor=false`. Repo-locating and config-injection `GIT_*` variables
are removed from the child environment.

**Consequences:** Local hooks no longer fire during a repopull run, including
hooks a user may have installed in a watched repo. LFS smudge filters and
submodule commands still run; this is not a full sandbox. It closes the easiest
local-code-execution path without changing the fetch/fast-forward contract.
On Linux, when `setpriv` is available and supports `--pdeathsig`, git is launched through `setpriv --pdeathsig TERM -- git`, so a
SIGKILL of repopull sends SIGTERM to git as well. It does not necessarily reach
processes git forked; that residual gap is accepted and recorded in
[hardening-backlog.md](hardening-backlog.md). Without `setpriv`, git itself can
also survive the parent. See
[configuration.md](configuration.md#environment-variables).

## 28. Discovery is asynchronous and remembers the root filesystem

**Context:** `os.walk()` on a removed USB mount can block the UI thread. A
path-only root check also cannot tell that a different disk was mounted at the
same path. The CLI has the same path problem without a UI to freeze. `st_dev`
is not a stable disk identity: btrfs and other filesystems can use an anonymous
`0:N` device, and the number can change across reboots while the same disk stays
mounted at the same path.

**Decision:** The GUI scans in a `QRunnable` and checks the saved root state in
that worker, then reports back through Qt signals; the empty view says
"Scanning the watched folder…" until it finishes. On the first healthy
discovery, `logs/root-state.json` records the path, filesystem UUID, mount source, device number, and repository count. The UUID is the
identity; the device number is only a fallback when no UUID is available. A
later different UUID, or an empty root that was non-empty, is refused. Repair is
offered only when the current root still contains a repository, so an empty disk
cannot replace a positive saved count and disable the empty-root guard.
Malformed, unreadable, and newer-version state files are refused rather than
overwritten. Legacy state files without a UUID use the device fallback once,
then are rewritten with the UUID after a successful check. The GUI offers
**Repair saved root state** for a mismatch, and the CLI offers
`repopull repair-root` (preview) and `repopull repair-root --yes` (accept).

**Consequences:** A reboot no longer looks like a disk replacement just because
an anonymous device number changed. A real replacement is still refused when
the UUID differs. The state is written from the identity that was checked, so a
remount between check and write cannot silently bless a different disk; a
transient UUID lookup failure preserves the previous UUID instead of falling
back to device-only comparison. A legacy state file can require one repair after
its first device change; the repair dialog shows both identities so the user can
confirm the disk. The state file lives with the logs, so it cannot detect a
change if the log directory is on the same missing disk. Smoke tests and
screenshots keep synchronous discovery so their output stays deterministic.

## 29. Remember the last GUI page and filter

**Context:** The GUI is a monitor used over many sessions. Always reopening on
an unfiltered All view loses the user's working context, especially when they
left it watching the Behind or Errors view or had Settings open.

**Decision:** Persist the page (`library`, `settings`, or `detail`), sidebar
filter, and detail label in `ui-state.json` next to `config.toml`. Save on every
navigation, not only on quit, so a crash or task-manager kill retains the last
view. Restore the filter and Settings page immediately; restore a detail page
only if its repository is still present, otherwise fall back to the library.

**Consequences:** Relaunching returns to the working view without hiding the
primary library behind a stale detail page. The state file is small and
best-effort; a malformed or unwritable file is ignored. It is deliberately not
in `config.toml`, so UI preferences do not become operator configuration.

## 30. Settings uses a section rail and a hybrid save model

**Context:** The Settings page had grown to five groups in one long form. At the
default 720 px window, Network, Updates, and Storage were below the fold; the
form labels inherited the group-box muted colour and read as disabled; and
Check folder sat below the Save footer, away from the path it checks. AppGlider
uses a compact section rail, one concept per page, and title/hint rows.

**Decision:** Give Settings a 140 px local section rail with five sections:
Watching, Refresh, Network, Updates, and Storage. Each section is a card of
title/hint/control rows, with a shared scroll for short windows. The footer
button reads **Saved** when clean and **Save unsaved settings** when deferred
edits exist; it turns amber for unsaved changes and red after a save failure.
Draft edits survive section switches. Refresh keeps its targeted immediate
writer, with switches for the three binary controls and an interval field that
says **Applies and saves immediately**; the other sections commit through
Save. Do not add
AppGlider-style autosave: its `QSettings` store has no user-edited comments to
lose, while `save_config()` rewrites `config.toml` and drops them. Full autosave
would first need a comment-preserving flat-TOML writer.

**Consequences:** At 1040×720 every section fits without scrolling; the shared
scroll covers unusually small windows or large text. The mixed save model is now
visible in the controls themselves: switches and the interval save immediately,
while the footer button owns the deferred sections. Quitting with unsaved
changes still discards them; a prompt would be a separate change. The section
rail adds a second 140 px column, leaving enough width for path fields at the
minimum window size. See [gui.md](gui.md#settings).

## 31. LFS status is rechecked on demand, not watched

**Context:** Installing `git-lfs` while the GUI is already running does not
change the status line until something reads the environment again. A file
watcher on `PATH` or a polling timer would keep the window updated
automatically, but both add machinery for a rare event and can keep the process
busy for no user-visible gain.

**Decision:** Re-read LFS status when Settings is shown, when the main window
becomes active with Settings open, after a run, or with the **Check again**
button, but only until the status is both installed and enabled. Once ready, the
result is kept for the rest of the session; **Check again** is the escape hatch,
and a new launch checks once. There is no background watcher, no extra timer,
and the check does not touch the watched repositories or their disk.

**Consequences:** Installing or enabling `git-lfs` is picked up as soon as the
user returns to the app with Settings open, opens Settings, or finishes a run.
Once ready, there are no further reads during that session. Removal or a version
change is not noticed until **Check again** or the next launch; that is the
deliberate trade-off for not polling. The normal cost is a `which` lookup when
LFS is absent; checking enabled state reads Git's system and global config only.
See [gui.md](gui.md#settings).

## 32. Automatic refresh can pause while the window is hidden

**Context:** A watched root on a spinning hard disk is woken by every status run;
the cost applies to internal and external HDDs, not to SSDs or NVMe drives. With
background mode and a short interval, a tray-only app can keep spinning the
drive up while nobody is using it. The user should be able to keep automatic
freshness while the window is open without paying that cost all day.

**Decision:** Add opt-in `auto_refresh_pause_when_hidden`. When enabled, the
automatic timer stops whenever the main window is not visible or is minimized.
No automatic fetch, network retry, or suspend-resume check starts while hidden.
When the window returns, the remaining interval continues; if it is already
due, one check runs. Manual runs from the window or tray are unaffected,
and an in-flight run is allowed to finish. The default is `false`, so existing
behavior is unchanged.

**Consequences:** A background repopull can now stay in the tray without waking
a spinning hard disk, at the cost of stale data until the window returns or a
manual refresh is requested. Minimized windows count as hidden; otherwise
minimizing would bypass the option. The setting lives in `config.toml` beside
the other refresh behavior and is written immediately, like background mode.
See [configuration.md](configuration.md#automatic-refresh) and
[gui.md](gui.md#settings).

## 33. Automatic-refresh decisions are a pure table

**Context:** The automatic timer has to account for visibility, the
pause-when-hidden option, manual pause, suspend/resume, an in-flight run, a
network retry ladder, the remaining cooldown, and an empty repository list.
Those conditions had spread across `_schedule_auto_refresh`,
`_auto_refresh_due`, and `_resume_after_visible`, making the combined behavior
hard to see and easy to regress.

**Decision:** Move the decision into `refresh.py` as a pure
`decide_refresh(state, event)` function with three events (`SCHEDULE`, `TIMER`,
`SHOW`) and three actions (`STOP`, `WAIT`, `RUN`). `MainWindow` builds a
`RefreshState` snapshot and applies the decision; it no longer duplicates the
conditions. `SCHEDULE` waits only the remaining interval instead of restarting
it, `TIMER` rechecks the cooldown and runs when due, and `SHOW` catches up only
when pause-when-hidden is on and the interval is already due. A pending resume
leaves the grace timer alone; no repositories waits for the interval or network
retry, not a tight loop.

**Consequences:** The decision table is exercised directly without Qt or real
timers, and future refresh changes have one place to reason about. The window
still owns the timers and the run itself, so the seam is the state snapshot and
the three actions. See [configuration.md](configuration.md#automatic-refresh)
and [gui.md](gui.md#settings).

## 34. Rows show state in the chip and numbers in the subtitle

**Context:** The row chip carried commit counts (`↑ 233 behind`, `✓ 17 updated`)
and also had to carry new per-repository policy labels. Combining a policy and a
count in a fixed 152 px chip forced awkward abbreviations, and a successful sync
left an event (`17 updated`) looking like a persistent state.

**Decision:** The chip carries only a state (`Behind`, `Up to date`, `Skipped`,
`Error`) or a hold (`No checks`, `No sync`, `No checks/sync`). Counts move to the
subtitle, where width is flexible; behind counts keep the chip's orange. A
successful sync renders `Up to date` plus `N commits pulled at last sync`; a force
sync uses its detail (`hard reset to upstream at last sync`). The "at last sync"
phrase is historical, so it needs no expiry timer or per-row timestamp. A held
repository excluded from checks shows no count at all because its row is stale.

**Consequences:** Counts can no longer overflow the chip, and every policy label
fits. Counts are less visually prominent, so behind counts are coloured. The
next check replaces the event text naturally; if an event-aware age is wanted
later, per-row observation timestamps would be required. See
[gui.md](gui.md#what-it-does).

## 35. Bulk-action holds are configuration, not UI state

**Context:** Per-repository "skip this in Refresh status / Sync all" switches
change what a run touches. Keeping them in `ui-state.json` would make them
disappear with cosmetic state and would leave the CLI silently disagreeing with
the GUI.

**Decision:** Store exact relative labels in `config.toml` as
`exclude_from_refresh` and `exclude_from_sync`. The repository page saves them
immediately through a comment-preserving updater. Bulk GUI, tray, automatic,
CLI, and menu runs obey them; explicit per-repository actions and `--only`
override them. Holds from checks are treated as stale for totals; holds from
sync remain live because refresh still runs.

**Consequences:** The terminal and GUI agree. Renaming a repository leaves a
stale label, which is harmless but no longer matches; pruning would risk losing
holds while a disk is unmounted. See
[configuration.md](configuration.md#per-repository-holds).

## 36. Root repair revalidates, and state writes are last-writer-wins

**Context:** A repair dialog can sit on screen while the disk is remounted, or
another process can replace `root-state.json`, between the check and the write.
Writing the confirmed-at-the-time identity would then overwrite a newer
observation with a stale one.

**Decision:** `repair_root_state()` re-reads the saved state and the current
filesystem identity immediately before writing. If either differs from the
values shown in the dialog, it refuses and asks for a refresh. Every state write
is still an atomic replace, so readers never see a partial file. Two concurrent
writers are last-writer-wins.

**Consequences:** A stale confirmation cannot silently accept the wrong disk or
replace a newer state. A real concurrent change requires one retry. A writer
that loses the race leaves a complete, readable state behind. See
[hardening-backlog.md](hardening-backlog.md).

## 37. Bundle only the Qt modules the app imports

**Context:** The AppImage shipped every module in the PySide6-Essentials wheel.
That wheel is built for all Qt applications, so it carried QML, Quick, Designer,
type stubs, the bundled pip, and Tk/SQLite from the Python base. The download was
95 MB, about twice AppGlider's 47 MB, even though repopull imports only QtCore,
QtGui, QtWidgets and QtNetwork.

**Decision:** The build trims the staged AppDir before packing. It deletes a
fixed list of known-unused trees, keeps the imported bindings, and walks
the ELF `NEEDED` entries of the retained bindings and plugins to keep exactly the
Qt shared libraries they load. A missing Qt dependency stops the build. Platform
plugins for X11, Wayland, offscreen and minimal stay. The build refuses an image
above 60 MB. A test compares the keep-list with the Qt modules imported under
`src/`, so a new module fails the suite until the trim is updated.

**Consequences:** The AppImage is about 46 MB instead of 95 MB, with no change in
behaviour; all 43 local repositories render under Wayland, X11 and offscreen.
The cost is a build step that must be revisited when a new Qt module is used,
which the import test makes loud. The trim is an independent implementation,
not a copy of AppGlider's GPL code. Third-party notices and the LGPL text ship
inside the image.

## 38. Clone creates a new folder and nothing else

**Context:** Decision 1 keeps repopull pull-only, but a fresh machine or a new
upstream still needs its first copy. Telling the user to run `git clone` by hand
breaks the "one window" workflow and bypasses the app's safety checks.

**Decision:** There is exactly one write path, **Clone…** / `repopull clone`. It
accepts only http(s), ssh, git, file or local-path addresses; rejects `ext::`
and unknown transports, option-like URLs, path separators and traversal in the
folder name; and clones into a hidden `.repopull-clone-*` folder that discovery
ignores. On success it renames the finished checkout into the requested name; on
failure or cancellation it removes the temporary folder. An existing name is
never overwritten. The clone takes the same run lock as sync, runs without
credential prompts, and is bounded by `clone_timeout_s`.

**Consequences:** A first mirror can be created without leaving the app, and an
interrupted clone never appears as a broken repository. Existing repositories
are still never written to, so the pull-only guarantee holds. Private remotes
need an SSH agent or credential helper, and submodules initialize on the first
sync rather than during the clone.

## 39. Stream clone progress without a second kill path

**Context:** `git clone` writes its progress to stderr, and `run_git` captured
it whole, so the GUI could only show an indeterminate bar for the length of a
clone. The obvious fix — open a `Popen` inside `clone.py` and read the pipe
there — would fork the timeout, cancellation, and process-group termination
logic that the hardening pass exists to keep in one place.

**Decision:** `run_git` takes an optional `on_stderr` callback. Without it,
every command keeps the original captured wait unchanged. With it, a selector
over the pipe descriptors reads fragments as they arrive, splits on CR as well
as LF because git rewrites its progress line in place, and calls the same
`_terminate_process_group` on cancel or timeout. `clone.py` owns the parsing: it
maps git's per-phase percentages onto one 0–100 scale and ignores anything that
is not a progress line. The GUI forwards only changes in the overall figure; the
CLI draws only when stderr is a terminal.

**Consequences:** A clone is observable while it runs, and the kill/reap path
still exists once. Progress stays a display concern: a bad parse cannot change
the clone's outcome, and failing to read progress cannot block the transfer. A
local clone that git serves with hardlinks reports only start and finish,
because git emits nothing in between.

## 40. Pin CI inputs by SHA; keep the published artifact off CI

**Context:** The workflow called `actions/checkout@v7` and
`actions/setup-python@v7`. A tag is a pointer that its owner, or whoever
compromises the owner, can move to a different commit after review, so a
reviewed workflow can later run unreviewed code. `pip install mypy` and
`pip install pip-audit` had the same problem one layer down: they executed
whatever PyPI served on the run's date. GitHub added workflow lockfiles in
October 2026, which keeps readable `vX.Y.Z` references and records the resolved
commit in a separate file.

**Decision:** Pin both actions to a full commit SHA with the release tag in a
trailing comment. The comment is what makes the pin reviewable, and it is what
Dependabot rewrites, so the pins do not rot. CI tools move into
`packaging/ci-requirements.txt` at exact versions, and the project install takes
`runtime-requirements.txt` as a constraint so both legs exercise the PySide6
version the image ships. `persist-credentials: false` keeps the read token out
of `.git/config`. Skip the lockfile for now: with two actions, no reusable
workflows, no composite actions and no Docker references, the machinery adds a
generated file and a verification job to solve a problem two comments solve.

**Consequences:** A moved tag or a hostile publish cannot change what CI runs,
and a PySide6 bump inside the allowed range no longer changes it either. The
cost is that CI now tests the shipped binding rather than the newest one, so
widening the `>=6.8,<7` range needs a manual check instead of showing up as a CI
surprise. What none of this protects is the artifact, because CI does not build
it: `make appimage` runs locally from `downloads.json`, whose three inputs are
verified against pinned SHA-256 digests. A runner compromise can therefore make
a check lie, but it cannot change the AppImage a user downloads, and the job
holds no secret that could be taken.

## 41. Generate completions from a declared table, and do not complete labels

**Context:** Tab completion means naming every command and option in a shell
script. argparse builds the command tree at runtime but exposes subparsers only
through a private attribute, and a hand-written script drifts the first time an
option is added. Completing repository labels is the thing users would most
want, but it requires a scan of the watched root on every TAB, and a library on
a spinning external disk makes that a multi-second stall the shell cannot
interrupt. The AppImage also ships no completion files, so however this is
installed it must come out of the command itself.

**Decision:** `completions.py` declares the commands and options in plain
tables and renders bash and fish scripts from them. A test walks the real parser
and fails when a command or option exists in one place and not the other, which
pins the tables the same way the AppImage keep-list is pinned to the source
imports. `repopull completions SHELL` prints a script, and it is dispatched
before the config is loaded so a broken `config.toml` cannot print an error at
the start of every shell. Zsh uses its `bashcompinit` emulation instead of a
native `_arguments` body, because the bash script can be syntax-checked by
`bash -n` wherever the tests run and a native zsh script cannot be checked
without zsh installed.

**Consequences:** Completion covers commands, global options, per-command
options and paths, and it cannot silently fall behind the parser. Labels stay
out, which is a real limitation: the glob is the supported way to narrow a run,
and the docs say so. The bash function is exercised in the suite by calling it
with `COMP_WORDS` and `COMP_CWORD` set, so the tests check behaviour and not
just the presence of strings.

## 42. The autostart entry is the state, and a hidden window must be reachable

**Context:** "Start after reboot" sounds like a boolean, but the desktop owns
that choice: KDE, GNOME and Xfce all show and edit `~/.config/autostart`, and
users disable entries there. A `start_at_login` key in `config.toml` would drift
from the file the moment someone used the desktop's own panel, and repopull
would then keep re-adding something the user removed. A systemd user unit is the
other obvious mechanism, but it does not appear in that panel, starts before
the graphical session's portals and tray are ready, and needs the session
environment passed by hand.

The awkward part is AppImages: `sys.argv[0]` inside one points at a mount that
is unmounted by the next login, so writing it produces an entry that fails
silently. And starting hidden creates a trap: a window that is not shown and a
tray icon that a second launch cannot find leaves the app unreachable, which is
worse than not starting at all.

**Decision:** The `[Desktop Entry]` file under `$XDG_CONFIG_HOME/autostart` is
the only record of the setting; the switches read it every time Settings is
shown and write or delete it immediately. `Exec` is built from `$APPIMAGE`, the
checkout's `bin/repopull-gui`, the installed `repopull-gui`, or
`python -m repopull.gui`, in that order, and nothing under `$APPDIR` is ever
used. If no stable command exists the switches are disabled with the reason
rather than writing a broken entry. Quoting follows the Desktop Entry spec,
including its two escaping passes, so a path with a space, `"`, `$`, backtick,
`%`, or newline still works. On launch, an entry is rewritten only when the
program it names has disappeared, so testing a checkout cannot silently repoint
an entry that still launches a working AppImage. `--hidden` is honoured only
when a tray icon is available, and the single-instance lock is complemented by a
local socket: a second launch asks the running window to come forward and exits
instead of showing an "already running" dialog.

**Consequences:** The desktop's own autostart panel and repopull never disagree,
and moving or upgrading the AppImage repairs itself on the next launch. A
systemd user could still add a unit and repopull would neither know nor fight
it. Because the entry stores the command that was running when it was written, a
checkout entry points at that checkout; deleting the checkout leaves an entry
that fails at login, which the desktop panel can remove. Hidden start still
depends on the tray host existing at login; when it does not, the window is
shown, and the limitation is documented rather than papered over.

## 43. Tell the user about a new release; never replace the image

**Context:** An AppImage can update itself: a `.zsync` lets a client download
only the changed blocks, and this build already ships a 46 MB image that users
have to re-download for every release. The temptation is a background updater
that keeps everyone current. That would make the updater the most valuable
attack surface in the project: it pulls code from the network and executes it,
while the release artifact is built by hand on one machine and CI never touches
it. A checksum published beside the download does not help — whoever can replace
the asset can replace the checksum. Real protection needs a signature key, and
key handling is a decision of its own.

**Decision:** The image carries `gh-releases-zsync` update information in its
`.upd_info` section and each release publishes the matching `.zsync`, so
AppImageUpdate and Gear Lever can update an installed copy, with delta downloads,
without repopull implementing anything. Inside repopull, `version --check` and
Settings → Startup → **Check now** only *report*: they read the GitHub releases
API, compare a parsed version (release candidates sort below their final
release), print or show the result, and exit 3 when a newer release exists. No
code downloads, verifies, or replaces the running image. The build verifies that
the control file describes the image it was built from, because a mismatched
`.zsync` fails silently in the client.

**Consequences:** Users get "is there a newer one?" from the app and the actual
update from a tool that already does it well, and repopull's promise — it does
not modify anything it did not create — stays intact. The check is one more
network call that is not git, so it is manual: nothing checks at startup, and a
failure is reported where the user asked, never as a background retry. Silent
self-replacement stays out until there is a signing key, a stable installed
filename (the autostart entry records the current one), and a decision about
what a half-finished update may leave behind.

## 44. Wait for a missing watched root instead of failing once

**Context:** Once repopull starts at login next to a removable disk, the first
scan races the mount. On this machine the window started 1.3 s before the
filesystem was mounted, found no watched folder, and showed the error; the
automatic schedule then waited a full interval — three hours — before looking
again, because a run with zero repositories deliberately waits an interval
rather than spinning. From the outside that looks like repopull having lost the
folder, and the only visible remedy was re-selecting the same path, which
happened to rescan it.

The scan itself cannot tell a late mount from a deleted folder, and it should
not: retrying forever would hide a genuinely broken configuration, and a
`Refresh status` loop would keep rewriting the report for an empty root.

**Decision:** When a scan leaves the library empty because the watched path does
not exist, the window arms its own single-shot timer and probes the path every
5 s for up to 10 minutes, rescanning on the first hit, and stops the timer on any
successful scan, on quit, and on **Try again**. The wait is a path check in the
GUI, not a udev or udisks subscription, and it is not part of the refresh
policy: the auto-refresh timers keep their own schedule. The first failed scan
writes one reason line to stderr, which systemd keeps in the journal, and
giving up writes another. **Try again** is offered for any failed scan; the wait
only applies where the path is missing.

**Consequences:** A login where the disk is a second late no longer costs an
interval of blindness, and the journal finally records what the window said
instead of leaving a toast behind. A device that never appears still shows the
error, after at most ten minutes of probing, and the ten-minute cap keeps a
wrong path from being probed for the life of the session. The probe costs one
`stat` per 5 s while it runs, which is cheaper than asking udisks over D-Bus and
adds no dependency. The limitation — up to 5 s of latency after the mount, and
no reaction to a disk that arrives after the window — is documented.

## 45. Survive a missing disk; never repair git for the user

**Context:** This machine loses power for a fraction of a second now and then,
which is indistinguishable from pulling the cord, and its external disk is a USB
enclosure that a driver hiccup can drop without anything crashing. The first
half of that was already safe by construction: `config.toml`, `root-state.json`,
`latest.json`, and the UI state are written through a temp file and a rename, so
a cut leaves the old file or the new one, never half of either. Two things were
not safe. The autostart entry was renamed without an fsync, so a cut could leave
an empty `.desktop` that starts nothing at the next login, silently. And a disk
that vanished *while the window was running* produced forty separate fetch
errors, one per repository, with nothing looking at the folder again until the
next scheduled check.

**Decision:** The sweep checks the watched folder itself once per repository and
stops the moment a folder that was there at the start is gone, marking what it
did not attempt `not attempted: watched folder disappeared`. The window treats
that, a resume from suspend, and any failed run as reasons to arm the same
10-minute probe as a late mount, so the library recovers by itself when the
disk comes back. The autostart write now fsyncs before its rename. A
`.repopull-clone-*` folder older than a day is deleted during discovery, because
`clone` already removes its own temp folder on every path it controls and only a
killed process can leave one.

Git's leftovers are a different matter. A power cut can leave `.git/*.lock`, or
a fast-forward applied to the index with the worktree partly written. Deleting a
lock that another process holds, or resetting a worktree that a user may have
edited, is how a pull-only tool loses somebody's work. So repopull names the
lock file in the error, says what leaves one behind, and changes nothing.

**Consequences:** A yanked cable costs one skipped report and at most five
seconds of probing after the disk returns, instead of a red wall followed by
hours of silence. A lock or a dirty tree still needs a human, which is the
correct outcome: the tool reports precisely enough that the human knows what to
do. The give-up after ten minutes is deliberate, so a folder that is genuinely
gone stays on screen instead of being polled forever. The fsync costs one disk
flush when a startup switch is toggled, and the clone sweep costs one directory
scan per discovery. Nothing here touches the watched repositories.

## 46. Measure the interval from the last completed check, not from launch

**Context:** The automatic status refresh has always been described as a
countdown from the last completed check. The window kept that anchor only in
memory: `_last_network_finished` was `None` at every launch, and the decision
table answered "no completed check" two different ways. The timer event treated
it as due; the schedule event waited a whole interval. So a launch with a disk
that had been checked two days earlier still waited the full three hours before
touching the network, and the window's own "watched folder found; scanning it
now" was the last thing that happened. The record of the last check existed on
disk all along, in `logs/latest.json`; nothing read it back for scheduling.

**Decision:** The anchor is derived from that record when the window starts.
`Report.finished_at` (start plus elapsed) is wall clock, so
`countdown_anchor()` converts it once into the monotonic clock the timers use,
counting a stamp in the future as "just finished" rather than postponing the
check by however far a clock change moved. "No completed check" now means the
same thing in every event: due now. And a check that is due but cannot start —
no repository survives the refresh exclusions, or the log directory refuses a
run — waits a whole interval before the next attempt, because a due state stays
due until a run completes, so re-deciding it immediately would retry on every
tick.

**Consequences:** A login after a long gap checks straight away instead of
hours later, which is what "status refresh every three hours" was supposed to
mean; a launch moments after a check waits only the remainder, so restarting the
window does not refetch forty repositories. A first run with no saved brief also
checks at once rather than a whole interval away. Two smaller effects are
deliberate: the exclusion-aware notion of "has repositories" means the policy is
told about repositories it will actually check, and the deferral replaces a
retry loop that used to re-flash a log-directory problem every jittered tick
when it was overdue.

## 47. An unreadable watched root is not ready yet, not a failure

**Context:** A watched folder can live on a removable disk, and a scan that
lands while the mount is still coming up fails: the kernel reports permission
denied for a path it cannot search yet, not "not found". The two answers
divided the code. "Not found" was already a first-class condition — the window
probed every 5 seconds for ten minutes and rescanned when the folder appeared.
Permission denied was a raw error: it surfaced as an errno string, and the
readiness check itself used `Path.exists()`, which raises `PermissionError` on
some Python versions and returns `False` on others. That check runs inside the
scan-failure handler, so on a raising version the handler dies before it can
arm the probe it was about to arm, and the window stays on a raw errno until
someone clicks **Try again**.

**Decision:** Every caller asks one question through `root_condition()` in
`discovery.py` — a single raw `os.stat` classified as `READY`, `MISSING`,
`INACCESSIBLE`, or `NOT_A_DIRECTORY` — and anything other than `READY` means
"not usable yet": wait and retry. `discover_repos` turns the state into a
`DiscoveryError` with a human message instead of leaking an errno; the sweep
treats an unreadable root like a vanished one instead of failing repository by
repository; `repopull where` reports `inaccessible`. The raw `os.stat` is
deliberate: it answers the same way on every supported Python, unlike
`pathlib`.

**Consequences:** A mount that outlasts the first scan heals itself within one
probe interval on every Python version, and the failure handler can no longer
crash before arming its own recovery. The message says what is happening
("isn't accessible yet — the disk may still be mounting") rather than an errno.
A genuinely wrong permission setup behaves like a missing folder: it waits out
the ten-minute window, then gives up on screen with **Try again** still
offered.

## 48. Let the system settle before the first demand

**Context:** Login is the busiest moment of a session: disks are still
mounting, session services are still starting, and an app launched at login
that immediately scans or refreshes competes with all of it — and races the
mount, which is how decision 47's failure happened in the first place.
Polling-until-ready fixes correctness, but a deliberate quiet period after
start is the right product behaviour: nothing should ask the system for
anything the moment it comes up.

**Decision:** `startup_delay_s` (Settings → **Startup**, 10–30 seconds,
default 10, clamped on load, no way to set it lower) holds back the first scan
of the watched folder — and with it anything due to run, since refresh and sync
cannot start until discovery returns repositories — from the moment a GUI
window starts. During the wait the empty view says how long is left; what
waits is the automatic work, while manual actions stay available. Unattended
runs (`--screenshot`, `--smoke-test`) scan immediately.

**Consequences:** An autostart after login lands outside the mount window in
practice, and a manual start gets the same quiet period — ten seconds of
"Starting up" before the library fills, which is exactly the floor the setting
deliberately enforces. The wait applies to every launch, cost included, and
decision 47's probe still covers any mount that outlasts it.

## 49. Saved results belong to the watched folder that produced them

**Context:** `logs/latest.json` merges a single-repository sync into the previous
snapshot so no repository's last result is lost. The merge keys rows by label,
and a label is only unique inside one watched folder.

**Decision:** When the configured root differs from the root recorded in
`root-state.json`, the window discards the saved snapshot — `latest.json` and
`latest.log`; timestamped run logs stay — instead of showing it, and the next
scan rebuilds it. This happens at launch and when the root changes in Settings.

**Consequences:** Pointing repopull at another folder never shows that folder a
"behind" count, an **Sync these** offer, or a chip that belongs to the previous
library, even when a repository name repeats. Switching back also starts without
history until the next scan, which is the price of not guessing.

## 50. Wheel scrolling is a row-based policy, not a Qt default

**Context:** The library uses `ScrollPerPixel`, but Qt's default wheel handler
still multiplies one detent by the platform wheel-line count and the item step.
That produced a multi-row jump that was hard to follow with the eye, and the
amount was tied to Qt's internal step rather than to the row layout.

**Decision:** `SmoothListWidget` owns the wheel path. A small frozen
`WheelScrollPolicy` states the only tuning points: rows per ordinary notch and
glide time. The widget converts those rows with the same height and spacing
constants the library uses for its items, animates a floating target so
high-resolution angles accumulate instead of rounding away, and retargets from
the current position when wheel events arrive quickly. Pixel deltas, which are
already fine-grained touchpad motion, are applied directly in preference to an
angle delta on the same event. The default Qt wheel path is not called.
Scrollbar input, keyboard scrolling, range changes, list rebuilds, and hiding
the library cancel the glide and resynchronize the target.

**Consequences:** A notch advances one row and a quick series of notches
accumulates; changing the row geometry or the feel requires editing one named
policy or the shared constants, not finding magic numbers in the view. The
cost is a little custom Qt event handling, covered by offscreen tests for
touchpad precedence, fractional accumulation, retargeting, clamping, and
cancellation.

## 51. A late tray host gets a bounded wait, and the tray icon is created early

**Context:** A login can start `--hidden` before the desktop tray host exists.
The window sampled `QSystemTrayIcon.isSystemTrayAvailable()` once, so it fell
back to showing the window and never created a tray icon in that session. Qt's
Linux tray is a StatusNotifierItem on Wayland, and a visible
`QSystemTrayIcon` registers itself when the tray becomes available later. The
availability call is a tray-level signal, not proof that the panel has already
drawn the icon.

**Decision:** The window creates and shows its tray icon at startup even when
no tray is available yet, leaving later registration to Qt. A `--hidden` start
stays hidden while a timed watch checks availability every 0.5 s for up to
10 s. If a tray appears, the icon stays and the window remains hidden; at the
deadline the window is shown if it is still hidden. A second launch can show
the window sooner, and no later tray event hides it. Close-to-tray requires
both the background setting and current tray availability, not merely a tray
object. Opening Settings and closing a background-mode window recheck
availability, which enables the controls without polling indefinitely. Quit
stops the watch, and the watch callback does nothing after a quit is requested.

**Consequences:** A tray host that starts a few seconds late can still produce
a hidden autostart, while a session with no tray still gets a reachable window.
The same icon can be registered by Qt if the tray appears after the deadline,
but the window is not hidden again and Settings may need reopening to enable
its tray controls. The implementation uses only Qt's public tray API and adds
no packaging-specific path or preference; a future Flatpak would need its own
D-Bus and filesystem permissions to reach the same path.

## 52. The watched path is authoritative; do not follow a remount by UUID

**Context:** The watched root lives on a removable filesystem. `root-state.json`
records its path, filesystem UUID, mount source, device, and repository count,
and discovery refuses a different UUID at the configured path. A disk that
remounts at a different path is not followed: the configured path is missing and
the GUI's ten-minute wait probes that path, not the filesystem UUID. That gap
looks like a candidate for automatic recovery. It is not a safe small change.
The watched root is usually a subdirectory of the mount, the state does not
record the old mount point or relative subdirectory, and a matching UUID alone
does not prove that the same watched tree is there. Bind mounts, subvolumes and
cloned UUIDs make the lookup ambiguous, and changing the watched folder either
discards saved results or risks carrying labels to a different library.

**Decision:** The configured `root` stays authoritative. Repopull does not
automatically switch to another mount point when the saved UUID appears
elsewhere. The existing same-path probe, UUID refusal, repair flow, and explicit
Settings selection remain. A future explicit re-link could record the mount
point and relative path, require an unambiguous same-UUID candidate, verify the
candidate, and ask for confirmation; that is deliberately not implemented now.

**Consequences:** A disk that mounts at a different path stays unwatched until
the user selects it; the window does not silently start scanning another tree
or replace the saved result history. This leaves a documented convenience gap,
not a data-safety gap: the UUID guard at the configured path still refuses a
different filesystem. Revisit this only if remounts at a new path become a real
operational problem, or as a separately scoped explicit re-link feature.

## 53. Display names are local presentation data

**Context:** Repository labels are relative paths, and some are hard to
recognize weeks later. A display name is useful, but the canonical label is
also the key for report rows, saved results, per-repository holds, detail-page
state, CLI selectors and menu choices. Letting a display name replace that
label would make identity ambiguous. A separate tool that captures a name only
when a repository is added, and hides it in an opaque data file, is also a
poor fit: users need to correct typos and change a name later.

**Decision:** Add a GUI-only alias store in `aliases.json` next to
`config.toml`, mapping normalized absolute repository paths to display names.
The row view carries the canonical label and a separate display label; clicks,
holds, reports, logs, the CLI and searches for operations keep using the
canonical label. The detail page can set or clear the display name, search
matches either name, and the real label/path stays visible in the detail view
and tooltip. Ordering stays canonical.

Aliases are local data keyed by path. Stale entries are retained, not pruned
when a repository is missing, so an unmounted disk or temporarily ignored
folder does not lose them. A moved or renamed repository does not carry its
alias; a different repository later placed at the same path can inherit the
old display name until it is changed or cleared. The Storage section shows the
aliases file location and offers an explicit **Remove unused aliases** action;
there is no automatic cleanup. Missing, malformed, or unwritable files disable
alias editing without blocking discovery, reports, holds or sync.

**Consequences:** A display name never changes what repopull operates on and
cannot enter a report or CLI selector. The display preference costs one small
local file and two small UI actions, with no git change, background job, or
per-repository metadata scan. Stale entries can remain; they are ignored unless
their exact path is currently discovered, and cleanup is explicit.

## 54. A recovered scan replaces only its own status message

**Context:** The status bar is written by scan failures, the root wait,
**Try again**, and run progress. A successful scan loaded the library but
wrote nothing there, so after the root wait gave up, a later recovery left
"Gave up waiting..." under a loaded library. Always writing a success message
on scan completion would instead overwrite something newer, such as a
settings save or a run already in progress.

**Decision:** The window marks the status-bar line when it belongs to the scan
flow: a scan failure, the root-wait probe finding or giving up on the folder,
**Try again**, and a sweep that found the watched folder missing. A completed
scan replaces only a marked line, with "Watched folder ready." on success or
the new scan error on failure. Any other status update clears the marker and
is left alone when the scan completes.

**Consequences:** A recovered scan cannot leave a stale watched-folder failure
on screen, and a late scan completion cannot erase a newer clone, save or run
message. The marker is in-memory UI state; it is not persisted or included in
reports or configuration.

For the full documentation index, see [README.md](../README.md#documentation-index).
