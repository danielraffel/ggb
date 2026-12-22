"""Writes bikepath-floods.ics, when the Mill Valley-Sausalito path may flood in the next year, and beside it
bikepath.html, its share image, and bikepath-floods.json, which the notice on index.html reads.

Uses the same rules as the GGB Weather app (SharedPackage/.../Flood/FloodForecast.swift).
Change both together. Floods entirely in the dark are left out.

Usage: make_flood_calendar.py [output] [saved tides] [saved alerts] (the saved responses are for testing)
"""
import json
import math
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from flood_page import clock, next_flood, page
from share_image import draw

PACIFIC = ZoneInfo("America/Los_Angeles")
LIKELY, POSSIBLE, WET, FLOOD = 6.3, 5.9, 5.5, 6.1  # feet
DRAIN = timedelta(hours=1)
ALERT_FEET = 0.4  # Added to the tide during a flood alert
ALERT_URL = "https://api.weather.gov/alerts/active?point=37.8800,-122.5170"


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "GGBWeather"})  # weather.gov requires one
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def fetch_tides():
    now = datetime.now(timezone.utc)
    start, end = now - timedelta(days=60), now + timedelta(days=365)
    url = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?station=9414819&product=predictions"
           "&datum=MLLW&interval=hilo&units=english&time_zone=gmt&format=json"
           f"&begin_date={start:%Y%m%d}&end_date={end:%Y%m%d}")
    return get(url)


def alerts(data):
    """National Weather Service coastal flood alerts, as (name, start, end)."""
    found = []
    for p in (f["properties"] for f in data["features"]):
        start, end = p.get("onset") or p.get("effective"), p.get("ends") or p.get("expires")
        if p["event"] in ("Coastal Flood Advisory", "Coastal Flood Warning") and start and end:
            found.append((p["event"], datetime.fromisoformat(start), datetime.fromisoformat(end)))
    return found


