"""Cat, more: site moods (cold / dark / dusty), idle tricks, sounds, purr haptic, personality and name,
badges, the check-in tail, Z-view pages. Simulated time, fakes only.
Run: python3 tests/test_cat_more.py urbex_wrist_computer_v10_6.py"""
import sys, os, importlib.util, tempfile, json, time, types, random, wave, array, threading
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat
spec = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1
def valid(frame):
    return len(frame) == 64 and all(len(p) == 3 and all(isinstance(v, int) and 0 <= v <= 255 for v in p) for p in frame)
black = (0, 0, 0)
white, green, red = w.white, w.green, w.red
C = w.CatCompanion
t = 3_000_000.0
n_file = [0]
def new(**data):
    n_file[0] += 1
    path = os.path.join(HOME, "cat_%d.json" % n_file[0])
    if data:
        json.dump(data, open(path, "w"))
    return C(path)
def wiggle(i):        # wrist moving, so the cat stays awake
    return (0.0, 0.3 if i % 2 else 0.0, 1.0)
random.seed(4)

# ---------------- font & ticker ----------------
check(all(len(g) == 5 and all(len(r) == 3 and set(r) <= set(".#") for r in g) for g in w.CAT_FONT.values()), "3x5 font")
check(all(ch in w.CAT_FONT for name in w.CAT_NAMES for ch in name), "every preset name can be drawn")
frames = []; off = 0
while True:
    f, done = w.cat_ticker_frame("FLOORS 12", (1, 2, 3), off); frames.append(f); off += 1
    if done or off > 200: break
check(done and all(valid(f) for f in frames) and frames[0] == [black] * 64, "ticker scrolls in from the right and finishes")
check(any((1, 2, 3) in f for f in frames) and all(f[i] == black for f in frames for i in list(range(8)) + list(range(48, 64))), "ticker uses rows 1-5 only")
check(w.cat_clean_name("  shadow-cat!! 2 ") == "SHADOW-CAT", "names cleaned to the font, max 10")
check(w.cat_clean_name("mr  whiskers") == "MR WHISKER", "spaces squeezed, cut to 10")

# ---------------- cold ----------------
c = new()
check(c.update(t, wiggle(0), env={"temp_c": 5.0}) == C.COLD, "cold: curls up")
f = c.frame(t + 0.5)
check(valid(f) and all(p == black for p in f[0:16]) and w.CAT_EYE_IDLE not in f, "curled sprite: low, eyes shut")
check(c.update(t + 1, wiggle(1), env={"temp_c": 9.0}) == C.COLD, "hysteresis: still cold at 9 C")
check(c.update(t + 2, wiggle(0), env={"temp_c": 9.6}) == C.IDLE, "uncurls at CAT_COLD_C + 1.5")
c.update(t + 3, wiggle(1), env={"temp_c": 4.0})
check(c.update(t + 3 + w.CAT_SLEEP_SECONDS, wiggle(1)) == C.SLEEP, "cold and still: sleeps")
check(c.update(t + 40, wiggle(0), gas_ratio=1.2) == C.WARY, "gas still beats cold")
check(valid(new().frame(0)), "frame works on a fresh cat")
c = new(); c.update(t, wiggle(0), env={"temp_c": 2.0})
sh = [c.frame(t + i * 0.02) for i in range(200)]
check(len({tuple(x) for x in sh}) > 1, "cold: shivers now and then")

# ---------------- dark ----------------
c = new()
check(c.update(t, wiggle(0), env={"dark": True}) == C.NERVOUS, "dark: nervous")
f = c.frame(t + 0.5); check(w.CAT_EYE_NERVOUS in f and f[8] != black and f[1] == black, "nervous: wide eyes, ears back")
check(c.update(t + 60, wiggle(0), env={"dark": True}) == C.NERVOUS, "too nervous to nap")
check(c.update(t + 61, wiggle(1), alert=True, env={"dark": True}) == C.ALERT, "alert beats nervous")
check(c.update(t + 80, wiggle(0), env={"dark": False}) == C.IDLE, "lights on: calm again")
b = new(personality="brave")
check(b.update(t, wiggle(0), env={"dark": True}) == C.IDLE, "a brave cat isn't nervous in the dark")
c = new(); c.update(t, wiggle(0), env={"dark": True})
check(len({tuple(c.frame(t + i * 0.03)) for i in range(150)}) > 1, "nervous: trembles")

