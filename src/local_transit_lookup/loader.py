"""Community-editable JSON and CSV timetable loaders and validator."""

import csv
from dataclasses import dataclass, field
import json
from pathlib import Path
import re

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

DAYS_OF_WEEK = ("daily", "weekdays", "weekends")


@dataclass
class Route:
    id: str
    origin: str
    destination: str
    operator: str
    service_type: str
    departures: list[str]
    duration_min: int
    fare_inr: float = 0.0
    stops: list[str] = field(default_factory=list)
    verified_on: str = ""
    days_of_week: str = "daily"


def is_valid_hhmm(value: str) -> bool:
    return bool(_TIME_RE.match(value.strip()))


def _route_from_dict(raw: dict) -> Route:
    return Route(
        id=str(raw.get("id", "")).strip(),
        origin=str(raw.get("origin", "")).strip(),
        destination=str(raw.get("destination", "")).strip(),
        operator=str(raw.get("operator", "")).strip(),
        service_type=str(raw.get("service_type", "")).strip(),
        departures=[str(d).strip() for d in raw.get("departures", []) if str(d).strip()],
        duration_min=int(raw.get("duration_min") or 0),
        fare_inr=float(raw.get("fare_inr") or 0),
        stops=[str(s).strip() for s in raw.get("stops", []) if str(s).strip()],
        verified_on=str(raw.get("verified_on", "")).strip(),
        days_of_week=str(raw.get("days_of_week") or "daily").strip().lower(),
    )


def load_routes(data_dir: Path) -> list[Route]:
    """Load all *.json and *.csv route timetables from data_dir."""
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    routes: list[Route] = []
    for json_file in sorted(data_dir.glob("*.json")):
        raw_list = json.loads(json_file.read_text(encoding="utf-8"))
        if not isinstance(raw_list, list):
            raise ValueError(f"{json_file.name}: top-level JSON must be an array of routes.")
        routes.extend(_route_from_dict(item) for item in raw_list)

    for csv_file in sorted(data_dir.glob("*.csv")):
        with csv_file.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                deps = [d.strip() for d in (row.get("departures") or "").split(";") if d.strip()]
                stops = [s.strip() for s in (row.get("stops") or "").split(";") if s.strip()]
                routes.append(
                    Route(
                        id=(row.get("id") or "").strip(),
                        origin=(row.get("origin") or "").strip(),
                        destination=(row.get("destination") or "").strip(),
                        operator=(row.get("operator") or "").strip(),
                        service_type=(row.get("service_type") or "").strip(),
                        departures=deps,
                        duration_min=int(row.get("duration_min") or 0),
                        fare_inr=float(row.get("fare_inr") or 0),
                        stops=stops,
                        verified_on=(row.get("verified_on") or "").strip(),
                        days_of_week=(row.get("days_of_week") or "daily").strip().lower(),
                    )
                )
    return routes


def validate_data_dir(data_dir: Path) -> list[str]:
    """Validate community timetable files and return a list of human-readable issues."""
    errors: list[str] = []
    try:
        routes = load_routes(data_dir)
    except Exception as exc:
        return [str(exc)]

    if not routes:
        return ["No routes found in data directory."]

    seen_ids: set[str] = set()
    for idx, r in enumerate(routes, start=1):
        label = r.id or f"route #{idx}"
        if not r.id:
            errors.append(f"{label}: missing route 'id'.")
        elif r.id in seen_ids:
            errors.append(f"{label}: duplicate route id.")
        seen_ids.add(r.id)

        if not r.origin or not r.destination or not r.operator:
            errors.append(f"{label}: origin, destination, and operator are required.")
        if r.duration_min <= 0:
            errors.append(f"{label}: duration_min must be > 0.")
        if not r.departures:
            errors.append(f"{label}: must specify at least one departure time.")
        for dep in r.departures:
            if not is_valid_hhmm(dep):
                errors.append(f"{label}: invalid departure time '{dep}' (expected HH:MM 24h).")
        if r.days_of_week not in DAYS_OF_WEEK:
            errors.append(
                f"{label}: invalid days_of_week '{r.days_of_week}' "
                f"(expected one of: {', '.join(DAYS_OF_WEEK)})."
            )

    return errors
