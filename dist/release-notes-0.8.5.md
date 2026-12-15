# repopull 0.8.5

The library now stays in one alphabetical order from A to Z.

## One alphabetical order

Repository labels were sorted case-sensitively, which put every name starting
with a capital letter ahead of every name starting with a lowercase letter. The
list therefore looked alphabetical at the top and then started a second
alphabetical run partway down.

- Discovery now compares labels case-insensitively and uses the original label
  as a stable tie-break for names that differ only in case.
- The library, the CLI and the menus all use the same order, so a repository
  keeps its place between views.

## Verifying

459 tests and `mypy` strict pass, `make audit` is clean, and the AppImage smoke
test shows the expected rows on a two-repository fixture.

## Installing

```bash
chmod +x repopull-0.8.5-x86_64.AppImage
./repopull-0.8.5-x86_64.AppImage
```

Gear Lever and AppImageUpdate can update an installed copy from the release
assets, using the embedded `gh-releases-zsync` information and the published
`.zsync`. repopull still never replaces its own image.

`SHA256SUMS.txt` covers the image and its `.zsync`.