# ---------------- dusty ----------------
c = new(); sneezes = 0; sneeze_frames = []
for i in range(300):
    now = t + i * 0.1
    c.update(now, wiggle(i), gas_ratio=1.08)
    sneezes += sum(1 for r in c.take_requests() if r == ("sound", "sneeze"))
    if c.sneezing(now): sneeze_frames.append(c.frame(now))
check(c.mood == C.IDLE and c.gas_level == 0, "dusty air is not a gas warning")
check(1 <= sneezes <= 4, "sneezes now and then in dusty air (%d in 30 s)" % sneezes)
check(any(w.CAT_MOUTH in f for f in sneeze_frames) and all(valid(f) for f in sneeze_frames), "achoo frame")
c = new(); s2 = 0
for i in range(300):
    c.update(t + i * 0.1, wiggle(i), gas_ratio=1.0); s2 += len([r for r in c.take_requests() if r[1:] == ("sneeze",)])
check(s2 == 0, "clean air: no sneezes")
c = new(); s3 = 0
for i in range(300):
    c.update(t + i * 0.1, wiggle(i), gas_ratio=1.2); s3 += len([r for r in c.take_requests() if r[1:] == ("sneeze",)])
check(s3 == 0 and c.mood == C.WARY, "wary (gas rising): no sneezing, ears back instead")

# ---------------- tricks ----------------
def run_tricks(cat, seconds, env=None):
    seen, mouse_frames, groom_frames = set(), [], []
    for i in range(int(seconds * 10)):
        now = t + i * 0.1
        cat.update(now, wiggle(i), env=env)
        cat.take_requests()
        if cat.trick:
            seen.add(cat.trick[0]); f = cat.frame(now)
            (mouse_frames if cat.trick[0] == "mouse" else groom_frames if cat.trick[0] == "groom" else []).append(f)
    return seen, mouse_frames, groom_frames
random.seed(1)
seen, mf, gf = run_tricks(new(personality="curious"), 400)
check({"mouse", "groom"} <= seen, "curious cat: chases the mouse and grooms (%s)" % sorted(seen))
check(any(w.CAT_MOUSE in f for f in mf) and all(valid(f) for f in mf), "pixel mouse on screen")
check(any(f[6 * 8 + 3] == w.CAT_NOSE for f in gf), "groom: tongue out")
random.seed(1)
lazy = new(personality="lazy"); lz = 0
for i in range(4000):
    lazy.update(t + i * 0.1, wiggle(i)); lazy.take_requests()
    if lazy.trick and lazy.trick[1] == t + i * 0.1: lz += 1
random.seed(1)
cur = new(personality="curious"); cz = 0
for i in range(4000):
    cur.update(t + i * 0.1, wiggle(i)); cur.take_requests()
    if cur.trick and cur.trick[1] == t + i * 0.1: cz += 1
check(lz < cz, "lazy does fewer tricks than curious (%d vs %d)" % (lz, cz))
lazy = new(personality="lazy"); lazy.update(t, (0, 0, 1))
check(lazy.update(t + w.CAT_SLEEP_SECONDS * 0.5, (0, 0, 1)) == C.SLEEP, "lazy naps in half the time")
random.seed(2)
seen, mf, _ = run_tricks(new(), 400, env={"mission": (3000.0, 3600.0)})
check("mouse" not in seen and seen, "no mouse chase while the tail shows the check-in")

