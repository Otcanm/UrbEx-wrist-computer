"""Site journal and site report export for the Urbex Wrist Computer (menu letter "J").

Site journal
    Pick a site name when you start a trip (from the sites you have used before, from
    ~/urbex_data/journal/sites.txt, or spelled on the matrix). Everything the wrist writes while the
    trip runs is filed under that site: markers, voice notes, typed notes, photos, videos, breadcrumbs,
    sensor readings, module readings, tripwire and safety events, and alert reports. Filing is by time:
    the trip keeps its start and end, so nothing else in the program had to change how it writes files,
    and a reboot in the middle of a trip keeps the trip running.

Site report
    One offline HTML page per trip, in ~/urbex_data/reports/<date>_<time>_<site>/index.html, with the
    trail map (dead reckoning from steps + compass), the timeline, notes, voice notes you can play,
    photos and sensor graphs. Photos and voice notes are hard-linked into the report folder (no extra
    space on the SD card), so the folder can be copied to a USB stick as it is. ~/urbex_data/reports/
    index.html lists every trip, grouped by site. Ending a trip writes its report; RIGHT in the J view
    writes one for the trip so far. On the Pi's desktop (monitor plugged in), open the page in the
    browser, or run:  python3 urbex_wrist_computer_v10_6.py --report --open

This file has no hardware code of its own: the main program hands it the SenseHat object.
Run `python3 site_journal.py --help` for the command line.
"""
import colorsys
import csv
import datetime
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time

STEP_LENGTH_M = 0.75              # Same step length the main program uses for distance
TRIP_COUNT_REFRESH_SECONDS = 10.0  # How often the J view recounts what is filed under the running trip
END_CONFIRM_SECONDS = 3.0         # LEFT, then LEFT again within this long, ends the trip
SITE_NAME_MAX = 24
ENTRY_DONE = "DONE"
ENTRY_CHARS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -") + [ENTRY_DONE]
NEW_SITE = "+"

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
MAGENTA = (255, 0, 255)
CYAN = (0, 255, 255)
GOLD = (255, 215, 0)
DIM_GREEN = (0, 90, 30)


# =============================================================================
# Small helpers
# =============================================================================
def stamp_of(ts):
    return datetime.datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def parse_stamp(text):
    """ISO timestamp as written by the wrist (local time) -> epoch seconds, or None."""
    if not text:
        return None
    try:
        return datetime.datetime.fromisoformat(str(text).strip()).timestamp()
    except ValueError:
        return None


def _file_stamp(name, pattern):
    """urbex_20261212_034501.jpg style names -> epoch seconds, or None."""
    match = re.search(pattern, name)
    if not match:
        return None
    try:
        return datetime.datetime.strptime(match.group(1) + match.group(2), "%Y%m%d%H%M%S").timestamp()
    except ValueError:
        return None


def slug(name):
    text = re.sub(r"[^A-Za-z0-9]+", "-", name or "").strip("-").lower()
    return text[:40] or "site"


def clean_site_name(name):
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    return name[:60]


def site_colour(name):
    """A stable bright colour for each site, so the J view looks the same for the same site."""
    total = sum((i + 1) * ord(c) for i, c in enumerate((name or "").lower()))
    r, g, b = colorsys.hsv_to_rgb((total % 360) / 360.0, 0.85, 1.0)
    return (int(r * 255), int(g * 255), int(b * 255))


