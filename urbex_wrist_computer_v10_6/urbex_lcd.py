"""Second screen: a 16x2 character LCD (1602, HD44780) with an I2C backpack (PCF8574), as a
text companion to the Sense HAT's 8x8 matrix. Add-on to v10.6, like urbex_env_motion.py.

Copy it next to urbex_wrist_computer_v10_6.py. If it is missing, or no LCD answers on the I2C bus,
the program runs exactly as before. The LCD can be unplugged and plugged back in while it runs.

What it shows
  * At the menus: the name of the highlighted letter ("> T  Temperature"), so you don't have to
    remember what every letter does.
  * In a view: that view's numbers in words (temperature, heading, steps, module readings,
    check-in time left, the text you typed on the Y keyboard, the cat's name and mood, ...).
  * The top-right corner always has small status icons: bell = tripwire armed,
    clock = check-in timer running, person = man-down armed.
  * Alarms take over the LCD just as they take over the matrix, in the same order
    (man-down / check-in > tripwire > module alert > check-in heads-up), and the backlight blinks.
    It only shows text: it never presses, silences or acknowledges anything.

Wiring (all on the I2C bus that the Sense HAT, the ADS7830 and the DAC already share; no GPIO pins):
    backpack GND -> GND,  VCC -> 5 V through a 2N3904 wired as a diode (about 4.3 V, see the setup
    notes), SDA -> SDA (Pi pin 3), SCL -> SCL (Pi pin 5). Address 0x27 (PCF8574T) or 0x3F
    (PCF8574AT): found by itself. Nothing else on the bus uses 0x20-0x27 or 0x38-0x3F.

The text part (screen_lines) is pure logic: the tests drive it with a fake namespace.
"""
import datetime
import math
import threading
import time

# ---------------------------------------------------------------------------
# Settings. Change them here, or from the main program: urbex_lcd.LCD_ENABLED = False
# ---------------------------------------------------------------------------
LCD_ENABLED = True
LCD_BUS = 1
LCD_ADDRESS = None                 # None = look for it (0x27, 0x3F, then the rest of 0x20-0x27, 0x38-0x3F)
LCD_COLS = 16
LCD_ROWS = 2
LCD_REFRESH_SECONDS = 0.5          # New text at most this often (alarms too). Writing never blocks the main loop
LCD_RETRY_SECONDS = 5.0            # No LCD / it fell off the bus: look again this often
LCD_PROBE_SECONDS = 2.0            # Text unchanged: check the LCD still answers this often (replugged = redrawn)
LCD_BACKLIGHT_WITH_MATRIX = True   # Backlight goes off when the matrix sleeps (the text stays, readable in daylight)
LCD_ALARM_BLINK = True             # Backlight blinks during an alarm (only one press still answers it, as before)

# PCF8574 bit -> HD44780 line. This is the layout of nearly every backpack (Freenove's too):
# P0 RS, P1 RW, P2 E, P3 backlight, P4-P7 = D4-D7.
PCF_RS, PCF_RW, PCF_EN, PCF_BL = 0x01, 0x02, 0x04, 0x08
LCD_ADDRESSES = (0x27, 0x3F, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26,
                 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E)

# Custom characters (CGRAM slots 0-7), 5 x 8 dots each, top row first
ICON_CAT, ICON_BELL, ICON_CLOCK, ICON_PERSON, ICON_UP, ICON_DOWN, ICON_PAW, ICON_HEART = (chr(i) for i in range(8))
CUSTOM_CHARS = [
    [0b00000, 0b10001, 0b11111, 0b10101, 0b11111, 0b11011, 0b01110, 0b00000],   # cat face
    [0b00100, 0b01110, 0b01110, 0b01110, 0b11111, 0b00000, 0b00100, 0b00000],   # bell: tripwire armed
    [0b00000, 0b01110, 0b10101, 0b10111, 0b10001, 0b01110, 0b00000, 0b00000],   # clock: check-in running
    [0b01110, 0b01110, 0b00100, 0b11111, 0b00100, 0b01010, 0b10001, 0b00000],   # person: man-down armed
    [0b00100, 0b01110, 0b10101, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000],   # up arrow
    [0b00100, 0b00100, 0b00100, 0b00100, 0b10101, 0b01110, 0b00100, 0b00000],   # down arrow
    [0b01010, 0b00000, 0b10101, 0b00000, 0b01110, 0b11111, 0b01110, 0b00000],   # paw
    [0b00000, 0b01010, 0b11111, 0b11111, 0b01110, 0b00100, 0b00000, 0b00000],   # heart
]
DEGREE = "\xdf"                     # the HD44780's own degree sign (ROM A00)
RIGHT_ARROW = "\x7e"

