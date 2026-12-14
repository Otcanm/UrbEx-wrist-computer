"""Main-loop run of the v10.6 cat (about 25 s, real time): boot logo, Z view, a module alert while the cat
is on screen, and the press that silences it. Checks that the alert overlay owns the screen and the press.
Run: python3 tests/smoke_cat.py urbex_wrist_computer_v10_6.py"""
import sys, os, tempfile, runpy, threading, time
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
subprocess.run = lambda *a, **k: None
src = open(sys.argv[1]).read()
letters = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')]
P = gpiozero.PINS; S = sense_hat.Stick; H = sense_hat.SenseHat
H.keep_history = True
EYE_IDLE, EYE_ALERT, HEART = (0, 210, 70), (255, 230, 0), (255, 20, 147)
marks = {}

def press(d, at):
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))

n = 5
for d in ["middle"] + ["right"] * letters.index("Z") + ["middle"]:   # leave the clock, walk to Z, open it
    press(d, n); n += 3
P[17] = 1; P[27] = 1; P[22] = 0          # flame module plugged in (ID pins), DO idle
S.limit = 10 ** 9

def driver():
    while S.calls < n + 40: time.sleep(0.01)
    marks["z_open"] = time.time()
    time.sleep(2.0)
    marks["fire"] = time.time(); P[17] = 0          # flame!
    time.sleep(3.0)
    marks["ack"] = time.time(); press("up", S.calls + 2)   # must only silence the alert, not pet the cat
    time.sleep(2.0)
    marks["after"] = time.time()
    time.sleep(6.0)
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
boot = [f for (_ts, calls, f) in hist if calls == 0]
print("boot frames: %d" % len(boot))
assert len(boot) >= 10 and any(f[3 * 8 + 2] == EYE_IDLE for f in boot) and boot[-1] == [(0, 0, 0)] * 64, "boot logo"
z = between("z_open", "fire")
assert z and any(f[3 * 8 + 2] == EYE_IDLE for f in z), "idle cat with green eyes"
during = between("fire", "ack")
def is_overlay(f):   # module alert: one colour (or dark) everywhere but a dark 2x2 centre
    outer = {p for i, p in enumerate(f) if not (i // 8 in (3, 4) and i % 8 in (3, 4))}
    return len(outer) == 1 and all(f[r * 8 + c] == (0, 0, 0) for r in (3, 4) for c in (3, 4))
overlay = [f for f in during if is_overlay(f)]
print("during alert: %d frames, %d full-screen overlay frames" % (len(during), len(overlay)))
late = [f for (ts, _c, f) in hist if marks["fire"] + 0.5 <= ts < marks["ack"]]
assert late and all(is_overlay(f) for f in late), "module alert overlay owns the whole screen, no cat pixels"
assert any(f[0] != (0, 0, 0) for f in late), "overlay flashes"
after = between("ack", "after")
assert any(f[2 * 8 + 2] == EYE_ALERT and f[3 * 8 + 2] == EYE_ALERT for f in after), "cat perked up after the alert"
assert all(HEART not in f for f in after), "the silencing press did not pet the cat"
calm = [f for (ts, _c, f) in hist if marks["ack"] + 7.0 <= ts < marks["end"]]
assert calm and any(f[3 * 8 + 2] == EYE_IDLE for f in calm), "back to idle after CAT_ALERT_SECONDS"
d = os.path.join(HOME, "urbex_data")
log = open(os.path.join(d, "modules.csv")).read(); print(log)
assert "ALERT_FLAME" in log and "ACK_FLAME" in log, "alert and ack logged"
err = os.path.join(d, "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors and "cat:" not in errors, "main loop raised"
print("SMOKE OK")
