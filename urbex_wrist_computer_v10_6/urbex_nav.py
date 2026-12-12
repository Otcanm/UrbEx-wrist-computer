"""Navigation for the Urbex wrist computer (menu letter B): the way back out, a silent compass, and a
hot-and-cold finder for ESP-NOW nodes, including an exit beacon left at the entrance.

Three pages, LEFT / RIGHT to switch (the page letter shows for a moment):

  T  Trail     Dead reckoning from the step counter and the compass. UP at the entrance starts a trail;
               the arrow then points straight back to where you started. UP again = "lead me out":
               the arrow points to the previous breadcrumb, one by one, back along the way you came.
               UP once more goes back to recording. DOWN twice (within 2 s) clears the trail.
  C  Compass   Silent compass: only the edge of the matrix glows, dimly, toward the target.
               UP picks the target: north (red), trail start (cyan) or the exit beacon (green).
  F  Finder    Hot and cold for any node the gateway hears. Left column = signal strength (blue cold,
               red hot), top-right pixel = warmer (red) or colder (blue) than 8 s ago. UP = next node,
               DOWN = turn scan: hold the wrist out level and turn slowly once around; your body blocks
               the signal behind you, so the strongest heading points toward the node.

Signal strength needs the v11.3 gateway (it adds a "Q<rssi>" line after each node packet). The exit
beacon is a tripwire node flashed with BEACON_ONLY 1 (v11.3 node sketch): it ignores arm commands,
reports state 5 (BEACON) and sends twice a second; the Pi keeps it out of the tripwire alarm logic.

Nothing here owns the screen or a press while a safety alert, tripwire alarm or module alert is up:
the main loop handles those first and only draws this view when no overlay is active.
NOT FIELD-TESTED. Dead reckoning from a wrist drifts: a few metres per 50 m is a good day.
"""
import json
import math
import os
import threading
import time

# ---------------------------------------------------------------- settings
NAV_STEP_METERS = 0.75            # same stride the step log uses for "estimated distance"
NAV_CRUMB_SPACING_M = 3.0         # a breadcrumb every this many metres of walking
NAV_ARRIVE_M = 2.5                # this close to a breadcrumb = reached it (lead-me-out moves to the next)
NAV_MAX_CRUMBS = 1500             # older crumbs are thinned (every other one kept) beyond this
NAV_LEVEL_Z = 0.60                # heading is only trusted while the screen faces up (accel z above this, g)
NAV_HEADING_SECONDS = 0.25        # how often the heading is sampled while a trail is recording
NAV_SAVE_SECONDS = 30.0           # trail saved this often (and on every change) so a restart keeps it
NAV_CLEAR_DOUBLE_SECONDS = 2.0    # DOWN twice within this clears the trail
NAV_BANNER_SECONDS = 0.7          # page letter shown after LEFT / RIGHT
NAV_GLOW_WIDTH_DEG = 40.0         # silent compass: edge pixels within this of the target light up
NAV_GLOW_LEVEL = 60               # 0-255 peak brightness of the silent compass (dim on purpose)
NAV_RSSI_FAR = -92                # dBm shown as an empty bar
NAV_RSSI_NEAR = -45               # dBm shown as a full bar
NAV_RSSI_WINDOW_SECONDS = 12.0    # RSSI samples kept per node
NAV_TREND_SECONDS = 8.0           # "warmer / colder" compares now with this long ago
NAV_TREND_DB = 3.0                # change needed to call it warmer or colder
NAV_NODE_LOST_SECONDS = 10.0      # no packet this long = node shown as lost
NAV_SCAN_SECONDS = 15.0           # turn scan length
NAV_SCAN_BINS = 12                # 30 degree sectors
NAV_SCAN_MIN_BINS = 6             # sectors that must have a reading for a result
NAV_SCAN_MIN_SPREAD_DB = 4.0      # strongest minus weakest sector needed for a direction
NAV_SCAN_VALID_SECONDS = 180.0    # a scan bearing is used this long ...
NAV_SCAN_VALID_M = 15.0           # ... or until you have walked this far since
NAV_EXIT_NODE_ID = None           # None = the first beacon node heard; or a node id, e.g. 3
NAV_VIEW_KEEPS_SCREEN_ON = True   # compass and finder pages stay lit (dim) instead of sleeping
STATE_BEACON = 5                  # node packet state of a BEACON_ONLY node (v11.3 node sketch)

