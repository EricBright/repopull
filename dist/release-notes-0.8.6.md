# repopull 0.8.6

The library scrolls one row per wheel notch, and a hidden login start can wait
for a late tray host.

## Smoother library scrolling

The library previously let Qt apply its own wheel-step distance, so one notch
could move several rows at once. It now moves one row per notch and eases over a
short glide.

- High-resolution wheel deltas accumulate instead of being rounded away.
- Touchpad motion is applied immediately, without the row-based glide.
- Dragging the scrollbar, using the keyboard, rebuilding the list or hiding the
  library stops an in-flight glide.
- The list and the scroll policy share one set of row geometry constants, so a
  row-size change cannot silently change the wheel distance.

## A late tray host at login

A hidden start no longer gives up the moment Qt cannot find a tray. The tray
icon is created early so Qt can register it when the desktop tray appears, while
the window waits up to ten seconds for that host before falling back to a visible
window.

- A tray that appears during the wait leaves the window hidden.
- A second launch can show the window sooner; later tray discovery never hides
  it again.
- Closing to the tray requires a currently available tray, not just a tray
  object.
- Settings and a close-to-tray attempt recheck availability, and quitting stops
  the wait.

## The watched path stays explicit

The configured watched folder remains authoritative. If a removable disk is
remounted at a different path, repopull does not silently follow it by filesystem
UUID. The saved UUID is still used to refuse a different filesystem at the
configured path, and choosing another folder stays an explicit Settings action.

## Verifying

480 tests and `mypy` strict pass, `make audit` is clean, and the AppImage smoke
test shows the expected rows on a two-repository fixture.

## Installing

```bash
chmod +x repopull-0.8.6-x86_64.AppImage
./repopull-0.8.6-x86_64.AppImage
```

Gear Lever and AppImageUpdate can update an installed copy from the release
assets, using the embedded `gh-releases-zsync` information and the published
`.zsync`. repopull still never replaces its own image.

`SHA256SUMS.txt` covers the image and its `.zsync`.
