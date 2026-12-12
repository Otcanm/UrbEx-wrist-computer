"""v10.4 safety timers: check-in timer and man-down monitor, with simulated time.
Run: python3 tests/test_safety.py urbex_wrist_computer_v10_4.py"""
import sys, os, importlib.util, tempfile, queue, csv, glob, json
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat
spec = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1
def drain(src):
    out = []
    while True:
        try: out.append(src.events.get_nowait()[0])
        except queue.Empty: return out
D = w.DATA_DIR
STILL = (0.0, 0.0, 1.0)

# ---------------- check-in timer ----------------
t = 1_000_000.0
c = w.CheckInTimer()
check(c.state == "IDLE" and c.minutes == 120, "idle, 2 h default")
check(c.change_minutes(15) and c.minutes == 135, "RIGHT +15")
for _ in range(20): c.change_minutes(-15)
check(c.minutes == 15, "min 15 min")
for _ in range(100): c.change_minutes(15)
check(c.minutes == 12 * 60, "max 12 h")
c.minutes = 60
check(c.start(t) and c.state == "RUNNING" and abs(c.remaining(t) - 3600) < 1e-6, "start 60 min")
check(not c.change_minutes(15), "preset locked while running")
check(drain(c) == ["START"], "START event")
c.update(t + 100)
check(c.state == "RUNNING" and drain(c) == [], "nothing early")
c.update(t + 3600 - 600 + 1)
check(drain(c) == ["HEADSUP"] and c.headsup_active(t + 3001), "heads-up 10 min before")
check(not c.headsup_active(t + 3001 + 3.1), "heads-up lasts 3 s")
c.update(t + 3100); check(drain(c) == [], "heads-up only once")
c.update(t + 3600)
check(c.state == "DUE" and drain(c) == ["DUE"], "DUE at deadline")
check(abs(c.grace_left(t + 3630) - 30) < 1e-6, "grace countdown")
# any press during DUE checks in
check(c.press(t + 3630) and c.state == "RUNNING" and abs(c.remaining(t + 3630) - 3600) < 1e-6, "press in grace = check in")
check(drain(c) == ["CHECKED_IN"], "CHECKED_IN")
# extend, then run out completely
check(c.extend(t + 3630) and abs(c.remaining(t + 3630) - 4500) < 1e-6, "RIGHT = +15 min")
dl = c.deadline
c.update(dl - 1); c.update(dl); check(c.state == "DUE", "due again")
c.update(dl + w.CHECKIN_GRACE_SECONDS - 1); check(c.state == "DUE", "still grace")
c.update(dl + w.CHECKIN_GRACE_SECONDS)
check(c.state == "OVERDUE", "OVERDUE after grace")
ev = drain(c); check(ev[-1] == "OVERDUE", "OVERDUE event %r" % ev)
check(c.press(dl + 100) and c.state == "IDLE" and drain(c) == ["ACK"], "press silences overdue")
# persistence across a reboot
c.start(t); drain(c)
c2 = w.CheckInTimer()
check(c2.state == "RUNNING" and abs(c2.deadline - c.deadline) < 1e-6 and drain(c2) == ["RESUMED"], "deadline survives restart")
check(c.stop(t + 5) and w.CheckInTimer().state == "IDLE", "stop clears the saved deadline")
# rebooted after the deadline passed: grace first, not straight to overdue
c.start(t); drain(c)
c3 = w.CheckInTimer(); drain(c3); c3.update(t + 99999)
check(c3.state == "DUE", "late resume -> DUE with grace first")
c3.state = "IDLE"; c3.deadline = None; c3._save()
# clock step (NTP) keeps the same time left
c4 = w.CheckInTimer(); c4.start(t); drain(c4)
c4.update(t + 10, 500.0)
c4.update(t + 10 + 86400, 501.0)     # wall clock jumped a day, 1 s really passed
check(c4.state == "RUNNING" and abs(c4.remaining(t + 10 + 86400) - (3600 - 11)) < 1e-6, "clock step ignored")
check("CLOCK_STEP" in drain(c4), "clock step logged")
c4.stop(t)

