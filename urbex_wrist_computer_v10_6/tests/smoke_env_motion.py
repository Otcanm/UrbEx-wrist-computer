"""Main-loop run of the mould / auto-rotate / gesture add-on (about 20 s, real time).
Tilts the fake wrist so the screen flips, checks the joystick follows the flip, flicks the wrist
for a marker, and checks nothing in the main loop raised.
Run: python3 tests/smoke_env_motion.py urbex_wrist_computer_v10_6.py"""
import sys, os, tempfile, runpy, threading, time, csv
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
subprocess.run = lambda *a, **k: None
src = open(sys.argv[1]).read()
letters = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')]
S = sense_hat.Stick; H = sense_hat.SenseHat
rotations = []
H.set_rotation = lambda s, r, redraw=True: rotations.append((time.time(), r))
marks = {}
UP, TOP_LOW, AWAY = {"x": 0.0, "y": 0.0, "z": 1.0}, {"x": 0.0, "y": -0.7, "z": 0.7}, {"x": 0.0, "y": 0.97, "z": 0.05}

def press(d):
    at = S.calls + 2
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))

def driver():
    while S.calls < 5: time.sleep(0.01)
    press("middle"); time.sleep(1.0)                 # leave the clock view for the menu
    marks["menu"] = len(H.letters)
    H.accel = dict(TOP_LOW); time.sleep(2.0)         # read it from the other side: flips
    marks["flipped"] = time.time()
    press("right"); time.sleep(1.0)                  # physical RIGHT = LEFT on the flipped picture
    marks["after_flip_press"] = len(H.letters)
    H.accel = {"x": 0.0, "y": 0.7, "z": 0.7}; time.sleep(2.0)   # back upright
    press("right"); time.sleep(1.0)
    marks["after_upright_press"] = len(H.letters)
    H.accel = dict(UP); time.sleep(1.0)              # look at it ...
    H.accel = dict(AWAY); time.sleep(0.25)           # ... flick the wrist over ...
    H.accel = dict(UP); time.sleep(2.0)              # ... and back
    marks["end"] = time.time(); S.limit = S.calls + 5
threading.Thread(target=driver, daemon=True).start()
t0 = time.time()
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
print("ran %.0f s, %d loop passes" % (time.time() - t0, S.calls))
print("rotations:", [r for _, r in rotations])
seq = [r for _, r in rotations]
seq = [r for i, r in enumerate(seq) if i == 0 or seq[i - 1] != r]
assert seq == [0, 180, 0], "mounted, flipped, back upright"
L = H.letters
print("letters after the flip press:", L[marks["menu"]:marks["after_flip_press"]],
      "after the upright press:", L[marks["after_flip_press"]:marks["after_upright_press"]])
assert L[marks["after_flip_press"] - 1] == letters[-1], "flipped: physical RIGHT moved the menu back (to the last letter)"
assert L[marks["after_upright_press"] - 1] == letters[0], "upright: RIGHT moved it forward again"
d = os.path.join(HOME, "urbex_data")
rows = list(csv.reader(open(os.path.join(d, "markers.csv"))))[1:]
print("markers:", [r[1] for r in rows])
assert [r[1] for r in rows] == ["POINT_OF_INTEREST"], "one flick = one marker"
err = os.path.join(d, "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors and "extras" not in errors and "not loaded" not in errors, "add-on raised"
print("SMOKE OK")
