"""Mould warning, auto-rotate and wrist gestures for the Urbex Wrist Computer (add-on to v10.6).

Lives in its own file so the main program only needs a few hooks. Copy it next to
urbex_wrist_computer_v10_6.py; if it is missing, the program runs exactly as before.

  * MouldWatch      - humidity that stays high and steady (a closed, damp room) flags likely mould.
  * AutoRotate      - flips the LED matrix (and the joystick directions) to stay upright on the arm.
  * GestureDetector - wrist flick = drop a marker; shake = silence a playing sound (voice note).

Hard rule kept from v10.4: safety alarms (man-down, check-in) own the screen and the first press.
Nothing here presses, acknowledges or silences any alarm. Gestures are ignored while any alarm or
alert is on (and for a while after), and a shake never stops an alarm beep, only non-alarm sounds.

The three classes are pure logic (no Sense HAT access) so the tests can drive them with numbers.
Extras is the glue: it reads the main program's live globals through a namespace.
"""
import math
import time

# ---------------------------------------------------------------------------
# Settings. Change them here, or from the main program: urbex_env_motion.MOULD_ENABLED = False
# ---------------------------------------------------------------------------
MOULD_ENABLED = True
MOULD_SAMPLE_SECONDS = 30.0        # One humidity reading this often
MOULD_WINDOW_MINUTES = 20          # Readings must stay high and steady this long
MOULD_POSSIBLE_RH = 70.0           # Every reading in the window at or above this = "possible" (mould can grow)
MOULD_LIKELY_RH = 80.0             # ... at or above this = "likely" (buzz + MOULD_RISK marker)
MOULD_STEADY_RH_SPREAD = 6.0       # Highest minus lowest RH in the window must be at most this (still air)
MOULD_STEADY_TEMP_SPREAD = 2.0     # ... and the temperature must hold within this many degrees C
MOULD_CLEAR_MARGIN = 5.0           # The window average must fall this far below a level to drop it
MOULD_CORRECT_RH = True            # Correct the HAT's RH for board heat using the calibrated temperature
MOULD_MARKER = "MOULD_RISK"

AUTO_ROTATE_ENABLED = True
AUTO_ROTATE_ANGLES = (0, 180)      # Turns allowed on top of DISPLAY_ROTATION. Add 90, 270 for sideways too
AUTO_ROTATE_MIN_TILT_G = 0.45      # The screen must lean at least this much (about 27 deg) to decide
AUTO_ROTATE_HOLD_SECONDS = 1.0     # ... and hold that lean this long before the screen turns
AUTO_ROTATE_FLIP_SENSE = False     # Set True if the screen turns upside down instead of upright
AUTO_ROTATE_LOCK_VIEWS = "BCDPGV"  # Views that read tilt or heading stay at DISPLAY_ROTATION

GESTURES_ENABLED = True
GESTURE_OFF_VIEWS = "DG"           # No gestures in the level view or while a game is open
GESTURE_AFTER_ALARM_SECONDS = 10.0 # Gestures stay off this long after any alarm or alert clears
GESTURE_COOLDOWN_SECONDS = 1.5     # Gap between two gestures
FLICK_FACE_UP_Z = 0.75             # Screen face up: z at least this ...
FLICK_READY_SECONDS = 0.4          # ... for this long (you are looking at it) before a flick counts
FLICK_AWAY_Z = 0.25                # Roll the wrist until z drops below this (about 75 deg) ...
FLICK_MAX_SECONDS = 0.9            # ... and back to face up within this long
FLICK_MARKER = "POINT_OF_INTEREST"
SHAKE_AXIS_G = 0.9                 # A swing this far from the resting reading on one axis ...
SHAKE_SWINGS = 5                   # ... alternating direction this many times ...
SHAKE_WINDOW_SECONDS = 1.2         # ... within this long = a shake

# Joystick: the stick does not turn with set_rotation, so a press is mapped to the direction
# it now points on the turned picture (worked out from the sense_hat library's rotation maps).
STICK_MAPS = {
    0: {},
    90: {"right": "up", "down": "right", "left": "down", "up": "left"},
    180: {"up": "down", "down": "up", "left": "right", "right": "left"},
    270: {"left": "up", "up": "right", "right": "down", "down": "left"},
}


def saturation_vapour_hpa(temp_c):
    """Magnus formula, over water."""
    return 6.112 * math.exp(17.62 * temp_c / (243.12 + temp_c))


