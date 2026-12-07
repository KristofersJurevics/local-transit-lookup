"""Tests for local-transit-lookup."""

from pathlib import Path

from local_transit_lookup.cli import main
from local_transit_lookup.loader import load_routes, validate_data_dir
from local_transit_lookup.search import search_departures
from local_transit_lookup.web_gen import build_static_site

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_load_both_json_and_csv_routes():
    routes = load_routes(DATA_DIR)
    ids = {r.id for r in routes}
    assert "BGM-HBL-01" in ids
    assert "HBL-DWD-01" in ids  # loaded from CSV
    assert validate_data_dir(DATA_DIR) == []


def test_search_with_aliases_after_time_and_midnight_rollover():
    routes = load_routes(DATA_DIR)

    # Alias normalization: Belgaum -> Belagavi, Hubli -> Hubballi
    matches = search_departures(routes, "Belgaum", "Hubli", after_time="11:00")
    assert [m.departure for m in matches] == ["11:00", "14:00", "17:00", "20:00"]

    # Midnight rollover for overnight Belagavi -> Bengaluru bus
    blr = search_departures(routes, "Belagavi", "Bangalore")
    assert blr[0].departure == "21:00"
    assert blr[0].arrival == "05:00 (+1d)"


def test_validator_catches_invalid_times_and_missing_fields(tmp_path: Path):
    (tmp_path / "bad.json").write_text(
        '[{"id": "BAD-1", "origin": "Belagavi", "destination": "", "operator": "NWKRTC", "departures": ["25:99"], "duration_min": -5}]',
        encoding="utf-8",
    )
    errors = validate_data_dir(tmp_path)
    assert any("origin, destination" in e for e in errors)
    assert any("duration_min" in e for e in errors)
    assert any("invalid departure time" in e for e in errors)


def test_build_web_and_cli_commands(tmp_path: Path, capsys):
    assert main(["--data-dir", str(DATA_DIR), "validate"]) == 0
    assert "OK:" in capsys.readouterr().out

    out_site = tmp_path / "site"
    assert main(["--data-dir", str(DATA_DIR), "build-web", "--out", str(out_site)]) == 0
    html = (out_site / "index.html").read_text(encoding="utf-8")
    assert "BGM-HBL-01" in html

    out_file = build_static_site(DATA_DIR, tmp_path / "site2")
    assert out_file.is_file()