# ---------------- tail (check-in run) ----------------
coat = w.CAT_COATS[0][1]; dark = w.CAT_COATS[0][2]
def tail_len(f): return sum(1 for p in f[56:64] if p != black)
c = new(); c.update(t, wiggle(0), env={"mission": None})
check(c.frame(t)[56:64] == w.cat_pixels("open", coat, dark, w.CAT_EYE_IDLE)[56:64], "no tail without a run")
for left, n in ((3600, 8), (2700, 6), (1800, 4), (500, 2), (10, 1), (0, 0)):
    c.update(t + 1, wiggle(1), env={"mission": (float(left), 3600.0)})
    f = c.frame(t + 1.2)
    check(tail_len(f) == n and all(p == black for p in f[56 + n:64]), "tail %d px at %d s left of 3600" % (n, left))
c.update(t + 2, wiggle(0), env={"mission": (3000.0, 3600.0)})
f = c.frame(t + 2.1); check(f[56:62] == [coat] * 6 and f[62] == dark and f[63] == black, "tail: coat with a dark tip")
c.update(t + 3, wiggle(1), env={"mission": (300.0, 3600.0)})
tips = {tuple(c.frame(t + 3 + i * 0.25)[56:64]) for i in range(8)}
check(len(tips) == 2, "last quarter: the tip flicks")
c.update(t + 3 + w.CAT_SLEEP_SECONDS, wiggle(1), env={"mission": (290.0, 3600.0)})
check(c.mood == C.SLEEP and max(max(p) for p in c.frame(t + 50)[56:64]) < 120, "sleeping cat: dim tail")

# ---------------- badges ----------------
c = new()
c.update(t, wiggle(0), env={"mission": True and (3600.0, 3600.0)}); c.take_requests()
check(c.stats["sites"] == 0, "a run already going at start-up is not a new site")
c.update(t + 1, wiggle(1), env={"mission": None})
c.update(t + 2, wiggle(0), env={"mission": (3600.0, 3600.0)})
req = c.take_requests()
check(c.stats["sites"] == 1 and c.badges["sites"] == 1 and ("sound", "chirp") in req, "new run = new site, first badge chirps")
check(w.CAT_STAR in c.frame(t + 2.1) and w.CAT_STAR not in c.frame(t + 5.0), "new badge: gold sparkles for 2.5 s")
c.update(t + 3, wiggle(1), env={"mission": (3500.0, 3600.0)})
check(c.stats["sites"] == 1, "the same run counts once")
# floors
c = new(); i = 0
for k in range(61):                      # 10 m up over 3 minutes
    c.update(t + k * 3, wiggle(k), env={"alt_m": 100.0 + k / 6.0})
check(c.stats["floors"] == 3, "10 m climbed = 3 floors (got %d)" % c.stats["floors"])
c = new(); rnd = random.Random(3)
for k in range(600):
    c.update(t + k * 5, wiggle(k), env={"alt_m": 100.0 + rnd.uniform(-0.9, 0.9)})
check(c.stats["floors"] == 0, "pressure noise: no floors")
c = new()
for k in range(2160):                    # weather drift, 16 m over 3 h
    c.update(t + k * 5, wiggle(k), env={"alt_m": 100.0 + k * 16.0 / 2160})
check(c.stats["floors"] == 0, "slow weather drift: no floors")
c = new()
for k in range(40):                      # down then up again
    c.update(t + k * 3, wiggle(k), env={"alt_m": 100.0 - k * 0.5 if k < 20 else 90.0 + (k - 20) * 0.5})
check(c.stats["floors"] == 3, "down 10 m, back up 10 m: 3 floors (%d)" % c.stats["floors"])
# notes
path = os.path.join(HOME, "notes.json")
c = C(path); c.update(t, wiggle(0), env={"notes": 4})
check(c.stats["notes"] == 4 and c.badges["notes"] == 1 and c.take_requests() == [], "first run: counts notes already taken, quietly")
c.update(t + 1, wiggle(1), env={"notes": 6}); req = c.take_requests()
check(c.stats["notes"] == 6 and ("sound", "chirp") not in req, "two more notes")
c2 = C(path); c2.update(t + 2, wiggle(0), env={"notes": 6})
check(c2.stats["notes"] == 6, "restart: no double counting")
c2.update(t + 3, wiggle(1), env={"notes": 10}); req = c2.take_requests()
check(c2.stats["notes"] == 10 and c2.badges["notes"] == 2 and ("sound", "chirp") in req, "10 notes: second tier")
c2.update(t + 4, wiggle(0), env={"notes": 3})
c2.update(t + 5, wiggle(1), env={"notes": 4})
check(c2.stats["notes"] == 11, "a smaller count (notes moved off) then a new one: +1")

