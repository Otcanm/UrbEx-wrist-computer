"""Main-loop run of the navigation view (about 20 s, real time): open B, start a trail, a module alert while
the trail page is on screen, the press that silences it, then the silent compass page.
Checks that the alert overlay owns the screen and the first press, and that nav never raises.
Run: python3 tests/smoke_nav.py urbex_wrist_computer_v10_6.py"""
import sys, os, tempfile, runpy, threading, time, json
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
subprocess.run = lambda *a, **k: None
src = open(sys.argv[1]).read()
letters = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')]
P = gpiozero.PINS; S = sense_hat.Stick; H = sense_hat.SenseHat
H.keep_history = True
marks = {}

def press(d, at):
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))

n = 5
for d in ["middle"] + ["right"] * letters.index("B") + ["middle"]:   # leave the clock, walk to B, open it
    press(d, n); n += 3
press("up", n); n += 3                     # start a trail here
P[17] = 1; P[27] = 1; P[22] = 0            # flame module plugged in (ID pins), DO idle
S.limit = 10 ** 9

def driver():
    while S.calls < n + 40: time.sleep(0.01)
    marks["trail"] = time.time()
    time.sleep(2.0)
    marks["fire"] = time.time(); P[17] = 0          # flame!
    time.sleep(3.0)
    marks["ack"] = time.time(); press("up", S.calls + 2)   # must only silence the alert, not touch the trail
    time.sleep(2.0)
    marks["compass"] = time.time(); press("right", S.calls + 2)
    time.sleep(3.0)
    marks["end"] = time.time(); S.limit = S.calls + 5
threading.Thread(target=driver, daemon=True).start()
t0 = time.time()
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
print("ran %.0f s, %d loop passes" % (time.time() - t0, S.calls))
hist = H.history
def between(a, b): return [f for (ts, _c, f) in hist if marks[a] <= ts < marks[b]]
trail = between("trail", "fire")
assert trail and any(f[3 * 8 + 3] == (60, 0, 60) for f in trail), "trail page: recording centre"
def is_overlay(f):
    outer = {p for i, p in enumerate(f) if not (i // 8 in (3, 4) and i % 8 in (3, 4))}
    return len(outer) == 1 and all(f[r * 8 + c] == (0, 0, 0) for r in (3, 4) for c in (3, 4))
late = [f for (ts, _c, f) in hist if marks["fire"] + 0.5 <= ts < marks["ack"]]
assert late and all(is_overlay(f) for f in late), "module alert overlay owns the whole screen"
d = os.path.join(HOME, "urbex_data")
state = json.load(open(os.path.join(d, "nav.json")))
print("nav.json:", state)
assert state["recording"] and not state["leading_out"], "the silencing press did not switch the trail to lead-out"
after = [f for (ts, _c, f) in hist if marks["compass"] + 1.5 <= ts < marks["end"]]
lit = [i for f in after for i, p in enumerate(f) if p != (0, 0, 0)]
assert after and lit and all(i // 8 in (0, 7) or i % 8 in (0, 7) or i in (27, 36) for i in lit), "compass: edge glow only"
log = open(os.path.join(d, "modules.csv")).read()
assert "ALERT_FLAME" in log and "ACK_FLAME" in log, "alert and ack logged"
ev = open(os.path.join(d, "nav_events.csv")).read(); print(ev)
assert "TRAIL_START" in ev and "LEAD_OUT" not in ev
err = os.path.join(d, "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors and "nav:" not in errors and "nav heading" not in errors, "main loop or nav raised"
print("SMOKE OK")
