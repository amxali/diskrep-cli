"""Scan a directory tree and aggregate byte counts by top-level entry."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Entry:
    label: str
    bytes_used: int
    files: int


def group_label(root: Path, path: Path) -> str:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return '.'
    return rel.parts[0] if rel.parts else '.'


def _walk(root: Path, follow_symlinks: bool, on_error):
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for item in it:
                    try:
                        if item.is_dir(follow_symlinks=follow_symlinks):
                            stack.append(Path(item.path))
                            continue
                        if not item.is_file(follow_symlinks=follow_symlinks):
                            continue
                        size = item.stat(follow_symlinks=follow_symlinks).st_size
                    except OSError as exc:
                        if on_error is not None:
                            on_error(item.path, exc)
                        continue
                    yield Path(item.path), size
        except OSError as exc:
            if on_error is not None:
                on_error(str(current), exc)


def scan(root, follow_symlinks=False, on_error=None):
    """Return (resolved_root, entries) sorted by descending size."""
    resolved = Path(root).resolve()
    totals = {}
    for path, size in _walk(resolved, follow_symlinks, on_error):
        label = group_label(resolved, path)
        used, count = totals.get(label, (0, 0))
        totals[label] = (used + size, count + 1)
    entries = [Entry(label, used, count) for label, (used, count) in totals.items()]
    entries.sort(key=lambda e: (-e.bytes_used, e.label))
    return resolved, entries


def filter_entries(entries, min_bytes):
    if min_bytes <= 0:
        return list(entries)
    return [e for e in entries if e.bytes_used >= min_bytes]
