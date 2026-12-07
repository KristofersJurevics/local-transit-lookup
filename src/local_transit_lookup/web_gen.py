"""Generate an offline static HTML timetable lookup page from data files."""

from dataclasses import asdict
import json
from pathlib import Path

from .loader import load_routes
from .search import CITY_ALIASES


def build_static_site(data_dir: Path, out_dir: Path) -> Path:
    routes = load_routes(data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps([asdict(r) for r in routes])
    aliases = json.dumps(CITY_ALIASES)

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Belagavi &amp; Nearby Transit Lookup</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 820px; margin: 1.5rem auto; padding: 0 1rem; background: #f8fafc; color: #0f172a; }}
  .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1rem; margin-bottom: 1rem; }}
  .row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 0.6rem; }}
  input, button {{ padding: 0.55rem; border: 1px solid #cbd5e1; border-radius: 8px; font: inherit; }}
  button {{ background: #1d4ed8; color: #fff; border: 0; font-weight: 600; cursor: pointer; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
  th, td {{ padding: 0.5rem 0.4rem; border-bottom: 1px solid #e2e8f0; text-align: left; }}
</style>
</head>
<body>
  <h1>Belagavi &amp; Nearby Bus Timetable</h1>
  <p style="color:#475569;">Community-maintained timetable data (offline-ready, zero scraping).</p>
  <div class="card">
    <div class="row">
      <input id="from" placeholder="From (e.g. Belagavi)" value="Belagavi" />
      <input id="to" placeholder="To (e.g. Hubballi)" value="Hubballi" />
      <input id="via" placeholder="Via (optional, e.g. Kittur)" />
      <input id="after" type="time" value="07:00" />
      <button onclick="find()">Search</button>
    </div>
  </div>
  <div class="card">
    <table>
      <thead><tr><th>Depart</th><th>Arrive</th><th>Operator</th><th>Service</th><th>Fare</th></tr></thead>
      <tbody id="out"></tbody>
    </table>
  </div>
<script>
const ROUTES = {payload};
const ALIASES = {aliases};
const norm = s => {{ const k = s.trim().toLowerCase(); return ALIASES[k] || k; }};
function addMin(hhmm, mins) {{
  const [h, m] = hhmm.split(":").map(Number);
  const tot = h * 60 + m + mins;
  const hh = String(Math.floor((tot % 1440) / 60)).padStart(2, "0");
  const mm = String(tot % 60).padStart(2, "0");
  return hh + ":" + mm + (tot >= 1440 ? " (+1d)" : "");
}}
function find() {{
  const o = norm(document.getElementById("from").value);
  const d = norm(document.getElementById("to").value);
  const via = norm(document.getElementById("via").value);
  const after = document.getElementById("after").value || "00:00";
  const rows = [];
  for (const r of ROUTES) {{
    if (norm(r.origin) !== o || norm(r.destination) !== d) continue;
    if (via && !r.stops.some(stop => norm(stop) === via)) continue;
    for (const dep of r.departures) {{
      if (dep >= after) rows.push({{ dep, arr: addMin(dep, r.duration_min), op: r.operator, svc: r.service_type, fare: r.fare_inr }});
    }}
  }}
  rows.sort((a, b) => a.dep.localeCompare(b.dep));
  document.getElementById("out").innerHTML = rows.map(x =>
    `<tr><td><strong>${{x.dep}}</strong></td><td>${{x.arr}}</td><td>${{x.op}}</td><td>${{x.svc}}</td><td>₹${{x.fare}}</td></tr>`
  ).join("") || "<tr><td colspan='5'>No matching departures found.</td></tr>";
}}
find();
</script>
</body>
</html>
"""
    out_file = out_dir / "index.html"
    out_file.write_text(html, encoding="utf-8")
    return out_file
