"""Command line entry point for diskrep."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone

from .scanner import filter_entries, scan
from .store import connect, history, record_scan, top_entries

MB = 1024 * 1024
UNITS = ('B', 'KiB', 'MiB', 'GiB', 'TiB')


def human(num):
    value = float(num)
    for unit in UNITS:
        if value < 1024 or unit == UNITS[-1]:
            return f'{value:.1f}{unit}'
        value /= 1024
    return f'{value:.1f}{UNITS[-1]}'


def build_parser():
    parser = argparse.ArgumentParser(
        prog='diskrep',
        description='Summarize disk usage by top-level directory.',
    )
    parser.add_argument('root', nargs='?', default='.', help='directory to scan')
    parser.add_argument('--top', type=int, default=15, help='rows to print')
    parser.add_argument('--min-mb', type=float, default=0.0, help='size threshold in MiB')
    parser.add_argument('--db', default='diskrep.sqlite3', help='sqlite file for snapshots')
    parser.add_argument('--json', action='store_true', help='machine readable output')
    parser.add_argument('--history', metavar='LABEL', help='stored sizes for one label')
    parser.add_argument('--no-store', action='store_true', help='scan without writing a snapshot')
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.top < 1:
        print('diskrep: --top must be >= 1', file=sys.stderr)
        return 2

    conn = connect(args.db)

    if args.history:
        rows = history(conn, args.history)
        if args.json:
            payload = [dict(row) for row in rows]
            print(json.dumps(payload, indent=2))
        else:
            for row in rows:
                print(f"{row['scanned_at']}  {human(row['bytes_used'])}")
        return 0

    errors = []
    root, entries = scan(args.root, on_error=lambda p, e: errors.append((p, str(e))))
    kept = filter_entries(entries, int(args.min_mb * MB))

    if not args.no_store:
        stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
        record_scan(conn, root, stamp, kept)

    shown = kept[: args.top]
    if args.json:
        payload = {'root': str(root), 'entries': [asdict(e) for e in shown]}
        print(json.dumps(payload, indent=2))
    else:
        for entry in shown:
            print(f'{human(entry.bytes_used):>10}  {entry.files:>7}  {entry.label}')
        total = sum(e.bytes_used for e in kept)
        print(f'{human(total):>10}  {len(kept)} entries above {args.min_mb:g} MiB')

    for path, message in errors[:5]:
        print(f'diskrep: skipped {path}: {message}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
