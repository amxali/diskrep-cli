# diskrep-cli

Walks a directory tree, sums bytes per top-level entry, and keeps every run in
SQLite so you can compare snapshots later. Stdlib only.

## Quick start

python -m diskrep /var --top 15 --min-mb 100

Sample output:

```
   412.7GiB     1841  lib
   301.2GiB     9204  log
    88.4GiB      612  cache
   802.3GiB  4 entries above 100 MiB
```

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `root` | `.` | Directory to scan |
| `--top N` | `15` | Rows printed after sorting by size |
| `--min-mb F` | `0` | Drop entries below F mebibytes before storing |
| `--db PATH` | `diskrep.sqlite3` | SQLite file for snapshots |
| `--json` | off | Emit machine readable output |
| `--history LABEL` | off | Print stored sizes for one label |
| `--no-store` | off | Scan without writing a snapshot |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Scan finished; unreadable paths are reported on stderr |
| `2` | Bad arguments, for example `--top 0` |

## Storage

Each run inserts one row in `scans` and one row per entry in `entries`.
`--min-mb` filters before insert, so the table stays small on noisy trees.
Snapshots are append only; delete the db file to start over.

## Tests

python -m unittest discover -s tests