def corrected_rh(rh_sensor, sensor_temp_c, ambient_temp_c):
    """The HAT's humidity sensor sits on a warm board, so it reads low. Same water vapour,
    cooler air: RH_ambient = RH_sensor * es(T_sensor) / es(T_ambient). Clamped to 0..100."""
    if sensor_temp_c is None or ambient_temp_c is None:
        return max(0.0, min(100.0, rh_sensor))
    value = rh_sensor * saturation_vapour_hpa(sensor_temp_c) / saturation_vapour_hpa(ambient_temp_c)
    return max(0.0, min(100.0, value))


class MouldWatch:
    NONE, POSSIBLE, LIKELY = "NONE", "POSSIBLE", "LIKELY"
    RANK = {NONE: 0, POSSIBLE: 1, LIKELY: 2}

    def __init__(self):
        self.samples = []             # (time, rh, temp)
        self.level = self.NONE
        self.last_sample = None

    def due(self, now):
        return self.last_sample is None or now - self.last_sample >= MOULD_SAMPLE_SECONDS

    def add(self, now, rh, temp_c):
        """One reading. Returns the new level if it went UP this time (for the buzz), else None."""
        self.last_sample = now
        if rh is None or not (0.0 <= rh <= 100.0):
            return None
        window = MOULD_WINDOW_MINUTES * 60.0
        self.samples.append((now, rh, temp_c))
        self.samples = [s for s in self.samples if now - s[0] <= window + MOULD_SAMPLE_SECONDS]
        old = self.level
        self.level = self._judge(now, window)
        if self.RANK[self.level] > self.RANK[old]:
            return self.level
        return None

    def _judge(self, now, window):
        if not self.samples or now - self.samples[0][0] < window:
            return self.NONE if self.level == self.NONE else self._hold()
        inside = [s for s in self.samples if now - s[0] <= window]
        rhs = [s[1] for s in inside]
        temps = [s[2] for s in inside if s[2] is not None]
        steady = (max(rhs) - min(rhs) <= MOULD_STEADY_RH_SPREAD
                  and (not temps or max(temps) - min(temps) <= MOULD_STEADY_TEMP_SPREAD))
        low, mean = min(rhs), sum(rhs) / len(rhs)
        new = self.NONE
        if steady and low >= MOULD_LIKELY_RH:
            new = self.LIKELY
        elif steady and low >= MOULD_POSSIBLE_RH:
            new = self.POSSIBLE
        # Hysteresis: keep a level while the average stays within the margin of it
        if self.RANK[new] < self.RANK[self.level]:
            keep = MOULD_LIKELY_RH if self.level == self.LIKELY else MOULD_POSSIBLE_RH
            if mean > keep - MOULD_CLEAR_MARGIN:
                return self.level
            if self.level == self.LIKELY and mean > MOULD_POSSIBLE_RH - MOULD_CLEAR_MARGIN:
                return max(new, self.POSSIBLE, key=self.RANK.get)
        return new

    def _hold(self):
        # Window not yet full again (gap in readings): keep what we had, using the latest reading
        latest = self.samples[-1][1]
        if self.level == self.LIKELY and latest > MOULD_LIKELY_RH - MOULD_CLEAR_MARGIN:
            return self.LIKELY
        if latest > MOULD_POSSIBLE_RH - MOULD_CLEAR_MARGIN:
            return self.POSSIBLE if self.level != self.NONE else self.NONE
        return self.NONE


class AutoRotate:
    def __init__(self):
        self.rel = 0                  # Turn on top of DISPLAY_ROTATION
        self._candidate = None
        self._since = 0.0

    def desired(self, accel):
        """The allowed turn that puts the picture's bottom edge lowest, or None if the screen is flat.
        Axis sense from the Marble Maze: +x = the right edge is low, +y = the bottom edge is low."""
        if accel is None:
            return None
        ax, ay = accel[0], accel[1]
        if AUTO_ROTATE_FLIP_SENSE:
            ax, ay = -ax, -ay
        if math.hypot(ax, ay) < AUTO_ROTATE_MIN_TILT_G:
            return None
        # Which edge of the unturned picture is lowest, and the turn that makes it the bottom
        low_edge = {0: ay, 180: -ay, 270: ax, 90: -ax}
        allowed = [r for r in AUTO_ROTATE_ANGLES if r in low_edge]
        if not allowed:
            return None
        best = max(allowed, key=lambda r: low_edge[r])
        return best if low_edge[best] >= AUTO_ROTATE_MIN_TILT_G * 0.7 else None

    def update(self, now, accel, locked=False):
        """Returns the turn to use now (0/90/180/270 on top of DISPLAY_ROTATION)."""
        if locked or not AUTO_ROTATE_ENABLED:
            self.rel, self._candidate = 0, None
            return self.rel
        want = self.desired(accel)
        if want is None or want == self.rel:
            self._candidate = None
            return self.rel
        if want != self._candidate:
            self._candidate, self._since = want, now
        elif now - self._since >= AUTO_ROTATE_HOLD_SECONDS:
            self.rel, self._candidate = want, None
        return self.rel

    def map_direction(self, direction):
        return STICK_MAPS.get(self.rel, {}).get(direction, direction)


