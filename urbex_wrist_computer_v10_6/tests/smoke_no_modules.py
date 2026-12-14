"""The interchangeable sensor modules are switched off for now (MODULE_PORT_ENABLED = False).
Checks the default program: no S or 2 in the menu, the main loop runs, no module port is started, none of the
module GPIOs are claimed, no modules.csv, and the ID tool refuses.
Run: python3 tests/smoke_no_modules.py urbex_wrist_computer_v10_6.py"""
import sys, os, tempfile, runpy, io, contextlib
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat, subprocess, modules_switch
subprocess.run = lambda *a, **k: None
PROG = sys.argv[1]
src = open(PROG).read()
assert "MODULE_PORT_ENABLED = False" in src, "modules are switched off by default"
letters = modules_switch.menu_letters(src)
assert "S" not in letters and "2" not in letters, "no S or 2 view"
P = gpiozero.PINS; S = sense_hat.Stick
MODULE_PINS = {17, 27, 22, 4, 26, 10, 9, 11, 8, 7}

def press(d, at):
    S.script.append((at, d, "pressed")); S.script.append((at + 1, d, "released"))

n = 5
for d in ["middle"] + ["right"] * len(letters):     # leave the clock, walk the whole menu once round
    press(d, n); n += 3
S.limit = n + 60
try:
    runpy.run_path(PROG, run_name="__main__")
except (SystemExit, KeyboardInterrupt):
    pass
d = os.path.join(HOME, "urbex_data")
claimed = MODULE_PINS & set(P)
assert not claimed, "module GPIOs claimed: {}".format(sorted(claimed))
assert not os.path.exists(os.path.join(d, "modules.csv")), "no module log"
shown = sense_hat.SenseHat.letters[-len(letters):]
assert sorted(shown) == sorted(letters), "walked the whole menu: {} vs {}".format(shown, letters)
err = os.path.join(d, "errors.log")
errors = open(err).read() if os.path.exists(err) else ""
assert "module" not in errors.lower(), "no module errors: " + errors

for args in (["--read-id"], ["--write-id", "gas"]):
    sys.argv = ["prog"] + args
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            runpy.run_path(PROG, run_name="__main__")
    except SystemExit as e:
        assert e.code == 2 and "switched off" in out.getvalue(), (e.code, out.getvalue())
    else:
        raise AssertionError("ID tool should refuse")
print("letters:", "".join(letters))
print("SMOKE OK")
