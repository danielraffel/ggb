"""Builds bikepath.html, a plain page of upcoming floods. make_flood_calendar.py calls it.

Everything is in the HTML itself, so search engines and agents can read it without running scripts.
"""
import json
import math
from datetime import datetime, timedelta
from html import escape

SITE = "https://www.generouscorp.com/ggb/"  # Its images are cached for hours, so the live photo comes from GitHub
DAYS = 7


def clock(t, exact=False):
    text = f"{t:%I:%M %p}".lstrip("0")
    return text if exact else text.replace(":00", "")


def span(start, end):
    a, b = clock(start), clock(end)
    return f"{a[:-3] if a[-2:] == b[-2:] else a}–{b}"


def date(t):
    return f"{t:%a, %b} {t.day}"


TOP, BOTTOM, HEIGHT = 34, 224, 264  # The chart's edges, in pixels


def scale(rows):
    """The lowest and highest feet the chart shows."""
    return min(-2, min(r[1] for r in rows)), max(7.2, max(r[1] for r in rows))


def level(feet, rows):
    low, high = scale(rows)
    return TOP + (high - feet) / (high - low) * (BOTTOM - TOP)


def chart(rows, found, first, local, half_hour, name, day_width):
    """The coming week's tide as one drawing. It scrolls sideways when it doesn't fit."""
    width, hourly = DAYS * day_width, day_width > 300
    noon = local(first).replace(hour=12, minute=0, second=0, microsecond=0)
    midnights = [(noon + timedelta(days=d)).replace(hour=0) for d in range(DAYS + 1)]
    start, seconds = midnights[0], midnights[-1].timestamp() - midnights[0].timestamp()
    low, high = scale(rows)
    x = lambda t: (t.timestamp() - start.timestamp()) / seconds * width
    y = lambda feet: level(feet, rows)
    upcoming = next((w for w in found if not w["dark"] and w["end"] > first), None)
    focus = x(upcoming["start"] + (upcoming["end"] - upcoming["start"]) / 2) if upcoming else x(first)
    out = [f'<svg id="{name}" viewBox="0 0 {width} {HEIGHT}" width="{width}" height="{HEIGHT}" role="img" aria-label="Predicted tide for the next {DAYS} days. The floods are listed below." '
           f'data-start="{start.timestamp():.0f}" data-seconds="{seconds:.0f}" data-low="{low}" data-high="{high}" data-focus="{focus:.0f}"{"" if hourly else " hidden"}>']
    for w in found:
        a, b = max(0, x(w["start"])), min(width, x(w["end"]))
        if b > a:
            kind = "likely" if w["likely"] else "possible"
            label = kind.title() + (f' {span(local(half_hour(w["start"])), local(half_hour(w["end"])))}' if hourly else "")
            out.append(f'<rect class="{kind}" x="{a:.0f}" y="0" width="{b - a:.0f}" height="{BOTTOM}"/>')
            if min(b, width) - a > (90 if hourly else 0) or 80 < (a + b) / 2 < width - 80:
                size = "" if hourly else ' style="font-size:11px"'
                out.append(f'<text class="{kind}"{size} x="{(a + b) / 2:.0f}" y="16">{label}</text>')
    for feet in (0, 3, 6):
        out.append(f'<line class="grid" x1="0" x2="{width}" y1="{y(feet):.1f}" y2="{y(feet):.1f}"/>')
    for a, b in zip(midnights, midnights[1:]):
        out.append(f'<line class="grid" x1="{x(a):.1f}" x2="{x(a):.1f}" y1="{TOP}" y2="{BOTTOM}"/>')
        if not hourly:
            out.append(f'<text x="{(x(a) + x(b)) / 2:.0f}" y="{BOTTOM + 22}">{a:%a} {a.day}</text>')
            continue
        out.append(f'<text class="day" x="{max(x(a), 38):.0f}" y="{BOTTOM + 22}">{date(a)}</text>')
        for hour in range(3, 24, 3):
            t = a.replace(hour=hour)
            out.append(f'<line class="grid hour" x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{TOP}" y2="{BOTTOM}"/><text x="{x(t):.0f}" y="{BOTTOM + 22}">{clock(t)}</text>')
    points = []
    for p, q in zip(rows, rows[1:]):
        for i in range(24):
            f = i / 24
            t = p[0] + (q[0] - p[0]) * f
            if -20 <= x(t) <= width + 20:
                points.append(f"{x(t):.1f},{y(p[1] + (q[1] - p[1]) * (1 - math.cos(math.pi * f)) / 2):.2f}")
    out.append(f'<polyline class="tide" points="{" ".join(points)}"/>')
    out.append(f'<line class="level" x1="0" x2="{width}" y1="{y(6.1):.1f}" y2="{y(6.1):.1f}"/><line class="now" y1="{TOP}" y2="{BOTTOM}" hidden/>'
               f'<g class="reading" hidden><line y1="{TOP}" y2="{BOTTOM}"/><circle r="5"/></g></svg>')
    return "".join(out)


