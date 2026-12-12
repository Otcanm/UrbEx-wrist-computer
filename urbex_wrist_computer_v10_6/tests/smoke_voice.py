"""Main-loop run of the v10.5 N view with a scripted joystick (no gateway, so the note stays on the recorder).
Run: python3 tests/smoke_voice.py urbex_wrist_computer_v10_5.py"""
import sys, os, tempfile, runpy, csv
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
subprocess.run = lambda *a, **k: None
src = open(sys.argv[1]).read()
idx = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')].index("N")
S = sense_hat.Stick; n = 5; sc = []
def ev(d, hold=0):
    global n
    sc.append((n, d, "pressed")); n += hold + 1; sc.append((n, d, "released")); n += 1
ev("middle")                       # clock view -> menu
for _ in range(idx): ev("right")   # walk to N
ev("middle")                       # open the N view
ev("up", hold=30)                  # hold UP ~1.5 s (30 passes x 50 ms)
n += 60                            # the copy fails (no gateway) and falls back
ev("down")                         # play it on the ISD1820
n += 10
S.script.extend(sc); S.limit = n + 10
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
d = os.path.join(HOME, "urbex_data")
rows = list(csv.DictReader(open(os.path.join(d, "voice_notes.csv"))))
print(rows)
assert len(rows) == 1 and rows[0]["Status"].startswith("recorder only"), rows
assert (6, 1) in gpiozero.LOG and (5, 1) in gpiozero.LOG, gpiozero.LOG
print(open(os.path.join(d, "markers.csv")).read())
err = os.path.join(d, "errors.log")
print("ERRORS:\n" + (open(err).read() if os.path.exists(err) else "(none)"))
print("letters shown:", sense_hat.SenseHat.letters[-6:])
print("PASS")