def _float(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def read_csv(path):
    """Rows of a wrist CSV as dicts with an extra '_ts' (epoch seconds). Missing file = []."""
    rows = []
    try:
        with open(path, newline="") as file:
            for row in csv.DictReader(file):
                ts = parse_stamp(row.get("Timestamp"))
                if ts is not None:
                    row["_ts"] = ts
                    rows.append(row)
    except (OSError, csv.Error, UnicodeDecodeError):
        pass
    return rows


def _write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as file:
        file.write(text)
    os.replace(tmp, path)


def _duration_text(seconds):
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    return "{} h {:02d} min".format(hours, rest // 60) if hours else "{} min".format(rest // 60)


# =============================================================================
# The journal: trips and site names
# =============================================================================
class SiteJournal:
    """Trips (site name + start + end) kept in ~/urbex_data/journal/trips.json."""

    def __init__(self, data_dir):
        self.data_dir = data_dir
        self.dir = os.path.join(data_dir, "journal")
        self.trips_file = os.path.join(self.dir, "trips.json")
        self.sites_file = os.path.join(self.dir, "sites.txt")
        self.log_file = os.path.join(self.dir, "journal.csv")
        self.lock = threading.Lock()
        self.error = None
        self.trips = self._load()

    # ---- storage ----------------------------------------------------------
    def _load(self):
        try:
            with open(self.trips_file) as file:
                data = json.load(file)
            trips = [t for t in data.get("trips", []) if t.get("site") and t.get("start_ts") is not None]
            return sorted(trips, key=lambda t: t["start_ts"])
        except (OSError, ValueError, AttributeError):
            return []

    def _save(self):
        try:
            os.makedirs(self.dir, exist_ok=True)
            _write_atomic(self.trips_file, json.dumps({"trips": self.trips}, indent=1))
            self.error = None
        except OSError as exc:
            self.error = "journal save failed: {}".format(exc)

    def _log(self, event, trip):
        try:
            os.makedirs(self.dir, exist_ok=True)
            new_file = not os.path.exists(self.log_file)
            with open(self.log_file, "a", newline="") as file:
                writer = csv.writer(file)
                if new_file:
                    writer.writerow(["Timestamp", "Event", "Trip", "Site"])
                writer.writerow([stamp_of(time.time()), event, trip["id"], trip["site"]])
        except OSError:
            pass

    # ---- site names -------------------------------------------------------
    def listed_sites(self):
        """Names from sites.txt (one per line; # starts a comment). Edit it on the Pi's desktop."""
        names = []
        try:
            with open(self.sites_file) as file:
                for line in file:
                    name = clean_site_name(line.split("#", 1)[0])
                    if name:
                        names.append(name)
        except (OSError, UnicodeDecodeError):
            pass
        return names

    def remember_site(self, name):
        name = clean_site_name(name)
        if not name or name.lower() in (n.lower() for n in self.listed_sites()):
            return
        try:
            os.makedirs(self.dir, exist_ok=True)
            new_file = not os.path.exists(self.sites_file)
            with open(self.sites_file, "a") as file:
                if new_file:
                    file.write("# Site names for the wrist's J view, one per line. Edit freely.\n")
                file.write(name + "\n")
        except OSError:
            pass

    def sites(self):
        """Most recently visited first, then the rest of sites.txt; no duplicates (case ignored)."""
        out, seen = [], set()
        for name in [t["site"] for t in reversed(self.trips)] + self.listed_sites():
            if name.lower() not in seen:
                seen.add(name.lower())
                out.append(name)
        return out

    # ---- trips ------------------------------------------------------------
    @property
    def current(self):
        with self.lock:
            if self.trips and self.trips[-1].get("end_ts") is None:
                return self.trips[-1]
        return None

    def start_trip(self, site, now=None):
        now = time.time() if now is None else now
        site = clean_site_name(site)
        if not site:
            return None
        if self.current is not None:
            self.end_trip(now)
        with self.lock:
            trip_id = datetime.datetime.fromtimestamp(now).strftime("%Y%m%d_%H%M%S")
            if any(t["id"] == trip_id for t in self.trips):
                trip_id += "b"
            trip = {"id": trip_id, "site": site, "start": stamp_of(now), "start_ts": now,
                    "end": None, "end_ts": None}
            self.trips.append(trip)
            self._save()
        self.remember_site(site)
        self._log("TRIP_START", trip)
        return trip

    def end_trip(self, now=None):
        now = time.time() if now is None else now
        trip = self.current
        if trip is None:
            return None
        with self.lock:
            trip["end"], trip["end_ts"] = stamp_of(now), now
            self._save()
        self._log("TRIP_END", trip)
        return trip

    def find(self, trip_id):
        for trip in self.trips:
            if trip["id"] == trip_id:
                return trip
        return None

    def trip_at(self, ts=None):
        ts = time.time() if ts is None else ts
        for trip in reversed(self.trips):
            if trip["start_ts"] <= ts and (trip.get("end_ts") is None or ts <= trip["end_ts"]):
                return trip
        return None

    def site_at(self, ts=None):
        trip = self.trip_at(ts)
        return trip["site"] if trip else None


# =============================================================================
# Collecting what was filed under a trip
# =============================================================================
def _in(ts, start, end):
    return ts is not None and start <= ts <= end


def _media_files(folder, pattern, exts):
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for name in names:
        if not name.lower().endswith(exts):
            continue
        path = os.path.join(folder, name)
        ts = _file_stamp(name, pattern)
        if ts is None:
            try:
                ts = os.path.getmtime(path)
            except OSError:
                continue
        out.append({"_ts": ts, "path": path, "name": name})
    return out


def _text_files(folder, prefix, pattern):
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for name in names:
        if not (name.startswith(prefix) and name.endswith(".txt")):
            continue
        path = os.path.join(folder, name)
        ts = _file_stamp(name, pattern)
        try:
            ts = ts if ts is not None else os.path.getmtime(path)
            with open(path, errors="replace") as file:
                text = file.read(20000)
        except OSError:
            continue
        out.append({"_ts": ts, "path": path, "name": name, "text": text})
    return out


def collect_trip(data_dir, trip, now=None):
    """Everything the wrist wrote between the trip's start and end (or now, while it runs)."""
    now = time.time() if now is None else now
    start = math.floor(trip["start_ts"])       # the wrist's files stamp whole seconds
    end = math.ceil(trip.get("end_ts") or now)
    def rows(name):
        return [r for r in read_csv(os.path.join(data_dir, name)) if _in(r["_ts"], start, end)]
    def files(items):
        return [i for i in items if _in(i["_ts"], start, end)]
    stamp = r"_(\d{8})_(\d{6})"
    return {
        "trip": trip, "start": start, "end": end, "running": trip.get("end_ts") is None,
        "readings": rows("wrist_log.csv"),
        "markers": rows("markers.csv"),
        "breadcrumbs": rows("breadcrumbs.csv"),
        "nav_trail": rows("nav_trail.csv"),        # breadcrumb navigation (menu B): X_m / Y_m per breadcrumb
        "nav_events": rows("nav_events.csv"),
        "voice": rows("voice_notes.csv"),
        "modules": rows("modules.csv"),
        "tripwire": rows("tripwire_events.csv"),
        "safety": rows("safety_events.csv"),
        "photos": files(_media_files(os.path.join(data_dir, "photos"), stamp, (".jpg", ".jpeg", ".png"))),
        "videos": files(_media_files(os.path.join(data_dir, "videos"), stamp, (".mp4", ".h264"))),
        "typed": files(_text_files(data_dir, "typed_", stamp)),
        "alerts": files(_text_files(data_dir, "alert_", stamp)),
    }


def trip_counts(data_dir, trip, now=None):
    data = collect_trip(data_dir, trip, now)
    return {"markers": len(data["markers"]), "photos": len(data["photos"]) + len(data["videos"]),
            "voice": len(data["voice"]), "notes": len(data["typed"]),
            "readings": len(data["readings"]), "alerts": len(data["alerts"])}


# =============================================================================
# Trail: dead reckoning from steps and compass heading
# =============================================================================
def _xy_columns(row):
    for xk, yk in (("X_m", "Y_m"), ("East_m", "North_m"), ("x_m", "y_m")):
        x, y = _float(row.get(xk)), _float(row.get(yk))
        if x is not None and y is not None:
            return x, y
    return None


def _mean_heading(a, b):
    ra, rb = math.radians(a), math.radians(b)
    return math.degrees(math.atan2(math.sin(ra) + math.sin(rb), math.cos(ra) + math.cos(rb))) % 360


def compute_trail(data):
    """Trail points [{ts, x, y}] in metres (x east, y north) from the trip's start.

    Uses the navigation trail (nav_trail.csv, X_m/Y_m) when it has positions, or X_m/Y_m columns in
    breadcrumbs.csv;
    otherwise walks the step count along the compass heading through every row that has both
    (breadcrumbs, markers, tripwire and safety events)."""
    crumbs = data.get("nav_trail") or []
    if len([r for r in crumbs if _xy_columns(r)]) < 2:
        crumbs = data["breadcrumbs"]
    direct = [(r["_ts"], _xy_columns(r)) for r in crumbs]
    direct = [(ts, xy) for ts, xy in direct if xy is not None]
    if len(direct) >= 2:
        return [{"ts": ts, "x": xy[0], "y": xy[1]} for ts, xy in sorted(direct)]
    samples = []
    for key, steps_col in (("breadcrumbs", "Cumulative_Steps"), ("markers", "Steps"),
                           ("tripwire", "Steps"), ("safety", "Steps")):
        for row in data[key]:
            steps, heading = _float(row.get(steps_col)), _float(row.get("Heading_deg"))
            if steps is not None and heading is not None:
                samples.append((row["_ts"], steps, heading))
    samples.sort()
    trail, x, y = [], 0.0, 0.0
    for i, (ts, steps, heading) in enumerate(samples):
        if i:
            prev_steps, prev_heading = samples[i - 1][1], samples[i - 1][2]
            walked = steps - prev_steps if steps >= prev_steps else steps    # step counter was reset
            direction = math.radians(_mean_heading(prev_heading, heading))
            x += walked * STEP_LENGTH_M * math.sin(direction)
            y += walked * STEP_LENGTH_M * math.cos(direction)
        trail.append({"ts": ts, "x": x, "y": y})
    return trail


def position_at(trail, ts):
    if not trail:
        return None
    if ts <= trail[0]["ts"]:
        return trail[0]["x"], trail[0]["y"]
    for a, b in zip(trail, trail[1:]):
        if a["ts"] <= ts <= b["ts"]:
            span = (b["ts"] - a["ts"]) or 1.0
            f = (ts - a["ts"]) / span
            return a["x"] + (b["x"] - a["x"]) * f, a["y"] + (b["y"] - a["y"]) * f
    return trail[-1]["x"], trail[-1]["y"]


def trail_length(trail):
    return sum(math.hypot(b["x"] - a["x"], b["y"] - a["y"]) for a, b in zip(trail, trail[1:]))


# =============================================================================
# HTML pieces
# =============================================================================
E = html.escape
MARKER_COLOURS = {"POINT_OF_INTEREST": "#3fa9f5", "CAUTION": "#ff5c5c", "DISCOVERY": "#5fd068",
                  "GENERAL_NOTE": "#c9c9c9", "VOICE_NOTE": "#ffd23f"}


def _clock(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def _nice_step(span):
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if span / step <= 5:
            return step
    return 10000


def svg_map(trail, items):
    """items: [(ts, kind, label, colour, number)] placed on the trail by time."""
    width, height, pad = 720, 460, 40
    if len(trail) < 2:
        return ('<p class="empty">No trail for this trip. Record breadcrumbs (X view) or drop markers '
                '(M view) while walking and the map is drawn from steps and compass heading.</p>')
    xs = [p["x"] for p in trail]
    ys = [p["y"] for p in trail]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    span = max(max_x - min_x, max_y - min_y, 5.0)
    scale = min((width - 2 * pad) / max(max_x - min_x, span * 0.2, 1e-6),
                (height - 2 * pad) / max(max_y - min_y, span * 0.2, 1e-6))
    cx, cy = (min_x + max_x) / 2, (min_y + max_y) / 2
    def sx(x): return width / 2 + (x - cx) * scale
    def sy(y): return height / 2 - (y - cy) * scale
    out = ['<svg class="map" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" '
           'aria-label="Trail map">'.format(w=width, h=height),
           '<rect width="100%" height="100%" fill="#14181d"/>']
    grid = _nice_step(span)
    gx = math.floor(min_x / grid) * grid - grid * 4
    while gx <= max_x + grid * 4:
        out.append('<line x1="{0:.1f}" y1="0" x2="{0:.1f}" y2="{1}" class="grid"/>'.format(sx(gx), height))
        gx += grid
    gy = math.floor(min_y / grid) * grid - grid * 4
    while gy <= max_y + grid * 4:
        out.append('<line x1="0" y1="{0:.1f}" x2="{1}" y2="{0:.1f}" class="grid"/>'.format(sy(gy), width))
        gy += grid
    points = " ".join("{:.1f},{:.1f}".format(sx(p["x"]), sy(p["y"])) for p in trail)
    out.append('<polyline points="{}" class="trail"/>'.format(points))
    s, e = trail[0], trail[-1]
    out.append('<circle cx="{:.1f}" cy="{:.1f}" r="7" fill="#5fd068"><title>Start {}</title></circle>'.format(
        sx(s["x"]), sy(s["y"]), _clock(s["ts"])))
    out.append('<rect x="{:.1f}" y="{:.1f}" width="12" height="12" fill="#ff5c5c"><title>Last position {}</title>'
               '</rect>'.format(sx(e["x"]) - 6, sy(e["y"]) - 6, _clock(e["ts"])))
    for ts, kind, label, colour, number in items:
        pos = position_at(trail, ts)
        if pos is None:
            continue
        x, y = sx(pos[0]), sy(pos[1])
        tip = "{} {} {}".format(number, _clock(ts), label)
        if kind == "photo":
            shape = '<rect x="{:.1f}" y="{:.1f}" width="10" height="8" rx="2" fill="{}"/>'.format(x - 5, y - 4, colour)
        elif kind == "voice":
            shape = '<path d="M{:.1f},{:.1f} l6,10 l-12,0 z" fill="{}"/>'.format(x, y - 6, colour)
        else:
            shape = '<circle cx="{:.1f}" cy="{:.1f}" r="5.5" fill="{}"/>'.format(x, y, colour)
        out.append('<a href="#e{n}"><g>{shape}<text x="{tx:.1f}" y="{ty:.1f}" class="lbl">{n}</text>'
                   '<title>{tip}</title></g></a>'.format(n=number, shape=shape, tx=x + 7, ty=y - 6, tip=E(tip)))
    bar_m = _nice_step(span / 2)
    bar_px = bar_m * scale
    out.append('<g class="scale"><line x1="20" y1="{y}" x2="{x2:.1f}" y2="{y}"/>'
               '<text x="20" y="{ty}">{m} m</text></g>'.format(y=height - 18, x2=20 + bar_px, ty=height - 24, m=bar_m))
    out.append('<g class="north"><path d="M{x},18 l8,20 l-8,-6 l-8,6 z"/><text x="{x}" y="52">N</text></g>'.format(
        x=width - 30))
    out.append("</svg>")
    return "\n".join(out)


def svg_chart(series, title, unit, colour, start, end, marks=()):
    """series: [(ts, value)]. marks: [(ts, colour)] drawn as thin ticks (markers)."""
    width, height, left, right, top, bottom = 720, 170, 52, 12, 26, 26
    series = [(t, v) for t, v in series if v is not None]
    if len(series) < 2:
        return ""
    values = [v for _, v in series]
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    span_t = max(end - start, 1.0)
    def px(t): return left + (t - start) / span_t * (width - left - right)
    def py(v): return top + (hi - v) / (hi - lo) * (height - top - bottom)
    out = ['<svg class="chart" viewBox="0 0 {} {}" xmlns="http://www.w3.org/2000/svg" role="img" '
           'aria-label="{}">'.format(width, height, E(title)),
           '<text x="{}" y="16" class="ct">{} ({})</text>'.format(left, E(title), E(unit))]
    for frac in (0.0, 0.5, 1.0):
        v = lo + (hi - lo) * frac
        out.append('<line x1="{l}" x2="{r}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>'
                   '<text x="{tx}" y="{ty:.1f}" class="ax" text-anchor="end">{v}</text>'.format(
                       l=left, r=width - right, y=py(v), tx=left - 6, ty=py(v) + 4, v=_fmt(v, hi - lo)))
    for ts, mark_colour in marks:
        if start <= ts <= end:
            out.append('<line x1="{0:.1f}" x2="{0:.1f}" y1="{1}" y2="{2}" stroke="{3}" stroke-width="1" '
                       'opacity="0.5"/>'.format(px(ts), top, height - bottom, mark_colour))
    pts = " ".join("{:.1f},{:.1f}".format(px(t), py(v)) for t, v in series)
    out.append('<polyline points="{}" fill="none" stroke="{}" stroke-width="2"/>'.format(pts, colour))
    out.append('<text x="{}" y="{}" class="ax">{}</text>'.format(left, height - 6, _clock(start)))
    out.append('<text x="{}" y="{}" class="ax" text-anchor="end">{}</text>'.format(width - right, height - 6,
                                                                                   _clock(end)))
    out.append("</svg>")
    return "\n".join(out)


def _fmt(v, span=None):
    """Enough decimals that the axis labels of a narrow range (air pressure) still differ."""
    places = 1 if not span else max(0, min(3, 1 - int(math.floor(math.log10(span)))))
    return "{:.{}f}".format(v, places)


def _module_label(row):
    """Module name from a modules.csv row, with "(port 2)" for the second port. Old logs have no Port column."""
    name = row.get("Module", "") or ""
    port = (row.get("Port") or "").strip()
    return "{} (port {})".format(name, port) if port and port != "1" else name


def _pretty(event):
    return str(event or "").replace("_", " ").capitalize()


ALARM_WORDS = ("ALERT", "ALARM", "OVERDUE", "DUE", "WARN", "FALL_SUSPECT", "TRIP", "LINK_LOST", "RFID_DENIED")


def _link_media(src, dest_dir, rel_root):
    """Hard-link (or copy) a file into the report folder. Returns its path relative to index.html."""
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, os.path.basename(src))
    if not os.path.exists(dest):
        try:
            os.link(src, dest)
        except OSError:
            try:
                if os.path.getsize(src) > 200 * 1024 * 1024:     # don't fill the card with a copy of a long video
                    return os.path.relpath(src, rel_root)
                shutil.copy2(src, dest)
            except OSError:
                return os.path.relpath(src, rel_root)
    return os.path.relpath(dest, rel_root)


CSS = """
:root { color-scheme: dark; }
body { font: 16px/1.45 system-ui, sans-serif; margin: 0; background: #0d1014; color: #e6e6e6; }
main { max-width: 980px; margin: 0 auto; padding: 24px 20px 60px; }
h1 { font-size: 30px; margin: 0 0 4px; }
h2 { font-size: 20px; margin: 34px 0 10px; border-bottom: 1px solid #2a3038; padding-bottom: 4px; }
a { color: #6cc4ff; }
.sub { color: #9aa4ae; margin: 0 0 14px; }
.stats { display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0; }
.stat { background: #171c22; border: 1px solid #2a3038; border-radius: 8px; padding: 8px 14px; }
.stat b { display: block; font-size: 22px; }
.stat span { color: #9aa4ae; font-size: 13px; }
.warn { background: #3a2a10; border: 1px solid #7a5a20; border-radius: 8px; padding: 8px 12px; }
svg { width: 100%; height: auto; display: block; }
.map { border-radius: 8px; border: 1px solid #2a3038; }
.grid { stroke: #232a32; stroke-width: 1; }
.trail { fill: none; stroke: #6cc4ff; stroke-width: 3; stroke-linejoin: round; stroke-linecap: round; }
.lbl { fill: #fff; font-size: 12px; font-weight: 600; }
.scale line { stroke: #e6e6e6; stroke-width: 3; } .scale text, .north text { fill: #e6e6e6; font-size: 12px; }
.north path { fill: #e6e6e6; } .north text { text-anchor: middle; }
.chart { background: #14181d; border: 1px solid #2a3038; border-radius: 8px; margin: 10px 0; }
.ct { fill: #e6e6e6; font-size: 13px; font-weight: 600; } .ax { fill: #9aa4ae; font-size: 11px; }
table { border-collapse: collapse; width: 100%; }
td, th { text-align: left; vertical-align: top; padding: 6px 8px; border-bottom: 1px solid #222830; }
th { color: #9aa4ae; font-weight: 500; font-size: 13px; }
td.t { white-space: nowrap; color: #9aa4ae; font-variant-numeric: tabular-nums; }
td.n { color: #9aa4ae; } .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }
.photos { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; }
.photos figure { margin: 0; background: #171c22; border-radius: 8px; overflow: hidden; }
.photos img { width: 100%; height: 150px; object-fit: cover; display: block; }
.photos figcaption { padding: 4px 8px; color: #9aa4ae; font-size: 13px; }
td img { max-width: 220px; border-radius: 6px; display: block; }
pre { white-space: pre-wrap; background: #171c22; padding: 10px; border-radius: 6px; margin: 4px 0; font-size: 14px; }
audio { width: 260px; max-width: 100%; }
.empty { color: #9aa4ae; font-style: italic; }
footer { color: #6d7782; font-size: 13px; margin-top: 40px; }
@media print { body { background: #fff; color: #000; } .stat, pre, .chart, .map { border-color: #ccc; } }
"""


def _page(title, body):
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>{}</title><style>{}</style></head><body><main>\n{}\n</main></body></html>\n").format(
                E(title), CSS, body)


def render_report(data, data_dir, out_dir, program_version="", now=None):
    """The HTML for one trip. Links the trip's photos and voice notes into out_dir/media/."""
    now = time.time() if now is None else now
    trip, start, end = data["trip"], data["start"], data["end"]
    trail = compute_trail(data)

    # One numbered timeline of everything, in time order.
    events = []
    for r in data["markers"]:
        label = r.get("Marker", "")
        events.append((r["_ts"], "marker", label.replace("_", " ").title(), MARKER_COLOURS.get(label, "#3fa9f5"), r))
    for r in data["voice"]:
        events.append((r["_ts"], "voice", "Voice note ({} s)".format(r.get("Seconds", "?")), "#ffd23f", r))
    for p in data["photos"]:
        events.append((p["_ts"], "photo", "Photo", "#00e5ff", p))
    for v in data["videos"]:
        events.append((v["_ts"], "video", "Video", "#00e5ff", v))
    for t in data["typed"]:
        events.append((t["_ts"], "typed", "Typed note", "#ffffff", t))
    for a in data["alerts"]:
        events.append((a["_ts"], "alert", "Alert report", "#ff5c5c", a))
    for r in data["safety"]:
        events.append((r["_ts"], "safety", "Safety: {}".format(_pretty(r.get("Event"))), "#ff9f40", r))
    for r in data["tripwire"]:
        events.append((r["_ts"], "tripwire", "Tripwire: {}".format(_pretty(r.get("Event"))), "#c77dff", r))
    for r in data.get("nav_events", []):
        events.append((r["_ts"], "nav", "Navigation: {}".format(_pretty(r.get("Event"))), "#80deea", r))
    for r in data["modules"]:
        if r.get("Event") != "READING":
            events.append((r["_ts"], "module", "Module {}: {}".format(_module_label(r), _pretty(r.get("Event")).lower()),
                           "#ff7ab8", r))
    events.sort(key=lambda e: e[0])

    media_root = os.path.join(out_dir, "media")
    rows, map_items, gallery = [], [], []
    for number, (ts, kind, label, colour, item) in enumerate(events, 1):
        detail = ""
        if kind == "marker":
            detail = "{} steps, heading {}&deg;".format(E(item.get("Steps", "")), E(item.get("Heading_deg", "")))
        elif kind == "voice":
            if item.get("File"):
                src = os.path.join(data_dir, "voice_notes", item["File"])
                if os.path.exists(src):
                    rel = _link_media(src, os.path.join(media_root, "voice"), out_dir)
                    detail = '<audio controls preload="none" src="{}"></audio>'.format(E(rel))
                else:
                    detail = "file {} is missing".format(E(item["File"]))
            else:
                detail = "only on the ISD1820 recorder ({})".format(E(item.get("Status", "")))
            if item.get("Marker"):
                detail += ' <span class="n">with marker {}</span>'.format(E(item["Marker"].replace("_", " ").lower()))
        elif kind in ("photo", "video"):
            rel = _link_media(item["path"], os.path.join(media_root, kind + "s"), out_dir)
            if kind == "photo":
                detail = '<a href="{0}"><img src="{0}" alt="Photo {1}" loading="lazy"></a>'.format(E(rel), number)
                gallery.append('<figure><a href="{0}"><img src="{0}" alt="Photo {1}" loading="lazy"></a>'
                               '<figcaption>#{1} &middot; {2}</figcaption></figure>'.format(E(rel), number, _clock(ts)))
            else:
                detail = '<a href="{}">{}</a>'.format(E(rel), E(item["name"]))
        elif kind in ("typed", "alert"):
            detail = "<pre>{}</pre>".format(E(item["text"].strip() or "(empty)"))
        elif kind in ("safety", "nav"):
            detail = E(item.get("Detail", ""))
        elif kind == "tripwire":
            detail = "node {} {}".format(E(item.get("Node", "")), E(item.get("State", "")))
        elif kind == "module":
            detail = "{} {}".format(E(item.get("Value", "")), E(item.get("Unit", "")))
        rows.append('<tr id="e{n}"><td class="n">{n}</td><td class="t">{t}</td><td><span class="dot" '
                    'style="background:{c}"></span>{l}</td><td>{d}</td></tr>'.format(
                        n=number, t=_clock(ts), c=colour, l=E(label), d=detail))
        if kind in ("marker", "voice", "photo", "video", "typed", "alert", "safety", "tripwire"):
            map_items.append((ts, "voice" if kind == "voice" else "photo" if kind in ("photo", "video") else "dot",
                              label, colour, number))

    # Sensor graphs
    marks = [(r["_ts"], MARKER_COLOURS.get(r.get("Marker", ""), "#3fa9f5")) for r in data["markers"]]
    readings = data["readings"]
    def col(name):
        return [(r["_ts"], _float(r.get(name))) for r in readings]
    charts = [svg_chart(col("Ambient_C"), "Temperature", "\u00b0C", "#ff8c42", start, end, marks),
              svg_chart(col("Humidity_Pct"), "Humidity", "%", "#4dd0e1", start, end, marks),
              svg_chart(col("Rel_Elevation_m"), "Relative elevation", "m, from pressure", "#a5d6a7", start, end, marks),
              svg_chart(col("Pressure_hPa"), "Air pressure", "hPa", "#b39ddb", start, end, marks),
              svg_chart(col("Steps"), "Steps", "count since reset", "#fff176", start, end, marks)]
    by_module = {}
    for r in data["modules"]:
        if r.get("Event") == "READING" and _float(r.get("Value")) is not None:
            by_module.setdefault((_module_label(r), r.get("Unit", "")), []).append((r["_ts"], _float(r["Value"])))
    for (module, unit), series in sorted(by_module.items()):
        charts.append(svg_chart(series, "Module: " + module, unit or "value", "#ff7ab8", start, end, marks))
    charts = [c for c in charts if c]

    temps = [v for _, v in col("Ambient_C") if v is not None]
    hums = [v for _, v in col("Humidity_Pct") if v is not None]
    steps_vals = [v for _, v in col("Steps") if v is not None]
    step_total = None
    if len(steps_vals) >= 2:
        step_total = sum(max(b - a, 0) if b >= a else b for a, b in zip(steps_vals, steps_vals[1:]))

    site = trip["site"]
    day = datetime.datetime.fromtimestamp(start).strftime("%A %d %B %Y")
    span = "{} &ndash; {}".format(_clock(start)[:5], "now (trip still running)" if data["running"] else _clock(end)[:5])
    stats = [(_duration_text(end - start), "duration"),
             (len(data["markers"]), "markers"),
             (len(data["photos"]) + len(data["videos"]), "photos / videos"),
             (len(data["voice"]), "voice notes"),
             (len(data["typed"]), "typed notes")]
    if len(trail) >= 2:
        stats.append(("{:.0f} m".format(trail_length(trail)), "trail (estimate)"))
    elif step_total is not None:
        stats.append(("{:.0f} m".format(step_total * STEP_LENGTH_M), "walked (estimate)"))
    if temps:
        stats.append(("{:.0f}&ndash;{:.0f} &deg;C".format(min(temps), max(temps)), "temperature"))
    if hums:
        stats.append(("{:.0f}&ndash;{:.0f} %".format(min(hums), max(hums)), "humidity"))
    alarms = [e for e in events if e[1] == "alert" or (e[1] in ("safety", "tripwire", "module")
                                                        and any(w in e[4].get("Event", "") for w in ALARM_WORDS))]

    body = ['<h1>{}</h1>'.format(E(site)),
            '<p class="sub">{} &middot; {} &middot; <a href="../index.html">all trips</a></p>'.format(day, span)]
    if data["running"]:
        body.append('<p class="warn">This trip was still running when the report was written; '
                    'it shows what was filed up to {}.</p>'.format(_clock(now)))
    if alarms:
        body.append('<p class="warn">{} alarm{} on this trip: see the timeline.</p>'.format(
            len(alarms), "" if len(alarms) == 1 else "s"))
    body.append('<div class="stats">' + "".join(
        '<div class="stat"><b>{}</b><span>{}</span></div>'.format(v, l) for v, l in stats) + "</div>")
    body.append("<h2>Map</h2>")
    body.append(svg_map(trail, map_items))
    if len(trail) >= 2:
        body.append('<p class="sub">Drawn from step count and compass heading (dead reckoning), so it drifts: '
                    'treat it as a sketch, not a survey. Numbers match the timeline.</p>')
    body.append("<h2>Timeline</h2>")
    body.append('<table><tr><th>#</th><th>Time</th><th>What</th><th></th></tr>{}</table>'.format("".join(rows))
                if rows else '<p class="empty">Nothing was filed under this trip.</p>')
    if gallery:
        body.append("<h2>Photos</h2><div class=\"photos\">{}</div>".format("".join(gallery)))
    body.append("<h2>Sensors</h2>")
    body.append("".join(charts) if charts else '<p class="empty">No sensor readings in this trip.</p>')
    if charts and marks:
        body.append('<p class="sub">Thin vertical lines are your markers.</p>')
    body.append('<footer>Urbex Wrist Computer {} &middot; trip {} &middot; report written {}</footer>'.format(
        E(program_version), E(trip["id"]), stamp_of(now).replace("T", " ")))
    return _page("{} - {}".format(site, day), "\n".join(body))


def report_dir(data_dir, trip):
    return os.path.join(data_dir, "reports", "{}_{}".format(trip["id"][:13], slug(trip["site"])))


def export_trip(data_dir, trip, program_version="", now=None):
    """Write one trip's report. Returns the path of its index.html."""
    out_dir = report_dir(data_dir, trip)
    os.makedirs(out_dir, exist_ok=True)
    data = collect_trip(data_dir, trip, now)
    page = render_report(data, data_dir, out_dir, program_version, now)
    path = os.path.join(out_dir, "index.html")
    _write_atomic(path, page)
    try:
        _write_atomic(os.path.join(out_dir, "trip.json"), json.dumps(trip, indent=1))
    except OSError:
        pass
    return path


def export_index(data_dir, journal, program_version=""):
    """~/urbex_data/reports/index.html: every trip, grouped by site, newest first."""
    root = os.path.join(data_dir, "reports")
    os.makedirs(root, exist_ok=True)
    groups = {}
    for trip in journal.trips:
        groups.setdefault(trip["site"], []).append(trip)
    order = sorted(groups, key=lambda s: -max(t["start_ts"] for t in groups[s]))
    body = ["<h1>Site journal</h1>",
            '<p class="sub">{} trips at {} sites</p>'.format(len(journal.trips), len(groups))]
    for site in order:
        body.append("<h2>{}</h2><table>".format(E(site)))
        for trip in sorted(groups[site], key=lambda t: -t["start_ts"]):
            folder = report_dir(data_dir, trip)
            when = datetime.datetime.fromtimestamp(trip["start_ts"]).strftime("%a %d %b %Y, %H:%M")
            length = ("running" if trip.get("end_ts") is None
                      else _duration_text(trip["end_ts"] - trip["start_ts"]))
            link = ('<a href="{}/index.html">open report</a>'.format(E(os.path.basename(folder)))
                    if os.path.exists(os.path.join(folder, "index.html")) else
                    '<span class="n">no report yet (RIGHT in the J view, or --report {})</span>'.format(E(trip["id"])))
            body.append('<tr><td class="t">{}</td><td>{}</td><td>{}</td></tr>'.format(when, length, link))
        body.append("</table>")
    if not groups:
        body.append('<p class="empty">No trips yet. Start one in the J view on the wrist.</p>')
    body.append("<footer>Urbex Wrist Computer {} &middot; written {}</footer>".format(
        E(program_version), stamp_of(time.time()).replace("T", " ")))
    path = os.path.join(root, "index.html")
    _write_atomic(path, _page("Site journal", "\n".join(body)))
    return path


class ReportJob:
    """Writes a report on a background thread so the wrist keeps running (and alarms keep working)."""

    def __init__(self, data_dir, journal, program_version="", on_error=None):
        self.data_dir, self.journal, self.version = data_dir, journal, program_version
        self.on_error = on_error
        self.thread = None
        self.last_path = None
        self.error = None
        self.finished_at = 0.0

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self, trip):
        if self.running or trip is None:
            return False
        self.error = None
        self.thread = threading.Thread(target=self._run, args=(dict(trip),), name="site-report", daemon=True)
        self.thread.start()
        return True

    def _run(self, trip):
        try:
            self.last_path = export_trip(self.data_dir, trip, self.version)
            export_index(self.data_dir, self.journal, self.version)
        except Exception as exc:                      # never take the wrist down over a report
            self.error = str(exc)
            if self.on_error:
                self.on_error("site report: {}".format(exc))
        self.finished_at = time.time()

    def wait(self, timeout=30.0):
        if self.thread is not None:
            self.thread.join(timeout)


