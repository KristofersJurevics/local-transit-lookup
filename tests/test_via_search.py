"""Listed-stop filtering agrees across Python, CLI and generated offline JavaScript."""

import json
import re
import shutil
import subprocess

import pytest
from local_transit_lookup.cli import main
from local_transit_lookup.loader import load_routes
from local_transit_lookup.search import search_departures
from local_transit_lookup.web_gen import build_static_site


@pytest.fixture
def route_dir(tmp_path):
    routes = []
    for name, stops, times in [
        ("Via", ["Alpha", "Kittur", "Omega"], ["08:00", "10:00"]),
        ("Direct", ["Alpha", "Omega"], ["09:00", "11:00"]),
        ("Alias", ["Alpha", "Hubballi", "Omega"], ["12:00"]),
        ("Cross", ["Alpha", "Kittur Cross", "Omega"], ["13:00"]),
    ]:
        routes.append({"id": name, "origin": "Alpha", "destination": "Omega", "operator": name + " Operator",
                       "service_type": "Test", "departures": times, "duration_min": 60, "fare_inr": 20,
                       "stops": stops})
    (tmp_path / "routes.json").write_text(json.dumps(routes))
    return tmp_path


@pytest.mark.parametrize("via,after,expected", [
    (None, None, ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00"]),
    (" kItTuR ", None, ["08:00", "10:00"]),
    ("Hubli", None, ["12:00"]),
    ("Kittur", "09:00", ["10:00"]),
    ("Kittur", "11:00", []),
    ("Unknown", None, []),
    ("  ", "09:00", ["09:00", "10:00", "11:00", "12:00", "13:00"]),
    ("Kittur Cross", None, ["13:00"]),
])
def test_via_filters_listed_stops(route_dir, via, after, expected):
    matches = search_departures(load_routes(route_dir), "Alpha", "Omega", after_time=after, via=via)
    assert [match.departure for match in matches] == expected


def test_cli_accepts_via_with_after_filter(route_dir, capsys):
    assert main(["--data-dir", str(route_dir), "search", "--from", "Alpha", "--to", "Omega",
                 "--via", "Kittur", "--after", "09:00"]) == 0
    output = capsys.readouterr().out
    assert "10:00" in output and "Via Operator" in output
    assert "Direct Operator" not in output and "08:00" not in output


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is optional for generated JavaScript regression")
def test_generated_page_executes_via_filter(route_dir, tmp_path):
    html = build_static_site(route_dir, tmp_path / "site").read_text()
    assert 'id="via"' in html
    script = re.search(r"<script>(.*?)</script>", html, re.DOTALL).group(1)
    runner = r"""
const vm = require('node:vm');
let input = '';
process.stdin.on('data', chunk => input += chunk);
process.stdin.on('end', () => {
  const payload = JSON.parse(input);
  const fields = {from: {value: 'Alpha'}, to: {value: 'Omega'}, after: {value: '09:00'}, via: {value: ''}, out: {innerHTML: ''}};
  const context = vm.createContext({document: {getElementById: id => fields[id]}});
  vm.runInContext(payload.script, context);
  const results = payload.vias.map(via => {
    fields.via.value = via;
    vm.runInContext('find()', context);
    return fields.out.innerHTML;
  });
  process.stdout.write(JSON.stringify(results));
});
"""
    vias = ["Kittur", " hubli ", "Unknown", "", "Kittur Cross"]
    result = subprocess.run([shutil.which("node"), "-e", runner], input=json.dumps({"script": script, "vias": vias}),
                            capture_output=True, text=True, timeout=10, check=True)
    outputs = json.loads(result.stdout)
    for via, output in zip(vias, outputs):
        matches = search_departures(load_routes(route_dir), "Alpha", "Omega", after_time="09:00", via=via)
        for operator in ["Via Operator", "Direct Operator", "Alias Operator", "Cross Operator"]:
            assert output.count(operator) == sum(match.operator == operator for match in matches)
        for match in matches:
            assert f"<strong>{match.departure}</strong>" in output
        assert ("No matching departures found." in output) == (not matches)
