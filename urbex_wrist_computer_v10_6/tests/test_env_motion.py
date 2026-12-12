"""Mould warning, auto-rotate and wrist gestures (urbex_env_motion.py). Simulated time, no hardware.
Run: python3 tests/test_env_motion.py urbex_wrist_computer_v10_6.py"""
import sys, os, importlib.util, tempfile, csv, collections
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat
spec = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
E = w.envmotion
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1

check(E is not None, "add-on module loads next to the program")
FACE_UP = (0.0, 0.0, 1.0)
t0 = 3_000_000.0

# ---------------- mould ----------------
check(abs(E.corrected_rh(50.0, 25.0, 25.0) - 50.0) < 1e-9, "no board heat: RH unchanged")
check(E.corrected_rh(50.0, 30.0, 22.0) > 70.0, "warm sensor reads low: corrected RH goes up")
check(E.corrected_rh(90.0, 35.0, 15.0) == 100.0 and E.corrected_rh(-3, None, None) == 0.0, "clamped 0..100")

def feed(m, start, minutes, rh_fn, temp=18.0):
    events, t = [], start
    for i in range(int(minutes * 60 / E.MOULD_SAMPLE_SECONDS) + 1):
        t = start + i * E.MOULD_SAMPLE_SECONDS
        r = m.add(t, rh_fn(i), temp if not callable(temp) else temp(i))
        if r: events.append((t, r))
    return events, t

M = E.MouldWatch
m = M(); ev, t = feed(m, t0, E.MOULD_WINDOW_MINUTES - 1, lambda i: 85.0)
check(m.level == M.NONE and not ev, "high but under the window: nothing yet")
ev, t = feed(m, t + 30, 2, lambda i: 85.0)
check(m.level == M.LIKELY and [r for _, r in ev] == [M.LIKELY], "85 % steady for the window: LIKELY, raised once")
ev, t = feed(m, t + 30, 10, lambda i: 84.0)
check(m.level == M.LIKELY and not ev, "stays LIKELY without raising again")
ev, t = feed(m, t + 30, 25, lambda i: 78.0)
check(m.level == M.LIKELY, "78 % average: inside the clear margin, still LIKELY")
ev, t = feed(m, t + 30, 25, lambda i: 72.0)
check(m.level == M.POSSIBLE and not ev, "72 %: drops to POSSIBLE (no buzz on the way down)")
ev, t = feed(m, t + 30, 25, lambda i: 55.0)
check(m.level == M.NONE, "dry room: clears")

m = M(); feed(m, t0, 25, lambda i: 74.0)
check(m.level == M.POSSIBLE, "74 % steady: POSSIBLE")
m = M(); feed(m, t0, 25, lambda i: 82.0 + (8 if i % 2 else 0))
check(m.level == M.NONE, "high but swinging 8 %: not steady (moving air / walking around)")
m = M(); feed(m, t0, 25, lambda i: 85.0, temp=lambda i: 15.0 + i * 0.1)
check(m.level == M.NONE, "temperature drifting 5 C: not one closed room")
m = M(); feed(m, t0, 25, lambda i: 90.0 if i < 30 else 60.0)
check(m.level == M.NONE, "walked out of the damp room before the window filled")
m = M(); m.add(t0, None, 20); m.add(t0 + 1, 140.0, 20)
check(m.samples == [], "bad readings ignored")
m = M(); check(m.due(t0), "first reading due at once"); m.add(t0, 50, 20)
check(not m.due(t0 + E.MOULD_SAMPLE_SECONDS - 1) and m.due(t0 + E.MOULD_SAMPLE_SECONDS), "then every MOULD_SAMPLE_SECONDS")

