"""Validate and archive public TSP share-price snapshots."""

import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from .engine import SharePrices

OFFICIAL_PAGE = "https://www.tsp.gov/share-price-history/"
OFFICIAL_CSV = "https://www.tsp.gov/data/fund-price-history.csv"
MIRROR_COMMIT = "6d5215118ab0adadce4de31aea0cda4b7347bc81"
MIRROR_CSV = (
    f"https://raw.githubusercontent.com/CAshad0w/tsp-share-price-history/{MIRROR_COMMIT}"
    "/data/tsp-share-price-history.csv"
)
MIRROR_SHA256 = "83605cdf72405810d1c33af826ed66d6520b567d034e714bb231da42377af5c3"
BASE_DATE = date(2003, 5, 31)
DATE_HEADERS = {"date", "all time", "all share prices", "5 days", "last 5 days", "last 30 days"}


@dataclass(frozen=True)
class PriceSnapshot:
    prices: dict[date, SharePrices]
    excluded_base_date: bool


def download(url: str) -> bytes:
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; TSP research data downloader)",
        "Referer": OFFICIAL_PAGE,
        "Accept": "text/csv, */*",
    })
    with urlopen(request, timeout=30) as response:
        return response.read()


def _price_date(value: str) -> date:
    for pattern in ("%Y-%m-%d", "%b %d, %Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized price date {value!r}")


def parse_prices(raw: bytes) -> PriceSnapshot:
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = [value.strip().lower() for value in next(reader, [])]
    if not header or header[0] not in DATE_HEADERS:
        raise ValueError("Expected a TSP price export with a date or period header")
    if header.count("c fund") != 1 or header.count("g fund") != 1:
        raise ValueError("Expected one C Fund column and one G Fund column")
    c_column, g_column = header.index("c fund"), header.index("g fund")
    prices: dict[date, SharePrices] = {}
    base = False
    for row in reader:
        if not any(value.strip() for value in row):
            continue
        day = _price_date(row[0].strip())
        if day in prices or (day == BASE_DATE and base):
            raise ValueError(f"Duplicate TSP price date {day}")
        try:
            quote = SharePrices(Decimal(row[c_column].strip()), Decimal(row[g_column].strip()))
        except (IndexError, InvalidOperation, ValueError) as exc:
            raise ValueError(f"Missing or invalid paired C/G prices on {day}") from exc
        if day == BASE_DATE:
            if quote != SharePrices(Decimal(10), Decimal(10)):
                raise ValueError("Unexpected value for 2003-05-31 initialization record")
            base = True
        elif day.weekday() >= 5:
            raise ValueError(f"Unexpected non-business TSP price date {day}")
        else:
            prices[day] = quote
    if not prices:
        raise ValueError("No paired C/G prices found")
    return PriceSnapshot(dict(sorted(prices.items())), base)


def archive_snapshot(
    raw: bytes,
    output_dir: Path,
    *,
    source: str,
    expected_sha256: str | None = None,
) -> dict:
    """Write a new bundle with raw bytes, normalized CSV and provenance."""
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256.lower():
        raise ValueError(f"Source SHA-256 mismatch (received {digest})")
    snapshot = parse_prices(raw)
    if output_dir.exists():
        raise ValueError(f"Output directory already exists: {output_dir}")

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent, prefix=".tsp-") as scratch:
        bundle = Path(scratch) / "snapshot"
        bundle.mkdir()
        (bundle / "source.csv").write_bytes(raw)
        normalized = bundle / "cg-prices.csv"
        with normalized.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("Date", "C Fund", "G Fund"))
            for day, quote in snapshot.prices.items():
                writer.writerow((day, format(quote.c, "f"), format(quote.g, "f")))
        manifest = {
            "official_source": OFFICIAL_PAGE,
            "input_source": source,
            "source_sha256": digest,
            "normalized_sha256": hashlib.sha256(normalized.read_bytes()).hexdigest(),
            "paired_sessions": len(snapshot.prices),
            "first_price_date": min(snapshot.prices).isoformat(),
            "last_price_date": max(snapshot.prices).isoformat(),
            "excluded_2003_05_31_base_record": snapshot.excluded_base_date,
        }
        (bundle / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8",
        )
        bundle.rename(output_dir)
    return manifest
