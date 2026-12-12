"""Main-loop run of the v10.4 safety views with a scripted joystick (about 40 s, real time).
Run: python3 tests/smoke_safety.py urbex_wrist_computer_v10_4.py"""
import sys, os, tempfile, runpy, threading, time, csv, glob, json
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
subprocess.run = lambda *a, **k: None
src = open(sys.argv[1]).read()
letters = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')]
S = sense_hat.Stick
D = os.path.join(HOME, "urbex_data")
LOG = os.path.join(D, "safety_events.csv")

def press(d, at):
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))

def script(seq, start):
    n = start
    for d in seq:
        press(d, n); n += 3
    return n

n = script(["middle"] + ["right"] * letters.index("F") + ["middle"], 5)   # open the F view
n = script(["right", "up"], n + 5)      # still minutes 3 -> 4, arm
n = script(["up"], n + 20)              # armed: UP = test pre-alarm
S.limit = 10 ** 9

def kinds():
    try: return [r[1] for r in list(csv.reader(open(LOG)))[1:]]
    except OSError: return []

def driver():
    deadline = time.time() + 60
    while "MANDOWN_ALARM" not in kinds() and time.time() < deadline: time.sleep(0.1)
    m = S.calls + 5
    m = script(["right"], m)            # consumed by the alarm: must NOT change the minutes again
    m = script(["middle"] + ["left"] * (letters.index("F") - letters.index("I")) + ["middle"], m + 10)  # to I
    m = script(["left", "up"], m + 5)   # preset 120 -> 105 min, start
    m = script(["down"], m + 10)        # one DOWN: nothing
    m = script(["down"], m + 2)         # second DOWN within 2 s: stop
    S.limit = m + 40
threading.Thread(target=driver, daemon=True).start()
t0 = time.time()
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
print("ran %.0f s, %d loop passes" % (time.time() - t0, S.calls))
rows = list(csv.reader(open(LOG)))
for r in rows: print(",".join(r))
k = [r[1] for r in rows[1:]]
expect = ["MANDOWN_ARMED", "MANDOWN_WARN_TEST", "MANDOWN_ALARM", "MANDOWN_ACK", "CHECKIN_START", "CHECKIN_STOPPED"]
pos = [k.index(e) for e in expect]
assert pos == sorted(pos), ("order", k)
assert json.load(open(os.path.join(D, "mandown.json")))["still_minutes"] == 4, "alarm press was consumed"
assert json.load(open(os.path.join(D, "checkin.json"))) == {"minutes": 105}, open(os.path.join(D, "checkin.json")).read()
assert glob.glob(os.path.join(D, "alert_mandown_alarm_*.txt")), "report"
err = os.path.join(D, "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors, "main loop raised"
print("SMOKE OK")
