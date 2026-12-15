"""Auto boot (autoboot/urbex-wrist.service + install_autoboot.sh).
Checks: the installer's --dry-run fills in every value and systemd accepts the unit (if systemd-analyze is
here); SIGTERM (what "systemctl stop" and a Pi shutdown send) runs the clean exit and the program ends with
code 0; and a second copy started by hand while one is running refuses to start and says how to stop the other.
Run: python3 tests/test_autoboot.py urbex_wrist_computer_v10_6.py"""
import os, sys, subprocess, tempfile, time, signal, shutil, getpass

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.abspath(sys.argv[1])
ROOT = os.path.dirname(PROG)
fails = 0
checks = 0


def check(ok, what):
    global fails, checks
    checks += 1
    if not ok:
        fails += 1
        print("FAIL:", what)


# --- 1. the installer's dry run ------------------------------------------------------------------
user = os.environ.get("SUDO_USER") or getpass.getuser()
if user == "root":
    user = "nobody"
env = dict(os.environ, URBEX_USER=user)
r = subprocess.run(["bash", os.path.join(ROOT, "autoboot", "install_autoboot.sh"), "--dry-run"],
                   capture_output=True, text=True, env=env)
unit = r.stdout
body = "\n".join(l for l in unit.splitlines() if not l.startswith("#"))
check(r.returncode == 0, "dry run exits 0 ({})".format(r.stderr.strip()))
check("@" not in body, "every @VALUE@ filled in")
check("User={}\n".format(user) in unit, "runs as the named user")
check('ExecStart="' in unit and PROG in unit, "ExecStart points at this program")
check("WorkingDirectory={}\n".format(ROOT) in unit, "working directory is the program's folder")
check("Restart=always" in unit and "StartLimitIntervalSec=0" in unit, "restarts for ever")
check("network" not in body, "never waits for a network")
check("WantedBy=multi-user.target" in unit, "enabled for normal boot")
r2 = subprocess.run(["bash", os.path.join(ROOT, "autoboot", "install_autoboot.sh"), "--bogus"],
                    capture_output=True, text=True, env=env)
check(r2.returncode == 2, "unknown option refused")
if shutil.which("systemd-analyze"):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "urbex-wrist.service"), "w") as f:
        f.write(unit)
    v = subprocess.run(["systemd-analyze", "verify", os.path.join(d, "urbex-wrist.service")],
                       capture_output=True, text=True)
    noise = [l for l in v.stderr.splitlines() if "urbex-wrist" in l and "masked" not in l and "Special user" not in l]
    check(v.returncode == 0 and not noise, "systemd-analyze verify: " + v.stderr.strip())
else:
    print("(systemd-analyze not here: unit syntax not checked)")

# --- 2. SIGTERM = clean exit; 3. one copy at a time ----------------------------------------------
RUNNER = r'''
import sys, os, runpy
sys.path.insert(0, {fakes!r})
import gpiozero, smbus2, sense_hat, subprocess
subprocess.run = lambda *a, **k: None
orig_clear = sense_hat.SenseHat.clear
def clear(s, *a):
    orig_clear(s, *a); open(os.path.join(os.environ["HOME"], "cleared"), "a").write("x")
sense_hat.SenseHat.clear = clear
orig_get = sense_hat.Stick.get_events
def get(s):
    out = orig_get(s)
    if sense_hat.Stick.calls == 30: open(os.path.join(os.environ["HOME"], "looping"), "w").write("1")
    return out
sense_hat.Stick.get_events = get
sys.argv = [{prog!r}]
runpy.run_path({prog!r}, run_name="__main__")
'''.format(fakes=os.path.join(HERE, "fakes"), prog=PROG)
home = tempfile.mkdtemp()
script = os.path.join(tempfile.mkdtemp(), "run_wrist.py")
with open(script, "w") as f:
    f.write(RUNNER)
penv = dict(os.environ, HOME=home, PYTHONUNBUFFERED="1")
first = subprocess.Popen([sys.executable, script], env=penv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
t0 = time.time()
while not os.path.exists(os.path.join(home, "looping")) and time.time() - t0 < 60 and first.poll() is None:
    time.sleep(0.1)
check(os.path.exists(os.path.join(home, "looping")), "main loop reached")

second = subprocess.run([sys.executable, script], env=penv, capture_output=True, text=True, timeout=60)
check(second.returncode == 3, "second copy exits with code 3 (got {})".format(second.returncode))
check("systemctl stop urbex-wrist" in second.stdout, "second copy says how to stop the running one")
check(first.poll() is None, "first copy still running after the second was refused")

cleared_before = os.path.getsize(os.path.join(home, "cleared")) if os.path.exists(os.path.join(home, "cleared")) else 0
first.send_signal(signal.SIGTERM)
try:
    out, _ = first.communicate(timeout=15)
except subprocess.TimeoutExpired:
    first.kill(); out, _ = first.communicate()
    check(False, "SIGTERM did not stop it within 15 s")
check(first.returncode == 0, "SIGTERM exit code 0 (got {}): {}".format(first.returncode, out[-400:]))
cleared_after = os.path.getsize(os.path.join(home, "cleared"))
check(cleared_after > cleared_before, "SIGTERM ran the clean exit (matrix cleared)")
check("Traceback" not in out, "no traceback on SIGTERM")
err = os.path.join(home, "urbex_data", "errors.log")
check(not (os.path.exists(err) and "KeyboardInterrupt" in open(err).read()), "no error logged for the stop")

# After the first copy is gone, a new one can start (the lock goes with the process).
third = subprocess.Popen([sys.executable, script], env=penv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
os.remove(os.path.join(home, "looping"))
t0 = time.time()
while not os.path.exists(os.path.join(home, "looping")) and time.time() - t0 < 60 and third.poll() is None:
    time.sleep(0.1)
check(os.path.exists(os.path.join(home, "looping")), "a new copy starts once the old one stopped")
third.send_signal(signal.SIGTERM)
third.communicate(timeout=15)
check(third.returncode == 0, "third copy stops cleanly too")

print("{} checks, {} failed".format(checks, fails))
sys.exit(1 if fails else 0)
