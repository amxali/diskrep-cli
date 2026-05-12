# diskrep-cli

Walks a directory tree, sums bytes per top-level entry, and keeps every run in
SQLite so you can compare snapshots later. Stdlib only.

## Quick start

python -m diskrep /var --top 15 --min-mb 100

## Tests

python -m unittest discover -s tests