VIEW_NAMES = {
    "K": "Clock and timers", "T": "Temperature", "H": "Humidity", "E": "Elevation", "L": "Torch",
    "Q": "Colour test", "C": "Compass", "V": "Camera", "W": "Steps", "D": "Level",
    "P": "Waypoint", "X": "Breadcrumbs", "B": "Navigation", "M": "Markers", "J": "Site journal",
    "R": "Tripwire", "S": "Module port 1", "2": "Module port 2", "Y": "Keyboard",
    "N": "Voice notes", "Z": "Cat", "A": "Safety", "I": "Check-in", "F": "Man-down",
    "G": "Games",
}
COMPASS_POINTS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def fit(text, width=LCD_COLS):
    """Exactly `width` characters: cut or padded with spaces. Non-LCD characters become '?'."""
    out = []
    for ch in str(text):
        code = ord(ch)
        if ch == "\xb0":
            ch = DEGREE
        elif code > 0xFF or (0x80 <= code < 0xA0):
            ch = "?"
        out.append(ch)
    text = "".join(out)[:width]
    return text + " " * (width - len(text))


def two_sides(left, right, width=LCD_COLS):
    """left text, then right text pinned to the right edge (right wins if both don't fit)."""
    right = str(right)
    room = max(0, width - len(right))
    return fit(str(left)[:room], room) + right if room else fit(right, width)