PAGES = ("trail", "compass", "finder")
PAGE_LETTERS = {"trail": ("T", (0, 200, 255)), "compass": ("C", (255, 0, 255)), "finder": ("F", (255, 140, 0))}
TARGETS = ("north", "start", "exit")
TARGET_COLORS = {"north": (255, 0, 0), "start": (0, 200, 255), "exit": (0, 255, 60)}

BLACK = (0, 0, 0)


# ---------------------------------------------------------------- geometry helpers
def angle_diff(a, b):
    """Smallest signed difference a - b in degrees, -180..180."""
    return (a - b + 180.0) % 360.0 - 180.0


def bearing_to(from_xy, to_xy):
    """Compass bearing (0 = north, clockwise) from one map point to another. x = east, y = north (metres)."""
    dx, dy = to_xy[0] - from_xy[0], to_xy[1] - from_xy[1]
    return math.degrees(math.atan2(dx, dy)) % 360.0


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def circular_mean(angles, weights=None):
    if not angles:
        return None
    weights = weights or [1.0] * len(angles)
    s = sum(w * math.sin(math.radians(a)) for a, w in zip(angles, weights))
    c = sum(w * math.cos(math.radians(a)) for a, w in zip(angles, weights))
    if abs(s) < 1e-9 and abs(c) < 1e-9:
        return None
    return math.degrees(math.atan2(s, c)) % 360.0


def _scale(color, f):
    f = max(0.0, min(1.0, f))
    return tuple(int(round(v * f)) for v in color)


EDGE = [(x, y) for y in range(8) for x in range(8) if x in (0, 7) or y in (0, 7)]


def _pixel_angle(x, y):
    """Screen angle of a pixel from the centre, 0 = top of the matrix, clockwise."""
    return math.degrees(math.atan2(x - 3.5, 3.5 - y)) % 360.0


def edge_glow(relative_deg, color, level=NAV_GLOW_LEVEL, pixels=None):
    """Light the matrix edge toward relative_deg (0 = straight up the screen)."""
    pixels = pixels if pixels is not None else [BLACK] * 64
    peak = level / 255.0
    for x, y in EDGE:
        off = abs(angle_diff(_pixel_angle(x, y), relative_deg))
        if off < NAV_GLOW_WIDTH_DEG:
            f = peak * (1.0 - off / NAV_GLOW_WIDTH_DEG) ** 1.5
            if f > 0.02:
                pixels[y * 8 + x] = _scale(color, f)
    return pixels


def pointer(relative_deg, color, pixels=None, cx=3.5, cy=3.5, radius=3.4):
    """An arrow from the centre toward relative_deg: dim shaft, bright tip."""
    pixels = pixels if pixels is not None else [BLACK] * 64
    a = math.radians(relative_deg)
    steps = 7
    for i in range(1, steps + 1):
        r = radius * i / steps
        x = int(round(cx + r * math.sin(a)))
        y = int(round(cy - r * math.cos(a)))
        if 0 <= x < 8 and 0 <= y < 8:
            pixels[y * 8 + x] = color if i == steps else _scale(color, 0.25 + 0.35 * i / steps)
    return pixels


