"""Builds bikepath.html, a plain page of upcoming floods. make_flood_calendar.py calls it.

Everything is in the HTML itself, so search engines and agents can read it without running scripts.
"""
import json
import math
from datetime import datetime, timedelta
from html import escape

SITE = "https://www.generouscorp.com/ggb/"
DAYS = 7


def clock(t, exact=False):
    text = f"{t:%I:%M %p}".lstrip("0")
    return text if exact else text.replace(":00", "")


def span(start, end):
    a, b = clock(start), clock(end)
    return f"{a[:-3] if a[-2:] == b[-2:] else a}–{b}"


def date(t):
    return f"{t:%a, %b} {t.day}"


def chart(rows, found, first, local):
    """The coming week's tide as one drawing. Wide, so it scrolls sideways on a phone."""
    width, height, top, bottom = 1400, 260, 34, 224
    midnights = [local(first + timedelta(hours=12) + timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0) for d in range(DAYS + 1)]
    start, seconds = midnights[0], (midnights[-1] - midnights[0]).total_seconds()
    high, low = max(7.2, max(r[1] for r in rows)), min(-2, min(r[1] for r in rows))
    x = lambda t: (t.timestamp() - start.timestamp()) / seconds * width
    y = lambda feet: top + (high - feet) / (high - low) * (bottom - top)
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Predicted tide for the next {DAYS} days. The floods are listed below." '
           f'data-start="{start.timestamp():.0f}" data-seconds="{seconds:.0f}">']
    for w in found:
        a, b = max(0, x(w["start"])), min(width, x(w["end"]))
        if b > a:
            kind = "likely" if w["likely"] else "possible"
            out.append(f'<rect class="{kind}" x="{a:.0f}" y="0" width="{b - a:.0f}" height="{bottom}"/>'
                       + (f'<text class="{kind}" x="{(a + b) / 2:.0f}" y="16">{kind.title()}</text>' if b - a > 36 else ""))
    for feet in (0, 3, 6):
        out.append(f'<line class="grid" x1="0" x2="{width}" y1="{y(feet):.1f}" y2="{y(feet):.1f}"/><text class="feet" x="{4}" y="{y(feet) - 4:.1f}">{feet} ft</text>')
    for a, b in zip(midnights, midnights[1:]):
        out.append(f'<line class="grid" x1="{x(a):.1f}" x2="{x(a):.1f}" y1="{top}" y2="{bottom}"/>'
                   f'<text x="{(x(a) + x(b)) / 2:.0f}" y="{bottom + 22}">{date(a)}</text>')
    points = []
    for p, q in zip(rows, rows[1:]):
        for i in range(12):
            f = i / 12
            t = p[0] + (q[0] - p[0]) * f
            if -10 <= x(t) <= width + 10:
                points.append(f"{x(t):.0f},{y(p[1] + (q[1] - p[1]) * (1 - math.cos(math.pi * f)) / 2):.1f}")
    out.append(f'<polyline class="tide" points="{" ".join(points)}"/>')
    out.append(f'<line class="level" x1="0" x2="{width}" y1="{y(6.1):.1f}" y2="{y(6.1):.1f}"/><line id="now" y1="{top}" y2="{bottom}" hidden/></svg>')
    return "".join(out)