def mmss(seconds):
    seconds = max(0, int(math.ceil(seconds)))
    if seconds >= 3600:
        return "{}:{:02d}:{:02d}".format(seconds // 3600, (seconds // 60) % 60, seconds % 60)
    return "{}:{:02d}".format(seconds // 60, seconds % 60)


def compass_point(heading):
    return COMPASS_POINTS[int(((heading % 360) + 22.5) // 45) % 8]


class _Live:
    """Reads the main program's globals at call time (they change as the program runs)."""

    def __init__(self, namespace):
        self._ns = namespace

    def __getattr__(self, name):
        try:
            return self._ns[name]
        except KeyError:
            raise AttributeError(name)

    def get(self, name, default=None):
        return self._ns.get(name, default)


# ---------------------------------------------------------------------------
# What to show (pure logic)
# ---------------------------------------------------------------------------
def status_icons(app, now):
    """Up to three icons for the top-right corner."""
    icons = ""
    try:
        tripwire = app.get("tripwire")
        if tripwire is not None and tripwire.snapshot()["state"] == app.get("STATE_ARMED", 1):
            icons += ICON_BELL
    except Exception:
        pass
    try:
        checkin = app.get("checkin")
        if checkin is not None and checkin.state != "IDLE":
            icons += ICON_CLOCK
    except Exception:
        pass
    try:
        mandown = app.get("mandown")
        if mandown is not None and mandown.state != "OFF":
            icons += ICON_PERSON
    except Exception:
        pass
    return icons


def alarm_lines(app, now):
    """(line1, line2) for the alarm that owns the screen, in the matrix overlay's order, or None."""
    top = app.top_safety_alert()
    if top == "MANDOWN_ALARM":
        return "!! MAN DOWN !!", "Press = I'm OK"
    if top == "OVERDUE":
        late = ""
        try:
            late = " late " + mmss(now - app.checkin.deadline)
        except Exception:
            pass
        return "!! OVERDUE !!", "Press" + late
    if top == "MANDOWN_WARN":
        return "Still? Move/press", "Alarm in " + mmss(app.mandown.warn_left(now))
    if top == "CHECKIN_DUE":
        return "CHECK IN NOW", "Press: " + mmss(app.checkin.grace_left(now)) + " left"
    tripwire = app.get("tripwire")
    if tripwire is not None and tripwire.alarm_active:
        kind = tripwire.alarm_kind or "ALARM"
        node = ""
        try:
            node = " node {}".format(tripwire.snapshot()["node"])
        except Exception:
            pass
        names = {"TRIP": "!! TRIPWIRE !!", "AUX": "!! TRIP AUX !!", "ALIGN_FAULT": "Beam misaligned",
                 "LINK_LOST": "Node link lost"}
        return names.get(kind, "!! " + kind + " !!"), ("Press = silence" if not node else node.strip() + " Press")
    port = app.alerting_module_port()
    if port is not None:
        snap = port.snapshot()
        module = snap.get("module")
        alert = app.MODULE_TYPES.get(module, {}).get("alert", "ALERT") if module else "ALERT"
        return "!! P{} {} !!".format(snap.get("port", 1), alert), module_line(app, snap) or "Press = silence"
    checkin = app.get("checkin")
    if checkin is not None and checkin.headsup_active(now):
        return "Check-in soon", mmss(checkin.remaining(now)) + " left"
    return None


def module_line(app, snap):
    module = snap.get("module")
    if not module:
        return "no module"
    value = snap.get("value")
    if value is None:
        if snap.get("do_active") is not None:
            return "{} {}".format(module, "ON" if snap.get("do_active") else "off")
        return module
    if module == "temp":
        return "{:.1f}{}C".format(value, DEGREE)
    if module == "flame":
        return "flame {:.0f}%".format(100 * value)
    if module in ("water", "rain"):
        return "wet {:.0f}%".format(100 * value)
    return "{:.2f}x clean air".format(value)


def menu_lines(app):
    """Top line: which menu and the letter; bottom line: what that letter does."""
    if app.in_time_menu:
        char, _, name = app.TIME_TOOL_ITEMS[app.time_tool_index]
        return "Time " + RIGHT_ARROW + " " + char, name
    if app.in_games_menu:
        char, _, name = app.GAME_MENU_ITEMS[app.game_menu_index]
        return "Games " + RIGHT_ARROW + " " + char, name
    char = app.menu_items[app.current_index][0]
    return "Menu " + RIGHT_ARROW + " " + char, VIEW_NAMES.get(char, "")


def view_lines(app, letter, now):
    """(title, detail) for an open view. Reads only what the view already reads."""
    title = VIEW_NAMES.get(letter, letter)
    detail = ""
    if letter == "K":
        index = app.time_tool_index
        if index == 1:
            title, detail = "Stopwatch", mmss(app.get_stopwatch_elapsed()) + (" run" if app.sw_running else "")
        elif index == 2:
            title = "Timer"
            detail = mmss(app.get_timer_remaining()) + (" run" if app.timer_running else "")
        elif index == 3:
            title = "Interval " + app.interval_phase.lower()
            detail = mmss(app.get_interval_remaining()) + (" run" if app.interval_running else "")
        else:
            title = datetime.datetime.fromtimestamp(now).strftime("%H:%M:%S")
            detail = datetime.datetime.fromtimestamp(now).strftime("%a %d %b %Y")
    elif letter == "T":
        detail = "{:.1f}{}C".format(app.get_calibrated_temp(), DEGREE)
    elif letter == "H":
        detail = "{:.0f}% RH".format(app.sense.get_humidity())
        extras = app.get("extras")
        try:
            level = extras.mould.level if extras is not None else None
            if level and level != "NONE":
                detail += "  mould?" if level == "POSSIBLE" else "  MOULD"
        except Exception:
            pass
    elif letter == "E":
        pressure = app.sense.get_pressure()
        base = app.get("baseline_pressure")
        if base and pressure > 0:
            detail = "{:+.1f} m  {:.0f}hPa".format((base - pressure) * 8.43, pressure)
        else:
            detail = "{:.0f} hPa".format(pressure)
    elif letter == "L":
        detail = app.flashlight_modes[app.flashlight_index][0]
    elif letter == "C":
        heading = app.get_tilt_compensated_heading()
        detail = "{:.0f}{} {}".format(heading, DEGREE, compass_point(heading))
    elif letter == "V":
        detail = "REC  " + RIGHT_ARROW + " stop" if app.camera_recording else ICON_UP + " photo  " + RIGHT_ARROW + " video"
    elif letter == "W":
        detail = "{} steps".format(app.step_count)
    elif letter == "D":
        accel = app.get("last_accel")
        if accel:
            ax, ay = accel[0], accel[1]
            detail = "x {:+.0f}{}  y {:+.0f}{}".format(math.degrees(math.asin(max(-1, min(1, ax)))), DEGREE,
                                                     math.degrees(math.asin(max(-1, min(1, ay)))), DEGREE)
    elif letter == "P":
        target = app.waypoint_heading
        if target is None:
            detail = ICON_UP + " = set here"
        else:
            now_h = app.get_tilt_compensated_heading()
            turn = (target - now_h + 540.0) % 360.0 - 180.0
            detail = "turn {:+.0f}{}".format(turn, DEGREE)
    elif letter == "X":
        detail = ("recording " if app.breadcrumb_recording else "off  ") + "{}".format(app.breadcrumb_samples)
    elif letter == "M":
        detail = "{} marked".format(app.marker_count)
        if app.get("last_marker_label"):
            detail = "{} last {}".format(app.marker_count, str(app.last_marker_label).split("_")[0].lower())
    elif letter == "R":
        tripwire = app.get("tripwire")
        snap = tripwire.snapshot() if tripwire is not None else None
        if snap is None or not snap.get("nodes"):
            detail = "no nodes heard"
        else:
            names = app.get("STATE_NAMES", {})
            node = snap["nodes"][0]
            detail = "{} {} {:.1f}V".format(len(snap["nodes"]), names.get(node["state"], "?").lower(),
                                            (node.get("batt_mv") or 0) / 1000.0)
    elif letter in ("S", "2"):
        port = app.get("module_port") if letter == "S" else app.get("module_port2")
        if port is None:
            detail = "port off"
        else:
            snap = port.snapshot()
            module = snap.get("module")
            if module:
                title = "P{} {}".format(snap.get("port", 1), app.MODULE_TYPES.get(module, {}).get("name", module))
            detail = module_line(app, snap)
            other = app.get("module_port2") if letter == "S" else None
            if other is not None and app.get("MODULE_SPLIT_SCREEN"):
                second = other.snapshot()
                if second.get("module"):
                    title = (title + "|" + second["module"])
                    detail = (detail[:7] + " " + module_line(app, second))
    elif letter == "Y":
        # the last 31 characters you typed (new lines shown as "/"), then a cursor
        tail = "".join("/" if ch == "\n" else ch for ch, _ in app.keyboard_text)[-31:] + "_"
        if len(tail) > LCD_COLS:
            title, detail = tail[:-LCD_COLS], tail[-LCD_COLS:]
        else:
            detail = tail
    elif letter == "N":
        voice = app.get("voice")
        state = getattr(voice, "state", "")
        detail = {"RECORDING": "recording...", "SAVING": "saving..."}.get(state, "hold " + ICON_UP + " to record")
    elif letter == "Z":
        cat = app.get("cat")
        if cat is not None:
            title = ICON_CAT + " " + cat.name.title()
            mood = {"SLEEP": "zzz...", "IDLE": "purring " + ICON_HEART, "ALERT": "ears up!", "WARY": "wary",
                    "HISS": "HISSSS!", "COLD": "cold, curled up", "NERVOUS": "nervous"}
            detail = mood.get(cat.mood, cat.mood.lower()) + " " + cat.personality[:7]
    elif letter == "I":
        checkin = app.checkin
        if checkin.state == "RUNNING":
            detail = "back in " + mmss(checkin.remaining(now))
        else:
            detail = "{} min  {}=start".format(checkin.minutes, ICON_UP)
    elif letter == "F":
        mandown = app.mandown
        if mandown.state == "OFF":
            detail = "off  {}=arm".format(ICON_UP)
        else:
            detail = "still {}/{}m".format(mmss(mandown.still_seconds(now)), mandown.still_minutes)
    elif letter == "G":
        game = app.get("active_game")
        title = (game or "games").title()
        score = app.get(str(game) + "_score")
        if score is not None:
            detail = "score {}".format(score)
    return title, detail


def screen_lines(app, now):
    """(line1, line2, alarm) for the LCD right now. alarm = an alarm owns the screen."""
    alarm = alarm_lines(app, now)
    if alarm is not None:
        return fit(alarm[0]), fit(alarm[1]), True
    icons = status_icons(app, now)
    if not app.in_sensor_view:
        title, detail = menu_lines(app)
    else:
        letter = "G" if app.active_game is not None else app.menu_items[app.current_index][0]
        try:
            title, detail = view_lines(app, letter, now)
        except Exception:
            title, detail = VIEW_NAMES.get(letter, letter), ""
    return two_sides(title, icons), fit(detail), False


# ---------------------------------------------------------------------------
# The LCD itself
# ---------------------------------------------------------------------------
class CharLcd:
    """HD44780 in 4-bit mode behind a PCF8574. Every method may raise OSError (LCD unplugged)."""

    def __init__(self, bus, address):
        self.bus = bus
        self.address = address
        self.backlight = True

    def _out(self, value):
        self.bus.write_byte(self.address, value | (PCF_BL if self.backlight else 0))

    def _nibble(self, nibble, rs):
        data = ((nibble & 0x0F) << 4) | (PCF_RS if rs else 0)
        self._out(data | PCF_EN)       # one I2C byte takes ~90 us at 100 kHz: longer than E needs
        self._out(data)

    def _byte(self, value, rs=False):
        self._nibble(value >> 4, rs)
        self._nibble(value, rs)

    def command(self, value):
        self._byte(value, rs=False)
        if value in (0x01, 0x02):      # clear / home take 1.5 ms
            time.sleep(0.002)

    def init(self):
        """The datasheet's 4-bit start-up, then: 2 lines, display on, cursor off, clear."""
        self._out(0)
        time.sleep(0.05)
        for delay in (0.005, 0.0002, 0.0002):
            self._nibble(0x03, False)
            time.sleep(delay)
        self._nibble(0x02, False)
        self.command(0x28)             # 4-bit, 2 lines, 5x8
        self.command(0x0C)             # display on, cursor off, no blink
        self.command(0x06)             # left to right, no shift
        for slot, rows in enumerate(CUSTOM_CHARS):
            self.command(0x40 | (slot << 3))
            for row in rows:
                self._byte(row, rs=True)
        self.command(0x01)

    def write_at(self, row, col, text):
        self.command(0x80 | ((0x40 if row else 0x00) + col))
        for ch in text:
            self._byte(ord(ch) & 0xFF, rs=True)

    def set_backlight(self, on):
        self.backlight = bool(on)
        self._out(0)


def find_lcd(bus, addresses=None):
    """The first address that answers a read, or None. A read is harmless on every chip in this build."""
    for address in addresses or ((LCD_ADDRESS,) if LCD_ADDRESS is not None else LCD_ADDRESSES):
        try:
            bus.read_byte(address)
            return address
        except OSError:
            continue
    return None


class LcdWorker:
    """Writes the wanted text in a background thread, only the characters that changed,
    so a slow or missing LCD never holds up the main loop."""

    def __init__(self, open_bus, log=None):
        self.open_bus = open_bus
        self.log = log or (lambda text: None)
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.wanted = (fit(""), fit(""), True)
        self.shown = None
        self.lcd = None
        self.address = None
        self.running = False
        self.thread = None
        self.next_try = 0.0
        self.last_probe = 0.0
        self.writes = 0
        self.error_logged = False

    def show(self, line1, line2, backlight):
        with self.lock:
            changed = (line1, line2, backlight) != self.wanted
            self.wanted = (line1, line2, backlight)
        if changed:
            self.wake.set()

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, name="lcd", daemon=True)
        self.thread.start()

    def stop(self, clear=True):
        self.running = False
        self.wake.set()
        if self.thread is not None:
            self.thread.join(timeout=2.0)
        if clear and self.lcd is not None:
            try:
                self.lcd.command(0x01)
                self.lcd.set_backlight(False)
            except OSError:
                pass

    def _connect(self, now):
        if now < self.next_try:
            return False
        self.next_try = now + LCD_RETRY_SECONDS
        try:
            bus = self.open_bus()
            address = find_lcd(bus)
            if address is None:
                return False
            lcd = CharLcd(bus, address)
            lcd.init()
        except Exception as exc:
            if not self.error_logged:
                self.log("lcd: {}".format(exc))
                self.error_logged = True
            return False
        self.lcd, self.address, self.shown = lcd, address, None
        self.log("lcd: found at 0x{:02X}".format(address))
        self.error_logged = False
        return True

    def step(self, now=None):
        """One pass: (re)connect if needed and bring the LCD up to date. Returns True if it is up to date."""
        now = time.time() if now is None else now
        if self.lcd is None and not self._connect(now):
            return False
        with self.lock:
            line1, line2, backlight = self.wanted
        try:
            shown = self.shown or (None, None, None)
            if shown == (line1, line2, backlight):
                if now - self.last_probe >= LCD_PROBE_SECONDS:   # nothing to write: is it still there?
                    self.last_probe = now
                    self.lcd.bus.read_byte(self.address)
                return True
            self.last_probe = now
            if shown[2] != backlight:
                self.lcd.set_backlight(backlight)
            for row, (new, old) in enumerate(((line1, shown[0]), (line2, shown[1]))):
                if old is None:
                    self.lcd.write_at(row, 0, new)
                    self.writes += 1
                    continue
                col = 0
                while col < LCD_COLS:            # rewrite only the runs of characters that changed
                    if new[col] == old[col]:
                        col += 1
                        continue
                    end = col
                    while end < LCD_COLS and new[end] != old[end]:
                        end += 1
                    self.lcd.write_at(row, col, new[col:end])
                    self.writes += 1
                    col = end
            self.shown = (line1, line2, backlight)
            return True
        except OSError as exc:
            self.log("lcd: lost ({}), looking again every {:.0f} s".format(exc, LCD_RETRY_SECONDS))
            self.lcd = None
            self.next_try = now + LCD_RETRY_SECONDS
            return False

    def _run(self):
        while self.running:
            self.wake.wait(LCD_RETRY_SECONDS if self.lcd is None else LCD_PROBE_SECONDS)
            self.wake.clear()
            if not self.running:
                break
            try:
                self.step()
            except Exception as exc:     # never let the thread die
                self.log("lcd worker: {}".format(exc))
                self.lcd = None


def _open_smbus():
    try:
        from smbus2 import SMBus
    except ImportError:
        from smbus import SMBus
    return SMBus(LCD_BUS)


class SecondScreen:
    """Glue to the main program. update() catches its own errors: an LCD problem must never stop
    the safety code."""

    def __init__(self, namespace, open_bus=None, start=True):
        self.app = _Live(namespace)
        self.worker = LcdWorker(open_bus or _open_smbus, log=self._log)
        self.last_update = -1e9
        self.last_lines = None
        if start and LCD_ENABLED:
            self.worker.start()

    def _log(self, text):
        try:
            self.app.log_error(text)
        except Exception:
            pass

    def update(self, now=None):
        now = time.time() if now is None else now
        if not LCD_ENABLED or now - self.last_update < LCD_REFRESH_SECONDS:
            return
        self.last_update = now
        try:
            line1, line2, alarm = screen_lines(self.app, now)
            if alarm:
                backlight = (not LCD_ALARM_BLINK) or int(now * 2) % 2 == 0
            elif LCD_BACKLIGHT_WITH_MATRIX and self.app.get("screen_asleep"):
                backlight = False
            else:
                backlight = True
            self.last_lines = (line1, line2, backlight)
            self.worker.show(line1, line2, backlight)
        except Exception as exc:
            self._log("lcd text: {}".format(exc))

    def goodbye(self):
        """Safe shutdown: leave a message (backlight off) instead of a frozen view."""
        try:
            self.worker.show(fit("Shutting down"), fit("wait 20 s " + ICON_PAW), False)
            self.worker.stop(clear=False)
            if self.worker.lcd is not None:
                self.worker.step()
        except Exception:
            pass

    def stop(self):
        try:
            self.worker.stop()
        except Exception:
            pass