# ---------------- man-down ----------------
m = w.ManDownMonitor()
check(m.state == "OFF" and m.still_minutes == 3, "off by default, 3 min")
m.update(t, STILL); check(m.state == "OFF", "off ignores motion")
check(m.arm(t) and m.state == "WATCHING" and drain(m) == ["ARMED"], "arm")
# moving keeps it quiet
for i in range(0, 600):
    m.update(t + i * 0.5, (0.0, 0.3 * (i % 2), 1.0))
check(m.state == "WATCHING", "moving: no alarm for 5 min")
t2 = t + 300
# still -> warn after 3 min
m.update(t2, STILL)
for i in range(1, 179): m.update(t2 + i, (0.0, 0.0, 1.0 + 0.01 * (i % 3)))   # breathing-size jitter
check(m.state == "WATCHING", "not yet at 178 s")
m.update(t2 + 181, STILL)
check(m.state == "WARNING" and m.reason == "STILL", "pre-alarm after 3 min still")
check("WARN_STILL" in drain(m), "WARN_STILL event")
m.update(t2 + 185, (0.5, 0.0, 0.8))
check(m.state == "WATCHING" and drain(m) == ["CANCEL"], "moving cancels the pre-alarm")
# still -> warn -> alarm -> press
t3 = t2 + 200
m.update(t3, STILL); m.last_motion = t3
m.update(t3 + 180, STILL); check(m.state == "WARNING", "warn")
m.update(t3 + 180 + 29, STILL); check(m.state == "WARNING", "29 s in, still warning")
m.update(t3 + 180 + 30, STILL); check(m.state == "ALARM", "alarm after 30 s")
m.update(t3 + 300, (0.9, 0.9, 0.0)); check(m.state == "ALARM", "movement does not end the alarm")
drain(m)
check(m.press(t3 + 301) and m.state == "WATCHING" and drain(m) == ["ACK"], "press silences, stays armed")
# fall: free fall, impact, then still
t4 = t3 + 400
m.update(t4, STILL)
for k in range(4): m.update(t4 + 0.05 * (k + 1), (0.0, 0.0, 0.1))     # 0.2 s of free fall
m.update(t4 + 0.30, (2.0, 1.5, 1.8))                                  # 3.1 g impact
m.update(t4 + 0.5, (0.9, 0.0, 0.3)); m.update(t4 + 1.5, (1.0, 0.0, 0.1))   # bounce, settles on its side
check(m.fall_at is not None and "FALL_SUSPECT" in drain(m), "fall suspected")
m.update(t4 + 1.5 + 14, (1.0, 0.0, 0.1)); check(m.state == "WATCHING", "not before 15 s still")
m.update(t4 + 1.5 + 15.1, (1.0, 0.0, 0.1))
check(m.state == "WARNING" and m.reason == "FALL" and drain(m) == ["WARN_FALL"], "fall + 15 s still = pre-alarm")
m.press(t4 + 20); drain(m)
# fall then getting up = no alarm
t5 = t4 + 100
m.update(t5, STILL); m.update(t5 + 0.1, (2.5, 0.5, 1.5))
m.update(t5 + 5, (0.0, 0.4, 0.9)); m.update(t5 + 6, (0.2, 0.0, 1.0))
check(m.fall_at is None and drain(m) == ["FALL_SUSPECT", "FALL_CLEARED"], "fall then moving = cleared")
for i in range(1, 40): m.update(t5 + 6 + i, (0.2, 0.0, 1.0) if i % 2 else (0.0, 0.0, 1.0))
check(m.state == "WATCHING", "no alarm after getting up")
# a press counts as activity
m.last_motion = t5; m.note_activity(t5 + 170); m.update(t5 + 200, (0.0, 0.0, 1.0))
check(m.state == "WATCHING", "press resets the still timer")
# test, disarm rules, minutes saved
check(m.test(t5 + 201) and m.state == "WARNING", "test pre-alarm")
check(not m.disarm(t5 + 202), "cannot disarm during a pre-alarm")
m.press(t5 + 203); drain(m)
check(m.change_minutes(+2) == 5 and w.ManDownMonitor().still_minutes == 5, "still minutes saved")
for _ in range(20): m.change_minutes(+1)
check(m.still_minutes == 15, "max 15")
m.change_minutes(-12)
check(m.disarm(t5 + 210) and m.state == "OFF", "disarm")

