# repopull 0.8.8

A watched folder that returns after being unavailable now clears its old
status line.

## Recovering the watched folder

When the watched folder was missing, the window waited and then said "Gave up
waiting for the watched folder; it is still missing." After the disk returned
and the library reloaded, that message could remain in the status bar even
though the repositories were listed again.

- A successful scan now replaces the wait or failure message with **Watched
  folder ready.**
- **Try again** shows **Scanning the watched folder…** while it runs.
- A scan that ends with a new problem shows the new reason instead of the old
  wait message.
- A message from another action, such as saving settings, is left in place.

## Verifying

496 tests and `mypy` strict pass, `make audit` is clean, and the AppImage smoke
test shows the expected rows on a two-repository fixture.

## Installing

```bash
chmod +x repopull-0.8.8-x86_64.AppImage
./repopull-0.8.8-x86_64.AppImage
```

Gear Lever and AppImageUpdate can update an installed copy from the release
assets, using the embedded `gh-releases-zsync` information and the published
`.zsync`. repopull still never replaces its own image.

`SHA256SUMS.txt` covers the image and its `.zsync`.
