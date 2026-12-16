"""Tests for local repository display names."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from repopull.aliases import (
    ALIASES_VERSION,
    AliasError,
    AliasStore,
    aliases_path,
    normalize_alias,
)


class AliasStoreTests(unittest.TestCase):
    def test_aliases_file_lives_next_to_config(self) -> None:
        config = Path("/tmp/example/config.toml")

        self.assertEqual(aliases_path(config), config.with_name("aliases.json"))
        self.assertIsNone(aliases_path(None))

    def test_missing_file_has_no_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = AliasStore(Path(tmp) / "aliases.json")

            store.load()

            self.assertTrue(store.available)
            self.assertIsNone(store.problem)
            self.assertEqual(store.get(Path(tmp) / "repo"), "")

    def test_set_clear_and_reload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aliases.json"
            repo = Path(tmp) / "repos" / "odd-name"
            store = AliasStore(path)
            store.load()

            self.assertTrue(store.set(repo, "  Budget tools  "))
            self.assertEqual(store.get(repo), "Budget tools")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["version"], ALIASES_VERSION)
            self.assertEqual(data["aliases"][str(repo)], "Budget tools")

            reloaded = AliasStore(path)
            reloaded.load()
            self.assertEqual(reloaded.get(repo), "Budget tools")

            self.assertTrue(reloaded.set(repo, ""))
            self.assertEqual(reloaded.get(repo), "")
            self.assertFalse(reloaded.set(repo, ""))

    def test_validation_and_clearing(self) -> None:
        self.assertEqual(normalize_alias("  Friendly  "), "Friendly")
        self.assertEqual(normalize_alias("   "), "")
        with self.assertRaises(ValueError):
            normalize_alias("bad\nname")
        with self.assertRaises(ValueError):
            normalize_alias("x" * 81)

    def test_stale_entries_are_kept_until_explicitly_removed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            path = base / "aliases.json"
            current = base / "repos" / "alpha"
            missing = base / "repos" / "removed"
            store = AliasStore(path)
            store.load()
            store.set(current, "Alpha")
            store.set(missing, "Old")

            self.assertEqual(store.unused([current]), [str(missing)])
            self.assertEqual(store.remove_unused([current]), 1)
            self.assertEqual(store.get(current), "Alpha")
            self.assertEqual(store.get(missing), "")

    def test_malformed_file_is_reported_and_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aliases.json"
            path.write_text("{not json", encoding="utf-8")
            store = AliasStore(path)
            store.load()

            self.assertFalse(store.available)
            self.assertIsNotNone(store.problem)
            with self.assertRaises(AliasError):
                store.set(Path(tmp) / "repo", "Friendly")
            self.assertEqual(path.read_text(encoding="utf-8"), "{not json")

    def test_nonabsolute_path_key_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aliases.json"
            path.write_text(
                json.dumps(
                    {"version": 1, "aliases": {"relative/repo": "Name"}}
                ),
                encoding="utf-8",
            )
            store = AliasStore(path)
            store.load()

            self.assertFalse(store.available)
            self.assertIn("absolute", store.problem or "")

    def test_unknown_version_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aliases.json"
            path.write_text(
                json.dumps({"version": 99, "aliases": {}}),
                encoding="utf-8",
            )
            store = AliasStore(path)
            store.load()

            self.assertFalse(store.available)
            self.assertIn("unsupported version", store.problem or "")


if __name__ == "__main__":
    unittest.main()