# ---------------- wiring into the program ----------------
w.checkin = w.CheckInTimer(); w.mandown = w.ManDownMonitor()
w.alert_outputs.append(gpiozero.OutputDevice(13))      # pretend a buzzer is fitted
w.write_exploration_marker("CAUTION"); w.write_exploration_marker("DISCOVERY")
now = w.time.time()
w.checkin.minutes = 15
w.checkin_view_press("up", now)
check(w.checkin.state == "RUNNING", "UP in I view starts")
w.process_safety_events()
check(w.mandown.armed, "starting a check-in arms man-down")
w.checkin_view_press("down", now + 0.5)
check(w.checkin.state == "RUNNING", "one DOWN does not stop")
w.draw_checkin(); check(len(sense_hat.SenseHat.last) == 64, "draw I (stop pending)")
w.checkin_view_press("down", now + 1.0)
check(w.checkin.state == "IDLE", "DOWN twice stops")
w.checkin_view_press("up", now + 5)
w.draw_checkin(); w.draw_mandown(); check(len(sense_hat.SenseHat.last) == 64, "draw I and F")
w.checkin.deadline = now - 1
w.update_safety(now); w.process_safety_events()
check(w.top_safety_alert() == "CHECKIN_DUE" and w.safety_overlay_active(now), "DUE owns the screen")
w.draw_safety_overlay(now); px = sense_hat.SenseHat.last
check(px[0] == w.white and not w.sense.low_light, "countdown bar, full brightness")
check(w.safety_press(now) and w.checkin.state == "RUNNING", "press checks in")
w.checkin.deadline = now - 1; w.update_safety(now); w.checkin.due_since = now - 61; w.update_safety(now)
w.process_safety_events()
check(w.top_safety_alert() == "OVERDUE", "overdue")
reports = glob.glob(os.path.join(D, "alert_checkin_overdue_*.txt"))
check(len(reports) == 1, "overdue report written")
text = open(reports[0]).read()
check("CAUTION" in text and "DISCOVERY" in text and "deadline" in text, "report lists last markers")
w.mandown.test(now); w.process_safety_events()
check(w.top_safety_alert() == "OVERDUE", "overdue beats a man-down pre-alarm")
w.mandown.update(now + 31, (0.0, 0.0, 1.0)); w.process_safety_events()
check(w.top_safety_alert() == "MANDOWN_ALARM", "man-down alarm on top")
for k in range(10):
    w.draw_safety_overlay(now + k * 0.2); check(len(sense_hat.SenseHat.last) == 64, "SOS frame")
w.draw_overlay()
check(w.safety_press(now) and w.top_safety_alert() == "OVERDUE", "1st press: man-down alarm")
check(w.safety_press(now) and w.top_safety_alert() is None, "2nd press: overdue")
w.process_safety_events()
rows = list(csv.reader(open(w.SAFETY_LOG_FILE)))
kinds = [r[1] for r in rows[1:]]
for k in ("CHECKIN_START", "MANDOWN_ARMED", "CHECKIN_STOPPED", "CHECKIN_DUE", "CHECKIN_CHECKED_IN",
          "CHECKIN_OVERDUE", "MANDOWN_WARN_TEST", "MANDOWN_ALARM", "MANDOWN_ACK", "CHECKIN_ACK"):
    check(k in kinds, "logged %s (%r)" % (k, kinds))
markers = open(os.path.join(D, "markers.csv")).read()
check("CHECKIN_OVERDUE" in markers and "MANDOWN_ALARM" in markers, "alarm markers")
check(len(glob.glob(os.path.join(D, "alert_mandown_alarm_*.txt"))) == 1, "man-down report")
w.time.sleep(0.05); check((13, 1) in gpiozero.LOG, "buzzer driven")
w.mandown_view_press("right", now); check(w.mandown.still_minutes == 4, "RIGHT in F = +1 min")
w.mandown_view_press("down", now + 10); w.mandown_view_press("down", now + 10.5)
check(not w.mandown.armed, "DOWN twice disarms")
w.mandown_view_press("up", now + 11); check(w.mandown.armed, "UP arms")
w.mandown_view_press("up", now + 12); check(w.mandown.state == "WARNING", "UP when armed = test")
print("PASS %d checks" % ok)
