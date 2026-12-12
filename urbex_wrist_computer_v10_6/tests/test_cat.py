"""v10.6 pixel cat: moods (sleep / idle / alert / wary / hiss), frames, coat setting, boot animation.
Simulated time, no hardware. Run: python3 tests/test_cat.py urbex_wrist_computer_v10_6.py"""
import sys, os, importlib.util, tempfile, json, time, types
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
STILL = (0.0, 0.0, 1.0)
black = (0, 0, 0)
C = w.CatCompanion
t = 2_000_000.0

# ---------------- sprites ----------------
for name, rows in w.CAT_SPRITES.items():
    check(len(rows) == 8 and all(len(r) == 8 and set(r) <= set(".odeinwfmh") for r in rows), "sprite " + name)
check(w.menu_items[[m[0] for m in w.menu_items].index("Z")][2] is w.draw_cat, "menu letter Z = cat view")
check(len({m[0] for m in w.menu_items}) == len(w.menu_items), "menu letters still unique")

# ---------------- sleep when still ----------------
c = C(os.path.join(HOME, "cat_a.json"))
check(c.update(t, STILL) == C.IDLE, "awake at start")
check(c.update(t + w.CAT_SLEEP_SECONDS - 0.1, (0.0, 0.03, 1.0)) == C.IDLE, "jitter under CAT_MOVE_G is still 'still'")
check(c.update(t + w.CAT_SLEEP_SECONDS, STILL) == C.SLEEP, "asleep after CAT_SLEEP_SECONDS still")
check(c.update(t + 60, STILL) == C.SLEEP, "stays asleep")
check(c.update(t + 61, (0.0, 0.3, 0.95)) == C.IDLE, "a wrist move wakes it")
check(c.update(t + 61 + w.CAT_SLEEP_SECONDS - 1, (0.0, 0.3, 0.95)) == C.IDLE, "new rest pose: timer restarted")
check(c.update(t + 61 + w.CAT_SLEEP_SECONDS, (0.0, 0.3, 0.95)) == C.SLEEP, "asleep again in the new pose")
c.poke(t + 90); check(c.update(t + 90, (0.0, 0.3, 0.95)) == C.IDLE, "a press in the Z view wakes it")
c2 = C(os.path.join(HOME, "cat_b.json"))
check(c2.update(t, None) == C.IDLE and c2.update(t + w.CAT_SLEEP_SECONDS, None) == C.SLEEP, "no accel sample: sleeps on time alone")

# ---------------- alerts ----------------
c = C(os.path.join(HOME, "cat_c.json"))
c.update(t, STILL); c.update(t + 30, STILL)
check(c.mood == C.SLEEP, "asleep before the alert")
check(c.update(t + 31, STILL, alert=True) == C.ALERT, "alert wakes and perks it up")
check(c.update(t + 45, STILL, alert=True) == C.ALERT, "stays perked while the alert lasts")
check(c.update(t + 46, STILL) == C.ALERT, "still perked just after it clears")
check(c.update(t + 45 + w.CAT_ALERT_SECONDS - 0.1, STILL) == C.ALERT, "perked for CAT_ALERT_SECONDS")
check(c.update(t + 45 + w.CAT_ALERT_SECONDS + 0.1, STILL) == C.IDLE, "then back to idle (awake)")
check(c.update(t + 45 + w.CAT_SLEEP_SECONDS + 0.1, STILL) == C.SLEEP, "and asleep again later")
c.notify(t + 100)
check(c.update(t + 100, STILL) == C.ALERT and c.update(t + 100 + w.CAT_PERK_SECONDS + 0.1, STILL) == C.IDLE,
      "small event perks it up for CAT_PERK_SECONDS")

# ---------------- gas ----------------
c = C(os.path.join(HOME, "cat_d.json"))
seq = [(1.00, C.IDLE), (1.10, C.IDLE), (1.16, C.WARY), (1.12, C.WARY), (1.31, C.HISS), (1.27, C.HISS),
       (1.24, C.WARY), (1.11, C.WARY), (1.09, C.IDLE), (2.0, C.HISS), (1.0, C.IDLE)]
for i, (ratio, mood) in enumerate(seq):
    got = c.update(t + i, STILL, gas_ratio=ratio)
    check(got == mood, "gas %.2f -> %s (got %s)" % (ratio, mood, got))
check(c.update(t + 12, STILL, gas_ratio=None) == C.IDLE, "gas module unplugged / warming = calm")
check(c.update(t + 13, STILL, alert=True, gas_ratio=1.4) == C.HISS, "hiss beats alert")
check(c.update(t + 14, STILL, alert=True, gas_ratio=1.2) == C.ALERT, "alert beats wary")
c3 = C(os.path.join(HOME, "cat_e.json")); c3.update(t, STILL); c3.update(t + 40, STILL)
check(c3.mood == C.SLEEP and c3.update(t + 41, STILL, gas_ratio=1.2) == C.WARY, "rising gas wakes a sleeping cat")

