# local-transit-lookup

Community-maintained bus timetable lookup for Belagavi and nearby cities — zero scraping, easy JSON/CSV contributions, CLI + offline static web page.

## Features

- Loads community-maintained `.json` and `.csv` timetable files from `data/` (no scraping).
- City alias support (`Belgaum` → `Belagavi`, `Hubli` → `Hubballi`, `Goa` → `Panaji`, `Bangalore` → `Bengaluru`).
- Filter departures by `--after HH:MM` with automatic arrival calculation (including `+1d` overnight routes).
- Per-route operating days via `days_of_week` (`daily`, `weekdays`, `weekends`).
- Built-in timetable validator (`transit-lookup validate`) for PR checks.
- Generates an offline static HTML search page (`transit-lookup build-web`).

![local-transit-lookup demo](docs/demo.svg)

## Install

```bash
cd projects/local-transit-lookup
python -m venv .venv
# On Windows: .venv\Scripts\activate
# On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```bash
transit-lookup search --from Belgaum --to Hubli --after 09:00
transit-lookup search --from Belgaum --to Hubli --via Kittur --after 09:00
transit-lookup validate
transit-lookup build-web --out dist-site
```

`--via` keeps routes that list the requested stop. It uses the same case-insensitive city aliases as the endpoints and matches complete stop names, so `Kittur` does not match `Kittur Cross`. The offline page has the same optional Via field; leaving it blank keeps all otherwise matching routes.

Sample output:

```text
Depart   Arrive         Operator         Service            Fare
------------------------------------------------------------------
09:00    10:45          NWKRTC           Non-Stop Express   INR 135
11:00    12:45          NWKRTC           Non-Stop Express   INR 135
...
```

## How to Add a Route (Data Format)

Contributors can add routes either in a `.json` file (`data/belagavi_routes.json`) or a `.csv` file (`data/nearby_routes.csv`), then run `transit-lookup validate`:

**JSON entry:**
```json
{
  "id": "BGM-SVD-01",
  "origin": "Belagavi",
  "destination": "Saundatti",
  "operator": "NWKRTC",
  "service_type": "Ordinary",
  "departures": ["07:00", "10:30", "15:00"],
  "duration_min": 110,
  "fare_inr": 85,
  "stops": ["Belagavi CBT", "Nesargi", "Saundatti"],
  "verified_on": "2026-12-06",
  "days_of_week": "daily"
}
```

`days_of_week` accepts `daily` (default), `weekdays`, or `weekends`.

**CSV columns:** `id,origin,destination,operator,service_type,departures,duration_min,fare_inr,stops,verified_on,days_of_week` (use `;` between multiple departure times or stops).

## Running tests

```bash
pytest -q
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and commit guidelines.

### Good first issues

1. Add verified local routes (e.g., Belagavi ↔ Bagalkot, Belagavi ↔ Karwar, Belagavi ↔ Vijayapura) to `data/belagavi_routes.json`.
2. Add intermediate stop search (`--via Kittur`) in `search.py` and the static web page.

## Roadmap

- [ ] Community PR GitHub Action running `transit-lookup validate` automatically
- [ ] Optional GTFS export for interoperability with transit apps
- [ ] Reverse-route helper (`--bidirectional`)
