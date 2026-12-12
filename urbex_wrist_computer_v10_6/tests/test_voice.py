"""v10.5 voice notes: ISD1820 control, gateway capture parsing, WAV saving, marker links, DAC playback.
Run: python3 tests/test_voice.py urbex_wrist_computer_v10_5.py"""
import sys, os, importlib.util, tempfile, threading, time, math, csv, base64, wave, queue
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fakes"))
import gpiozero, smbus2, sense_hat
spec = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
P = gpiozero.PINS
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1

# ---------------- mu-law ----------------
for v in (0, 1, -1, 100, -100, 1000, -5000, 20000, -32768, 32767):
    back = w.ULAW_TABLE[w.ulaw_encode(v)]
    check(abs(back - v) <= max(8, abs(v) * 0.07), "mu-law round trip %d -> %d" % (v, back))
check(w.ULAW_TABLE[0xFF] == 0 and w.ULAW_TABLE[0x7F] == 0, "mu-law zero codes")

# ---------------- fake gateway ----------------
RATE = 6400
class FakeLink:
    def __init__(s, mode="ok"):
        s.mode = mode; s.sent = []; s.capture = None
    def gateway_ready(s): return s.mode != "offline"
    def send_line(s, text):
        s.sent.append(text)
        if text.startswith("R") and s.mode not in ("silent",):
            threading.Thread(target=s._stream, args=(int(text[1:], 16),), daemon=True).start()
        return True
    def _stream(s, ms):
        feed = s.audio_sink
        total = ms * RATE // 1000
        if s.mode == "busy":
            feed(b"AFbusy"); return
        feed(("AS%d,%d" % (RATE, total)).encode())
        t0 = time.time()
        while P.get(w.ISD_PLAYL_PIN) != 1:          # the Pi must start the ISD1820 playing
            if time.time() - t0 > 2: return
            time.sleep(0.005)
        data = bytes(w.ulaw_encode(int(8000 * math.sin(2 * math.pi * 500 * i / RATE))) for i in range(total))
        for seq in range(0, total, 48):
            if s.mode == "drop" and seq == 480: continue
            feed(b"A%04X" % (seq // 48) + base64.b64encode(data[seq:seq + 48]))
        feed(b"AE%d,%04X" % (total, sum(data) & 0xFFFF))

def new_voice(mode="ok"):
    link = FakeLink(mode)
    v = w.VoiceNotes(link)
    check(v.start(), "voice start")
    check(link.audio_sink == v.capture.feed, "audio sink attached")
    w.voice = v
    return v, link

def wait_idle(v, timeout=10):
    t0 = time.time()
    while v.busy() and time.time() - t0 < timeout: time.sleep(0.01)
    return not v.busy()

def events(v):
    out = []
    while True:
        try: out.append(v.events.get_nowait())
        except queue.Empty: return out

D = w.DATA_DIR
# 1) normal note, no marker yet -> VOICE_NOTE marker written and linked
v, link = new_voice()
gpiozero.LOG.clear()
t = time.time()
check(v.start_recording(t) and P[w.ISD_REC_PIN] == 1 and v.state == "RECORDING", "REC high while recording")
check(v.stop_recording(t + 1.5) and P[w.ISD_REC_PIN] == 0, "REC low on release")
check(wait_idle(v), "saved in time")
ev = events(v)
check(ev and ev[0][0] == "SAVED", "SAVED event %r" % ev)
check(link.sent[0] == "R%04X" % 1900, "asked for 1.5 s + 0.4 s: %r" % link.sent)
check(P[w.ISD_PLAYL_PIN] == 0 and (w.ISD_PLAYL_PIN, 1) in gpiozero.LOG, "PLAYL pulsed high then low")
note = ev[0][1]
path = os.path.join(w.VOICE_DIR, note["File"])
with wave.open(path) as f:
    check(f.getframerate() == RATE and f.getnchannels() == 1 and f.getsampwidth() == 2, "WAV format")
    check(f.getnframes() == 1900 * RATE // 1000, "WAV length")
rows = list(csv.DictReader(open(w.VOICE_LOG_FILE)))
check(rows[-1]["Status"] == "saved" and rows[-1]["Marker"] == "VOICE_NOTE" and rows[-1]["Seconds"] == "1.5", "CSV row %r" % rows[-1])
markers = list(csv.reader(open(os.path.join(D, "markers.csv"))))
check(markers[-1][1] == "VOICE_NOTE" and rows[-1]["Marker_Timestamp"] == markers[-1][0], "linked to the new marker")

# 2) a recent marker is reused
w.write_exploration_marker("CAUTION")
n_markers = len(list(csv.reader(open(os.path.join(D, "markers.csv")))))
t = time.time(); v.start_recording(t); v.stop_recording(t + 1.0); wait_idle(v)
rows = list(csv.DictReader(open(w.VOICE_LOG_FILE)))
check(rows[-1]["Marker"] == "CAUTION", "tied to the CAUTION marker")
check(len(list(csv.reader(open(os.path.join(D, "markers.csv"))))) == n_markers, "no extra marker")
events(v)

# 3) too short, and the 10 s cap
t = time.time(); v.start_recording(t)
check(not v.stop_recording(t + 0.2) and v.state == "IDLE" and events(v)[0][0] == "TOO_SHORT", "short press ignored")
t = time.time(); v.start_recording(t - 10.5)
v.update(t)
check(P[w.ISD_REC_PIN] == 0 and v.state == "SAVING", "auto-stop at 10 s")
t0 = time.time()
while len(link.sent) < 4 and time.time() - t0 < 3: time.sleep(0.01)
check(link.sent[-1] == "R%04X" % 10400, "capture 10 s + 0.4 s")
v.capture.cancel()
wait_idle(v, 30)          # the fake streams 10.4 s of audio immediately
events(v)

# 4) busy while saving: a new recording is refused
t = time.time(); v.start_recording(t); v.stop_recording(t + 1)
check(not v.start_recording(time.time()), "no recording while saving")
wait_idle(v); events(v)

# 5) gateway does not answer (old v11.1 sketch) -> recorder only; DOWN plays it on the ISD1820
v, link = new_voice("silent")
t = time.time(); v.start_recording(t); v.stop_recording(t + 2)
check(wait_idle(v, 5), "gives up")
ev = events(v)
check(ev[0][0] == "RECORDER_ONLY" and "v11.2" in ev[0][1]["Status"], "recorder-only reason %r" % ev)
gpiozero.LOG.clear()
check(v.play_selected() and (w.ISD_PLAYE_PIN, 1) in gpiozero.LOG and P[w.ISD_PLAYE_PIN] == 0, "PLAYE pulse plays it on the chip")
rows = list(csv.DictReader(open(w.VOICE_LOG_FILE)))
check(rows[-1]["File"] == "" and rows[-1]["Status"].startswith("recorder only"), "CSV says recorder only")

# 6) a lost chunk / a refusal / no gateway at all
for mode, word in (("drop", "missing"), ("busy", "busy"), ("offline", "not connected")):
    v, link = new_voice(mode)
    t = time.time(); v.start_recording(t); v.stop_recording(t + 1.5)
    wait_idle(v, 8)
    ev = events(v)
    check(ev[0][0] == "RECORDER_ONLY" and word in ev[0][1]["Status"], "%s -> %r" % (mode, ev[0][1]["Status"]))

# 7) DAC playback with aplay (Popen faked)
launched = []
class FakeProc:
    def __init__(s, args, **k): launched.append(args); s.returncode = None; s.alive = True
    def poll(s): return None if s.alive else 0
    def communicate(s):
        while s.alive: time.sleep(0.01)
        s.returncode = -15; return b"", b""
    def terminate(s): s.alive = False
    def wait(s, timeout=None): return 0
    def kill(s): s.alive = False
w.subprocess.Popen = FakeProc
w.shutil.which = lambda name: "/usr/bin/" + name
w.audio_out = w.AudioOut()
check(w.audio_out.available, "aplay found")
v, link = new_voice()
v.notes = [r for r in csv.DictReader(open(w.VOICE_LOG_FILE))]
v.selected = 0
check(v.notes[0]["Status"] == "saved", "first note was saved")
check(v.play_selected() and launched[-1][:4] == ["aplay", "-q", "-D", w.AUDIO_DEVICE], "aplay on the DAC: %r" % launched[-1:])
check(launched[-1][4].endswith(v.notes[0]["File"]), "the selected file")
check(w.audio_out.playing("note"), "playing")
check(v.play_selected() and not w.audio_out.playing(), "DOWN again stops")
v.select(+100); check(v.selected == len(v.notes) - 1, "RIGHT stops at the newest")
v.select(-100); check(v.selected == 0, "LEFT stops at the oldest")
# recording stops a playing note
v.play_selected(); t = time.time(); v.start_recording(t)
check(not w.audio_out.playing("note"), "recording stops playback"); v.stop_recording(t + 0.1); events(v)

# 8) alarm tones through the DAC
n = len(launched)
w.alert_pattern(((0.1, 0.05), (0.1, 0.0)), sound=True)
check(len(launched) == n + 1 and ".tone_" in launched[-1][4], "alarm tone plays")
with wave.open(launched[-1][4]) as f:
    check(abs(f.getnframes() - int(0.25 * 16000)) < 5, "tone length")
w.alert_pattern(((0.1, 0.05),), sound=True)
check(len(launched) == n + 1, "no second tone while one plays")
w.alert_pattern(((0.1, 0.05),))
check(len(launched) == n + 1, "game beeps stay off the speaker")

# 9) TripwireLink routes A lines to the voice sink, P lines still work
link = w.TripwireLink()
got = []
link.audio_sink = got.append
link._handle_gateway_line(b"AS6400,100")
link._handle_gateway_line(b"G")
check(got == [b"AS6400,100"] and link.gateway_last > 0, "A lines routed, G still heartbeat")

# 10) drawing the N view in each state
w.tripwire = link
for state in ("IDLE", "RECORDING", "SAVING"):
    v.state = state; v.rec_started = time.time() - 3
    w.draw_voice()
    check(len(sense_hat.SenseHat.last) == 64, "draw " + state)
v.state = "IDLE"
check(sense_hat.SenseHat.last[0] == w.magenta, "no gateway pixel")
# 11) a burst of audio bigger than the old 512-byte line buffer arrives in one read: nothing is lost
lines = [b"A%04X" % i + base64.b64encode(bytes(range(48))) for i in range(40)]
blob = b"\n".join(lines) + b"\nG\n"
class BurstSerial:
    def __init__(s): s.chunks = [blob[:1500], blob[1500:]]; s.in_waiting = 0
    def read(s, n):
        if s.chunks: return s.chunks.pop(0)
        link.running = False; return b""
    def write(s, b): pass
    def close(s): pass
link = w.TripwireLink(); got = []
link.audio_sink = got.append; link.serial = BurstSerial(); link.running = True
link._run_serial()
check(got == lines, "all %d burst lines delivered (got %d)" % (len(lines), len(got)))
print("PASS %d checks" % ok)