# =============================================================================
# The J view on the 8x8 matrix
# =============================================================================
class JournalView:
    """No trip: LEFT/RIGHT = browse sites ("+" = new name), UP = start the trip, DOWN = scroll the name.
    Spelling a new name: UP/DOWN = letter, RIGHT = take it (on the green tick = done), LEFT = rub out
    (on an empty name = back).
    Trip running: RIGHT = write the report so far, DOWN = scroll the site name, LEFT twice = end the trip
    (and write its report)."""

    def __init__(self, journal, sense, job, data_dir):
        self.journal, self.sense, self.job, self.data_dir = journal, sense, job, data_dir
        self.browse_index = 0
        self.entering = False
        self.entry_name = ""
        self.entry_index = 0
        self.end_armed_until = 0.0
        self.flash_until = 0.0
        self.flash_colour = None
        self._counts = None
        self._counts_at = -1e9
        self._job_seen = 0.0

    # ---- helpers --------------------------------------------------------
    def choices(self):
        return self.journal.sites() + [NEW_SITE]

    def selected_site(self):
        choices = self.choices()
        self.browse_index %= len(choices)
        return choices[self.browse_index]

    def _flash(self, colour, now, seconds=1.0):
        self.flash_colour, self.flash_until = colour, now + seconds

    def _scroll(self, text, colour):
        try:
            self.sense.show_message(text, scroll_speed=0.04, text_colour=colour, back_colour=BLACK)
            self.sense.stick.get_events()             # drop presses made while it scrolled
        except Exception:
            pass

    def counts(self, now):
        trip = self.journal.current
        if trip is None:
            return None
        if self._counts is None or now - self._counts_at >= TRIP_COUNT_REFRESH_SECONDS:
            self._counts = trip_counts(self.data_dir, trip, now)
            self._counts_at = now
        return self._counts

    def start_trip(self, site, now):
        trip = self.journal.start_trip(site, now)
        self._counts = None
        self._flash(GREEN if trip else RED, now)
        return trip

    # ---- joystick --------------------------------------------------------
    def press(self, direction, now=None):
        now = time.time() if now is None else now
        if self.journal.current is not None:
            return self._press_trip(direction, now)
        if self.entering:
            return self._press_entry(direction, now)
        return self._press_browse(direction, now)

    def _press_browse(self, direction, now):
        if direction == "right":
            self.browse_index = (self.browse_index + 1) % len(self.choices())
        elif direction == "left":
            self.browse_index = (self.browse_index - 1) % len(self.choices())
        elif direction == "down":
            site = self.selected_site()
            self._scroll("New site" if site == NEW_SITE else site, WHITE if site == NEW_SITE else site_colour(site))
        elif direction == "up":
            site = self.selected_site()
            if site == NEW_SITE:
                self.entering, self.entry_name, self.entry_index = True, "", 0
            else:
                self.start_trip(site, now)

    def _press_entry(self, direction, now):
        if direction == "up":
            self.entry_index = (self.entry_index - 1) % len(ENTRY_CHARS)
        elif direction == "down":
            self.entry_index = (self.entry_index + 1) % len(ENTRY_CHARS)
        elif direction == "left":
            if self.entry_name:
                self.entry_name = self.entry_name[:-1]
            else:
                self.entering = False
        elif direction == "right":
            char = ENTRY_CHARS[self.entry_index]
            if char == ENTRY_DONE:
                name = clean_site_name(self.entry_name).title()
                if not name:
                    self._flash(RED, now, 0.5)
                    return
                self.entering = False
                self._scroll(name, site_colour(name))
                self.start_trip(name, now)
                self.browse_index = 0
            else:
                self.entry_name += char
                if len(self.entry_name) >= SITE_NAME_MAX:
                    self.entry_index = ENTRY_CHARS.index(ENTRY_DONE)

    def _press_trip(self, direction, now):
        if direction == "left":
            if now <= self.end_armed_until:
                self.end_armed_until = 0.0
                trip = self.journal.end_trip(now)
                self.job.start(trip)
                self._flash(YELLOW, now, 0.6)
                self.browse_index = 0
                self._counts = None
            else:
                self.end_armed_until = now + END_CONFIRM_SECONDS
            return
        self.end_armed_until = 0.0
        if direction == "right":
            if not self.job.start(self.journal.current):
                self._flash(RED, now, 0.5)
        elif direction == "down":
            site = self.journal.current["site"]
            self._scroll(site, site_colour(site))

    # ---- drawing ---------------------------------------------------------
    def draw(self, now=None):
        now = time.time() if now is None else now
        self.sense.low_light = True
        if self.job.finished_at > self._job_seen:
            self._job_seen = self.job.finished_at
            self._flash(RED if self.job.error else GREEN, now, 1.2)
        if now < self.flash_until:
            self.sense.set_pixels(self._flash_frame(self.flash_colour))
            return
        if self.journal.current is not None:
            self.sense.set_pixels(self.trip_frame(now))
        elif self.entering:
            char = ENTRY_CHARS[self.entry_index]
            if char == ENTRY_DONE:
                self.sense.set_pixels(self._tick_frame())
            else:
                self.sense.show_letter("_" if char == " " else char,
                                       text_colour=YELLOW if len(self.entry_name) % 2 else CYAN, back_colour=BLACK)
        else:
            site = self.selected_site()
            if site == NEW_SITE:
                self.sense.show_letter("+", text_colour=WHITE, back_colour=BLACK)
            else:
                self.sense.show_letter(site[0].upper(), text_colour=site_colour(site), back_colour=BLACK)

    @staticmethod
    def _flash_frame(colour):
        pixels = [BLACK] * 64
        for i in range(64):
            if i // 8 in (0, 7) or i % 8 in (0, 7):
                pixels[i] = colour
        return pixels

    @staticmethod
    def _tick_frame():
        pixels = [BLACK] * 64
        for x, y in ((1, 4), (2, 5), (3, 6), (4, 5), (5, 4), (6, 3), (7, 2), (2, 4), (3, 5), (4, 4), (5, 3), (6, 2)):
            pixels[y * 8 + x] = GREEN
        return pixels

    def trip_frame(self, now):
        """Row 0 = site colour (blinks red when LEFT is waiting for the second press, pulses yellow while
        a report is being written). Rows 1-2 markers, 3-4 photos, 5 voice notes, 6 typed notes
        (one pixel each), row 7 = time on site (one pixel per 30 min)."""
        trip = self.journal.current
        counts = self.counts(now) or {}
        pixels = [BLACK] * 64
        top = site_colour(trip["site"])
        if now <= self.end_armed_until:
            top = RED if int(now * 4) % 2 else BLACK
        elif self.job.running:
            top = YELLOW if int(now * 3) % 2 else BLACK
        for x in range(8):
            pixels[x] = top
        def bar(rows, count, colour):
            for i in range(min(count, 8 * len(rows))):
                pixels[rows[i // 8] * 8 + i % 8] = colour
        bar([1, 2], counts.get("markers", 0), MAGENTA)
        bar([3, 4], counts.get("photos", 0), CYAN)
        bar([5], counts.get("voice", 0), GOLD)
        bar([6], counts.get("notes", 0), WHITE)
        halves = int((now - trip["start_ts"]) // 1800) + 1
        bar([7], min(halves, 8), DIM_GREEN)
        if int(now) % 2 and halves <= 8:
            pixels[7 * 8 + min(halves, 8) - 1] = BLACK      # the newest half hour blinks: the trip is running
        return pixels


# =============================================================================
# Command line: python3 site_journal.py [--data DIR] [list | TRIP_ID | latest | all] [--open]
# =============================================================================
def open_in_browser(path):
    for cmd in (["xdg-open", path], ["chromium-browser", path], ["chromium", path], ["firefox", path]):
        if shutil.which(cmd[0]):
            try:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except OSError:
                continue
    return False


def main(argv=None, data_dir=None, program_version=""):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "-h" in argv or "--help" in argv:
        print("usage: --report [list | latest | all | TRIP_ID] [--open] [--data DIR]\n"
              "  list      show every trip\n"
              "  latest    write the report of the newest trip (default)\n"
              "  all       write every trip's report\n"
              "  TRIP_ID   write one trip's report (ids from 'list')\n"
              "  --open    open the page in the desktop browser afterwards")
        return 0
    if "--data" in argv:
        i = argv.index("--data")
        data_dir = argv[i + 1]
        del argv[i:i + 2]
    data_dir = data_dir or os.path.expanduser("~/urbex_data")
    want_open = "--open" in argv
    argv = [a for a in argv if a != "--open"]
    what = argv[0] if argv else "latest"
    journal = SiteJournal(data_dir)
    if what == "list":
        for trip in journal.trips:
            end = trip["end"] or "running"
            print("{}  {:<28} {} -> {}".format(trip["id"], trip["site"], trip["start"], end))
        if not journal.trips:
            print("no trips yet")
        return 0
    if what == "all":
        trips = journal.trips
    elif what == "latest":
        trips = journal.trips[-1:]
    else:
        trip = journal.find(what)
        if trip is None:
            print("no trip {} (try 'list')".format(what))
            return 2
        trips = [trip]
    path = None
    for trip in trips:
        path = export_trip(data_dir, trip, program_version)
        print("wrote", path)
    index = export_index(data_dir, journal, program_version)
    print("wrote", index)
    if want_open:
        target = path if len(trips) == 1 else index
        if not open_in_browser(target):
            print("no desktop browser found: open file://{} by hand".format(target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