def heat_color(f):
    """0 = cold blue, 1 = hot red, through green and yellow."""
    f = max(0.0, min(1.0, f))
    stops = [(0.0, (0, 40, 255)), (0.35, (0, 220, 120)), (0.65, (255, 220, 0)), (1.0, (255, 0, 0))]
    for (f0, c0), (f1, c1) in zip(stops, stops[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return tuple(int(round(a + (b - a) * t)) for a, b in zip(c0, c1))
    return stops[-1][1]


def rssi_fraction(rssi):
    return max(0.0, min(1.0, (rssi - NAV_RSSI_FAR) / float(NAV_RSSI_NEAR - NAV_RSSI_FAR)))


# ---------------------------------------------------------------- the navigator
class Navigator:
    def __init__(self, path, log=None):
        self.path = path
        self.log = log or (lambda message: None)
        self.lock = threading.RLock()
        # trail / dead reckoning
        self.recording = False
        self.leading_out = False
        self.pos = [0.0, 0.0]
        self.crumbs = []              # [[x, y], ...]; crumbs[0] = the trail start
        self.back_index = None        # crumb the lead-me-out arrow points at
        self.arrived = False
        self.heading = None           # last trusted (screen-level) heading
        self.last_steps = None
        self.last_heading_sample = 0.0
        self.heading_window = []      # (t, deg) of the last second, averaged
        self.last_save = 0.0
        self.dirty = False
        self.last_down = 0.0
        # ui
        self.page = 0
        self.target = 0
        self.banner = None            # (letter, colour, until)
        # nodes: id -> {"state", "batt_mv", "last_rx", "rssi": [(t, dBm), ...], "beacon"}
        self.nodes = {}
        self.selected = None
        self.user_selected = False
        self._last_node = None
        self.has_rssi = False
        # turn scan
        self.scan = None              # {"node", "until", "bins": [[dBm...]...], "last_sample_t"}
        self.scan_result = None       # {"node", "bearing", "t", "pos", "spread"} or {"node", "bearing": None}
        self.load()

    # ---- persistence -----------------------------------------------------
    def load(self):
        try:
            with open(self.path) as file:
                data = json.load(file)
        except (OSError, ValueError):
            return
        try:
            self.crumbs = [[float(x), float(y)] for x, y in data.get("crumbs", [])][-NAV_MAX_CRUMBS:]
            self.pos = [float(v) for v in data.get("pos", [0.0, 0.0])][:2]
            self.recording = bool(data.get("recording")) and bool(self.crumbs)
            self.leading_out = bool(data.get("leading_out")) and self.recording
            self.back_index = data.get("back_index") if self.leading_out else None
            if self.back_index is not None:
                self.back_index = max(0, min(len(self.crumbs) - 1, int(self.back_index)))
            self.target = int(data.get("target", 0)) % len(TARGETS)
        except (TypeError, ValueError):
            self.crumbs, self.pos, self.recording, self.leading_out = [], [0.0, 0.0], False, False

    def save(self, now=None):
        data = {"crumbs": [[round(x, 2), round(y, 2)] for x, y in self.crumbs],
                "pos": [round(self.pos[0], 2), round(self.pos[1], 2)], "recording": self.recording,
                "leading_out": self.leading_out, "back_index": self.back_index, "target": self.target}
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w") as file:
                json.dump(data, file)
            os.replace(tmp, self.path)
        except OSError as exc:
            self.log("nav: could not save {}: {}".format(self.path, exc))
        self.last_save = now if now is not None else time.time()
        self.dirty = False

    # ---- node feed (called from the tripwire gateway thread) -----------------
    def heard(self, node, state, batt_mv, now=None):
        now = time.time() if now is None else now
        with self.lock:
            rec = self.nodes.setdefault(node, {"state": None, "batt_mv": 0, "last_rx": 0.0, "rssi": [],
                                               "beacon": False})
            rec["state"], rec["batt_mv"], rec["last_rx"] = state, batt_mv, now
            rec["beacon"] = rec["beacon"] or state == STATE_BEACON
            # the finder starts on the exit beacon, or the first node heard, until you pick one
            if not self.user_selected and (self.selected is None or node == self.exit_node()):
                self.selected = node
            self._last_node = node

    def rssi(self, dbm, node=None, now=None):
        """RSSI of a node packet. node None = the packet heard just before (the gateway's Q line)."""
        now = time.time() if now is None else now
        with self.lock:
            node = self._last_node if node is None else node
            rec = self.nodes.get(node)
            if rec is None:
                return
            self.has_rssi = True
            rec["rssi"].append((now, int(dbm)))
            while rec["rssi"] and now - rec["rssi"][0][0] > NAV_RSSI_WINDOW_SECONDS:
                rec["rssi"].pop(0)

    def exit_node(self):
        with self.lock:
            if NAV_EXIT_NODE_ID is not None:
                return NAV_EXIT_NODE_ID
            beacons = [n for n, r in self.nodes.items() if r["beacon"]]
            return min(beacons) if beacons else None

    def node_signal(self, node, now):
        """(smoothed dBm or None, trend -1/0/+1, lost?)"""
        with self.lock:
            rec = self.nodes.get(node)
            if rec is None:
                return None, 0, True
            lost = now - rec["last_rx"] > NAV_NODE_LOST_SECONDS
            samples = [(t, v) for t, v in rec["rssi"] if now - t <= NAV_RSSI_WINDOW_SECONDS]
        if lost or not samples:
            return None, 0, lost
        recent = sorted(v for _, v in samples[-3:])
        current = recent[len(recent) // 2]
        old = sorted(v for t, v in samples if now - t >= NAV_TREND_SECONDS * 0.75)
        trend = 0
        if old:
            then = old[len(old) // 2]
            if current - then >= NAV_TREND_DB:
                trend = 1
            elif then - current >= NAV_TREND_DB:
                trend = -1
        return current, trend, False

    def node_ids(self):
        with self.lock:
            return sorted(self.nodes)

    # ---- trail -------------------------------------------------------------
    def start_trail(self, now):
        self.pos = [0.0, 0.0]
        self.crumbs = [[0.0, 0.0]]
        self.recording, self.leading_out, self.back_index, self.arrived = True, False, None, False
        self.scan_result = None
        self.save(now)
        self.log_event("TRAIL_START")

    def clear_trail(self, now):
        self.crumbs, self.recording, self.leading_out, self.back_index, self.arrived = [], False, False, None, False
        self.pos = [0.0, 0.0]
        self.save(now)
        self.log_event("TRAIL_CLEARED")

    def set_leading_out(self, on, now):
        self.leading_out = bool(on) and bool(self.crumbs)
        self.back_index = len(self.crumbs) - 1 if self.leading_out else None
        self.arrived = False
        if self.leading_out:
            self._advance_back()
        self.save(now)
        self.log_event("LEAD_OUT" if self.leading_out else "TRAIL_RESUMED")

    def _advance_back(self):
        """Move the lead-me-out target to the earliest crumb you are already close to (shortcuts count)."""
        if self.back_index is None:
            return
        for i in range(0, self.back_index + 1):
            if distance(self.pos, self.crumbs[i]) <= NAV_ARRIVE_M:
                self.back_index = max(0, i - 1) if i > 0 else 0
                if i == 0:
                    self.arrived = True
                break

    def walked(self, metres, heading):
        """Advance the dead-reckoning position by metres along heading (also used by the tests)."""
        a = math.radians(heading)
        pieces = max(1, int(math.ceil(metres / NAV_CRUMB_SPACING_M)))   # a long jump still drops its crumbs
        for _ in range(pieces):
            self.pos[0] += metres / pieces * math.sin(a)
            self.pos[1] += metres / pieces * math.cos(a)
            if not self.leading_out:
                if self.crumbs and distance(self.pos, self.crumbs[-1]) >= NAV_CRUMB_SPACING_M:
                    self.crumbs.append([self.pos[0], self.pos[1]])
                    self.log_crumb(heading)
                    if len(self.crumbs) > NAV_MAX_CRUMBS:
                        self.crumbs = self.crumbs[:1] + self.crumbs[1::2]
            else:
                self._advance_back()
        self.dirty = True

    def start_distance(self):
        return distance(self.pos, self.crumbs[0]) if self.crumbs else None

    def start_bearing(self):
        if not self.crumbs or self.start_distance() < 0.5:
            return None
        return bearing_to(self.pos, self.crumbs[0])

    def back_target(self):
        if not self.leading_out or self.back_index is None:
            return None
        return self.crumbs[self.back_index]

    def distance_left(self):
        """Metres still to walk along the trail when leading out (else straight line to the start)."""
        if not self.crumbs:
            return None
        if self.back_index is None:
            return self.start_distance()
        d = distance(self.pos, self.crumbs[self.back_index])
        for i in range(self.back_index, 0, -1):
            d += distance(self.crumbs[i], self.crumbs[i - 1])
        return d

    # ---- update, once per main-loop pass --------------------------------------
    def update(self, now, steps, accel, read_heading):
        """steps = the program's step counter; accel = (ax, ay, az) or None; read_heading() = compass."""
        level = accel is not None and accel[2] > NAV_LEVEL_Z
        need_heading = self.recording or self.scan is not None
        if need_heading and level and now - self.last_heading_sample >= NAV_HEADING_SECONDS:
            self.last_heading_sample = now
            try:
                h = read_heading()
            except Exception as exc:
                self.log("nav heading: {}".format(exc))
                h = None
            if h is not None:
                self.heading_window = [(t, d) for t, d in self.heading_window if now - t <= 1.0] + [(now, h)]
                self.heading = circular_mean([d for _, d in self.heading_window])
                if self.scan is not None:
                    self._scan_sample(now, h)
        if self.last_steps is None or steps < self.last_steps:
            self.last_steps = steps           # first pass, or the pedometer was reset
        if steps > self.last_steps:
            new = steps - self.last_steps
            self.last_steps = steps
            if self.recording and self.heading is not None:
                self.walked(new * NAV_STEP_METERS, self.heading)
        if self.scan is not None and now >= self.scan["until"]:
            self._finish_scan(now)
        if self.dirty and now - self.last_save >= NAV_SAVE_SECONDS:
            self.save(now)

    # ---- turn scan -------------------------------------------------------------
    def start_scan(self, now):
        node = self.selected
        if node is None:
            return False
        self.scan = {"node": node, "until": now + NAV_SCAN_SECONDS, "bins": [[] for _ in range(NAV_SCAN_BINS)],
                     "seen_t": now, "heading": None}
        return True

    def _scan_sample(self, now, heading):
        scan = self.scan
        scan["heading"] = heading
        with self.lock:
            rec = self.nodes.get(scan["node"])
            fresh = [v for t, v in (rec["rssi"] if rec else []) if t > scan["seen_t"]]
            if rec and rec["rssi"]:
                scan["seen_t"] = max(scan["seen_t"], rec["rssi"][-1][0])
        if fresh:
            b = int(heading // (360.0 / NAV_SCAN_BINS)) % NAV_SCAN_BINS
            scan["bins"][b].extend(fresh)

    def _finish_scan(self, now):
        scan, self.scan = self.scan, None
        self.scan_result = self.scan_bearing(scan["bins"], scan["node"], now)
        self.scan_result["pos"] = list(self.pos)
        b = self.scan_result["bearing"]
        self.log_event("SCAN node {} {}".format(scan["node"], "no clear direction" if b is None
                                                else "bearing {:.0f}".format(b)))

    @staticmethod
    def scan_bearing(bins, node, now):
        width = 360.0 / len(bins)
        means = [(sum(v) / len(v)) if v else None for v in bins]
        filled = [(i, m) for i, m in enumerate(means) if m is not None]
        result = {"node": node, "t": now, "bearing": None, "spread": 0.0, "bins": len(filled)}
        if len(filled) < NAV_SCAN_MIN_BINS:
            return result
        top = max(m for _, m in filled)
        low = min(m for _, m in filled)
        result["spread"] = top - low
        if top - low < NAV_SCAN_MIN_SPREAD_DB:
            return result
        # weight the sectors within 3 dB of the best one, by how strong they are
        angles, weights = [], []
        for i, m in filled:
            if m >= top - 3.0:
                angles.append((i + 0.5) * width)
                weights.append(m - (top - 3.0) + 0.5)
        result["bearing"] = circular_mean(angles, weights)
        return result

    def scan_bearing_for(self, node, now):
        r = self.scan_result
        if (r is None or r["node"] != node or r["bearing"] is None or now - r["t"] > NAV_SCAN_VALID_SECONDS
                or distance(self.pos, r.get("pos", self.pos)) > NAV_SCAN_VALID_M):
            return None
        return r["bearing"]

    # ---- targets -------------------------------------------------------------
    def target_bearing(self, name, now):
        if name == "north":
            return 0.0
        if name == "start":
            return self.start_bearing()
        if name == "exit":
            node = self.exit_node()
            b = self.scan_bearing_for(node, now) if node is not None else None
            return b if b is not None else self.start_bearing()
        return None

    # ---- joystick (only reached when no alert owns the press) -----------------
    def press(self, direction, now=None):
        now = time.time() if now is None else now
        page = PAGES[self.page]
        if direction in ("left", "right"):
            self.page = (self.page + (1 if direction == "right" else -1)) % len(PAGES)
            letter, colour = PAGE_LETTERS[PAGES[self.page]]
            self.banner = (letter, colour, now + NAV_BANNER_SECONDS)
            return
        if page == "trail":
            if direction == "up":
                if not self.recording:
                    self.start_trail(now)
                else:
                    self.set_leading_out(not self.leading_out, now)
            elif direction == "down":
                if now - self.last_down <= NAV_CLEAR_DOUBLE_SECONDS and self.crumbs:
                    self.clear_trail(now)
                    self.last_down = 0.0
                else:
                    self.last_down = now
        elif page == "compass":
            if direction == "up":
                self.target = (self.target + 1) % len(TARGETS)
                self.dirty = True
        elif page == "finder":
            if direction == "up":
                ids = self.node_ids()
                if ids:
                    i = ids.index(self.selected) if self.selected in ids else -1
                    self.selected = ids[(i + 1) % len(ids)]
                    self.user_selected = True
                    self.scan = None
                    self.banner = (str(self.selected % 10), (255, 140, 0), now + NAV_BANNER_SECONDS)
            elif direction == "down":
                if self.scan is not None:
                    self.scan = None
                else:
                    self.start_scan(now)

    def keeps_screen_on(self):
        return NAV_VIEW_KEEPS_SCREEN_ON and (PAGES[self.page] in ("compass", "finder") or self.scan is not None)

    def banner_letter(self, now):
        if self.banner and now < self.banner[2]:
            return self.banner[0], self.banner[1]
        return None

    # ---- drawing (pure: returns 64 pixels) --------------------------------------
    def frame(self, now, heading):
        page = PAGES[self.page]
        if page == "trail":
            return self._frame_trail(now, heading)
        if page == "compass":
            return self._frame_compass(now, heading)
        return self._frame_finder(now, heading)

    def _frame_trail(self, now, heading):
        px = [BLACK] * 64
        blink = int(now * 2) % 2 == 0
        if not self.recording:
            # a dim footprint pair: "press UP at the entrance"
            for x, y in ((2, 2), (2, 3), (2, 4), (5, 3), (5, 4), (5, 5)):
                px[y * 8 + x] = (90, 90, 0)
            return px
        if self.arrived:
            for x, y in EDGE:
                px[y * 8 + x] = (0, 255, 60) if blink else (0, 80, 20)
            return px
        if self.leading_out:
            target = self.back_target()
            colour = (0, 255, 60)
        else:
            target = self.crumbs[0]
            colour = (0, 200, 255)
        # distance bar along the bottom row, 10 m per pixel, drawn first so the arrow stays on top
        left = self.distance_left() or 0.0
        for i in range(min(8, int(math.ceil(left / 10.0)))):
            px[7 * 8 + i] = (40, 40, 40)
        if target is not None and distance(self.pos, target) >= 0.5 and heading is not None:
            pointer(angle_diff(bearing_to(self.pos, target), heading), colour, px)
        centre = (60, 0, 60) if not self.leading_out else (60, 60, 0)
        if self.heading is None and blink:
            centre = (120, 0, 0)          # no level heading yet: hold the wrist flat
        for x, y in ((3, 3), (4, 3), (3, 4), (4, 4)):
            if px[y * 8 + x] == BLACK:
                px[y * 8 + x] = centre
        return px

    def _frame_compass(self, now, heading):
        name = TARGETS[self.target]
        colour = TARGET_COLORS[name]
        b = self.target_bearing(name, now)
        if heading is None:
            return [BLACK] * 64
        if b is None:
            # target not known yet: glow north dimly, blink the target colour in the centre
            px = edge_glow(angle_diff(0.0, heading), TARGET_COLORS["north"], level=NAV_GLOW_LEVEL // 2)
            if int(now * 2) % 2 == 0:
                px[3 * 8 + 3] = px[4 * 8 + 4] = _scale(colour, NAV_GLOW_LEVEL / 255.0)
            return px
        return edge_glow(angle_diff(b, heading), colour)

    def _frame_finder(self, now, heading):
        px = [BLACK] * 64
        node = self.selected
        if node is None:
            # nothing heard: a slow dim orange blink
            if int(now) % 2 == 0:
                px[3 * 8 + 3] = px[3 * 8 + 4] = px[4 * 8 + 3] = px[4 * 8 + 4] = (60, 30, 0)
            return px
        dbm, trend, lost = self.node_signal(node, now)
        if node == self.exit_node():
            px[0 * 8 + 6] = (0, 120, 30)              # exit beacon marker
        if lost:
            if int(now * 2) % 2 == 0:
                px[7 * 8 + 0] = (200, 0, 200)
        elif dbm is None:
            # heard, but no signal strength (old gateway or nRF24): grey bar
            if not self.has_rssi:
                for y in range(8):
                    px[y * 8 + 0] = (30, 30, 30)
        else:
            f = rssi_fraction(dbm)
            rows = int(round(f * 8))
            c = heat_color(f)
            for i in range(rows):
                px[(7 - i) * 8 + 0] = c
            if trend:
                px[0 * 8 + 7] = (255, 0, 0) if trend > 0 else (0, 60, 255)
        if self.scan is not None:
            done = sum(1 for b in self.scan["bins"] if b)
            for i in range(NAV_SCAN_BINS):
                ang = (i + 0.5) * 360.0 / NAV_SCAN_BINS
                rel = angle_diff(ang, heading) if heading is not None else ang
                x = int(round(4.5 + 2.6 * math.sin(math.radians(rel))))
                y = int(round(3.5 - 2.6 * math.cos(math.radians(rel))))
                if 1 <= x < 8 and 0 <= y < 8:
                    px[y * 8 + x] = heat_color(rssi_fraction(sum(self.scan["bins"][i]) / len(self.scan["bins"][i]))) \
                        if self.scan["bins"][i] else (25, 25, 25)
            if done < NAV_SCAN_MIN_BINS and int(now * 4) % 2 == 0:
                px[3 * 8 + 4] = px[4 * 8 + 5] = (255, 255, 255)   # keep turning
            return px
        b = self.scan_bearing_for(node, now)
        r = self.scan_result
        if b is not None and heading is not None:
            pointer(angle_diff(b, heading), (0, 255, 60) if node == self.exit_node() else (255, 140, 0),
                    px, cx=4.5, cy=3.5, radius=2.9)
        elif r is not None and r["node"] == node and r["bearing"] is None and now - r["t"] < 5.0:
            for i in range(5):                       # scan gave no clear direction: a dim yellow X
                px[(1 + i) * 8 + 2 + i] = (120, 120, 0)
                px[(1 + i) * 8 + 6 - i] = (120, 120, 0)
        return px

    # ---- logging ------------------------------------------------------------
    def log_crumb(self, heading):
        """One row per breadcrumb in nav_trail.csv (the site report reads X_m / Y_m by column name)."""
        try:
            path = os.path.join(os.path.dirname(self.path), "nav_trail.csv")
            new = not os.path.exists(path)
            with open(path, "a") as file:
                if new:
                    file.write("Timestamp,Heading_deg,Cumulative_Steps,X_m,Y_m\n")
                file.write("{},{:.1f},{},{:.2f},{:.2f}\n".format(
                    time.strftime("%Y-%m-%dT%H:%M:%S"), heading, self.last_steps if self.last_steps is not None else "",
                    self.pos[0], self.pos[1]))
        except OSError as exc:
            self.log("nav trail log: {}".format(exc))

    def log_event(self, text):
        try:
            path = os.path.join(os.path.dirname(self.path), "nav_events.csv")
            new = not os.path.exists(path)
            with open(path, "a") as file:
                if new:
                    file.write("Timestamp,Event,X_m,Y_m,Crumbs\n")
                file.write("{},{},{:.1f},{:.1f},{}\n".format(
                    time.strftime("%Y-%m-%dT%H:%M:%S"), text, self.pos[0], self.pos[1], len(self.crumbs)))
        except OSError as exc:
            self.log("nav log: {}".format(exc))