# ---------------- auto-rotate ----------------
A = E.AutoRotate
r = A()
check(r.desired(FACE_UP) is None and r.desired(None) is None, "flat or no sample: no opinion")
check(r.desired((0.0, 0.7, 0.7)) == 0, "bottom edge low: upright as mounted")
check(r.desired((0.0, -0.7, 0.7)) == 180, "top edge low: flip")
check(r.desired((0.7, 0.0, 0.7)) is None, "sideways lean with only 0/180 allowed: no opinion")
check(r.update(t0, (0.0, -0.7, 0.7)) == 0, "flip waits ...")
check(r.update(t0 + E.AUTO_ROTATE_HOLD_SECONDS - 0.1, (0.0, -0.7, 0.7)) == 0, "... for the hold time")
check(r.update(t0 + E.AUTO_ROTATE_HOLD_SECONDS + 0.01, (0.0, -0.7, 0.7)) == 180, "then flips")
check(r.update(t0 + 5, FACE_UP) == 180, "laid flat: keeps the last turn")
r.update(t0 + 6, (0.0, 0.7, 0.7)); check(r.update(t0 + 6.5, (0.0, -0.7, 0.7)) == 180, "a short lean back is ignored")
r.update(t0 + 7, (0.0, 0.7, 0.7)); check(r.update(t0 + 8.1, (0.0, 0.7, 0.7)) == 0, "a held lean turns it back")
r.update(t0 + 9, (0.0, -0.7, 0.7)); r.update(t0 + 10.1, (0.0, -0.7, 0.7))
check(r.update(t0 + 10.2, (0.0, -0.7, 0.7), locked=True) == 0, "locked view: back to mounted at once")
check(r.map_direction("up") == "up", "turn 0: stick unchanged")
r.rel = 180
check([r.map_direction(d) for d in ("up", "down", "left", "right", "middle")] == ["down", "up", "right", "left", "middle"],
      "turn 180: stick flipped, middle kept")
for rel, m_ in E.STICK_MAPS.items():
    if m_:
        check(sorted(m_.values()) == sorted(m_.keys()) == ["down", "left", "right", "up"], "stick map %d is a 1:1 turn" % rel)
check(all(E.STICK_MAPS[90][E.STICK_MAPS[270][d]] == d for d in E.STICK_MAPS[90]), "90 and 270 undo each other")
saved = E.AUTO_ROTATE_ANGLES; E.AUTO_ROTATE_ANGLES = (0, 90, 180, 270)
check(A().desired((0.7, 0.0, 0.7)) == 270 and A().desired((-0.7, 0.0, 0.7)) == 90, "sideways turns when allowed")
E.AUTO_ROTATE_ANGLES = saved
E.AUTO_ROTATE_FLIP_SENSE = True; check(A().desired((0.0, -0.7, 0.7)) == 0, "FLIP_SENSE inverts the axis sense")
E.AUTO_ROTATE_FLIP_SENSE = False

# ---------------- gestures ----------------
G = E.GestureDetector
def run(g, samples, start=t0, dt=0.07):
    out = []
    for i, a in enumerate(samples):
        k = g.update(start + i * dt, a)
        if k: out.append(k)
    return out