def page(rows, found, alerted, now, local, half_hour):
    coming = [w for w in found if not w["dark"] and w["end"] > now][:12]
    entries = []
    for w in coming:
        kind = "likely" if w["likely"] else "possible"
        start, end, peak = local(half_hour(w["start"])), local(half_hour(w["end"])), local(w["peak"])
        entries.append((date(start), kind, span(start, end), f"{w['height']:.1f} ft at {clock(peak, exact=True)}", start, end))
    day, kind, times, tide, _, _ = entries[0]
    alert = next((a for a in alerted if a[2] > now), None)
    notice = f'<p class="alert"><strong>{escape(alert[0])}</strong> until {date(local(alert[2]))}, {clock(local(alert[2]))}. Water may run higher than predicted.</p>' if alert else ""
    table = "\n".join(
        f'<tr><td><time datetime="{s:%Y-%m-%dT%H:%M%z}">{d}</time></td><td class="{k}">{k.title()} {t}</td><td>{h}</td></tr>' for d, k, t, h, s, _ in entries)
    about = "When the Mill Valley–Sausalito bike path (Bay Trail) in Marin may flood at high tide, with a week of tides, the next flood times and a live photo."
    data = {
        "@context": "https://schema.org", "@type": "Dataset", "name": "Mill Valley–Sausalito bike path flood forecast",
        "description": about, "url": SITE + "bikepath.html", "isAccessibleForFree": True,
        "keywords": ["king tide", "tide forecast", "bike path flooding", "Sausalito", "Mill Valley", "Marin", "Bay Trail"],
        "creator": {"@type": "Organization", "name": "GGB Weather", "url": SITE},
        "spatialCoverage": {"@type": "Place", "name": "Mill Valley–Sausalito Path, Marin County, California",
                            "geo": {"@type": "GeoCoordinates", "latitude": 37.88, "longitude": -122.517}},
        "temporalCoverage": f"{local(now):%Y-%m-%d}/{local(now + timedelta(days=365)):%Y-%m}",
        "distribution": [{"@type": "DataDownload", "encodingFormat": "text/calendar", "contentUrl": SITE + "bikepath-floods.ics"}],
    }
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mill Valley–Sausalito Bike Path Flooding: Tides and Next Floods</title>
<meta name="description" content="{about}">
<link rel="canonical" href="{SITE}bikepath.html">
<link rel="alternate" type="text/calendar" title="Bike path floods" href="{SITE}bikepath-floods.ics">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta property="og:title" content="Mill Valley–Sausalito Bike Path Flooding">
<meta property="og:description" content="{about}">
<meta property="og:url" content="{SITE}bikepath.html">
<meta property="og:image" content="{SITE}bikepath.screenshot.jpg">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>
<style>
:root {{ color-scheme: light dark; --bg: #fff; --card: #f2f2f7; --text: #111; --quiet: #63636b; --line: #c9c9d0; --link: #0066cc; --tide: #0a9aa8; --likely: #b8440f; --possible: #7a6200; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #111; --card: #1f1f23; --text: #f3f3f5; --quiet: #a5a5ad; --line: #45454c; --link: #6cb2ff; --tide: #3cc4d1; --likely: #ff9a5c; --possible: #e0c14a; }} }}
body {{ font: 17px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); max-width: 720px; margin: 0 auto; padding: 24px 16px 48px; }}
h1 {{ font-size: 1.6rem; line-height: 1.2; margin: 0 0 16px; }}
h2 {{ font-size: 1.1rem; margin: 0 0 8px; }}
section {{ background: var(--card); border-radius: 12px; padding: 16px; margin: 0 0 16px; }}
p {{ margin: 0 0 8px; }} section > :last-child {{ margin-bottom: 0; }}
a {{ color: var(--link); }}
.big {{ font-size: 1.5rem; font-weight: 700; }}
.likely {{ color: var(--likely); fill: var(--likely); }} .possible {{ color: var(--possible); fill: var(--possible); }}
.quiet {{ color: var(--quiet); font-size: .9rem; }}
img {{ display: block; width: 100%; height: auto; border-radius: 12px; margin-bottom: 16px; }}
.scroll {{ overflow-x: auto; }}
svg {{ display: block; }}
svg text {{ font-size: 13px; text-anchor: middle; }} svg text:not([class]), svg .feet {{ fill: var(--quiet); }} svg .feet {{ text-anchor: start; }}
svg rect {{ opacity: .18; }} .grid {{ stroke: var(--line); stroke-width: .7; }}
.tide {{ fill: none; stroke: var(--tide); stroke-width: 2.5; }} .level {{ stroke: var(--likely); stroke-dasharray: 5 4; }} #now {{ stroke: var(--text); }}
table {{ width: 100%; border-collapse: collapse; font-size: .95rem; }}
th {{ text-align: left; font-weight: 400; color: var(--quiet); font-size: .85rem; }}
td {{ padding: 8px 8px 8px 0; border-top: 1px solid var(--line); vertical-align: top; }} td:last-child, th:last-child {{ text-align: right; padding-right: 0; }}
input {{ width: 100%; box-sizing: border-box; font: inherit; font-size: .9rem; padding: 8px; border: 1px solid var(--line); border-radius: 8px; background: var(--bg); color: var(--text); }}
</style>
</head>
<body>
<h1>Mill Valley–Sausalito Bike Path Flooding</h1>
<section>
<p class="quiet">Next possible flood</p>
<p class="big {kind}">Flooding {kind}</p>
<p><strong>{day}, {times}</strong></p>
<p class="quiet">Predicted high tide of {tide}. The path can flood from about 6.1 ft.</p>
{notice}
</section>
<a href="https://clubevexia.com/live-web-cams/"><img src="bikepath.screenshot.jpg" width="1280" height="720" alt="Latest photo of the parking lot and bike path by Club Evexia in Sausalito"></a>
<section>
<h2>Tides This Week</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Tide chart">{chart(rows, found, now, local)}</div>
<p class="quiet">Shaded: the path may be flooded. Dashed line: 6.1 ft, about where flooding starts.</p>
</section>
<section>
<h2>Coming Up</h2>
<table>
<thead><tr><th>Day</th><th>Path may be flooded</th><th>High tide</th></tr></thead>
<tbody>
{table}
</tbody>
</table>
</section>
<section>
<h2>Add to Your Calendar</h2>
<p><a href="webcal://www.generouscorp.com/ggb/bikepath-floods.ics">Add to Apple Calendar</a></p>
<p>For Google Calendar, use a computer: click + next to Other calendars, choose From URL and paste this link.</p>
<input readonly value="{SITE}bikepath-floods.ics" aria-label="Calendar link" onfocus="this.select()">
</section>
<p class="quiet">These are estimates, updated every hour from <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id=9414819">NOAA tide predictions for Sausalito</a> and National Weather Service flood alerts. Rain and wind can add water, so check conditions before you go. Floods at night aren't listed. The flood level is based on <a href="https://mv-sausalito-bike-flood-forecast.bandoro.dev/">Justin Bandoro's forecast</a>, which can also email you.</p>
<p><a href="./">Golden Gate Bridge weather and best times to cross</a></p>
<script>
// Marks the current time on the chart and scrolls to it
const svg = document.querySelector("svg"), line = document.getElementById("now");
const x = (Date.now() / 1000 - svg.dataset.start) / svg.dataset.seconds * svg.viewBox.baseVal.width;
if (x > 0 && x < svg.viewBox.baseVal.width) {{
  line.setAttribute("x1", x); line.setAttribute("x2", x); line.removeAttribute("hidden");
  svg.parentElement.scrollLeft = x - 40;
}}
</script>
</body>
</html>
"""