# ---------------- frames ----------------
coat = w.CAT_COATS[0][1]
def eyes(frame, row):
    return frame[row * 8 + 2], frame[row * 8 + 5]
c = C(os.path.join(HOME, "cat_f.json"))
c.update(t, STILL)
idle_frames = [c.frame(t + i * 0.05) for i in range(400)]
check(all(valid(x) for x in idle_frames), "idle frames valid over 20 s")
check(any(eyes(x, 3) == (w.CAT_EYE_IDLE,) * 2 for x in idle_frames), "idle: green eyes open")
check(any(eyes(x, 3) == (w.CAT_COATS[0][2],) * 2 for x in idle_frames), "idle: blinks")
c.update(t + w.CAT_SLEEP_SECONDS, STILL)
sl = [c.frame(t + w.CAT_SLEEP_SECONDS + i * 0.1) for i in range(60)]
check(all(valid(x) for x in sl) and all(max(max(p) for p in x) < 160 for x in sl), "sleep frames are dim")
check(all(w.CAT_EYE_IDLE not in x for x in sl), "sleep: eyes shut")
check(any(any(p != black for p in x[3:8]) for x in sl), "sleep: a z drifts along the top row")
c.update(t + 100, STILL, alert=True)
al = [c.frame(t + 100 + i * 0.1) for i in range(20)]
check(all(valid(x) for x in al) and any(eyes(x, 2) == (w.CAT_EYE_ALERT,) * 2 for x in al), "alert: tall yellow eyes")
c.update(t + 200, STILL, gas_ratio=1.2)
f = c.frame(t + 200); check(valid(f) and eyes(f, 3) == (w.CAT_EYE_WARY,) * 2 and f[1] == black, "wary: ears back, yellow-green eyes")
c.update(t + 201, STILL, gas_ratio=1.6)
hs = [c.frame(t + 201 + i * 0.02) for i in range(20)]
check(all(valid(x) for x in hs), "hiss frames valid")
check(all(w.CAT_EYE_HISS in x and w.CAT_FANG in x for x in hs), "hiss: red eyes and fangs")
check(len({tuple(x) for x in hs}) > 1, "hiss: the cat shakes")
c.update(t + 202, STILL, gas_ratio=1.3)
low = c.frame(t + 202)[4 * 8 + 3]; c.update(t + 203, STILL, gas_ratio=1.8); high = c.frame(t + 203)[4 * 8 + 3]
check(high[1] < low[1], "redder as the ratio climbs")

# ---------------- coat & pet ----------------
path = os.path.join(HOME, "cat_g.json")
c = C(path)
check(c.cycle_coat(1) == "grey" and json.load(open(path)) == {"coat": 1}, "RIGHT: next coat, saved")
check(C(path).coat_index == 1, "coat survives a restart")
check(c.cycle_coat(-1) == "ginger" and c.cycle_coat(-1) == "black", "LEFT wraps round")
json.dump({"coat": "x"}, open(path, "w")); check(C(path).coat_index == 0, "bad cat.json ignored")
c.update(t, STILL); c.pet(t)
check(w.CAT_HEART in c.frame(t + 0.5) and w.CAT_HEART not in c.frame(t + 2.5), "UP pets: hearts for 2 s")

