"""Main-loop run of the site journal (about 20 s, real time): open J, spell a new site, start the trip,
drop a marker in M, come back, a module alert while the J view is open (it must own the screen and the
press), then LEFT, LEFT ends the trip and the report is written.
Run: python3 tests/smoke_journal.py urbex_wrist_computer_v10_6.py"""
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
j, m = letters.index("J"), letters.index("M")
seq = ["middle"] + ["right"] * j + ["middle"]                 # leave the clock, walk to J, open it
seq += ["up", "right", "down", "right", "up", "up", "right"]   # '+' -> spell A, B -> tick -> start "Ab"
seq += ["middle"] + ["left"] * (j - m) + ["middle", "up", "middle"] + ["right"] * (j - m) + ["middle"]  # marker in M
for d in seq:
    press(d, n); n += 3
P[17] = 1; P[27] = 1; P[22] = 0          # flame module plugged in (ID pins), DO idle
S.limit = 10 ** 9

def driver():
    while S.calls < n + 40: time.sleep(0.01)
    marks["j_open"] = time.time()
    time.sleep(1.5)
    marks["fire"] = time.time(); P[17] = 0          # flame!
    time.sleep(2.5)
    marks["ack"] = time.time(); press("left", S.calls + 2)   # must only silence the alert
    time.sleep(1.5)
    P[17] = 1
    marks["after_ack"] = time.time()
    time.sleep(2.5)                                  # alert clears
    press("left", S.calls + 2); press("left", S.calls + 6)   # end the trip
    time.sleep(4.0)
    marks["end"] = time.time(); S.limit = S.calls + 5
threading.Thread(target=driver, daemon=True).start()
t0 = time.time()
g = {}
try:
    g = runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
print("ran %.0f s, %d loop passes" % (time.time() - t0, S.calls))
d = os.path.join(HOME, "urbex_data")
trips = json.load(open(os.path.join(d, "journal", "trips.json")))["trips"]
print(trips)
assert len(trips) == 1 and trips[0]["site"] == "Ab", "trip started with the spelled name"
assert trips[0]["end_ts"] is not None, "LEFT, LEFT ended it"
assert "Ab" in open(os.path.join(d, "journal", "sites.txt")).read(), "site remembered"
mk = open(os.path.join(d, "markers.csv")).read(); print(mk)
assert "POINT_OF_INTEREST" in mk, "marker dropped during the trip"
log = open(os.path.join(d, "modules.csv")).read()
assert "ALERT_FLAME" in log and "ACK_FLAME" in log, "alert and ack logged"
hist = H.history
late = [f for (ts, _c, f) in hist if marks["fire"] + 0.5 <= ts < marks["ack"]]
outer = lambda f: {p for i, p in enumerate(f) if not (i // 8 in (3, 4) and i % 8 in (3, 4))}
assert late and all(len(outer(f)) == 1 for f in late), "module alert overlay owns the screen in the J view"
reports = [x for x in os.listdir(os.path.join(d, "reports")) if x != "index.html"]
print("reports:", reports)
assert len(reports) == 1 and reports[0].endswith("_ab"), "one report folder for the trip"
page = open(os.path.join(d, "reports", reports[0], "index.html")).read()
assert "<h1>Ab</h1>" in page and "Point Of Interest" in page and "Module flame: alert flame" in page, "report has the marker and alert"
assert "trip still running" not in page, "report written after the trip ended"
assert os.path.exists(os.path.join(d, "reports", "index.html")), "index written"
err = os.path.join(d, "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors and "site report" not in errors and "site journal" not in errors, "no errors"
print("SMOKE OK")
