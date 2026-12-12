"""Navigation (menu B, urbex_nav.py): trail back out, silent compass, exit beacon, node finder and turn scan.
Simulated time, no hardware. Run: python3 tests/test_nav.py urbex_wrist_computer_v10_6.py"""
import sys, os, importlib.util, tempfile, json, math, struct
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat
spec = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
N = w.urbex_nav
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1
def valid(frame):
    return len(frame) == 64 and all(len(p) == 3 and all(isinstance(v, int) and 0 <= v <= 255 for v in p) for p in frame)
def near(a, b, tol):
    return abs(N.angle_diff(a, b)) <= tol
LEVEL = (0.0, 0.0, 1.0)
HANGING = (0.0, -1.0, 0.1)
black = (0, 0, 0)
t = 3_000_000.0

# ---------------- wiring ----------------
letters = [m[0] for m in w.menu_items]
check("B" in letters and w.menu_items[letters.index("B")][2] is w.draw_nav, "menu letter B = navigation")
check(len(set(letters)) == len(letters), "menu letters still unique")

# ---------------- geometry ----------------
check(abs(N.bearing_to((0, 0), (0, 10)) - 0) < 1e-6 and abs(N.bearing_to((0, 0), (10, 0)) - 90) < 1e-6
      and abs(N.bearing_to((0, 0), (-10, -10)) - 225) < 1e-6, "bearing_to: north 0, east 90, south-west 225")
check(N.angle_diff(10, 350) == 20 and N.angle_diff(350, 10) == -20, "angle_diff wraps")
check(near(N.circular_mean([350, 10]), 0, 0.01), "circular mean across north")

# ---------------- walking a trail ----------------
def walk(nav, steps_now, heading, accel=LEVEL, passes=6, dt=0.3):
    """A few main-loop passes with the wrist level at heading, then the pedometer jumps to steps_now."""
    global t
    for _ in range(passes):
        t += dt; nav.update(t, nav.last_steps if nav.last_steps is not None else 0, accel, lambda: heading)
    t += dt; nav.update(t, steps_now, accel, lambda: heading)

path = os.path.join(HOME, "nav_a.json")
nav = N.Navigator(path)
nav.update(t, 100, LEVEL, lambda: 0.0)
check(not nav.recording and nav.frame(t, 0.0)[2 * 8 + 2] != black, "no trail: footprint hint")
nav.press("up", t)
check(nav.recording and nav.crumbs == [[0.0, 0.0]], "UP on the trail page starts a trail here")
walk(nav, 100 + 40, 0.0)                     # 40 steps north = 30 m
check(abs(nav.pos[1] - 30.0) < 0.01 and abs(nav.pos[0]) < 0.01, "30 m north")
walk(nav, 140 + 20, 90.0)                    # 20 steps east = 15 m
check(abs(nav.pos[0] - 15.0) < 0.01, "then 15 m east")
check(len(nav.crumbs) >= 10, "a crumb every few metres (%d)" % len(nav.crumbs))
rows = open(os.path.join(HOME, "nav_trail.csv")).read().splitlines()
check(rows[0] == "Timestamp,Heading_deg,Cumulative_Steps,X_m,Y_m" and len(rows) == len(nav.crumbs), "nav_trail.csv: one row per crumb")
check(abs(float(rows[-1].split(",")[3]) - nav.pos[0]) < 3.1, "nav_trail.csv has X_m / Y_m")
check(near(nav.start_bearing(), 180 + math.degrees(math.atan2(15, 30)), 0.5), "start is back south-south-west")
check(abs(nav.start_distance() - math.hypot(15, 30)) < 0.01, "straight-line distance to the start")
# heading only trusted with the screen level: a hanging arm keeps the last good heading
walk(nav, 160 + 4, 270.0, accel=HANGING)
check(abs(nav.pos[0] - 18.0) < 0.01, "hanging arm: steps follow the last level heading (east), not the garbage one")
nav.update(t + 0.1, 10, LEVEL, lambda: 90.0); t += 0.1
check(nav.last_steps == 10 and abs(nav.pos[0] - 18.0) < 0.01, "pedometer reset is not a jump")
# arrow points back to the start
f = nav.frame(t, 0.0)
check(valid(f) and any(f[y * 8 + x] == (0, 200, 255) for y in range(5, 8) for x in range(0, 4)), "arrow toward the start (down-left)")
check(f[7 * 8 + 0] != black and f[7 * 8 + 3] != black, "distance bar on the bottom row (about 35 m)")

# persistence
nav.save(t)
again = N.Navigator(path)
check(again.recording and len(again.crumbs) == len(nav.crumbs) and abs(again.pos[0] - 18.0) < 0.01, "trail survives a restart")

# ---------------- lead me out ----------------
nav.press("up", t)
check(nav.leading_out and nav.back_index is not None, "UP again = lead me out")
crumbs_before = len(nav.crumbs)
first_target = list(nav.back_target())
check(N.distance(nav.pos, first_target) > N.NAV_ARRIVE_M, "first target is a crumb you are not standing on")
heads = []
for _ in range(200):                         # follow the arrow, one step at a time
    tgt = nav.back_target()
    b = N.bearing_to(nav.pos, tgt)
    heads.append(b)
    walk(nav, nav.last_steps + 1, b, passes=4, dt=0.26)
    if nav.arrived:
        break