AWAY = (0.0, 0.97, 0.05)
flick = [FACE_UP] * 8 + [(0.0, 0.6, 0.6), AWAY, (0.0, 0.6, 0.6)] + [FACE_UP] * 4
check(run(G(), flick) == [G.FLICK], "look at it, roll away and back fast: FLICK")
check(run(G(), [FACE_UP] * 2 + flick[8:]) == [], "not looking at it first (under FLICK_READY_SECONDS): nothing")
slow = [FACE_UP] * 8 + [AWAY] * 15 + [FACE_UP] * 4
check(run(G(), slow) == [], "slow turn over and back (> FLICK_MAX_SECONDS): nothing")
check(run(G(), [FACE_UP] * 8 + [(0.0, 0.6, 0.6)] * 3 + [FACE_UP] * 4) == [], "small wobble (never past FLICK_AWAY_Z): nothing")
check(run(G(), flick + [FACE_UP] * 10 + flick) == [G.FLICK, G.FLICK], "two flicks two seconds apart: two markers")
check(run(G(), flick[:14] + flick[2:14], dt=0.05) == [G.FLICK], "inside GESTURE_COOLDOWN_SECONDS: only one")
walk = [(0.0, 0.95 + 0.3 * ((i % 6) / 6.0), 0.1) for i in range(120)]
check(run(G(), walk) == [], "arm hanging while walking: nothing")
shake = [FACE_UP] * 5 + [(1.4 if i % 2 else -1.2, 0.0, 1.0) for i in range(8)] + [FACE_UP] * 5
check(run(G(), shake) == [G.SHAKE], "fast side-to-side shake: SHAKE")
check(run(G(), [FACE_UP] * 5 + [(1.4 if i % 2 else -1.2, 0.0, 1.0) for i in range(3)] + [FACE_UP] * 5) == [], "two swings: nothing")
check(run(G(), [FACE_UP] * 5 + [(1.4 if (i // 6) % 2 else -1.2, 0.0, 1.0) for i in range(30)]) == [], "slow sway: nothing")
check(run(G(), [FACE_UP] * 5 + [(0.0, 0.0, 3.0), FACE_UP, FACE_UP] + [FACE_UP] * 20) == [], "one jolt (a bump or a fall): nothing")
check(G().update(t0, None) is None, "no sample: nothing")

# ---------------- glue on the real program ----------------
class FakeAudio:
    def __init__(s, kind): s.kind = kind; s.stopped = 0
    def playing(s, kind=None): return s.kind is not None and (kind is None or kind == s.kind)
    def stop(s): s.stopped += 1; s.kind = None
buzzes = []
w.alert_pattern = lambda p, sound=False: buzzes.append((p, sound))
w.flash_confirm = lambda c: None
w.checkin = w.CheckInTimer(); w.mandown = w.ManDownMonitor()
w.tripwire = None; w.module_port = None
X = E.Extras(vars(w)); w.extras = X
E.MOULD_ENABLED = False
def marker_labels():
    path = os.path.join(w.DATA_DIR, "markers.csv")
    if not os.path.exists(path): return []
    return [row[1] for row in list(csv.reader(open(path)))[1:]]
def drive(samples, start, dt=0.07):
    for i, a in enumerate(samples):
        w.last_accel = a; X.update(start + i * dt)
    return start + len(samples) * dt

w.in_sensor_view = False
n0 = len(marker_labels()); t = drive(flick, t0)
check(marker_labels()[n0:] == ["POINT_OF_INTEREST"] and X.last_gesture[1] == "FLICK", "flick at the menu drops a marker")
check(buzzes and not buzzes[-1][1], "flick confirms with a haptic buzz, no speaker sound")
w.audio_out = FakeAudio("note"); t = drive(shake, t + 3)
check(w.audio_out.stopped == 1 and X.last_gesture[2] == "silenced", "shake stops a playing voice note")
w.audio_out = FakeAudio("tone"); t = drive(shake, t + 3)
check(w.audio_out.stopped == 0 and X.last_gesture[2] == "nothing", "shake never stops an alarm beep")
w.audio_out = FakeAudio(None); t = drive(shake, t + 3)
check(w.audio_out.stopped == 0, "shake with nothing playing does nothing")

# Safety alarms: gestures are off, and stay off for a while afterwards
real_top = w.top_safety_alert
for alarm in ("MANDOWN_ALARM", "CHECKIN_OVERDUE", "MANDOWN_WARNING", "CHECKIN_DUE"):
    w.top_safety_alert = lambda a=alarm: a
    w.audio_out = FakeAudio("note"); n0 = len(marker_labels()); X.last_gesture = None
    t = drive(flick + shake, t + 3)
    check(X.last_gesture is None and len(marker_labels()) == n0 and w.audio_out.stopped == 0,
          "%s on: no gesture does anything" % alarm)
w.top_safety_alert = real_top
t = drive(flick + shake, t)
check(X.last_gesture is None, "still off just after the alarm cleared")
t = drive([FACE_UP] * int(E.GESTURE_AFTER_ALARM_SECONDS / 0.07 + 2), t)
t = drive(flick, t); check(X.last_gesture and X.last_gesture[1] == "FLICK", "back on after GESTURE_AFTER_ALARM_SECONDS")
class Trip: alarm_active = True
w.tripwire = Trip(); X.last_gesture = None; w.audio_out = FakeAudio("note")
t = drive([FACE_UP] * 3 + shake, t + 20)
check(X.last_gesture is None and w.audio_out.stopped == 0, "tripwire alarm on: shake does nothing")
w.tripwire = None
w.top_safety_alert = lambda: 1 / 0
check(X.alarm_on(t), "an error while checking alarms counts as an alarm (fail safe)")
w.top_safety_alert = real_top
# Safety state untouched by any of this
check(w.mandown.state == w.ManDownMonitor.IDLE if hasattr(w.ManDownMonitor, "IDLE") else True, "man-down left alone")
check(w.checkin.state == w.CheckInTimer.IDLE, "check-in left alone")

# Views: games and the level view have no gestures; tilt views lock rotation
t += 20; w.in_sensor_view = True; w.active_game = "marble"; X.last_gesture = None
t = drive(flick, t); check(X.last_gesture is None, "no gestures while a game is open")
w.active_game = None; w.current_index = [m[0] for m in w.menu_items].index("D")
t = drive(flick, t + 2); check(X.last_gesture is None, "no gestures in the level view")

rotations = []
w.sense.set_rotation = lambda r, redraw=True: rotations.append(r)
X.applied_rotation = None
w.current_index = [m[0] for m in w.menu_items].index("H")
t = drive([(0.0, -0.7, 0.7)] * 20, t + 2)
check(rotations[-1] == (w.DISPLAY_ROTATION + 180) % 360 and X.rotate.rel == 180, "H view, top edge low: screen flips")
Ev = collections.namedtuple("InputEvent", "timestamp direction action")
got = X.remap([Ev(1, "up", "pressed"), Ev(2, "middle", "released")])
check([e.direction for e in got] == ["down", "middle"] and got[0].action == "pressed", "joystick follows the flip")
check(w.remap_stick([Ev(1, "left", "pressed")])[0].direction == "right", "the main loop hook remaps too")
class PlainEv:
    direction, action = "right", "pressed"
check(X.remap([PlainEv()])[0].direction == "left", "non-namedtuple events remapped too")
w.current_index = [m[0] for m in w.menu_items].index("C")
t = drive([(0.0, -0.7, 0.7)] * 3, t)
check(rotations[-1] == w.DISPLAY_ROTATION and X.rotate.rel == 0, "compass view: back to the mounted rotation")
n = len(rotations); t = drive([(0.0, -0.7, 0.7)] * 3, t)
check(len(rotations) == n, "set_rotation only called on a change")
w.in_sensor_view = False; t = drive([(0.0, 0.7, 0.7)] * 20, t)
check(X.rotate.rel == 0 and X.remap([Ev(1, "up", "pressed")])[0].direction == "up", "upright: stick as mounted")
E.AUTO_ROTATE_ENABLED = False; t = drive([(0.0, -0.7, 0.7)] * 20, t)
check(X.rotate.rel == 0, "AUTO_ROTATE_ENABLED = False keeps it fixed")
E.AUTO_ROTATE_ENABLED = True

# Mould through the glue: corrected reading, buzz + marker once, H view block
E.MOULD_ENABLED = True
X.mould = E.MouldWatch(); buzzes.clear()
w.sense.get_humidity = lambda: 68.0
w.sense.get_temperature_from_humidity = lambda: 26.0
w.get_calibrated_temp = lambda: 20.0
n0 = len(marker_labels()); t = t + 100
for i in range(int(E.MOULD_WINDOW_MINUTES * 60 / E.MOULD_SAMPLE_SECONDS) + 3):
    w.last_accel = FACE_UP; X.update(t + i * E.MOULD_SAMPLE_SECONDS)
check(X.mould.samples[-1][1] > 85, "68 % on a 6 C warm board = about 97 % in the room")
check(X.mould.level == E.MouldWatch.LIKELY, "LIKELY through the glue")
check(marker_labels()[n0:] == ["MOULD_RISK"], "one MOULD_RISK marker")
check(len(buzzes) == 1 and buzzes[0][1] is False, "one haptic buzz, no speaker (a notice, not an alarm)")
px = [(0, 0, 0)] * 64
import time as _t
X.decorate_humidity(px)
check(all(px[i] in ((120, 200, 0), (0, 0, 0)) for i in (6, 7, 14, 15)) and px[0] == (0, 0, 0), "H view: block top right")
X.mould.level = E.MouldWatch.POSSIBLE; px = [(9, 9, 9)] * 64; X.decorate_humidity(px)
check(px[7] == (170, 120, 0) and px[5] == (9, 9, 9), "POSSIBLE: amber block")
X.mould.level = E.MouldWatch.NONE; px = [(9, 9, 9)] * 64; X.decorate_humidity(px)
check(px == [(9, 9, 9)] * 64, "no risk: H view unchanged")
w.draw_humidity(); check(len(sense_hat.SenseHat.last) == 64, "draw_humidity still draws with the hook")
w.sense.get_temperature_from_humidity = lambda: 1 / 0
X.mould.last_sample = None; X.update(t + 99999)
check(True, "sensor error inside the add-on does not raise")

# Errors never escape
logged = []
w.log_error = lambda m_: logged.append(m_)
X.app._ns["sense"] = None
X.update(t + 200000)
check(logged, "a broken Sense HAT is logged, not raised")
print("PASS %d checks" % ok)
