"""CLI entry point for local-transit-lookup."""

import argparse
from pathlib import Path
import sys

from .loader import load_routes, validate_data_dir
from .search import search_departures
from .web_gen import build_static_site


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="transit-lookup", description="Community bus timetable lookup.")
    parser.add_argument("--data-dir", default="data", help="Directory containing route JSON/CSV files.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search departures by origin, destination, and time.")
    p_search.add_argument("--from", dest="origin", required=True)
    p_search.add_argument("--to", dest="destination", required=True)
    p_search.add_argument("--via", help="Only routes listing this stop (city aliases supported).")
    p_search.add_argument("--after", help="Show departures at or after HH:MM (24-hour).")

    sub.add_parser("validate", help="Validate community JSON/CSV timetable files.")

    p_web = sub.add_parser("build-web", help="Generate offline static HTML search page.")
    p_web.add_argument("--out", default="dist-site")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    data_dir = Path(args.data_dir)

    if args.cmd == "validate":
        errors = validate_data_dir(data_dir)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        routes = load_routes(data_dir)
        print(f"OK: {len(routes)} valid route(s) in {data_dir}")
        return 0

    if args.cmd == "build-web":
        out = build_static_site(data_dir, Path(args.out))
        print(f"Built static timetable lookup -> {out}")
        return 0

    try:
        routes = load_routes(data_dir)
        matches = search_departures(routes, args.origin, args.destination, after_time=args.after, via=args.via)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if not matches:
        print(f"No departures found from {args.origin} to {args.destination}.")
        return 0

    print(f"{'Depart':<8} {'Arrive':<14} {'Operator':<16} {'Service':<18} {'Fare'}")
    print("-" * 66)
    for m in matches:
        print(f"{m.departure:<8} {m.arrival:<14} {m.operator:<16} {m.service_type:<18} INR {m.fare_inr:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
