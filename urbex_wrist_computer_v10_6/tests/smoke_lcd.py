"""Main-loop run with the 16x2 LCD plugged in (about 15 s, real time).
Walks the menu and checks the LCD names each letter, opens the T view, fires a flame alert on module
port 1 and checks the LCD shows it and the first press still only silences it, unplugs and replugs the LCD,
and checks nothing in the main loop raised.
Run: python3 tests/smoke_lcd.py urbex_wrist_computer_v10_6.py"""
import sys, os, tempfile, runpy, threading, time
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
subprocess.run = lambda *a, **k: None
P = gpiozero.PINS
src = open(sys.argv[1]).read()
letters = [l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')]
S = sense_hat.Stick
smbus2.LCD = smbus2.FakeLcd(0x27)
seen = {}

def press(d):
    at = S.calls + 2
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))

def lcd():
    return smbus2.LCD.line(0) + "|" + smbus2.LCD.line(1)

def driver():
    while S.calls < 5: time.sleep(0.01)
    time.sleep(1.5); seen["clock"] = lcd()
    press("middle"); time.sleep(1.2); seen["menu0"] = lcd()          # menu, first letter (K)
    press("right"); time.sleep(1.2); seen["menu1"] = lcd()           # T
    press("middle"); time.sleep(1.2); seen["t_view"] = lcd()         # open the T view
    P[17] = 1; P[27] = 1; P[22] = 0                                  # flame board on port 1 (ID 2), idle
    time.sleep(2.0)
    P[17] = 0; time.sleep(1.5); seen["alert"] = lcd()                # flame!
    seen["letters_before_ack"] = len(sense_hat.SenseHat.letters)
    press("up"); time.sleep(1.2); seen["after_ack"] = lcd()          # first press: silence only
    seen["letters_after_ack"] = len(sense_hat.SenseHat.letters)
    smbus2.LCD.fail = True; time.sleep(2.5)                          # unplug the LCD
    smbus2.LCD = smbus2.FakeLcd(0x27); time.sleep(6.5)               # a new (blank) one
    seen["replugged"] = lcd()
    S.limit = S.calls + 5
threading.Thread(target=driver, daemon=True).start()
t0 = time.time()
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit:
    pass
print("ran %.0f s, %d loop passes" % (time.time() - t0, S.calls))
for k in ("clock", "menu0", "menu1", "t_view", "alert", "after_ack", "replugged"):
    print("%-10s %r" % (k, seen.get(k)))
assert ":" in seen["clock"].split("|")[0], "start-up K view shows the time"
assert seen["menu0"].startswith("Menu ~ K") and "|Clock and timers" in seen["menu0"], "menu names K"
assert seen["menu1"].startswith("Menu ~ T") and "|Temperature" in seen["menu1"], "menu names T"
assert seen["t_view"].startswith("Temperature"), "T view"
assert "P1 FLAME" in seen["alert"], "module alert on the LCD"
assert seen["letters_after_ack"] == seen["letters_before_ack"], "first press only silenced the alert"
assert seen["after_ack"].startswith("P1 Flame"), "alert gone; hot-swap opened the S view (as on the matrix)"
assert seen["replugged"] == seen["after_ack"], "replugged LCD redrawn"
err = os.path.join(HOME, "urbex_data", "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
print("ERRORS:\n" + (errors or "(none)"))
assert "main loop" not in errors and "lcd text" not in errors and "lcd worker" not in errors, "LCD code raised"
assert "lcd: found at 0x27" in errors, "found logged"
print("smoke_lcd OK")
