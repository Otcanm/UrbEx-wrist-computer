"""Main-loop run of the cat's new parts (about 25 s, real time): a resumed check-in run shows as the tail,
DOWN walks the Z-view pages, UP starts the badge read-out, then a module alert fires mid-scroll.
The alert overlay must own the whole screen and the first press, and no cat sound may play during it.
Run: python3 tests/smoke_cat_more.py urbex_wrist_computer_v10_6.py"""
import sys, os, tempfile, runpy, threading, time, json
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
subprocess.run = lambda *a, **k: None
popens = []
class Proc:
    def __init__(s, args, **k): s.args = args; s.done = False; s.returncode = None; popens.append((time.time(), args))
    def poll(s): return 0 if s.done else None
    def terminate(s): s.done = True; s.returncode = -15
    def kill(s): s.done = True
    def wait(s, timeout=None): return s.returncode
    def communicate(s):
        time.sleep(0.3); s.done = True; s.returncode = 0; return (b"", b"")
subprocess.Popen = Proc
import shutil; shutil.which = lambda name: "/usr/bin/" + name
src = open(sys.argv[1]).read()
letters = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')]
os.makedirs(os.path.join(HOME, "urbex_data"), exist_ok=True)
json.dump({"minutes": 120, "deadline": time.time() + 3600, "total": 7200, "started": time.time() - 3600},
          open(os.path.join(HOME, "urbex_data", "checkin.json"), "w"))
P = gpiozero.PINS; S = sense_hat.Stick; H = sense_hat.SenseHat
H.keep_history = True
STAR = (255, 215, 0)
marks = {}
def press(d, at):
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))
n = 5
for d in ["middle"] + ["right"] * letters.index("Z") + ["middle"]:
    press(d, n); n += 3
P[17] = 1; P[27] = 1; P[22] = 0          # flame module (ID pins), DO idle
S.limit = 10 ** 9
def driver():
    while S.calls < n + 40: time.sleep(0.01)
    marks["z_open"] = time.time(); time.sleep(2.0)
    marks["badges"] = time.time(); press("down", S.calls + 2); time.sleep(1.0)
    marks["scroll"] = time.time(); press("up", S.calls + 2); time.sleep(0.6)
    marks["fire"] = time.time(); P[17] = 0; time.sleep(3.0)
    marks["ack"] = time.time(); press("up", S.calls + 2); time.sleep(1.0)
    marks["end"] = time.time(); S.limit = S.calls + 5
threading.Thread(target=driver, daemon=True).start()
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
hist = H.history
def between(a, b): return [f for (ts, _c, f) in hist if marks[a] <= ts < marks[b]]
coat, dark = (255, 140, 0), (110, 45, 0)
z = between("z_open", "badges")
assert z and all(f[56:59] == [coat] * 3 and f[59] == dark and f[60:64] == [(0, 0, 0)] * 4 for f in z), "tail: 1 h left of 2 h = half a tail"
b = [f for (ts, _c, f) in hist if marks["badges"] + 0.3 <= ts < marks["scroll"]]
assert b and all(f[0] == (0, 200, 255) and f[3] == (30, 30, 30) for f in b), "badges page (no badges yet)"
sc = [f for (ts, _c, f) in hist if marks["scroll"] + 0.3 <= ts < marks["fire"]]
assert sc and any(STAR in f for f in sc), "badge counts scrolling"
def is_overlay(f):
    outer = {p for i, p in enumerate(f) if not (i // 8 in (3, 4) and i % 8 in (3, 4))}
    return len(outer) == 1 and all(f[r * 8 + c] == (0, 0, 0) for r in (3, 4) for c in (3, 4))
late = [f for (ts, _c, f) in hist if marks["fire"] + 0.5 <= ts < marks["ack"]]
assert late and all(is_overlay(f) for f in late), "the alert overlay owns the screen, the scroll is gone"
cat_sounds = [(ts, a) for ts, a in popens if any(".cat_" in str(x) for x in a)]
assert not [1 for ts, _ in cat_sounds if marks["fire"] <= ts < marks["ack"] + 0.2], "no cat sound during the alert"
tones = [ts for ts, a in popens if any(".tone_" in str(x) for x in a)]
assert any(marks["fire"] <= ts < marks["ack"] for ts in tones), "the alarm beep played"
d = os.path.join(HOME, "urbex_data")
log = open(os.path.join(d, "modules.csv")).read()
assert "ALERT_FLAME" in log and "ACK_FLAME" in log, "alert and ack logged"
err = os.path.join(d, "errors.log"); errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors and "cat" not in errors, "main loop raised"
print("cat sounds played:", [os.path.basename(a[-1]) for _, a in cat_sounds])
print("SMOKE OK")
