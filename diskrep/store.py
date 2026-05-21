"""SQLite persistence for scan snapshots."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,
    scanned_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS entries (
    scan_id INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    label TEXT NOT NULL,
    bytes_used INTEGER NOT NULL,
    files INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entries_scan ON entries(scan_id, bytes_used DESC);
'''


def connect(db_path):
    path = Path(db_path)
    if str(path.parent) not in ('', '.'):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.executescript(SCHEMA)
    return conn


def record_scan(conn, root, scanned_at, entries):
    with conn:
        cur = conn.execute(
            'INSERT INTO scans (root, scanned_at) VALUES (?, ?)',
            (str(root), scanned_at),
        )
        scan_id = cur.lastrowid
        conn.executemany(
            'INSERT INTO entries (scan_id, label, bytes_used, files) VALUES (?, ?, ?, ?)',
            [(scan_id, e.label, e.bytes_used, e.files) for e in entries],
        )
    return scan_id


def latest_scan(conn, root=None):
    if root is None:
        return conn.execute('SELECT * FROM scans ORDER BY id DESC LIMIT 1').fetchone()
    return conn.execute(
        'SELECT * FROM scans WHERE root = ? ORDER BY id DESC LIMIT 1',
        (str(root),),
    ).fetchone()


def top_entries(conn, scan_id, limit=15):
    return conn.execute(
        'SELECT label, bytes_used, files FROM entries '
        'WHERE scan_id = ? ORDER BY bytes_used DESC, label ASC LIMIT ?',
        (scan_id, limit),
    ).fetchall()


def history(conn, label, limit=10):
    return conn.execute(
        'SELECT s.scanned_at, e.bytes_used FROM entries e '
        'JOIN scans s ON s.id = e.scan_id '
        'WHERE e.label = ? ORDER BY s.id DESC LIMIT ?',
        (label, limit),
    ).fetchall()
