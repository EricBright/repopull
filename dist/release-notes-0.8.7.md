# repopull 0.8.7

Repositories can now have local display names that are easier to recognize in
the library.

## Display names

A display name changes only how a repository appears in the library. The real
repository label and path stay visible in the detail page and tooltip.

- Use **Display name…** on a repository's detail page to set or clear the name.
- Search matches either the display name or the real repository label.
- Display names are local to this machine and stored in `aliases.json` beside
  `config.toml`.
- The CLI, reports, logs, per-repository holds and saved state still use the
  canonical repository label.

## Lifecycle and cleanup

Display names are keyed by absolute repository path. They survive a refresh, a
remount at the same path, and a temporary absence from the library. A moved or
renamed repository does not carry its name to the new path.

Removed repositories keep their entries in `aliases.json` but those entries are
not shown. They can be removed explicitly with **Settings → Storage → Remove
unused aliases**. The cleanup action never deletes repositories, and it is
disabled while the watched folder is missing or scanning.

A malformed alias file is reported and left untouched; alias editing is
disabled, while discovery, holds, reports and sync continue normally.

## Verifying

494 tests and `mypy` strict pass, `make audit` is clean, and the AppImage smoke
test shows the expected rows on a two-repository fixture.

## Installing

```bash
chmod +x repopull-0.8.7-x86_64.AppImage
./repopull-0.8.7-x86_64.AppImage
```

Gear Lever and AppImageUpdate can update an installed copy from the release
assets, using the embedded `gh-releases-zsync` information and the published
`.zsync`. repopull still never replaces its own image.

`SHA256SUMS.txt` covers the image and its `.zsync`.
