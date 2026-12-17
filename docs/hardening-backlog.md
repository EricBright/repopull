# Hardening backlog

Recorded 2026-11-07 after the 0.4.16 release. All five actions were implemented
on 2026-11-09; this file remains the rationale and known-gap record.

**Status 2026-11-09 (0.5.2, public):** all five actions are done. Action 1 is
`tools/soak.py`, which measures repeated discovery/status cycles (`make soak`)
and Qt window create/close cycles (`make soak-qt`), reporting RSS, file
descriptors, threads, and tracemalloc.

- CLI, 300 cycles: RSS +0.01 MB, 0 descriptors, 0 threads, tracemalloc +24 KB
  (it plateaus, so the early growth was cache, not a leak).
- Qt, 100 cycles: RSS +0.05 MB, 0 descriptors, 0 threads, tracemalloc +62 KB.
  Every window was collected (`weakref` and `shiboken6.isValid`) and the widget
  count returned to baseline after each cycle.
- Falsifiability: a planted 64 KiB-per-cycle allocation fails the metrics, and
  a held Qt window fails the window-survival check.

Action 2 hardens the process layer: `run_git()` now kills and reaps the group
when `communicate()` raises, `_terminate_process_group()` escalates from
SIGTERM to SIGKILL without masking the original error, and tests cover both.
One gap is accepted and documented: a process that `git` forked can outlive a
SIGKILL of repopull. Timeout and cancellation kill the whole group.

Action 3 audits Qt lifetime. Worker signals auto-disconnect when the window is
destroyed, so a finished task cannot retain it; close-while-running cancels the
task and quits only after it reports; windows and tasks are collectable in the
tests. The only parentless widget is the pre-window "already running" warning.

Action 4 adds TOCTOU coverage. Root repair re-reads the state file and the
mounted identity before writing, so a stale confirmation cannot overwrite a
newer observation; concurrent state writers are atomic last-writer-wins; a
cancellation during fetch leaves the worktree unchanged; the existing
check/save identity test covers a remount between scan and write.

