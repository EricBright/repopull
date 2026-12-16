"""Local display names for watched repositories.

An alias is presentation data, never identity. The store is keyed by normalized
absolute repository path, so moving the watched root or re-mounting the same
filesystem at the same path keeps aliases, while a same-named repository
elsewhere does not inherit one. Stale entries are deliberately retained until
the user removes them; a missing disk must not erase aliases.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path

ALIASES_FILE = "aliases.json"
ALIASES_VERSION = 1
ALIAS_MAX_LENGTH = 80

_ALIAS_UNAVAILABLE = "No config file location is available for aliases."


class AliasError(RuntimeError):
    """A display name could not be read, validated, or saved."""


def aliases_path(config_path: Path | None) -> Path | None:
    """The alias store next to the config file, or None without a config."""
    if config_path is None:
        return None
    return config_path.with_name(ALIASES_FILE)


def normalize_alias(value: str) -> str:
    """Trim and validate a display name; empty means clear the alias."""
    text = value.strip()
    if not text:
        return ""
    if len(text) > ALIAS_MAX_LENGTH:
        raise ValueError(
            f"Display names are limited to {ALIAS_MAX_LENGTH} characters."
        )
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in text):
        raise ValueError("Display names cannot contain control characters.")
    return text


def _write_aliases(path: Path, aliases: Mapping[str, str]) -> None:
    """Atomically write a versioned alias file in path-sorted order."""
    payload = {
        "version": ALIASES_VERSION,
        "aliases": {key: aliases[key] for key in sorted(aliases)},
    }
    text = json.dumps(payload, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = -1
    temporary: Path | None = None
    try:
        descriptor, name = tempfile.mkstemp(
            prefix=path.name + ".", suffix=".tmp", dir=path.parent
        )
        temporary = Path(name)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            descriptor = -1
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


class AliasStore:
    """Load, edit, and persist local repository display names."""

    def __init__(self, path: Path | None) -> None:
        self.path = path
        self.problem: str | None = None
        self._aliases: dict[str, str] = {}

    @property
    def available(self) -> bool:
        return self.path is not None and self.problem is None

    def load(self) -> None:
        """Read the file; a bad file is reported and left alone."""
        self._aliases = {}
        self.problem = None
        if self.path is None:
            return
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        except (OSError, UnicodeError) as exc:
            self.problem = f"cannot read {self.path}: {exc}"
            return
        try:
            data = json.loads(text)
        except (TypeError, ValueError) as exc:
            self.problem = f"{self.path} is malformed: {exc}"
            return
        if not isinstance(data, dict):
            self.problem = f"{self.path} is malformed: expected a JSON object"
            return
        version = data.get("version")
        if isinstance(version, bool) or version != ALIASES_VERSION:
            self.problem = (
                f"{self.path} has unsupported version {version!r}; "
                f"expected {ALIASES_VERSION}"
            )
            return
        raw = data.get("aliases")
        if not isinstance(raw, dict):
            self.problem = f"{self.path} is malformed: aliases must be an object"
            return
        aliases: dict[str, str] = {}
        for key, value in raw.items():
            if not isinstance(key, str) or not isinstance(value, str):
                self.problem = (
                    f"{self.path} is malformed: aliases must map paths to names"
                )
                return
            if not os.path.isabs(key):
                self.problem = (
                    f"{self.path} is malformed: alias key {key!r} is not an "
                    "absolute repository path"
                )
                return
            try:
                name = normalize_alias(value)
            except ValueError as exc:
                self.problem = f"{self.path} is malformed: {exc}"
                return
            if not name:
                self.problem = f"{self.path} is malformed: empty display name"
                return
            aliases[key] = name
        self._aliases = aliases

    def get(self, repo_path: Path) -> str:
        """The alias for a repository, or an empty string."""
        return self._aliases.get(str(repo_path), "")

    def set(self, repo_path: Path, value: str) -> bool:
        """Set or clear one alias; return whether the stored data changed."""
        if self.path is None:
            raise AliasError(_ALIAS_UNAVAILABLE)
        if self.problem is not None:
            raise AliasError(self.problem)
        key = str(repo_path)
        if not os.path.isabs(key):
            raise AliasError(f"repository path is not absolute: {repo_path}")
        try:
            name = normalize_alias(value)
        except ValueError as exc:
            raise AliasError(str(exc)) from exc
        updated = dict(self._aliases)
        if name:
            updated[key] = name
        else:
            updated.pop(key, None)
        if updated == self._aliases:
            return False
        try:
            _write_aliases(self.path, updated)
        except OSError as exc:
            raise AliasError(f"cannot write {self.path}: {exc}") from exc
        self._aliases = updated
        return True

    def unused(self, repo_paths: Iterable[Path]) -> list[str]:
        """Alias paths that do not match a currently discovered repository."""
        if self.problem is not None or self.path is None:
            return []
        known = {str(path) for path in repo_paths}
        return sorted(key for key in self._aliases if key not in known)

    def remove_unused(self, repo_paths: Iterable[Path]) -> int:
        """Remove aliases for repositories not currently discovered."""
        if self.path is None:
            raise AliasError(_ALIAS_UNAVAILABLE)
        if self.problem is not None:
            raise AliasError(self.problem)
        known = {str(path) for path in repo_paths}
        updated = {
            key: value for key, value in self._aliases.items() if key in known
        }
        removed = len(self._aliases) - len(updated)
        if not removed:
            return 0
        try:
            _write_aliases(self.path, updated)
        except OSError as exc:
            raise AliasError(f"cannot write {self.path}: {exc}") from exc
        self._aliases = updated
        return removed