class GestureDetector:
    FLICK, SHAKE = "FLICK", "SHAKE"

    def __init__(self):
        self.reset()

    def reset(self):
        self._face_up_since = None
        self._left_at = None          # when a ready face-up screen rolled away
        self._went_away = False
        self._rest = None             # slow average of the accelerometer (the resting pose)
        self._swings = []             # (time, axis, sign)
        self._last_gesture = -1e9

    def update(self, now, accel):
        """One accelerometer sample (x, y, z in g). Returns FLICK, SHAKE or None."""
        if accel is None:
            return None
        ax, ay, az = accel
        found = self._shake(now, (ax, ay, az)) or self._flick(now, az)
        if found and now - self._last_gesture < GESTURE_COOLDOWN_SECONDS:
            return None
        if found:
            self._last_gesture = now
            self._swings, self._left_at, self._went_away = [], None, False
            self._face_up_since = now if az >= FLICK_FACE_UP_Z else None
        return found

    def _flick(self, now, az):
        if self._left_at is not None:
            if now - self._left_at > FLICK_MAX_SECONDS:
                self._left_at, self._went_away = None, False
            else:
                if az < FLICK_AWAY_Z:
                    self._went_away = True
                elif az >= FLICK_FACE_UP_Z and self._went_away:
                    self._left_at, self._went_away = None, False
                    return self.FLICK
                return None
        if az >= FLICK_FACE_UP_Z:
            if self._face_up_since is None:
                self._face_up_since = now
            return None
        ready = self._face_up_since is not None and now - self._face_up_since >= FLICK_READY_SECONDS
        self._face_up_since = None
        if ready:
            self._left_at = now
            self._went_away = az < FLICK_AWAY_Z
        return None

    def _shake(self, now, a):
        if self._rest is None:
            self._rest = list(a)
            return None
        found = None
        best_axis, best_dev = None, 0.0
        for i in range(3):
            dev = a[i] - self._rest[i]
            if abs(dev) > abs(best_dev):
                best_axis, best_dev = i, dev
        if abs(best_dev) >= SHAKE_AXIS_G:
            sign = 1 if best_dev > 0 else -1
            if not self._swings or self._swings[-1][2] != sign:
                self._swings.append((now, best_axis, sign))
        self._swings = [s for s in self._swings if now - s[0] <= SHAKE_WINDOW_SECONDS]
        if len(self._swings) >= SHAKE_SWINGS:
            found = self.SHAKE
        # The resting pose follows slowly, so a shake does not drag it along
        for i in range(3):
            self._rest[i] += (a[i] - self._rest[i]) * (0.02 if abs(best_dev) >= SHAKE_AXIS_G else 0.15)
        return found


class _Live:
    """Reads the main program's globals at call time (they change as the program runs)."""

    def __init__(self, namespace):
        self._ns = namespace

    def __getattr__(self, name):
        try:
            return self._ns[name]
        except KeyError:
            raise AttributeError(name)