def next_flood(coming, local, half_hour):
    """What the page and its share image say about the first flood."""
    w = coming[0]
    start, end = local(half_hour(w["start"])), local(half_hour(w["end"]))
    return {"kind": "likely" if w["likely"] else "possible", "day": date(start), "times": span(start, end),
            "tide": f"{w['height']:.1f} ft at {clock(local(w['peak']), exact=True)}", "start": start, "end": end, "peak": local(w["peak"])}


def page(rows, coming, found, alerted, now, local, half_hour):
    entries = []
    for w in coming:
        kind = "likely" if w["likely"] else "possible"
        start, end, peak = local(half_hour(w["start"])), local(half_hour(w["end"])), local(w["peak"])
        entries.append((date(start), kind, span(start, end), f"<span>{w['height']:.1f} ft</span> <span>at {clock(peak, exact=True)}</span>", start))
    first = next_flood(coming, local, half_hour)
    kind, day, times, tide = (first[k] for k in ("kind", "day", "times", "tide"))
    alert = next((a for a in alerted if a[2] > now), None)
    notice = f'<p class="alert"><strong>{escape(alert[0])}</strong> until {date(local(alert[2]))}, {clock(local(alert[2]))}. Water may run higher than predicted. This is a <a href="https://forecast.weather.gov/MapClick.php?lat=37.88&amp;lon=-122.517">National Weather Service alert</a> for the coast, not just the path.</p>' if alert else ""
    table = "\n".join(
        f'<tr><td><time datetime="{s:%Y-%m-%dT%H:%M%z}">{d}</time></td><td class="{k}">{k.title()} <span>{t}</span></td><td>{h}</td></tr>' for d, k, t, h, s in entries)
    about = "See when high tides may flood the Mill Valley–Sausalito bike path in Marin: next flood times, a week of tides, king tide dates and a live photo."
    share = f"Flooding {kind} {day}, {times}, with a predicted high tide of {tide}. See the week's tides and a live photo."
    image = f"{SITE}bikepath-share.png?v=2-{first['start']:%Y%m%d}{kind}"  # A new address, because apps remember share images
    data = {
        "@context": "https://schema.org", "@type": "Dataset", "name": "Sausalito bike path flood forecast", "alternateName": "Mill Valley–Sausalito Path flood forecast",
        "description": about, "url": SITE + "bikepath.html", "image": image, "isAccessibleForFree": True,
        "isBasedOn": "https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id=9414819",
        "variableMeasured": ["Predicted tide height", "Likelihood of path flooding"],
        "keywords": ["king tide", "tide forecast", "bike path flooding", "Sausalito", "Mill Valley", "Marin", "Bay Trail"],
        "creator": {"@type": "Organization", "name": "GGB Weather", "url": SITE},
        "spatialCoverage": {"@type": "Place", "name": "Mill Valley–Sausalito Path, Marin County, California",
                            "geo": {"@type": "GeoCoordinates", "latitude": 37.88, "longitude": -122.517}},
        "temporalCoverage": f"{local(now):%Y-%m-%d}/{local(now + timedelta(days=365)):%Y-%m}",
        "distribution": [{"@type": "DataDownload", "encodingFormat": "text/calendar", "contentUrl": SITE + "bikepath-floods.ics"},
                         {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "bikepath-floods.json"}],
    }
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sausalito Bike Path Flooding: Mill Valley–Sausalito Tides</title>
<meta name="description" content="{about}">
<link rel="canonical" href="{SITE}bikepath.html">
<link rel="alternate" type="text/calendar" title="Bike path floods" href="{SITE}bikepath-floods.ics">
<link rel="icon" type="image/png" href="apple-touch-icon.png?v=2">
<link rel="apple-touch-icon" href="apple-touch-icon.png?v=2">
<link rel="alternate" type="application/json" title="Next bike path floods" href="{SITE}bikepath-floods.json">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Golden Gate Bridge Weather">
<meta property="og:title" content="Sausalito Bike Path Flooding">
<meta property="og:description" content="{share}">
<meta property="og:url" content="{SITE}bikepath.html">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Flooding {kind} {day}, {times}, above a chart of the tide that day">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>
<style>
/* The same colors and night hours as index.html */
body {{ color-scheme: light; --bg: #f3f4f6; --card: #fff; --shadow: 0 4px 6px -1px rgba(0,0,0,.1), 0 2px 4px -1px rgba(0,0,0,.06); --text: #111; --quiet: #5f6368; --line: #d1d5db; --link: #2563eb; --tide: #0a8f9c; --likely: #9a380b; --possible: #6b5600; }}
body.night-mode {{ color-scheme: dark; --bg: #1a1a1a; --card: #2a2a2a; --shadow: 0 4px 6px -1px rgba(255,255,255,.1), 0 2px 4px -1px rgba(255,255,255,.06); --text: #f0f0f0; --quiet: #a8a8ad; --line: #4a4a4a; --link: #7ab0ff; --tide: #3cc4d1; --likely: #ffb185; --possible: #ecd06a; }}
body {{ font: 17px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); max-width: 720px; margin: 0 auto; padding: 24px 16px 48px; }}
h1 {{ font-size: min(1.6rem, 6.4vw); line-height: 1.2; margin: 0 0 16px; }}
h1 {{ margin-bottom: 8px; }} .where {{ margin-bottom: 16px; }}
h2 {{ font-size: 1.1rem; margin: 0 0 8px; }}
section {{ background: var(--card); box-shadow: var(--shadow); border-radius: 8px; padding: 16px; margin: 0 0 16px; }}
p {{ margin: 0 0 8px; }} section > :last-child {{ margin-bottom: 0; }}
a {{ color: var(--link); }}
.big {{ font-size: 1.5rem; font-weight: 700; }}
.likely {{ color: var(--likely); fill: var(--likely); }} .possible {{ color: var(--possible); fill: var(--possible); }}
.quiet {{ color: var(--quiet); font-size: .9rem; }}
img {{ display: block; width: 100%; height: auto; border-radius: 8px; margin-bottom: 16px; }}
.scroll {{ overflow-x: auto; }}
svg {{ display: block; }}
svg text {{ font-size: 13px; text-anchor: middle; }} svg text:not([class]) {{ fill: var(--quiet); }} svg .day {{ fill: var(--text); font-weight: 600; }}
.top {{ display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }} .top h2 {{ margin: 0; }} #reading {{ margin-left: auto; font-variant-numeric: tabular-nums; }}
.zoom {{ display: flex; }} .zoom[hidden] {{ display: none; }}
button {{ font: inherit; font-size: .85rem; padding: 4px 12px; border: 1px solid var(--line); background: none; color: var(--text); cursor: pointer; }}
button:first-child {{ border-radius: 8px 0 0 8px; }} button:last-child {{ border-radius: 0 8px 8px 0; border-left: 0; }} button[aria-pressed=true] {{ background: var(--line); }}
.plot {{ position: relative; padding-left: 34px; margin-bottom: 8px; }} .feet {{ position: absolute; left: 0; transform: translateY(-50%); font-size: 13px; color: var(--quiet); }}
svg[hidden] {{ display: none; }} .hour {{ stroke-dasharray: 3 3; }}
@media (max-width: 480px) {{ .top {{ flex-wrap: wrap; }} .zoom {{ margin-left: auto; }} #reading {{ order: 3; margin: 0; width: 100%; min-height: 1.4em; }} }}
svg rect {{ opacity: .18; }} .grid {{ stroke: var(--line); stroke-width: .7; }}
.tide {{ fill: none; stroke: var(--tide); stroke-width: 2.5; }} .level {{ stroke: var(--likely); stroke-dasharray: 5 4; }} .now {{ stroke: var(--text); }} .reading line {{ stroke: var(--quiet); }} .reading circle {{ fill: var(--tide); }}
table {{ width: 100%; border-collapse: collapse; font-size: .95rem; }}
th {{ text-align: left; font-weight: 400; color: var(--quiet); font-size: .85rem; }}
td:first-child, td span {{ white-space: nowrap; }}
td {{ padding: 8px 8px 8px 0; border-top: 1px solid var(--line); vertical-align: top; }} td:last-child, th:last-child {{ text-align: right; padding-right: 0; }}
input {{ width: 100%; box-sizing: border-box; font: inherit; font-size: .9rem; padding: 8px; border: 1px solid var(--line); border-radius: 8px; background: var(--bg); color: var(--text); }}
</style>
</head>
<body>
<script>const hour = new Date().getHours(); document.body.classList.toggle("night-mode", hour < 6 || hour >= 20)</script>
<script src="app-banner.js"></script>
<h1>Sausalito Bike Path Flooding</h1>
<p class="quiet where">The Mill Valley–Sausalito Path runs 2.3 miles along Richardson Bay, from Mike's Bikes in Sausalito north to E Blithedale Ave near Camino Alto in Mill Valley. <a href="https://maps.apple.com/directions?source=37.87323,-122.50657&amp;destination=37.90055,-122.52678&amp;mode=cycling">See it on a map</a></p>
<section>
<p class="quiet">Next possible flood</p>
<p class="big {kind}">Flooding {kind}</p>
<p><strong>{day}, {times}</strong></p>
<p class="quiet">Predicted high tide of {tide}. The path can flood from about 6.1 ft.</p>
{notice}
</section>
<a href="https://clubevexia.com/live-web-cams/"><img id="path-image" src="https://raw.githubusercontent.com/danielraffel/ggb/main/bikepath.screenshot.jpg" width="1280" height="720" alt="Latest photo of the parking lot and bike path by Club Evexia in Sausalito"></a>
<section>
<div class="top"><h2>Tides This Week</h2><span id="reading" class="quiet" aria-live="polite"></span>
<span class="zoom" hidden><button type="button" data-show="hours" aria-pressed="true">Hours</button><button type="button" data-show="week" aria-pressed="false">Week</button></span></div>
<div class="plot">{"".join(f'<span class="feet" style="top:{level(feet, rows):.0f}px">{feet} ft</span>' for feet in (0, 3, 6))}
<div class="scroll" tabindex="0" role="region" aria-label="Tide chart">{chart(rows, found, now, local, half_hour, "hours", 600)}{chart(rows, found, now, local, half_hour, "week", 92)}</div></div>
<p class="quiet">Shaded: the path may be flooded. Dashed line: 6.1 ft, about where flooding starts. Point at or tap the chart to read a time.</p>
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
<p><a href="app.html">Get the iPhone app</a>, with flood forecasts and widgets</p>
<p><a href="./">Golden Gate Bridge weather and best times to cross</a></p>
<script src="photo-night.js?v=2"></script>
<script>
const box = document.querySelector(".scroll"), charts = [...box.querySelectorAll("svg")], reading = document.getElementById("reading");
const shown = () => charts.find(c => !c.hasAttribute("hidden"));
const wide = c => c.viewBox.baseVal.width;
for (const c of charts) {{ // Marks the current time
  const x = (Date.now() / 1000 - c.dataset.start) / c.dataset.seconds * wide(c), now = c.querySelector(".now");
  if (x > 0 && x < wide(c)) {{ now.setAttribute("x1", x); now.setAttribute("x2", x); now.removeAttribute("hidden"); }}
}}
box.scrollLeft = shown().dataset.focus - box.clientWidth / 2; // Opens on the next flood

document.querySelector(".zoom").hidden = false;
for (const button of document.querySelectorAll(".zoom button")) button.onclick = () => {{
  const from = shown(), to = document.getElementById(button.dataset.show);
  if (from === to) return;
  clear();
  const middle = (box.scrollLeft + box.clientWidth / 2) / wide(from);
  from.setAttribute("hidden", ""); to.removeAttribute("hidden");
  box.scrollLeft = middle * wide(to) - box.clientWidth / 2;
  for (const b of document.querySelectorAll(".zoom button")) b.setAttribute("aria-pressed", b === button);
}};

function clear() {{ reading.textContent = ""; for (const c of charts) c.querySelector(".reading").setAttribute("hidden", ""); }}
function read(event) {{
  const c = shown(), x = event.clientX - c.getBoundingClientRect().left;
  if (x < 0 || x > wide(c)) return clear();
  const points = [...c.querySelector(".tide").points], i = Math.max(1, points.findIndex(p => p.x >= x)), a = points[i - 1], b = points[i];
  const y = a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x), low = +c.dataset.low, high = +c.dataset.high;
  const feet = high - (y - {TOP}) / {BOTTOM - TOP} * (high - low), mark = c.querySelector(".reading");
  mark.setAttribute("transform", `translate(${{x}} 0)`); mark.querySelector("circle").setAttribute("cy", y); mark.removeAttribute("hidden");
  const time = new Date((+c.dataset.start + x / wide(c) * c.dataset.seconds) * 1000)
    .toLocaleString("en-US", {{ timeZone: "America/Los_Angeles", weekday: "short", hour: "numeric", minute: "2-digit" }});
  reading.textContent = `${{time.replace(",", "")}}, ${{feet.toFixed(1)}} ft`;
}}
box.addEventListener("pointermove", e => {{ if (e.pointerType === "mouse") read(e); }});
box.addEventListener("pointerleave", e => {{ if (e.pointerType === "mouse") clear(); }});
box.addEventListener("click", read);
</script>
</body>
</html>
"""
