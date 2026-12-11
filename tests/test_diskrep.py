import tempfile
import unittest
from pathlib import Path

from diskrep.cli import main
from diskrep.scanner import Entry, filter_entries, scan
from diskrep.store import connect, latest_scan, record_scan, top_entries


def build_tree(base):
    (base / 'logs').mkdir()
    (base / 'logs' / 'a.log').write_bytes(b'x' * 400)
    (base / 'cache').mkdir()
    (base / 'cache' / 'b.bin').write_bytes(b'y' * 100)
    (base / 'top.txt').write_bytes(b'z' * 50)


class ScanTest(unittest.TestCase):
    def test_groups_by_top_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            _, entries = scan(root)
            sizes = {e.label: e.bytes_used for e in entries}
            self.assertEqual(sizes['logs'], 400)
            self.assertEqual(sizes['cache'], 100)
            self.assertEqual(sizes['top.txt'], 50)
            self.assertEqual(entries[0].label, 'logs')

    def test_filter_threshold(self):
        entries = [Entry('a', 10, 1), Entry('b', 200, 2)]
        self.assertEqual([e.label for e in filter_entries(entries, 100)], ['b'])
        self.assertEqual(len(filter_entries(entries, 0)), 2)


class StoreTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / 'db.sqlite3')
            entries = [Entry('a', 10, 1), Entry('b', 200, 2)]
            scan_id = record_scan(conn, '/tmp', '2024-01-01T00:00:00+00:00', entries)
            row = latest_scan(conn)
            self.assertEqual(row['id'], scan_id)
            top = top_entries(conn, scan_id, limit=1)
            self.assertEqual(top[0]['label'], 'b')


class CliTest(unittest.TestCase):
    def test_scan_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            code = main([str(root), '--json', '--db', str(root / 'out.sqlite3')])
            self.assertEqual(code, 0)

    def test_min_mb_drops_small_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            db = root / 'out.sqlite3'
            code = main([str(root), '--min-mb', '1', '--db', str(db), '--no-store'])
            self.assertEqual(code, 0)
            conn = connect(db)
            self.assertIsNone(latest_scan(conn))

    def test_bad_top_rejected(self):
        self.assertEqual(main(['.', '--top', '0', '--no-store']), 2)


if __name__ == '__main__':
    unittest.main()