# ---------------- wiring to the safety state ----------------
w.cat = C(os.path.join(HOME, "cat_h.json"))
w.checkin = w.CheckInTimer(os.path.join(HOME, "ci.json"))
w.mandown = w.ManDownMonitor(os.path.join(HOME, "md.json"))
w.tripwire = None
w.module_port = None
now = time.time()
check(not w.cat_alert_now(now) and w.cat_gas_ratio() is None, "nothing going on")
w.mandown.state = w.ManDownMonitor.ALARM
check(w.cat_alert_now(now), "man-down alarm counts as an alert")
w.update_cat(now); check(w.cat.mood == C.ALERT, "update_cat: perks up on man-down")
w.mandown.state = w.ManDownMonitor.OFF
w.checkin.state = w.CheckInTimer.OVERDUE; check(w.cat_alert_now(now), "check-in overdue counts"); w.checkin.state = w.CheckInTimer.IDLE
w.checkin.state = w.CheckInTimer.RUNNING; w.checkin.headsup_until = now + 3; check(w.cat_alert_now(now), "check-in heads-up counts"); w.checkin.headsup_until = 0; w.checkin.state = w.CheckInTimer.IDLE
w.tripwire = types.SimpleNamespace(alarm_active=True); check(w.cat_alert_now(now), "tripwire alarm counts"); w.tripwire = None
snap = {"module": "gas", "warming": True, "value": 1.6}
w.module_port = types.SimpleNamespace(alert_active=False, snapshot=lambda: dict(snap))
check(w.cat_gas_ratio() is None, "gas warming: ignored")
snap["warming"] = False; check(w.cat_gas_ratio() == 1.6, "gas ratio read once warm")
snap["module"] = "flame"; check(w.cat_gas_ratio() is None, "other modules: no gas")
snap.update(module="air"); check(w.cat_gas_ratio() == 1.6, "air-quality board counts as gas")
w.module_port.alert_active = True; check(w.cat_alert_now(now), "module alert counts"); w.module_port.alert_active = False
w.update_cat(now + 100); check(w.cat.mood == C.HISS, "update_cat: hisses at 1.6")
def boom(): raise OSError("i2c glitch")
w.module_port = types.SimpleNamespace(alert_active=False, snapshot=boom)
w.update_cat(now + 101)
check("cat: i2c glitch" in open(w.ERROR_LOG_FILE).read(), "update_cat never raises; logs instead")
w.module_port = None
w.cat_view_press("right", now); check(w.cat.coat_index == 1, "cat_view_press RIGHT")
w.cat_view_press("up", now + 200); w.cat.update(now + 200, STILL)
w.draw_cat(); check(w.CAT_HEART in sense_hat.SenseHat.last, "draw_cat draws the cat")
w.cat = None; w.draw_cat(); check(sense_hat.SenseHat.last == [(0, 0, 0)] * 64, "cat off: blank view")

# ---------------- boot animation ----------------
S = sense_hat.SenseHat; S.keep_history = True
w.BOOT_ANIMATION_SPEED = 50.0
if os.path.exists(w.CHECKIN_FILE): os.remove(w.CHECKIN_FILE)
S.history.clear(); t0 = time.time()
check(w.play_boot_animation() is True, "boot animation plays")
frames = [h[2] for h in S.history]
check(time.time() - t0 < 1.0, "speed setting honoured")
check(len(frames) == len(w.BOOT_FRAMES) + 1 and frames[-1] == [black] * 64, "one frame per step, ends dark")
openf = w.cat_pixels("open", w.CAT_COATS[0][1], w.CAT_COATS[0][2], w.CAT_EYE_IDLE)
blinkf = w.cat_pixels("blink", w.CAT_COATS[0][1], w.CAT_COATS[0][2], w.CAT_EYE_IDLE)
check(openf in frames and blinkf in frames, "eyes open and blink")
check(sum(1 for a, b in zip(frames, frames[1:]) if a == openf and b == blinkf) == 2, "blinks twice")
check(any(f == w.cat_pixels("ear_left", w.CAT_COATS[0][1], w.CAT_COATS[0][2], w.CAT_EYE_IDLE) for f in frames)
      and any(f == w.cat_pixels("ear_right", w.CAT_COATS[0][1], w.CAT_COATS[0][2], w.CAT_EYE_IDLE) for f in frames), "both ears twitch")
check(max(max(p) for p in frames[1]) < max(max(p) for p in frames[3]), "fades in")
w._save_json(w.CAT_FILE, {"coat": 2})
S.history.clear(); w.play_boot_animation()
check(w.cat_pixels("open", w.CAT_COATS[2][1], w.CAT_COATS[2][2], w.CAT_EYE_IDLE) in [h[2] for h in S.history], "logo uses the saved coat")
w._save_json(w.CHECKIN_FILE, {"minutes": 60, "deadline": time.time() + 120, "total": 3600})
S.history.clear()
check(w.play_boot_animation() is False and S.history == [], "skipped when a resumed check-in is inside its heads-up window")
w._save_json(w.CHECKIN_FILE, {"minutes": 60, "deadline": time.time() - 500, "total": 3600})
check(w.play_boot_animation() is False, "skipped when the deadline already passed")
w._save_json(w.CHECKIN_FILE, {"minutes": 60, "deadline": time.time() + 7200, "total": 7200})
check(w.play_boot_animation() is True, "plays when the deadline is hours away")
os.remove(w.CHECKIN_FILE)
w.BOOT_ANIMATION = False; check(w.play_boot_animation() is False, "BOOT_ANIMATION = False")
w.BOOT_ANIMATION = True; w.CAT_ENABLED = False; check(w.play_boot_animation() is False, "CAT_ENABLED = False")
w.CAT_ENABLED = True
real = w.sense.set_pixels
def bad(p): raise OSError("matrix")
w.sense.set_pixels = bad
check(w.play_boot_animation() is False and "boot animation: matrix" in open(w.ERROR_LOG_FILE).read(), "animation error is logged, never raised")
w.sense.set_pixels = real
print("PASS %d checks" % ok)