# ---------------- all-OK purr ----------------
w.CAT_PURR_OK_MINUTES = 15
c = new(); c.update(t, wiggle(0), env={"mission": None}); c.take_requests()
purrs = []
for k in range(0, 46 * 60, 5):
    c.update(t + 1 + k, wiggle(k // 5), env={"mission": (3600.0 - k, 3600.0)})
    if ("purr",) in c.take_requests(): purrs.append(k)
check(len(purrs) == 3 and abs(purrs[0] - 900) <= 5, "all-OK purr every 15 min during a run (%s)" % purrs)
c = new(); c.update(t, wiggle(0), env={"mission": None}); got = 0
for k in range(0, 31 * 60, 5):
    c.update(t + 1 + k, wiggle(k // 5), gas_ratio=1.2, env={"mission": (3600.0 - k, 3600.0)})
    got += c.take_requests().count(("purr",))
check(got == 0, "no all-OK purr while the cat is wary")
c = new(); got = 0
for k in range(0, 31 * 60, 5):
    c.update(t + k, wiggle(k // 5), env={"mission": None}); got += c.take_requests().count(("purr",))
check(got == 0, "no periodic purr without a run")

# ---------------- pages & presses ----------------
path = os.path.join(HOME, "pages.json")
c = C(path); c.update(t, wiggle(0))
pages = [c.press("down", t + i) for i in range(5)]
check(pages == ["badges", "sound", "personality", "name", "cat"], "DOWN steps through the pages")
c.press("down", t + 10)
c.stats["floors"] = 12; c.badges["floors"] = 1
f = c.view_frame(t + 10.1)
check(valid(f) and f[3] == w.CAT_STAR and f[4] == (30, 30, 30) and f[0] == w.CAT_BADGES["floors"][1], "badges page: 1 of 4 floor badges gold")
c.press("up", t + 11)
frames = [c.view_frame(t + 11 + i * 0.05) for i in range(20)]
check(any(w.CAT_STAR in f for f in frames[5:]) and c.ticker is not None, "UP reads the counts out (scrolling)")
t0 = time.time(); [c.view_frame(t + 11 + i * 0.05) for i in range(200)]
check(time.time() - t0 < 1.0, "scrolling never blocks")
later = c.view_frame(t + 11 + 40)
check(c.ticker is None, "ticker ends")
check(c.page == "cat" and valid(later), "page times out back to the cat")
c.press("down", t + 60); c.press("down", t + 60.1)
check(c.page == "sound" and white in c.view_frame(t + 60.2) and green in c.view_frame(t + 60.2), "speaker page: sound on")
c.press("up", t + 61)
f = c.view_frame(t + 61.1); check(c.muted and red in f and green not in f, "UP mutes: red cross")
check(C(path).muted, "mute is saved")
c.take_requests(); c.press("left", t + 62); check(not c.muted and ("sound", "mrrp") in c.take_requests(), "unmute: a little mrrp")
c.press("down", t + 63)
check(c.page == "personality" and c.personality == "curious", "personality page")
c.press("right", t + 63.5); check(c.personality == "brave" and C(path).personality == "brave", "RIGHT: brave, saved")
c.press("right", t + 64); check(c.personality == "lazy", "wraps to lazy")
f = c.view_frame(t + 70); check(valid(f) and w.CAT_PERSONALITIES["lazy"]["color"] in f, "shows L in lazy colour")
c.press("down", t + 71); check(c.page == "name" and c.name == "PIXEL", "name page, default name")
c.press("right", t + 72); check(c.name == "MOCHI" and C(path).name == "MOCHI", "RIGHT: next name, saved")
c.press("left", t + 72.5); c.press("left", t + 73); check(c.name == "BISCUIT", "LEFT wraps")
c.set_name("Shadow"); check(c.names()[0] == "SHADOW" and C(path).name == "SHADOW", "custom name first in the list")
c.press("right", t + 74); c.press("left", t + 75); check(c.name == "SHADOW", "custom name stays in the cycle")
c.press("down", t + 76); check(c.page == "cat", "back to the cat")
c.take_requests(); c.press("up", t + 77)
check(("sound", "purr") in c.take_requests() and w.CAT_HEART in c.view_frame(t + 77.5), "pet: purr + hearts")
c.press("right", t + 78); check(c.coat_index == 1, "cat page RIGHT: coat")
json.dump({"coat": 1, "personality": "grumpy", "name": "!!", "stats": {"floors": "x"}}, open(path, "w"))
c = C(path); check(c.personality == "curious" and c.name == "PIXEL" and c.stats["floors"] == 0, "bad cat.json values ignored")

# ---------------- sounds (wiring) ----------------
class FakeAudio:
    def __init__(s): s.available = True; s.busy = None; s.played = []; s.stopped = 0
    def playing(s, kind=None): return s.busy is not None and (kind is None or s.busy == kind)
    def play_file(s, path, kind="note"): s.played.append((os.path.basename(path), kind)); s.busy = kind; return True
    def stop(s): s.stopped += 1; s.busy = None
A = FakeAudio()
w.audio_out = A; w.voice = None; w.tripwire = None; w.module_port = None; w.sos_active = False
w.checkin = w.CheckInTimer(os.path.join(HOME, "ci.json")); w.mandown = w.ManDownMonitor(os.path.join(HOME, "md.json"))
w.cat = new(); w._cat_last_sound = -1e9
now = time.time()
w.update_cat(now); w.cat_notify(now); w.update_cat(now)
check(A.played == [(".cat_meow.wav", "cat")], "small event: a meow through the DAC")
A.busy = None; w.cat_notify(now + 5); w.update_cat(now + 5)
check(len(A.played) == 1, "gap: no second meow within CAT_SOUND_GAP_SECONDS")
w.cat_notify(now + 30); A.busy = "note"; w.update_cat(now + 30)
check(len(A.played) == 1, "never over a voice note (or anything else playing)")
A.busy = "tone"; w.cat_notify(now + 60); w.update_cat(now + 60)
check(len(A.played) == 1, "never over an alarm beep")
A.busy = None
w.tripwire = types.SimpleNamespace(alarm_active=True)
w.cat_notify(now + 90); w.update_cat(now + 90)
check(len(A.played) == 1, "never during an alarm")
w.tripwire = types.SimpleNamespace(alarm_active=False); w._cat_last_sound = -1e9
w.update_cat(now + 91)
check(A.played[-1] == (".cat_mrrp.wav", "cat"), "alarm over: a soft mrrp, only afterwards")
w.tripwire = None; A.busy = None
w.mandown.state = w.ManDownMonitor.WARNING; w._cat_last_sound = -1e9
n0 = len(A.played); w.cat_notify(now + 120); w.update_cat(now + 120); check(len(A.played) == n0, "never during a man-down warning")
w.mandown.state = w.ManDownMonitor.OFF; A.busy = None; w.update_cat(now + 121); A.busy = None
w.sos_active = True; w._cat_last_sound = -1e9; n0 = len(A.played)
w.cat_notify(now + 150); w.update_cat(now + 150); check(len(A.played) == n0, "never during SOS"); w.sos_active = False
w.cat.muted = True; w._cat_last_sound = -1e9; n0 = len(A.played)
w.cat_notify(now + 200); w.update_cat(now + 200); check(len(A.played) == n0, "muted: silent")
w.cat.muted = False
w.CAT_SOUNDS = False; w.cat_notify(now + 230); w.update_cat(now + 230); check(len(A.played) == n0, "CAT_SOUNDS = False"); w.CAT_SOUNDS = True
w.cat.page = "sound"; A.busy = "cat"; s0 = A.stopped
w.cat_view_press("up", now + 240); check(w.cat.muted and A.stopped == s0 + 1, "muting stops a cat sound that is playing")
w.cat_view_press("up", now + 241)
w.cat.page = "cat"; A.busy = None; w._cat_last_sound = now + 241
w.cat_view_press("up", now + 242); check(A.played[-1] == (".cat_purr.wav", "cat"), "petting purrs at once (no gap)")
# the WAVs
for kind in ("meow", "mrrp", "chirp", "purr", "sneeze"):
    p = w.cat_sound_file(kind)
    with wave.open(p) as wf:
        n = wf.getnframes(); rate = wf.getframerate(); data = array.array("h", wf.readframes(n))
    peak = max(abs(v) for v in data)
    check(0.1 < n / rate < 1.6 and 0 < peak <= 32767 * w.CAT_SOUND_VOLUME + 1, "%s.wav: short and quiet (%.2f s, peak %d)" % (kind, n / rate, peak))
    check(peak < 32767 * w.AUDIO_TONE_VOLUME, "%s quieter than the alarm beep" % kind)

# real AudioOut: an alarm beep replaces a cat sound at once
class Proc:
    def __init__(s, *a, **k): s.done = False; s.returncode = None
    def poll(s): return 0 if s.done else None
    def terminate(s): s.done = True; s.returncode = -15
    def wait(s, timeout=None): return s.returncode
    def kill(s): s.done = True
    def communicate(s):
        while not s.done: time.sleep(0.01)
        return (b"", b"")
real_popen = w.subprocess.Popen; procs = []
def popen(*a, **k): p = Proc(); procs.append((a[0][-1], p)); return p
w.subprocess.Popen = popen
ao = w.AudioOut(); ao.available = True
w.audio_out = ao; w._cat_last_sound = -1e9; w.cat.muted = False
check(w.cat_play_sound("meow", time.time()) and ao.playing("cat"), "real AudioOut plays the meow")
ao.play_pattern(((0.2, 0.1), (0.2, 0.0)))
check(procs[0][1].done and ao.playing("tone") and not ao.playing("cat"), "alarm beep stops the meow and plays")
check(not w.cat_play_sound("meow", time.time() + 100), "and the cat waits until the beep is done")
w.subprocess.Popen = real_popen; ao.stop(); w.audio_out = A; A.busy = None

# ---------------- purr haptic ----------------
class Dev:
    def __init__(s, name): s.name = name; s.log = []; s.lock = threading.Lock()
    def on(s): s.log.append(("on", time.time()))
    def off(s): s.log.append(("off", time.time()))
hap, buz = Dev("haptic"), Dev("buzzer")
w.alert_outputs[:] = [hap, buz]; w.haptic_output = hap
check(w.cat_purr_haptic(time.time()), "purr starts")
time.sleep(1.3)
check(sum(1 for e in hap.log if e[0] == "on") == len(w.CAT_PURR_PATTERN) and buz.log == [], "purr: haptic motor only, never the buzzer")
check(not w._cat_purr_running and w.alert_lock.acquire(False), "purr done, motor free"); w.alert_lock.release()
hap.log.clear(); buz.log.clear()
w.cat_purr_haptic(time.time()); time.sleep(0.15)
t_alarm = time.time(); w.alert_pattern(((0.2, 0.05),))
time.sleep(0.6)
alarm_on = [e for e in buz.log if e[0] == "on"]
check(alarm_on and alarm_on[0][1] - t_alarm < 0.2, "alarm buzz cuts in on a purr within 0.2 s")
check(not w._cat_purr_running, "the purr stopped")
purr_ons_after = [e for e in hap.log if e[0] == "on" and e[1] > t_alarm + 0.01 and e[1] < alarm_on[0][1] - 0.01]
check(not purr_ons_after, "no purr pulse after the alarm asked")
hap.log.clear(); buz.log.clear(); time.sleep(0.3)
w.tripwire = types.SimpleNamespace(alarm_active=True)
check(not w.cat_purr_haptic(time.time()) and hap.log == [], "no purr during an alarm"); w.tripwire = None
w.alert_lock.acquire()
check(not w.cat_purr_haptic(time.time()), "no purr while an alarm pattern holds the motor"); w.alert_lock.release()
w.haptic_output = None; check(not w.cat_purr_haptic(time.time()), "no motor fitted: nothing")
w.CAT_PURR_HAPTIC = False; w.haptic_output = hap; check(not w.cat_purr_haptic(time.time()), "CAT_PURR_HAPTIC = False"); w.CAT_PURR_HAPTIC = True
w.alert_outputs[:] = []; w.haptic_output = None
# init_alert_outputs records the motor
w.HAPTIC_PIN, w.BUZZER_PIN = 5, 6; w.init_alert_outputs()
check(w.haptic_output is w.alert_outputs[0] and w.haptic_output.pin == 5 and len(w.alert_outputs) == 2, "init_alert_outputs keeps the motor apart")
w.alert_outputs[:] = []; w.haptic_output = None; w.HAPTIC_PIN = w.BUZZER_PIN = None

# ---------------- environment from the hardware ----------------
w.cat = new(); w._cat_env_at = -1e9; w._cat_light_ok = None
w.in_sensor_view = True; w.current_index = [m[0] for m in w.menu_items].index("Z"); w.torch_overlay = False
env = w.cat_environment(time.time())
check(env["dark"] is False and "temp_c" in env and "alt_m" in env and env["notes"] == 0 and env["mission"] is None, "v1 board (no light sensor): not dark")
check(w._cat_light_ok is False, "no light sensor remembered")
w.sense.colour = types.SimpleNamespace(clear=2, gain=1, integration_cycles=1); w._cat_light_ok = None; w._cat_env_at = -1e9
env = w.cat_environment(time.time()); check(env["dark"] is True and w.sense.colour.gain == 16, "v2 light sensor: dark")
w.sense.colour.clear = 120; w._cat_env_at = -1e9
check(w.cat_environment(time.time())["dark"] is False, "v2 light sensor: lit")
w.torch_overlay = True; w._cat_env_at = -1e9
check(w.cat_environment(time.time())["dark"] is True, "torch on = dark"); w.torch_overlay = False
env2 = w.cat_environment(time.time())
check("alt_m" not in env2 and "notes" not in env2 and "dark" in env2, "between sensor reads: nothing recounted")
open(os.path.join(w.KEYBOARD_TEXT_DIR, "typed_20261212_010101.txt"), "w").write("hi")
w.voice = types.SimpleNamespace(notes=[1, 2, 3], busy=lambda: False)
check(w.cat_note_count() == 4, "notes = voice notes + typed notes")
w.checkin.state = w.CheckInTimer.RUNNING; w.checkin.deadline = time.time() + 1800; w.checkin.total = 3600
m = w.cat_environment(time.time())["mission"]; check(m and abs(m[0] - 1800) < 2 and m[1] == 3600, "check-in run = the tail")
w.update_cat(); check(w.cat.mission is not None, "update_cat passes it on")
w.checkin.state = w.CheckInTimer.IDLE; w.checkin.deadline = None
w.voice = None
def boom(): raise OSError("baro")
w.sense.get_pressure = boom; w._cat_env_at = -1e9
w.update_cat(); check("alt_m" not in w._cat_env, "a sensor error just skips that reading")
del w.sense.get_pressure

# ---------------- CLI ----------------
if os.path.exists(w.CAT_FILE): os.remove(w.CAT_FILE)
check(w.cat_cli(["p", "--cat-name", "Shadow", "cat"]) == 0 and C().name == "SHADOW CAT", "--cat-name")
check(w.cat_cli(["p", "--cat-personality", "Brave"]) == 0 and C().personality == "brave" and C().name == "SHADOW CAT", "--cat-personality keeps the name")
check(w.cat_cli(["p", "--cat-personality", "grumpy"]) == 2 and w.cat_cli(["p", "--cat-name"]) == 2, "bad CLI args")
print("PASS %d checks" % ok)
