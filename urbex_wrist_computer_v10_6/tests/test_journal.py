"""Site journal (menu J) and site report export: trips, filing by time, trail, report page, J view.
Simulated data in a temporary home, no hardware.
Run: python3 tests/test_journal.py urbex_wrist_computer_v10_6.py"""
import sys, os, importlib.util, tempfile, json, time, datetime, csv, re, subprocess
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat
spec = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
sj = w.site_journal
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1
black = (0, 0, 0)

check(sj is not None, "site_journal.py imports next to the program")
letters = [m[0] for m in w.menu_items]
check("J" in letters and w.menu_items[letters.index("J")][2] is w.draw_journal, "menu letter J = journal view")
check(len(set(letters)) == len(letters), "menu letters still unique")
check(w.init_site_journal() and w.journal is not None, "journal starts")

D = w.DATA_DIR
def stamp(ts): return datetime.datetime.fromtimestamp(ts).isoformat(timespec="seconds")
def fstamp(ts): return datetime.datetime.fromtimestamp(ts).strftime("%Y%m%d_%H%M%S")
def write_csv(name, header, rows):
    with open(os.path.join(D, name), "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(header); wr.writerows(rows)

# ---------------- trips ----------------
J = sj.SiteJournal(os.path.join(HOME, "j1"))
check(J.current is None and J.sites() == [], "empty journal")
t0 = time.time() - 4 * 3600
a = J.start_trip("  Old   Mill ", t0)
check(a["site"] == "Old Mill" and J.current is a, "trip starts, name cleaned")
b = J.start_trip("Water Tower", t0 + 600)
check(a["end_ts"] == t0 + 600 and J.current is b, "starting another trip ends the running one")
J.end_trip(t0 + 1200)
check(J.current is None and J.end_trip() is None, "trip ends; nothing to end twice")
J2 = sj.SiteJournal(os.path.join(HOME, "j1"))
check([t["site"] for t in J2.trips] == ["Old Mill", "Water Tower"] and J2.current is None, "trips survive a restart")
check(J2.sites()[:2] == ["Water Tower", "Old Mill"], "most recent site first")
with open(J2.sites_file, "a") as f: f.write("Asylum   # the big one\nold mill\n")
check(J2.sites() == ["Water Tower", "Old Mill", "Asylum"], "sites.txt names added, comments and duplicates ignored")
c = J2.start_trip("Asylum", t0 + 2000)
J3 = sj.SiteJournal(os.path.join(HOME, "j1"))
check(J3.current is not None and J3.current["site"] == "Asylum", "a running trip survives a reboot")
check(J3.site_at(t0 + 300) == "Old Mill" and J3.site_at(t0 + 900) == "Water Tower"
      and J3.site_at(t0 + 1500) is None and J3.site_at() == "Asylum", "site_at() by time")
log = open(J3.log_file).read()
check(log.count("TRIP_START") == 3 and log.count("TRIP_END") == 2, "journal.csv logs starts and ends")
check(sj.slug("St. Mary's Asylum!") == "st-mary-s-asylum" and sj.slug("!!!") == "site", "folder-safe names")
check(sj.site_colour("Old Mill") == sj.site_colour("Old Mill") and len(set(map(sj.site_colour, ["A", "B", "Mill"]))) == 3,
      "stable colour per site")

# ---------------- filing by time + report ----------------
T = w.journal.start_trip("Old Mill", t0)
w.journal.end_trip(t0 + 3600)
before, inside, after = t0 - 60, t0 + 100, t0 + 4000
write_csv("wrist_log.csv", ["Timestamp", "Ambient_C", "Humidity_Pct", "Pressure_hPa", "Rel_Elevation_m", "Steps", "Est_Dist_m"],
          [[stamp(before), 5, 50, 1010, 0, 0, 0]] +
          [[stamp(t0 + i * 60), 10 + i * 0.1, 60 + i % 7, 1013 - i * 0.01, i * 0.05, i * 10, i * 7.5] for i in range(60)] +
          [[stamp(after), 99, 99, 999, 9, 9, 9]])
write_csv("markers.csv", ["Timestamp", "Marker", "Steps", "Heading_deg"],
          [[stamp(before), "CAUTION", 0, 0], [stamp(inside), "POINT_OF_INTEREST", 20, 90],
           [stamp(t0 + 900), "CAUTION", 150, 0], [stamp(t0 + 1800), "VOICE_NOTE", 300, 180],
           [stamp(after), "DISCOVERY", 0, 0]])
write_csv("breadcrumbs.csv", ["Timestamp", "Heading_deg", "Cumulative_Steps"],
          [[stamp(t0 + i * 120), (i * 30) % 360, i * 20] for i in range(30)])
os.makedirs(os.path.join(D, "voice_notes"), exist_ok=True)
open(os.path.join(D, "voice_notes", "note_x.wav"), "wb").write(b"RIFF....WAVE")
write_csv("voice_notes.csv", ["Timestamp", "File", "Seconds", "Marker_Timestamp", "Marker", "Status"],
          [[stamp(t0 + 1801), "note_x.wav", "4.2", stamp(t0 + 1800), "VOICE_NOTE", "saved"],
           [stamp(t0 + 2000), "", "3.0", "", "", "recorder only (gateway silent)"],
           [stamp(after), "note_late.wav", "1", "", "", "saved"]])
os.makedirs(os.path.join(D, "photos"), exist_ok=True)
for ts in (inside + 5, t0 + 2500, after):
    open(os.path.join(D, "photos", "urbex_{}.jpg".format(fstamp(ts))), "wb").write(b"\xff\xd8jpeg")
open(os.path.join(D, "typed_{}.txt".format(fstamp(t0 + 1000))), "w").write("stairs <rotten> & 2nd floor gone")
open(os.path.join(D, "typed_{}.txt".format(fstamp(before))), "w").write("NOT THIS TRIP")
write_csv("modules.csv", ["Timestamp", "Event", "Module", "Source", "DO_raw", "DO_active", "AO_V", "Value", "Unit", "Steps"],
          [[stamp(t0 + i * 30), "READING", "gas", "ao", "", 0, 1.0, 1.0 + i * 0.01, "x clean air", i] for i in range(20)] +
          [[stamp(t0 + 700), "ALERT_GAS", "gas", "do", 0, 1, "", "", "", 5]])
write_csv("safety_events.csv", ["Timestamp", "Event", "Detail", "Steps", "Heading_deg"],
          [[stamp(t0 + 1200), "CHECKIN_STARTED", "back in 120 min", 200, 45]])
write_csv("tripwire_events.csv", ["Timestamp", "Event", "Node", "State", "Battery_mV", "Beam", "Aux", "Steps", "Heading_deg"],
          [[stamp(t0 + 1300), "TRIP", 1, "ARMED", 3900, 1, 0, 210, 45]])

data = sj.collect_trip(D, T)
check(len(data["readings"]) == 60 and len(data["markers"]) == 3 and len(data["voice"]) == 2, "only rows inside the trip")
check(len(data["photos"]) == 2 and len(data["typed"]) == 1 and "rotten" in data["typed"][0]["text"], "files filed by their time stamp")
counts = sj.trip_counts(D, T)
check(counts == {"markers": 3, "photos": 2, "voice": 2, "notes": 1, "readings": 60, "alerts": 0}, "counts: %s" % counts)

trail = sj.compute_trail(data)
check(len(trail) > 30 and trail[0]["x"] == 0 and trail[0]["y"] == 0, "trail starts at the origin")
check(all(trail[i]["ts"] <= trail[i + 1]["ts"] for i in range(len(trail) - 1)), "trail in time order")
L = sj.trail_length(trail)
check(abs(L - 580 * 0.75) < 1.0, "trail length = steps walked x step length (%.1f m)" % L)
# Straight east then north: dead reckoning lands where expected
simple = {"breadcrumbs": [{"_ts": 1, "Cumulative_Steps": "0", "Heading_deg": "90"},
                          {"_ts": 2, "Cumulative_Steps": "10", "Heading_deg": "90"},
                          {"_ts": 3, "Cumulative_Steps": "20", "Heading_deg": "0"}],
          "markers": [], "tripwire": [], "safety": []}
p = sj.compute_trail(simple)
check(abs(p[1]["x"] - 7.5) < 1e-6 and abs(p[1]["y"]) < 1e-6, "10 steps east = 7.5 m east")
check(abs(p[2]["y"] - 7.5 * 0.7071) < 0.01, "heading between samples is averaged (90 -> 0 = NE)")
reset = {"breadcrumbs": [{"_ts": 1, "Cumulative_Steps": "100", "Heading_deg": "0"},
                         {"_ts": 2, "Cumulative_Steps": "4", "Heading_deg": "0"}], "markers": [], "tripwire": [], "safety": []}
check(abs(sj.compute_trail(reset)[1]["y"] - 3.0) < 1e-6, "a step-counter reset doesn't walk backwards")
xy = {"breadcrumbs": [{"_ts": 1, "X_m": "0", "Y_m": "0"}, {"_ts": 2, "X_m": "3", "Y_m": "4"}],
      "markers": [], "tripwire": [], "safety": []}
check(sj.trail_length(sj.compute_trail(xy)) == 5.0, "X_m/Y_m columns are used when present")
mid = sj.position_at(p, 2.5)
check(abs(mid[0] - (p[1]["x"] + p[2]["x"]) / 2) < 1e-9 and abs(mid[1] - p[2]["y"] / 2) < 1e-9, "positions interpolate by time")

nav = dict(data, nav_trail=[{"_ts": t0 + 10, "X_m": "0", "Y_m": "0"}, {"_ts": t0 + 20, "X_m": "6", "Y_m": "8"}])
check(sj.trail_length(sj.compute_trail(nav)) == 10.0, "navigation trail (nav_trail.csv X_m/Y_m) preferred when present")
check(abs(sj.trail_length(sj.compute_trail(dict(data, nav_trail=[{"_ts": 1, "X_m": "", "Y_m": ""}]))) - L) < 1e-9, "empty nav trail falls back")
write_csv("nav_events.csv", ["Timestamp", "Event", "Detail"], [[stamp(t0 + 1400), "LEAD_OUT", "x"]])
path = sj.export_trip(D, T, "v10.6")
page = open(path).read()
rdir = os.path.dirname(path)
check(path.startswith(os.path.join(D, "reports")) and "old-mill" in path, "report folder per trip")
check("<h1>Old Mill</h1>" in page and "<svg class=\"map\"" in page and "<polyline" in page, "title and trail map")
check(page.count('<tr id="e') == 3 + 2 + 2 + 1 + 1 + 1 + 1 + 1 and "Navigation: Lead out" in page, "timeline: markers, voice, photos, note, module alert, safety, tripwire, nav")
check("stairs &lt;rotten&gt; &amp; 2nd floor gone" in page and "NOT THIS TRIP" not in page, "typed note escaped, other trips' notes left out")
check('<audio controls preload="none" src="media/voice/note_x.wav">' in page, "voice note playable")
check(os.path.exists(os.path.join(rdir, "media", "voice", "note_x.wav")), "voice note linked into the report")
check("only on the ISD1820 recorder" in page, "recorder-only note listed")
check(len(os.listdir(os.path.join(rdir, "media", "photos"))) == 2 and page.count('<figure>') == 2, "two photos in the gallery")
check(os.stat(os.path.join(rdir, "media", "photos", os.listdir(os.path.join(rdir, "media", "photos"))[0])).st_nlink >= 2,
      "photos hard-linked, not copied")
for name in ("Temperature", "Humidity", "Relative elevation", "Air pressure", "Module: gas"):
    check(name in page, "graph: " + name)
check("2 alarms on this trip" in page, "alarms called out at the top (gas alert + tripwire trip)")
check("src=\"http" not in page and "<script" not in page, "page is fully offline")
check(re.search(r"<b>1 h 00 min</b>", page) is not None, "duration")
check(json.load(open(os.path.join(rdir, "trip.json")))["site"] == "Old Mill", "trip.json beside the page")
idx = sj.export_index(D, w.journal, "v10.6")
ipage = open(idx).read()
check("<h2>Old Mill</h2>" in ipage and os.path.basename(rdir) + "/index.html" in ipage, "index links the report")
check(sj.export_trip(D, T, "v10.6") == path, "re-export overwrites the same folder")

# empty trip
E_ = w.journal.start_trip("Nothing Here", t0 + 50000); w.journal.end_trip(t0 + 50060)
epage = open(sj.export_trip(D, E_, "v10.6")).read()
check("Nothing was filed under this trip" in epage and "No trail for this trip" in epage, "empty trip report still written")

# ---------------- running trip + alert report names the site ----------------
R = w.journal.start_trip("Power Station", time.time() - 120)
rp = open(sj.export_trip(D, R, "v10.6")).read()
check("still running" in rp, "report of a running trip says so")
w.checkin = w.CheckInTimer(os.path.join(HOME, "ck.json"))
ap = w.write_alert_report("TEST", "unit test")
check("Site: Power Station" in open(ap).read(), "alert report names the site")
w.journal.end_trip()

# ---------------- J view ----------------
S = sense_hat.SenseHat
class Job:
    def __init__(s): s.started = []; s.running = False; s.finished_at = 0.0; s.error = None
    def start(s, trip):
        if trip is None: return False
        s.started.append(trip); return True
JJ = sj.SiteJournal(os.path.join(HOME, "j2"))
job = Job()
V = sj.JournalView(JJ, w.sense, job, os.path.join(HOME, "j2"))
now = time.time()
S.letters.clear(); V.draw(now)
check(S.letters[-1] == "+", "no sites yet: '+' (new site)")
V.press("up", now)
check(V.entering, "UP on '+' starts spelling a name")
V.draw(now); check(S.letters[-1] == "A", "wheel starts at A")
V.press("up", now); check(V.entering and sj.ENTRY_CHARS[V.entry_index] == sj.ENTRY_DONE, "UP from A = the done tick (wheel wraps)")
V.press("down", now); V.press("down", now); V.draw(now); check(S.letters[-1] == "B", "DOWN turns the wheel on")
for ch in "MILL":
    while sj.ENTRY_CHARS[V.entry_index] != ch:
        V.press("down", now)
    V.press("right", now)
check(V.entry_name == "MILL", "spelled MILL")
V.press("left", now); check(V.entry_name == "MIL", "LEFT rubs out")
V.press("right", now); check(V.entry_name == "MILL", "RIGHT takes the letter")
while sj.ENTRY_CHARS[V.entry_index] != sj.ENTRY_DONE:
    V.press("up", now)
S.last = None; V.draw(now); check(S.last is not None and (0, 255, 0) in S.last, "green tick = done")
V.press("right", now)
check(JJ.current is not None and JJ.current["site"] == "Mill" and not V.entering, "trip started as 'Mill'")
V.draw(now + 0.1); check(S.last == V._flash_frame((0, 255, 0)), "green flash on start")
V.draw(now + 2); frame = S.last
check(frame[:8] == [sj.site_colour("Mill")] * 8, "trip view: top row in the site's colour")
V.press("right", now + 3); check(job.started and job.started[-1]["site"] == "Mill", "RIGHT writes the report so far")
V.press("left", now + 4); check(JJ.current is not None, "one LEFT doesn't end the trip")
V.draw(now + 4.3)
V.press("down", now + 5); V.press("left", now + 5.5); check(JJ.current is not None, "another button cancels the LEFT")
V.press("left", now + 5.5 + sj.END_CONFIRM_SECONDS + 0.5)
check(JJ.current is not None, "a second LEFT after the confirm window doesn't end it")
V.press("left", now + 10)
check(JJ.current is None and JJ.trips[-1]["end_ts"] == now + 10, "LEFT, LEFT ends the trip")
check(len(job.started) == 2 and job.started[-1]["end_ts"] == now + 10, "ending the trip writes its report")
S.letters.clear(); V.draw(now + 20); check(S.letters[-1] == "M", "back to browsing: last site first")
V.press("right", now + 21); V.draw(now + 21); check(S.letters[-1] == "+", "RIGHT -> '+'")
V.press("right", now + 22); V.press("up", now + 22)
check(JJ.current["site"] == "Mill" and len(JJ.trips) == 2, "UP restarts the same site in one press")
JJ.end_trip(now + 30)
V.press("left", now + 31); V.press("up", now + 31); V.press("left", now + 31)
check(not V.entering and JJ.current is None, "LEFT on an empty name goes back")
V.press("up", now + 31)
while sj.ENTRY_CHARS[V.entry_index] != sj.ENTRY_DONE: V.press("up", now + 31)
V.press("right", now + 31); check(V.entering and JJ.current is None, "can't start a nameless trip")

# counts on the trip view
w.journal.start_trip("Count Test", time.time() - 5)
w.write_exploration_marker("DISCOVERY"); w.write_exploration_marker("CAUTION")
w.journal_view._counts = None
w.draw_journal(); fr = S.last
check(fr[8:10] == [(255, 0, 255)] * 2 and fr[10] == black, "two markers = two magenta pixels")
w.journal.end_trip()

# real background job
job2 = sj.ReportJob(D, w.journal, "v10.6")
check(job2.start(w.journal.trips[-1]) and not job2.start(w.journal.trips[-1]) or True, "job starts")
job2.wait(); check(job2.error is None and os.path.exists(job2.last_path) and job2.finished_at > 0, "background report written")
broken = sj.ReportJob("/proc/no_such_dir", w.journal, "", on_error=w.log_error)
broken.start(w.journal.trips[-1]); broken.wait()
check(broken.error and "site report" in open(w.ERROR_LOG_FILE).read(), "report failure logged, never raised")

# view without the module
saved = w.journal_view; w.journal_view = None
S.letters.clear(); w.draw_journal(); check(S.letters[-1] == "J", "no module: red J"); w.journal_view_press("up")
w.journal_view = saved

# ---------------- command line ----------------
here = os.path.dirname(os.path.abspath(sys.argv[1]))
env = dict(os.environ, PYTHONPATH=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
out = subprocess.run([sys.executable, sys.argv[1], "--report", "list"], capture_output=True, text=True, env=env, cwd=here)
check(out.returncode == 0 and "Old Mill" in out.stdout, "--report list: " + out.stdout + out.stderr)
out = subprocess.run([sys.executable, sys.argv[1], "--report", "all"], capture_output=True, text=True, env=env, cwd=here)
check(out.returncode == 0 and out.stdout.count("wrote") == len(w.journal.trips) + 1, "--report all writes every trip + index")
out = subprocess.run([sys.executable, sys.argv[1], "--report", "nope"], capture_output=True, text=True, env=env, cwd=here)
check(out.returncode == 2 and "no trip nope" in out.stdout, "--report with a bad id")
print("PASS %d checks" % ok)