def tides(data):
    return [(datetime.strptime(p["t"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc), float(p["v"]), p["type"].startswith("H"))
            for p in data["predictions"]]


def is_light(time):
    """Civil daylight at the path."""
    rad = math.pi / 180
    latitude, longitude = 37.88 * rad, -122.517
    n = time.timestamp() / 86400 - 10957.5
    g = (357.528 + 0.9856003 * n) * rad
    lam = (280.46 + 0.9856474 * n + 1.915 * math.sin(g) + 0.02 * math.sin(2 * g)) * rad
    tilt = 23.439 * rad
    ascension = math.atan2(math.cos(tilt) * math.sin(lam), math.cos(lam))
    declination = math.asin(math.sin(tilt) * math.sin(lam))
    hour = (280.46062 + 360.98564737 * n + longitude) * rad - ascension
    return math.asin(math.sin(latitude) * math.sin(declination)
                     + math.cos(latitude) * math.cos(declination) * math.cos(hour)) / rad >= -6


def crossing(level, peak, low):
    """When the tide passes a level between a high tide and its neighbouring low, on a cosine curve."""
    if low is None or low[2] or low[1] >= level or abs(low[0] - peak[0]) >= timedelta(hours=12):
        return None
    fraction = math.acos(1 - 2 * (peak[1] - level) / (peak[1] - low[1])) / math.pi
    return peak[0] + (low[0] - peak[0]) * fraction


def windows(rows, alerted=()):
    found = []
    for i, peak in enumerate(rows):
        alert = next((name for name, start, end in alerted if start <= peak[0] <= end), None)
        height = peak[1] + (ALERT_FEET if alert else 0)
        if not peak[2] or height < POSSIBLE:
            continue
        level = min(WET, peak[1] - 0.3)
        start = crossing(level, peak, rows[i - 1] if i else None) or peak[0] - timedelta(hours=2.5)
        end = (crossing(level, peak, rows[i + 1] if i + 1 < len(rows) else None) or peak[0] + timedelta(hours=2)) + DRAIN
        dark = not any(is_light(t) for t in (start, start + (end - start) / 2, end))
        found.append({"start": start, "end": end, "peak": peak[0], "height": peak[1], "likely": height >= LIKELY, "dark": dark, "alert": alert})
    return found


def half_hour(time):
    """To the nearest half hour, because the times are estimates."""
    return datetime.fromtimestamp(math.floor(time.timestamp() / 1800 + 0.5) * 1800, timezone.utc)


def fold(line):
    """Calendar files allow 75 bytes a line. Continuations start with a space."""
    out, current = [], ""
    for ch in line:
        if len((current + ch).encode()) > 74:
            out.append(current)
            current = " "
        current += ch
    return "\r\n".join(out + [current])


def event(w):
    word = "likely" if w["likely"] else "possible"
    high = f"{w['peak'].astimezone(PACIFIC):%I:%M %p}".lstrip("0")
    note = f"Highest around {high}, at a predicted {w['height']:.1f} ft. The path can flood from {FLOOD} ft.\\n\\n"
    if w["alert"]:
        note += f"A {w['alert']} covers this time, so the water may be higher than predicted.\\n\\n"
    note += "This is an estimate from tide predictions. Rain and wind can add water. Check conditions before you go."
    lines = ["BEGIN:VEVENT", f"UID:{w['peak']:%Y%m%dT%H%MZ}@bikepath-floods.ggb",
             "DTSTAMP:20261222T000000Z",  # Fixed, so the file only changes when a flood does
             f"DTSTART:{half_hour(w['start']):%Y%m%dT%H%M%SZ}", f"DTEND:{half_hour(w['end']):%Y%m%dT%H%M%SZ}",
             f"SUMMARY:Bike path flooding {word}", "LOCATION:Mill Valley-Sausalito Path",
             f"DESCRIPTION:{note.replace(',', chr(92) + ',')}", "TRANSP:TRANSPARENT", "END:VEVENT"]
    return "\r\n".join(fold(l) for l in lines)


def events_in(text):
    """The events in a calendar this script wrote, by the time of their high tide."""
    found = {}
    for block in re.findall(r"BEGIN:VEVENT.*?END:VEVENT", text, re.S):
        peak = re.search(r"UID:(\d{8}T\d{4}Z)@", block).group(1)
        found[datetime.strptime(peak, "%Y%m%dT%H%MZ").replace(tzinfo=timezone.utc)] = block
    return found


def calendar(found, before, now, oldest):
    events = {w["peak"]: event(w) for w in found if not w["dark"]}
    # Once the tide has peaked, keep what was forecast, so a flood doesn't change or vanish when its alert ends
    events.update({peak: block for peak, block in events_in(before).items() if oldest <= peak <= now})
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//GGB Weather//Bike Path Floods//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:Bike Path Floods", "X-APPLE-CALENDAR-COLOR:#B8440F",
             "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]
    return "\r\n".join(lines + [events[peak] for peak in sorted(events)] + ["END:VCALENDAR"]) + "\r\n"


def main(output="bikepath-floods.ics", saved_tides=None, saved_alerts=None):
    rows = tides(json.load(open(saved_tides)) if saved_tides else fetch_tides())
    alerted = alerts(json.load(open(saved_alerts)) if saved_alerts else get(ALERT_URL))
    found, now = windows(rows, alerted), datetime.now(timezone.utc)
    before = open(output, newline="").read() if os.path.exists(output) else ""
    text = calendar(found, before, now, rows[0][0])
    count = text.count("BEGIN:VEVENT")
    if count < 20:
        sys.exit(f"Only {count} floods in more than a year. Something is wrong, so the calendar was not changed.")
    coming = [w for w in found if not w["dark"] and w["end"] > now][:12]
    local = lambda t: t.astimezone(PACIFIC)
    web = page(rows, coming, found, alerted, now, local, half_hour)
    folder, first = os.path.dirname(output), next_flood(coming, local, half_hour)
    draw(os.path.join(folder, "bikepath-share.png"), rows=rows, local=local, clock=clock, **first)
    with open(output, "w", newline="") as f:
        f.write(text)
    with open(os.path.join(folder, "bikepath.html"), "w") as f:
        f.write(web)
    soon = [{"start": f"{half_hour(w['start']):%Y-%m-%dT%H:%MZ}", "end": f"{half_hour(w['end']):%Y-%m-%dT%H:%MZ}", "likely": w["likely"]}
            for w in coming]
    with open(os.path.join(folder, "bikepath-floods.json"), "w") as f:
        json.dump({"floods": soon}, f, indent=1)
    print(f"{count} floods written, {text.count('flooding likely')} likely, {sum(bool(w['alert']) and not w['dark'] for w in found)} during an alert")


if __name__ == "__main__":
    main(*sys.argv[1:])
