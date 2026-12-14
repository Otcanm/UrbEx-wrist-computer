import sys, os, tempfile, runpy, threading, time
HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),"fakes"))
import gpiozero, smbus2, sense_hat, subprocess
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
subprocess.run=lambda *a,**k: None
P=gpiozero.PINS
src=open(sys.argv[1]).read()
idx=[l.strip()[2] for l in src.split("menu_items = [")[1].split("]")[0].splitlines() if l.strip().startswith('("')].index("S")
S=sense_hat.Stick; n=5; sc=[]
def ev(d): 
    global n; sc.append((n,d,"pressed")); sc.append((n,d,"released")); n+=2
ev("middle")                       # leave the clock view -> menu
for _ in range(idx): ev("right")   # walk to S
ev("middle")                       # open S view
ev("right"); n+=25                 # choice auto -> temp (letter shown)
ev("left"); n+=25                  # back to auto
# flame plugged, DO idle
P[17]=1; P[27]=1; P[22]=0
n+=40
ALERT_AT=n
n+=40
ev("up")                           # this press should only acknowledge the alert
n+=10
ev("down"); n+=10; ev("down")      # invert twice
S.script.extend(sc); S.limit=n+40
def firer():
    while S.calls<ALERT_AT: time.sleep(0.01)
    P[17]=0                        # flame!
threading.Thread(target=firer,daemon=True).start()
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit: pass
d=os.path.join(HOME,"urbex_data")
print(open(os.path.join(d,"modules.csv")).read())
err=os.path.join(d,"errors.log")
print("ERRORS:\n"+(open(err).read() if os.path.exists(err) else "(none)"))
print("letters shown:", sense_hat.SenseHat.letters[-12:])
print(open(os.path.join(d,"markers.csv")).read())