check(nav.arrived and nav.start_distance() <= N.NAV_ARRIVE_M + 0.01, "following the arrow gets you back to the start")
check(len(nav.crumbs) == crumbs_before, "no new crumbs while leading out")
check(any(near(h, 270, 5) for h in heads) and any(near(h, 180, 5) for h in heads), "went back west, then south")
f = nav.frame(t, 0.0)
check(all(f[y * 8 + x] != black for x, y in N.EDGE) or all(f[y * 8 + x] in ((0, 255, 60), (0, 80, 20)) for x, y in N.EDGE),
      "arrived: green ring")
# clear needs two DOWNs
nav.press("down", t)
check(nav.crumbs, "one DOWN does not clear")
nav.press("down", t + 3.0)
check(nav.crumbs, "two DOWNs far apart do not clear")
nav.press("down", t + 3.5)
check(not nav.crumbs and not nav.recording, "DOWN twice clears the trail")
check(not N.Navigator(path).recording, "cleared trail stays cleared after a restart")
json.dump({"crumbs": "bad"}, open(path, "w")); check(not N.Navigator(path).recording, "bad nav.json ignored")

# ---------------- silent compass ----------------
nav = N.Navigator(os.path.join(HOME, "nav_b.json"))
nav.press("right", t)
check(N.PAGES[nav.page] == "compass" and nav.banner_letter(t) == ("C", N.PAGE_LETTERS["compass"][1]), "RIGHT: compass page, letter C")
check(nav.banner_letter(t + 1.0) is None, "page letter goes away")
f = nav.frame(t + 1, 0.0)
lit = [i for i, p in enumerate(f) if p != black]
check(valid(f) and lit and all(i // 8 == 0 or i % 8 in (0, 7) for i in lit), "facing north: only the top edge glows")
check(max(max(p) for p in f) <= N.NAV_GLOW_LEVEL, "glow stays dim")
f = nav.frame(t + 1, 90.0)
lit = [i for i, p in enumerate(f) if p != black]
check(lit and all(i % 8 == 0 for i in lit), "facing east: north glows on the left edge")
nav.press("up", t)
check(N.TARGETS[nav.target] == "start", "UP: target = trail start")
f = nav.frame(t + 0.25, 0.0)
check(valid(f) and f[3 * 8 + 3] != black, "no trail yet: centre blinks the target colour")
nav.press("up", t)
check(N.TARGETS[nav.target] == "exit", "UP: target = exit beacon")
check(nav.keeps_screen_on(), "compass page keeps the screen on")
nav.press("left", t)
check(N.PAGES[nav.page] == "trail" and not nav.keeps_screen_on(), "trail page lets the screen sleep")

# ---------------- node finder ----------------
nav = N.Navigator(os.path.join(HOME, "nav_c.json"))
nav.page = N.PAGES.index("finder")
f = nav.frame(t, 0.0); check(valid(f), "nothing heard: valid frame")
nav.heard(1, w.STATE_ARMED, 3900, t)
check(nav.selected == 1, "first node heard is selected")
f = nav.frame(t, 0.0)
check(all(f[y * 8] == (30, 30, 30) for y in range(8)), "no RSSI lines (old gateway): grey bar")
nav.heard(3, N.STATE_BEACON, 3900, t)
check(nav.exit_node() == 3 and nav.selected == 3, "a beacon node becomes the exit and the finder jumps to it")
for i in range(10):
    nav.heard(3, N.STATE_BEACON, 3900, t + i); nav.rssi(-85, node=3, now=t + i)
for i in range(10, 13):
    nav.heard(3, N.STATE_BEACON, 3900, t + i); nav.rssi(-60, node=3, now=t + i)
dbm, trend, lost = nav.node_signal(3, t + 12)
check(dbm == -60 and trend == 1 and not lost, "warmer: -85 -> -60 dBm")
f = nav.frame(t + 12, 0.0)
check(f[0 * 8 + 7] == (255, 0, 0), "warmer pixel red")
bar = sum(1 for y in range(8) if f[y * 8] != black)
check(bar == round(N.rssi_fraction(-60) * 8) and f[0 * 8 + 6] == (0, 120, 30), "heat bar height, exit marker")
dbm, trend, lost = nav.node_signal(3, t + 12 + N.NAV_NODE_LOST_SECONDS + 1)
check(lost and dbm is None, "no packet for 10 s = lost")
nav.press("up", t + 13)
check(nav.selected == 1 and nav.user_selected and nav.banner_letter(t + 13)[0] == "1", "UP: next node, digit shown")
nav.heard(3, N.STATE_BEACON, 3900, t + 14)
check(nav.selected == 1, "a picked node stays picked")
check(N.Navigator(os.path.join(HOME, "nav_c.json")).selected is None, "node choice is not persisted")

# ---------------- turn scan ----------------
def run_scan(nav, node, peak_bearing, spread_db, start):
    """Turn once around in NAV_SCAN_SECONDS; the node's RSSI is strongest when facing peak_bearing."""
    nav.selected = node
    nav.press("down", start)
    check(nav.scan is not None, "DOWN in the finder starts a turn scan")
    tt = start; heading = 0.0
    while nav.scan is not None:
        tt += 0.25
        heading = (360.0 * (tt - start) / (N.NAV_SCAN_SECONDS * 0.9)) % 360.0
        if int(tt * 4) % 2 == 0:             # a packet twice a second
            facing = math.cos(math.radians(N.angle_diff(heading, peak_bearing)))
            nav.heard(node, N.STATE_BEACON, 3900, tt); nav.rssi(int(-75 + spread_db / 2 * facing), node=node, now=tt)
        nav.update(tt, nav.last_steps or 0, LEVEL, lambda: heading)
        if tt - start < 3:
            check(valid(nav.frame(tt, heading)), "scan frame valid")
    return tt
end = run_scan(nav, 3, 120.0, 14, t + 100)
r = nav.scan_result
check(r["bearing"] is not None and near(r["bearing"], 120, 20), "scan finds the bearing (%s)" % r["bearing"])
check(near(nav.target_bearing("exit", end), 120, 20), "exit target uses the scan bearing")
f = nav.frame(end, 120.0)
check(any(f[y * 8 + x] == (0, 255, 60) for y in range(0, 2) for x in range(3, 7)), "finder arrow points ahead when facing it")
check(nav.scan_bearing_for(3, end + N.NAV_SCAN_VALID_SECONDS + 1) is None, "scan bearing expires")
end = run_scan(nav, 3, 0.0, 1, end + 300)
check(nav.scan_result["bearing"] is None, "flat signal: no clear direction")
f = nav.frame(end + 0.5, 0.0)
check(f[1 * 8 + 2] == (120, 120, 0), "no direction: yellow X")
nav.press("down", end + 10); nav.press("down", end + 10.5)
check(nav.scan is None, "DOWN again cancels a scan")
res = N.Navigator.scan_bearing([[-70]] * 3 + [[]] * 9, 3, t)
check(res["bearing"] is None, "too few sectors: no result")

# exit target falls back to the trail start without a scan
nav = N.Navigator(os.path.join(HOME, "nav_d.json"))
nav.start_trail(t); nav.walked(20, 0.0)
check(near(nav.target_bearing("exit", t), 180, 0.5), "exit without a scan = the way to the trail start")

# ---------------- TripwireLink: beacon packets and Q lines ----------------
def pkt_line(node, state, ptype=1):
    body = struct.pack("<BBBBHHHH", w.PKT_MAGIC, ptype, node, state, 7, 3900, 0, 0)
    return b"P" + (body + bytes([w.crc8(body)])).hex().encode()
w.nav = N.Navigator(os.path.join(HOME, "nav_e.json"))
link = w.TripwireLink()
link._handle_gateway_line(pkt_line(1, w.STATE_ARMED)); link._handle_gateway_line(b"Q-71")
link._handle_gateway_line(pkt_line(3, N.STATE_BEACON)); link._handle_gateway_line(b"Q-58")
link._handle_gateway_line(b"Q-40")           # a stray Q without a packet before it: ignored
check(set(link.nodes) == {1}, "the beacon is not a tripwire node")
check(not link.alarm_active and link.state == w.STATE_ARMED, "the beacon raises no alarm and leaves the state alone")
check([v for _, v in w.nav.nodes[1]["rssi"]] == [-71] and [v for _, v in w.nav.nodes[3]["rssi"]] == [-58],
      "each Q line goes to the packet just before it")
check(w.nav.nodes[3]["beacon"] and w.nav.exit_node() == 3, "beacon seen by the finder")
link._handle_gateway_line(b"P00"); link._handle_gateway_line(b"Q-50")
check(len(w.nav.nodes[3]["rssi"]) == 1, "Q after a bad packet line is dropped")
link._handle_gateway_line(b"Qxyz")
link.arm(); link._handle_gateway_line(pkt_line(1, w.STATE_ARMING)); link._handle_gateway_line(pkt_line(3, N.STATE_BEACON))
check(link.pending_cmd == w.CMD_NOP, "ARM completes even though the beacon never arms")
link.nodes[1]["last_rx"] -= 100; link._check_link()
check(link.alarm_kind == "LINK_LOST" and set(link.nodes) == {1}, "link-lost logic still only for tripwire nodes")

# draw_nav through the real Sense HAT fake
w.nav = N.Navigator(os.path.join(HOME, "nav_f.json"))
w.draw_nav(); check(valid(sense_hat.SenseHat.last), "draw_nav paints a frame")
n0 = len(sense_hat.SenseHat.letters); w.nav.press("right"); w.draw_nav()
check(sense_hat.SenseHat.letters[n0:] == ["C"], "draw_nav shows the page letter after RIGHT")
w.update_nav()
print("PASS %d checks" % ok)