Action 5 adds CI guardrails. `make test` runs under `-X dev -X faulthandler
-W error`; CI audits both packaging requirement files with `pip-audit`; the
update and pin policy is in [packaging.md](packaging.md#updates-and-dependency-checks).
The Rust decision remains gated and no Rust is built.

## Current state and next session (2026-12-17)

- **Release 0.8.8:** tag `v0.8.8`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.8>. A completed
  rescan now replaces its own failure or wait status with "Watched folder
  ready."; a new scan error replaces the old message, and unrelated messages
  such as a settings save are left alone. 496 tests, 1 expected failure, mypy
  strict clean, `make audit` clean, README 1,671 words. Decision 54 records the
  rule. The GitHub release is marked Latest, and CI is green on 3.11, 3.13 and
  3.15 for the release commit.
- **AppImage 0.8.8:** `dist/repopull-0.8.8-x86_64.AppImage`, 46,262,776 bytes,
  SHA-256 `c5260f36...446c4b02`, with `repopull-0.8.8-x86_64.AppImage.zsync`
  (158,425 bytes, `ac00bbd2...e236c4a7`). `--cli version` reports 0.8.8,
  `.upd_info` carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches
  the image's (`a568e3a3...e20a772`), `sha256sum -c SHA256SUMS.txt` passes, the
  offscreen smoke test shows 2 rows on a two-repository fixture and the build's
  own smoke showed 61 rows on the configured watched root. The extracted GUI
  contains `_flash_discovery` and the "Watched folder ready." message, and its
  metadata reports 0.8.8, so the image is not stale. It keeps the pinned 3.13
  runtime.
- **Release 0.8.7:** tag `v0.8.7`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.7>. Repositories
  can have local display names in the library, editable from the detail page,
  searchable alongside real labels, and stored in `aliases.json` keyed by
  absolute path. Canonical labels remain the identity for holds, reports, logs,
  CLI and saved state; stale name entries are retained and removed only by an
  explicit Settings action. 494 tests, 1 expected failure, mypy strict clean,
  `make audit` clean, README 1,663 words. Decision 53 records the design. The
  GitHub release is marked Latest, and CI is green on 3.11, 3.13 and 3.15 for
  the release commit.
- **AppImage 0.8.7:** `dist/repopull-0.8.7-x86_64.AppImage`, 46,262,776 bytes,
  SHA-256 `380a8fbe...0b356b07`, with `repopull-0.8.7-x86_64.AppImage.zsync`
  (158,425 bytes, `148cf4f6...090e92fd`). `--cli version` reports 0.8.7,
  `.upd_info` carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches
  the image's (`c9b86e47...ed7ebdfe`), `sha256sum -c SHA256SUMS.txt` passes, the
  offscreen smoke test shows 2 rows on a two-repository fixture and the build's
  own smoke showed 61 rows on the configured watched root. The extracted
  `site-packages/repopull/aliases.py` contains `AliasStore`, the extracted GUI
  contains `display_label` and the Storage cleanup action, and a bundled-runtime
  alias check rendered `Budget tools` over the canonical `alpha` row, so the
  image is not stale. It keeps the pinned 3.13 runtime.
- **Release 0.8.6:** tag `v0.8.6`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.6>. The library
  wheel scrolls one row per notch with a short glide; a hidden start waits up to
  10 s for a late tray host, creates its tray icon early so Qt can register it
  later, and falls back to a visible window if needed. A second launch can show
  the window sooner, and later tray discovery never hides it. The watched path
  stays authoritative when a disk remounts at a different path; automatic UUID
  re-linking is deliberately deferred (decision 52). 480 tests, 1 expected
  failure, mypy strict clean, `make audit` clean, README 1,652 words.
- **AppImage 0.8.6:** `dist/repopull-0.8.6-x86_64.AppImage`, 46,250,488 bytes,
  SHA-256 `432eb4fd...41359256`, with `repopull-0.8.6-x86_64.AppImage.zsync`
  (158,383 bytes, `775b33e7...20200556`). `--cli version` reports 0.8.6,
  `.upd_info` carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches
  the image's (`f7f2fc54...9e3cc96a`), `sha256sum -c SHA256SUMS.txt` passes, the
  offscreen smoke test shows 2 rows on a two-repository fixture and the build's
  own smoke showed 61 rows on the configured watched root. The extracted
  `site-packages/repopull/gui/window.py` contains `present_at_startup` and
  `TRAY_WAIT_WINDOW_S`, and `gui/scrolling.py` contains `WheelScrollPolicy`, so
  the image is not stale. It keeps the pinned 3.13 runtime.
- **Release 0.8.5:** tag `v0.8.5`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.5>. Repository
  labels are discovered in one case-insensitive alphabetical order, so names
  starting with a capital letter no longer form a separate run ahead of names
  starting with a lowercase letter; the library, the CLI and the menus share
  the order. 459 tests, 1 expected failure, mypy strict clean, `make audit`
  clean, README 1,643 words.
- **AppImage 0.8.5:** `dist/repopull-0.8.5-x86_64.AppImage`, 46,242,296 bytes,
  SHA-256 `90423bbe...4ed2414e`, with `repopull-0.8.5-x86_64.AppImage.zsync`
  (158,355 bytes, `cf339413...b0111bd1`). `--cli version` reports 0.8.5,
  `.upd_info` carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches
  the image's (`8f63d3c0...6c013a`), `sha256sum -c SHA256SUMS.txt` passes, the
  offscreen smoke test shows 2 rows on a two-repository fixture and the build's
  own smoke ran on the configured watched root, and the extracted
  `site-packages/repopull/discovery.py` contains the `casefold()` sort key, so
  the image is not stale. It keeps the pinned 3.13 runtime.
- **Release 0.8.4:** tag `v0.8.4`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.4>. The **Sync
  these** strip counts merged outcomes, so a single-repository sync no longer
  hides it; saved results are discarded when the watched folder changes; and
  `make dev-env` plus a `make check` preflight make the release gate
  reproducible. 459 tests, 1 expected failure, mypy strict clean, `make audit`
  clean, README 1,643 words.
- **AppImage 0.8.4:** `dist/repopull-0.8.4-x86_64.AppImage`, 46,242,296 bytes,
  SHA-256 `ed1c8eb7...3544e17`, with `repopull-0.8.4-x86_64.AppImage.zsync`
  (158,355 bytes, `8aaea084...2e684c`). `--cli version` reports 0.8.4,
  `.upd_info` carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches
  the image's (`c9ebaa25...0ac43`), `sha256sum -c SHA256SUMS.txt` passes, the
  offscreen smoke test passes on a two-repository fixture and the build's own
  smoke on the real watched root, and the extracted `site-packages/repopull`
  contains `clear_saved_snapshot` and `_adopt_saved_root`, so the image is not
  stale. It keeps the pinned 3.13 runtime and is the first image built after CI
  gained the 3.15 leg.
- **Release 0.8.3:** tag `v0.8.3`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.3>. Adds the
  unusable-root readiness classification (`root_condition()`) and the startup
  quiet period (`startup_delay_s`). 450 tests, 1 expected failure, mypy strict
  clean, `make audit` clean, README 1,997 words.
- **AppImage 0.8.3:** `dist/repopull-0.8.3-x86_64.AppImage`, 46,242,296 bytes,
  SHA-256 `b2376885...329e34b9`, with
  `repopull-0.8.3-x86_64.AppImage.zsync` (158,355 bytes,
  `1859522b...7bc98f87`). `--cli version` reports 0.8.3, `.upd_info`
  carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches the image's
  (`94425e14...b13fe52a`), `sha256sum -c SHA256SUMS.txt` passes, the offscreen
  smoke test passes against a fixture and against the real watched root, and
  the extracted `site-packages/repopull` contains `root_condition` and
  `_startup_delay_elapsed`, so the image is not stale. It differs from 0.8.2 in
  size, both hashes, `--cli version`, and the extracted code.
- **Release 0.8.2:** tag `v0.8.2`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.2>. Adds the
  countdown anchor. 437 tests, 1 expected failure, mypy strict clean,
  `make audit` clean, README 1,997 words.
- **AppImage 0.8.2:** `dist/repopull-0.8.2-x86_64.AppImage`, 46,238,200 bytes,
  SHA-256 `f369078a...802ade3fa`, with
  `repopull-0.8.2-x86_64.AppImage.zsync` (158,341 bytes,
  `173cb5d6...f2d40218ed84a`). `--cli version` reports 0.8.2, `.upd_info`
  carries the `gh-releases-zsync` string, the `.zsync` SHA-1 matches the image's
  (`58198b82...7f6d6f3c8c`), the offscreen smoke test shows the real watched
  root's full library, and the extracted `site-packages/repopull` contains
  `countdown_anchor` and `_defer_auto_refresh`, so the image is not stale. It is
  the same size as 0.8.1 but not the same file: the SHA-256, the SHA-1 the
  `.zsync` carries, `--cli version`, and the extracted code all differ.
- **Release:** 0.8.0, tag `v0.8.0`;
  <https://github.com/EricBright/repopull/releases/tag/v0.8.0>. The tree adds
  bash/fish completions, launch at login with a hidden tray start, the release
  check, and the zsync update metadata (349 → 414 tests). 0.7.0 stays at tag
  `v0.7.0`, `62d6908`.
- **Release 0.8.1:** tag `v0.8.1`,
  <https://github.com/EricBright/repopull/releases/tag/v0.8.1>. Adds the mount
  guard and the power-loss hardening. 427 tests, 1 expected failure, mypy
  strict clean, `make audit` clean, README 1,999 words.
- **AppImage 0.8.1:** `dist/repopull-0.8.1-x86_64.AppImage`, 46,238,200 bytes,
  SHA-256 `8202e540...f346ebd`, with
  `repopull-0.8.1-x86_64.AppImage.zsync` (158,341 bytes,
  `966cb1d7...39253ec1`). Offscreen smoke test 41 rows on the real watched root
  and 45 on the build's fixture, `--cli version` reports 0.8.1, `.upd_info`
  carries the `gh-releases-zsync` string, the build's `check_zsync` matched the
  image's SHA-1 (re-checked by hand), and the extracted `site-packages/repopull`
  contains the sweep, the wait and the lock advice, so the image is not stale.
- **AppImage:** `dist/repopull-0.8.0-x86_64.AppImage`, 46,230,008 bytes,
  SHA-256 `0fac3b9b...c2550fc5a8`, with
  `repopull-0.8.0-x86_64.AppImage.zsync` (158,313 bytes,
  `90773923...7981ee811`) beside it. The offscreen smoke test passed with 45
  rows, `--cli version` reports 0.8.0, `--cli completions bash` prints a script,
  and `--cli version --check` reached api.github.com from inside the bundled
  Python. `readelf`-free inspection confirms `.upd_info` holds the
  `gh-releases-zsync` string, and the build's own check confirms the `.zsync`
  SHA-1 matches the image. The published asset was re-downloaded and its
  SHA-256 matches `SHA256SUMS.txt`; `gh release view` lists the image, the
  `.zsync` and the sums. Gear Lever reports the integrated copy as
  `manager: GithubUpdater`, `embedded_source: true`, so it reads the embedded
  update information; it installs AppImages under a version-less name
  (`~/AppImages/repopull.appimage`), which is the stable path an autostart entry
  wants. The Wayland/X11 GUI pass still needs a human at a screen.
- **Checks:** 414 tests (349 at the 0.7.0 tag), 1 expected failure, mypy strict
  clean, `make audit` clean, README 1,995 words.
- **Trim:** `packaging/trim_appdir.py`; the keep-list is tied to `src/` imports
  by `tests/test_packaging.py`, and the build refuses images over 60 MB. The
  step is an independent implementation, not AppGlider code.
- **Clone:** `repopull clone URL [--name NAME]` plus the library button/dialog.
  Temporary `.repopull-clone-*` folders are invisible to discovery; existing
  folders are never overwritten; `ext::` is rejected; `clone_timeout_s`
  defaults to 1800.
- **Clone progress (unreleased):** `run_git` takes an optional `on_stderr`; with
  it set, a selector-based wait streams git's fragments and still kills the
  process group on cancel or timeout. `CloneProgress` maps git's per-phase
  percentages onto one 0–100 scale, the GUI throttles to overall steps, and the
  CLI draws only on a TTY. A local clone that git serves with hardlinks reports
  only start and finish, because git emits nothing in between.
- **CI matrix:** the `check` job runs on Python 3.11 (the declared floor),
  3.13 (the image interpreter) and 3.15 (a current distribution base, and the
  interpreter the development host runs), with `fail-fast: false` so every leg
  reports. The runner is pinned to `ubuntu-24.04` while `ubuntu-latest`
  migrates to 26.04 between 19 October and 19 November 2026.
- **Python 3.15 (unreleased):** a distribution update moved the development
  host to 3.15 and left the optional GUI dependency uninstalled for it, which
  exposed `tests/test_icons.py` importing PySide6 unguarded: a checkout without
  the extra errored instead of skipping, unlike the other GUI test modules. It
  now uses the same `HAVE_PYSIDE` guard. Nothing users receive changed:
  `requires-python` stays 3.11 and the image keeps the pinned 3.13 runtime,
  because the floor and the image runtime are promises, not build convenience.
- **CI status (2026-11-11):** green on both legs, 330 tests each. The earlier
  reds were the runner failing to resolve Canonical's apt mirrors (`Temporary
  failure resolving 'azure.archive.ubuntu.com'`) in "Install Qt system
  libraries", which is why the step carries short retry timeouts. Qt6Gui needs
  `libEGL.so.1` at load time even for the offscreen platform, so the step
  cannot be dropped. Run `43124916256` is the first green run of the 3.11 leg.
- **CI inputs:** both actions are pinned to a commit SHA with the tag in a
  comment, `persist-credentials: false` keeps the read token out of
  `.git/config`, and the tools come from `packaging/ci-requirements.txt` at
  exact versions. `dependabot.yml` proposes action updates with an eight-day
  cooldown. The workflow holds no secrets, builds no release, and the token is
  read-only, so a compromised action could lie about a test result but could
  not alter anything a user installs.
- **Completions:** `repopull completions bash|fish` prints a script
  rendered from `src/repopull/completions.py`. A test compares that table with
  the real parser, so an option cannot be added without also being completed.
  Labels are not completed on purpose: that would scan the watched root on every
  TAB. 19 new tests, 349 total.
- **Startup:** Settings → Startup writes
  `$XDG_CONFIG_HOME/autostart/repopull.desktop`; the file is the only state, so
  the desktop's own autostart panel and the switches cannot disagree. `Exec`
  comes from `$APPIMAGE`, the checkout launcher, the installed `repopull-gui`,
  or `python -m repopull.gui`, never from a mounted AppDir, and quoting handles
  the spec's two escape passes; an entry is repaired only when its recorded
  program has disappeared. `--hidden` falls back to a visible window without a
  tray, and a second launch
  raises the running window over a local socket in the log directory instead of
  showing a dialog. QtNetwork joined the AppImage keep-list, but no image has
  been rebuilt yet: the next `make appimage` is the first to carry it, and its
  built-in smoke test is the proof. 28 autostart tests and 9 GUI tests, 386
  total.
- **Updates:** `updates.py` reads
  `api.github.com/repos/EricBright/repopull/releases/latest` with an injected
  fetcher for tests; `version --check` dispatching before the config loads is
  the CLI side, and **Check now** in Settings → Startup plus "Check for
  updates…" in the tray is the GUI side, running on the thread pool. Exit `3`
  means "newer release exists". The build embeds
  `gh-releases-zsync|EricBright|repopull|latest|repopull-*-x86_64.AppImage.zsync`
  and keeps the `.zsync` appimagetool produces, after checking that its `SHA-1`
  matches the image. Measured on the 0.7.0 image: a `.zsync` costs 263 KB, an
  overwritten 1 MB region downloads 1,001,472 bytes, and an 8 KB insertion
  (which shifts everything after it) downloads 2048 bytes. 14 update tests, 5
  CLI tests, 6 GUI tests.
- **Mount guard (2026-11-13):** a scan that finds the watched path
  missing probes it every 5 s for 10 minutes instead of waiting a refresh
  interval, so a login where the disk mounts a second late costs seconds. The
  first failure and the give-up each write one line to stderr, which lands in
  the journal, and **Try again** rescans on demand. 4 GUI tests, and
  `test_empty_root_mismatch_shows_removal_guidance` no longer hard-codes a
  filesystem UUID, which is what made the v0.8.0 CI run red on 3.13 only.
- **Power-loss and unplug review (2026-11-13):** the state files
  were already atomic (temp file, fsync, rename), so a cut leaves the old or the
  new file; the autostart entry now fsyncs too, because it was the one file a
  cut could empty. A sweep checks the watched folder once per repository and
  stops when a folder that was there at the start is gone, marking the rest
  `not attempted: watched folder disappeared`; the window then uses the same
  10-minute probe, including after a resume. A `.repopull-clone-*` folder older
  than a day is swept during discovery. 9 tests cover the sweep, the wait, the
  clone sweep and the lock advice. A failure on a stale `.git/*.lock` names
  the lock instead of passing git's line through. Deliberately not automated:
  deleting a lock another process may hold, resetting a worktree an interrupted
  fast-forward left dirty, and repairing a filesystem. Decision 45 records why.
  Decision 52 later declined automatic UUID re-linking when a disk remounts at
  a different path. A dirty tree from an interrupted update still needs a human.
- **Countdown anchor (2026-11-15):** a login found the watched folder seconds
  later and then did nothing, because the window
  anchored the refresh interval only in memory and "no check yet" meant a whole
  interval to the schedule decision but "due" to the timer. The anchor is now
  read back from `logs/latest.json` through a wall-clock-to-monotonic
  conversion, a missing check means due now in both events, and a due check
  that cannot start defers one interval instead of re-deciding every tick. 10
  new tests: 4 for the anchor, 1 for `Report.finished_at`, 5 GUI tests covering
  a recent saved check, an old one, none at all, no runnable repository, and a
  log directory that refuses the run. Decision 46 records why.
- **Root readiness and startup delay (2026-11-15):** a scan that lands while a
  removable disk is still mounting fails with permission denied, not
  not-found, and `Path.exists()` raises on some Python versions and returns
  `False` on others — inside the failure handler, so the 10-minute probe never
  armed and the window sat on a raw errno until **Try again**. Every caller now
  classifies the root with one raw `os.stat` (`root_condition()`): anything but
  ready means wait and retry, discovery says "isn't accessible yet — the disk
  may still be mounting", the sweep treats it like a vanished disk, and `where`
  says `inaccessible`. New `startup_delay_s` (Settings → **Startup**, 10–30 s,
  floor 10) holds the first scan back until a freshly started system settles;
  unattended runs scan at once. 13 new tests, using a real unsearchable
  directory (skipped when running as root). Decisions 47 and 48 record why.
- **Library memory and its folder (2026-11-20):** the **Sync these** strip
  counted the last run's report, so a one-repository sync replaced that report
  and hid the fast path for the other behind repositories — the nav count and
  the rows still listed them, which is how the mismatch was spotted. The strip
  now counts the merged outcome table that `_behind_refs()` reads, ticks down as
  each repository finishes, and is rebuilt at launch from `logs/latest.json`.
  That snapshot already merged a single sync into the previous rows, so the
  restart case worked; what it lacked was a tie to the watched folder, and a
  reused label could show another folder's result and be offered for sync. A
  different root recorded in `root-state.json` now discards `latest.json` and
  `latest.log` — at launch, on discovery, and before a CLI run — and the next
  scan rebuilds them. 7 new tests, 459 total; decision 49 records the rule. The
  release gate also became reproducible: `make dev-env` builds `.venv` from the
  pinned requirements, `make check` refuses without PySide6, `typecheck` and
  `audit` use `$(PYTHON)`, and CI gained a 3.15 leg. README trimmed from 1,997
  to 1,643 words with its cap lowered to 1,700.
- **Still window after an output-loss resume (2026-12-07, seen once, not
  reproduced):** the machine resumed and the compositor recreated its outputs;
  Qt clients logged `There are no outputs - creating placeholder screen`. Some
  minutes later the window showed a still picture — clicking anything inside it
  was like clicking on an image — while the process stayed idle in its event
  loop: no worker thread, no child process, 0 % CPU, mount healthy. The first
  click that arrived afterwards was then handled normally, including its config
  write and repaint. So the events never reached the window and no repopull code
  ran or blocked. Ruled out at the time: a run-lock wait, a stuck `git` child, a
  dead disk, and the failed fetch from the run before it. No fix attempted,
  because it cannot be reproduced on demand. If it recurs, capture in this
  order: hover a button (no hover highlight means the window stopped committing
  frames), `py-spy dump --pid <python pid>` (an idle
  `main (repopull/gui/app.py:149)` means the app is healthy and the loss is
  below it), and `journalctl --user -b | grep 'no outputs'`.
- **Next:** 0.8.8 is the latest published release. Known follow-ups: native zsh
  completion, signature-key setup before any self-replacement, and the accepted
  gaps in [limitations.md](limitations.md). Automatic re-linking of a watched
  disk that mounts at a different path is deliberately deferred (decision 52).
  CI runs three interpreter legs; the release image stays on the pinned 3.13
  runtime.
- **Resume with:** `make dev-env` once (it builds `.venv` with PySide6 and the
  pinned tools), then `make check PYTHON=.venv/bin/python` and `make audit
  PYTHON=.venv/bin/python`. Run `make appimage` if the image needs rebuilding;
  the tree is clean; tag `v0.8.8` is the release snapshot, with this handoff
  commit after it. That release is Latest, and CI is green on 3.11, 3.13 and
  3.15.

## Language decision: Python first; no Rust wrappers

**Conclusion:** keep the orchestration, state handling, and GUI in Python. Do not
wrap the Python code in a "safe Rust" layer.

Reasons:

- Python already prevents the ordinary memory-corruption class in Python code:
  no buffer overflows, use-after-free, double-free, or pointer arithmetic.
- A Rust wrapper around Python is normally a Python extension: Python still runs
  in CPython, and the boundary uses unsafe FFI. `#![forbid(unsafe_code)]` in our
  crate would not cover PyO3, CPython's C API, or PySide6's Qt/C++ layer.
- Rust does not prevent leaks (`Rc` cycles, `Box::leak`, forgotten resources),
  deadlocks, TOCTOU races, orphaned processes, command injection, or Qt lifetime
  bugs. It prevents undefined behavior in safe Rust, not all resource bugs.
- PySide6 is the largest native surface. Wrapping the Python layer does nothing
  for Qt's C++ code.

Rust becomes reasonable only for a **small, self-contained native component**
with a narrow API and a measured need, such as a process supervisor/cgroup
killer or a strict parser for untrusted binary input. Prefer a separate helper
binary over a Python extension when fault isolation is the goal. Do not start a
Rust rewrite without evidence that it fixes a specific observed failure class.

## What Python covers, and what it does not

| Risk | Python's position |
|---|---|
| Buffer overflow, use-after-free, double-free | Handled for Python objects by CPython; native extensions are outside that guarantee. |
| Ordinary object leaks | Reference counting plus cycle GC, but long-lived references, signals, caches, and Qt parents can still retain objects. |
| Data races | The GIL does not make compound operations atomic or protect filesystem check-then-act. |
| Deadlocks | Not prevented; locks and worker handoffs still need design and tests. |
| Runaway processes | OS-level problem; timeouts, process groups, cgroups, and signal handling are required. |
| Qt lifetime bugs | Python wrappers do not protect against deleted C++ objects or signal connections that retain windows. |

## Top 5 proposed actions

1. **Add a resource soak harness.** Run hundreds of discovery/check/repair cycles
   and measure RSS, open file descriptors, thread count, and `tracemalloc`
   growth. Add a repeated Qt window create/close test with `weakref` and
   `shiboken6.isValid()` checks. Done when a leak produces a failing report.
   **Done 2026-11-09:** `tools/soak.py`, `make soak`, and `make soak-qt`.
   CLI and Qt baselines were flat; planted allocation and window leaks both
   fail the run.

2. **Test and harden process-tree termination.** Add a fake `git` that forks a
   sleeping child; verify timeout, cancellation, and parent-SIGKILL behavior.
   Audit `run_git()` so any exception from `communicate()` still kills and reaps
   the child. Done when no descendant survives the tested paths, or the residual
   parent-SIGKILL gap is explicitly accepted and documented. **Done 2026-11-09
   (one accepted gap):** timeout, cancellation, and parent-SIGKILL of `git`
   itself are tested; `communicate()` exceptions now kill and reap the group;
   SIGTERM escalation is tested. A forked descendant surviving a parent SIGKILL
   is documented by an expected-failure test and accepted, because `pdeathsig`
   applies to `git`, not its children.

3. **Audit Qt lifetime and signal ownership.** Check long-lived signal
   connections, parentless widgets, worker callbacks, and close-while-running
   behavior. Add a quit/cancel stress test and ensure windows and tasks are
   collectable. Done when repeated open/close leaves no retained windows.
   **Done 2026-11-09:** `make soak-qt` covers repeated create/close; GUI tests
   cover close-while-running, task collectability, and signal ownership.

4. **Add race and TOCTOU fault injection.** Deterministically test mount changes
   between scan and state write, state-file changes during repair, cancellation
   during `git`, and simultaneous state writers. Done when each scenario has a
   failing test or a documented last-writer-wins policy. **Done 2026-11-09:**
   repair revalidates state and mount identity (core and GUI tests); concurrent
   writes are atomic last-writer-wins; cancellation during fetch is tested;
   check/save identity reuse was already covered.

5. **Add low-cost CI guardrails and keep the Rust decision gated.** Run tests
   with `-X dev -W error` and `faulthandler`; add dependency/security checks for
   the packaging environment; keep Python/PySide6 updated. Done when CI catches
   resource/lifecycle regressions and the packaging update policy is written
   down. **Done 2026-11-09:** tests run in dev mode with warnings as errors and
   faulthandler; CI runs `pip-audit` on both requirement files; the update
   policy is in packaging.md; no Rust is built.

## Existing strengths (audited at 0.4.16)

- `git.py`: timeouts, `start_new_session=True`, process-group SIGTERM/SIGKILL,
  scrubbed `GIT_*` environment, disabled hooks/fsmonitor, and
  `setpriv --pdeathsig` when available.
- `runtime.py`: one-run `flock` guard.
- `rootstate.py`: atomic, unique-temp state writes; malformed state refused.
- GUI workers: discovery and root-state checks run off the UI thread and return
  immutable results through Qt signals.

## Known gaps

- A SIGKILL of repopull can still leave children forked by `git`; `pdeathsig`
  kills `git`, not necessarily its descendants. Accepted and covered by an
  expected-failure test.
- `list`/GUI state writes are atomic but not all serialized by the run lock.
- A filesystem that remounts at a different path is not followed by UUID; the
  watched path is authoritative. This is deliberate (decision 52).
- GUI tests leave one uncollectable PySide6 `Property` object at interpreter
  shutdown under `-X dev`. Windows and tasks themselves are collectable; this
  is a Qt wrapper/descriptor cycle, not a retained window.

For the full documentation index, see [README.md](../README.md#documentation-index).
