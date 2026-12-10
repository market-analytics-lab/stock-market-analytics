"""Command-line ingestion and offline replay."""

import argparse
import csv
from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from .data import (
    MIRROR_CSV, MIRROR_SHA256, OFFICIAL_CSV, archive_snapshot, download, parse_prices,
)
from .engine import Reallocation, backtest


def _read_csv(path: Path, columns: list[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != columns:
            raise ValueError(f"{path} must have these CSV headings: {', '.join(columns)}")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError(f"{path} has rows with an unexpected number of columns")
        return rows


def _encode(value: date | Decimal) -> str:
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"Cannot serialize {type(value).__name__}")


def _replay(args: argparse.Namespace) -> dict:
    sessions = [
        date.fromisoformat(row["date"])
        for row in _read_csv(args.calendar, ["date"])
    ]
    columns = ["target_c_percent", "observed_at", "calculated_at", "requested_at", "close_session"]
    rows = _read_csv(args.requests, columns) if args.requests else []
    requests = [
        Reallocation(
            int(row["target_c_percent"]),
            datetime.fromisoformat(row["observed_at"]),
            datetime.fromisoformat(row["calculated_at"]),
            datetime.fromisoformat(row["requested_at"]),
            date.fromisoformat(row["close_session"]) if row["close_session"] else None,
        )
        for row in rows
    ]
    result = backtest(
        parse_prices(args.prices.read_bytes()).prices, sessions, requests,
        initial_value=args.initial_value, initial_c_percent=args.initial_c_percent,
        initial_unrestricted_used=args.initial_unrestricted_used,
    )
    return {
        "total_return": result.total_return,
        "balances": [asdict(row) for row in result.balances],
        "postings": [asdict(row) | {"posting_date": row.posting_date} for row in result.postings],
    }


def _ingest(args: argparse.Namespace) -> dict:
    if args.input:
        raw = args.input.read_bytes()
        source = args.source_url or args.input.name
        checksum = args.sha256
    else:
        source = OFFICIAL_CSV if args.official else MIRROR_CSV
        raw = download(source)
        checksum = args.sha256 if args.official else MIRROR_SHA256
    return archive_snapshot(raw, args.output, source=source, expected_sha256=checksum)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("ingest", help="Archive and normalize C/G prices")
    source = ingest.add_mutually_exclusive_group()
    source.add_argument("--input", type=Path, help="Path to a saved TSP CSV")
    source.add_argument("--official", action="store_true", help="Fetch the current TSP.gov CSV")
    ingest.add_argument("--source-url", help="Record the origin URL of a saved CSV")
    ingest.add_argument("--sha256", help="Require this SHA-256 for an official or local file")
    ingest.add_argument("--output", type=Path, required=True, help="New snapshot directory")
    replay = commands.add_parser("replay", help="Replay requests against an explicit session calendar")
    replay.add_argument("--prices", type=Path, required=True)
    replay.add_argument("--calendar", type=Path, required=True)
    replay.add_argument("--requests", type=Path)
    replay.add_argument("--initial-value", type=Decimal, default=Decimal("10000"))
    replay.add_argument("--initial-c-percent", type=int, default=100)
    replay.add_argument("--initial-unrestricted-used", type=int, default=0)
    args = parser.parse_args()

    if args.command == "ingest" and not args.input:
        if args.source_url or (args.sha256 and not args.official):
            parser.error("Use --source-url with --input and --sha256 with --input or --official")
    try:
        result = _ingest(args) if args.command == "ingest" else _replay(args)
    except (OSError, ValueError, InvalidOperation, csv.Error) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, indent=2, default=_encode))


if __name__ == "__main__":
    main()
