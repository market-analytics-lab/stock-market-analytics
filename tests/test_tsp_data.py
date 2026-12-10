from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tsp_backtest.data import archive_snapshot, parse_prices


EXPORT = (
    'All Time,L Income,G Fund,C Fund\r\n'
    '"Jun 3, 2003",,10.0100,10.0800\r\n'
    '06/02/2003,,10.0000,10.0300\r\n'
    '2003-05-31,,10.0000,10.0000\r\n\r\n'
).encode("utf-8-sig")


class IngestionTests(unittest.TestCase):
    def test_export_and_initialization_record(self):
        snapshot = parse_prices(EXPORT)
        self.assertEqual(list(snapshot.prices), [date(2003, 6, 2), date(2003, 6, 3)])
        self.assertTrue(snapshot.excluded_base_date)
        self.assertEqual(str(snapshot.prices[date(2003, 6, 2)].c), "10.0300")

    def test_fails_on_missing_invalid_or_duplicate_prices(self):
        for rows in [
            b"2003-06-02,10,\n", b"2003-06-02,10\n", b"2003-06-02,inf,12\n",
            b"2003-06-02,10,0\n", b"2003-06-02,10,NaN\n",
            b"2003-06-02,10,10\n2003-06-02,10,10\n", b"2003-06-07,10,10\n",
            b"2003-05-31,10,12\n",
        ]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                parse_prices(b"Date,C Fund,G Fund\n" + rows)
        for header in [b"", b"Date,C Fund,C Fund,G Fund\n", b"Date,SPX,G Fund\n"]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                parse_prices(header + b"2003-06-02,10,10\n")

    def test_bundle_preserves_raw_bytes_and_records_hashes(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot"
            digest = sha256(EXPORT).hexdigest()
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                archive_snapshot(EXPORT, path, source="test", expected_sha256="0" * 64)
            self.assertFalse(path.exists())
            result = archive_snapshot(EXPORT, path, source="test", expected_sha256=digest)
            self.assertEqual(result, json.loads((path / "manifest.json").read_text()))
            self.assertEqual((path / "source.csv").read_bytes(), EXPORT)
            normalized = (path / "cg-prices.csv").read_bytes()
            self.assertEqual(result["normalized_sha256"], sha256(normalized).hexdigest())
            self.assertEqual(parse_prices(normalized).prices, parse_prices(EXPORT).prices)
            self.assertEqual(result["paired_sessions"], 2)
            with self.assertRaisesRegex(ValueError, "already exists"):
                archive_snapshot(EXPORT, path, source="replacement")
            self.assertEqual(result, json.loads((path / "manifest.json").read_text()))


if __name__ == "__main__":
    unittest.main()
