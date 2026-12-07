"""City alias normalization and departure search."""

from dataclasses import dataclass

from .loader import Route, is_valid_hhmm

CITY_ALIASES = {
    "belgaum": "belagavi",
    "bgm": "belagavi",
    "hubli": "hubballi",
    "hbl": "hubballi",
    "dwd": "dharwad",
    "goa": "panaji",
    "panjim": "panaji",
    "bangalore": "bengaluru",
    "blr": "bengaluru",
}


@dataclass
class DepartureMatch:
    route_id: str
    origin: str
    destination: str
    operator: str
    service_type: str
    departure: str
    arrival: str
    duration_min: int
    fare_inr: float


def normalize_city(name: str) -> str:
    low = name.strip().lower()
    return CITY_ALIASES.get(low, low)


def _to_minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _add_minutes(hhmm: str, duration: int) -> str:
    total = _to_minutes(hhmm) + duration
    next_day = total >= 1440
    total %= 1440
    h, m = divmod(total, 60)
    suffix = " (+1d)" if next_day else ""
    return f"{h:02d}:{m:02d}{suffix}"


def search_departures(
    routes: list[Route],
    origin: str,
    destination: str,
    after_time: str | None = None,
    via: str | None = None,
) -> list[DepartureMatch]:
    """Find matching departures sorted chronologically."""
    want_from = normalize_city(origin)
    want_to = normalize_city(destination)
    want_via = normalize_city(via) if via else ""
    if not want_from or not want_to:
        raise ValueError("Both origin and destination are required.")

    cutoff_min: int | None = None
    if after_time is not None:
        if not is_valid_hhmm(after_time):
            raise ValueError(f"Invalid --after time '{after_time}'. Expected HH:MM (24-hour).")
        cutoff_min = _to_minutes(after_time)

    matches: list[DepartureMatch] = []
    for r in routes:
        if normalize_city(r.origin) != want_from or normalize_city(r.destination) != want_to:
            continue
        if want_via and not any(normalize_city(stop) == want_via for stop in r.stops):
            continue
        for dep in r.departures:
            if cutoff_min is not None and _to_minutes(dep) < cutoff_min:
                continue
            matches.append(
                DepartureMatch(
                    route_id=r.id,
                    origin=r.origin,
                    destination=r.destination,
                    operator=r.operator,
                    service_type=r.service_type,
                    departure=dep,
                    arrival=_add_minutes(dep, r.duration_min),
                    duration_min=r.duration_min,
                    fare_inr=r.fare_inr,
                )
            )

    matches.sort(key=lambda m: m.departure)
    return matches