class Extras:
    """Glue to the main program. Every public method catches its own errors: an add-on problem
    must never stop the safety code."""

    MOULD_COLOURS = {MouldWatch.POSSIBLE: (170, 120, 0), MouldWatch.LIKELY: (120, 200, 0)}

    def __init__(self, namespace):
        self.app = _Live(namespace)
        self.mould = MouldWatch()
        self.rotate = AutoRotate()
        self.gestures = GestureDetector()
        self.applied_rotation = None
        self.alarm_clear_at = -1e9
        self.last_gesture = None      # (time, kind, what it did), for the tests and the log

    # ---- helpers on the main program ----
    def _log(self, text):
        try:
            self.app.log_error(text)
        except Exception:
            pass

    def alarm_on(self, now):
        """Any alarm or alert that owns the screen or the first press. Errors count as 'on'."""
        app = self.app
        try:
            if app.top_safety_alert() is not None:
                return True
            checkin = app.checkin
            if checkin is not None and checkin.headsup_active(now):
                return True
            tripwire = app.tripwire
            if tripwire is not None and tripwire.alarm_active:
                return True
            for module_port in (app.module_port, getattr(app, "module_port2", None)):
                if module_port is not None and module_port.alert_active:
                    return True
            return bool(app.sos_active)
        except Exception:
            return True

    def current_view(self):
        """Menu letter of the open view, or None at the menus."""
        app = self.app
        try:
            if not app.in_sensor_view:
                return None
            if app.active_game is not None:
                return "G"
            return app.menu_items[app.current_index][0]
        except Exception:
            return None

    # ---- once per main-loop pass ----
    def update(self, now=None):
        now = time.time() if now is None else now
        try:
            accel = self.app.last_accel
        except Exception:
            accel = None
        for name, step in (("mould", lambda: self._update_mould(now)),
                           ("rotate", lambda: self._update_rotation(now, accel)),
                           ("gesture", lambda: self._update_gestures(now, accel))):
            try:
                step()
            except Exception as exc:
                self._log("extras {}: {}".format(name, exc))

    def _update_mould(self, now):
        if not MOULD_ENABLED or not self.mould.due(now):
            return
        sense = self.app.sense
        rh = sense.get_humidity()
        ambient = self.app.get_calibrated_temp()
        if MOULD_CORRECT_RH:
            try:
                sensor_temp = sense.get_temperature_from_humidity()
            except Exception:
                sensor_temp = None
            rh = corrected_rh(rh, sensor_temp, ambient)
        raised = self.mould.add(now, rh, ambient)
        if raised == MouldWatch.LIKELY:
            self.app.write_exploration_marker(MOULD_MARKER)
            self.app.alert_pattern(((0.3, 0.2), (0.3, 0.0)))      # haptic only: a notice, not an alarm

    def _update_rotation(self, now, accel):
        view = self.current_view()
        locked = view is not None and view in AUTO_ROTATE_LOCK_VIEWS
        rel = self.rotate.update(now, accel, locked=locked)
        rotation = (self.app.DISPLAY_ROTATION + rel) % 360
        if rotation != self.applied_rotation:
            self.app.sense.set_rotation(rotation)
            self.applied_rotation = rotation

    def _update_gestures(self, now, accel):
        if not GESTURES_ENABLED:
            return
        if self.alarm_on(now):
            self.alarm_clear_at = now
            self.gestures.reset()
            return
        view = self.current_view()
        if now - self.alarm_clear_at < GESTURE_AFTER_ALARM_SECONDS or (view and view in GESTURE_OFF_VIEWS):
            self.gestures.reset()
            return
        kind = self.gestures.update(now, accel)
        if kind == GestureDetector.FLICK:
            self.app.write_exploration_marker(FLICK_MARKER)
            self.app.alert_pattern(((0.06, 0.06), (0.06, 0.0)))
            self._flash((255, 0, 255))
            self.last_gesture = (now, kind, "marker")
        elif kind == GestureDetector.SHAKE:
            did = self._silence(now)
            self.last_gesture = (now, kind, did)

    def _silence(self, now):
        """Stops a playing non-alarm sound. Alarm beeps (kind 'tone') are never stopped here."""
        audio = self.app.audio_out
        if audio is None or not audio.playing() or audio.playing("tone"):
            return "nothing"
        audio.stop()
        self.app.alert_pattern(((0.05, 0.0),))
        return "silenced"

    def _flash(self, colour):
        try:
            if not self.app.screen_asleep:
                self.app.flash_confirm(colour)
        except Exception:
            pass

    # ---- hooks for the joystick and the H view ----
    def remap(self, events):
        """Joystick events, with directions turned to match the picture."""
        if self.rotate.rel == 0:
            return events
        out = []
        for event in events:
            try:
                mapped = self.rotate.map_direction(event.direction)
                if mapped != event.direction:
                    event = event._replace(direction=mapped) if hasattr(event, "_replace") \
                        else _Event(event, mapped)
            except Exception as exc:
                self._log("extras remap: {}".format(exc))
            out.append(event)
        return out

    def decorate_humidity(self, pixels):
        """H view: a 2 x 2 block top right while mould is possible (amber) or likely (green, blinking)."""
        try:
            colour = self.MOULD_COLOURS.get(self.mould.level)
            if colour is None:
                return pixels
            if self.mould.level == MouldWatch.LIKELY and int(time.time() * 2) % 2:
                colour = (0, 0, 0)
            for i in (6, 7, 14, 15):
                pixels[i] = colour
        except Exception as exc:
            self._log("extras humidity: {}".format(exc))
        return pixels


class _Event:
    """Stand-in for a joystick event whose direction was turned."""

    def __init__(self, event, direction):
        self.direction = direction
        self.action = event.action
        self.timestamp = getattr(event, "timestamp", None)
