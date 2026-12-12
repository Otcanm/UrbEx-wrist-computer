# Mould warning, auto-rotate and wrist gestures (add-on to v10.6)

Three features in their own file, `urbex_env_motion.py`. Copy it into the same folder as
`urbex_wrist_computer_v10_6.py`. If the file is missing, the program logs
`urbex_env_motion.py not loaded` once and runs exactly as before.

No new hardware: everything uses the Sense HAT's humidity sensor and accelerometer, and the
haptic motor if you have one. All settings are at the top of `urbex_env_motion.py`.

## The safety rule still holds

Man-down and check-in alarms own the screen and the first press, as in v10.4.

- Gestures are **off** while any alarm or alert is on: man-down (pre-alarm and alarm), check-in
  (heads-up, due and overdue), tripwire, sensor module, and SOS. They stay off for
  `GESTURE_AFTER_ALARM_SECONDS` (10 s) after the alarm clears, so the shake you give while
  silencing an alarm cannot also do something else.
- A gesture never presses, acknowledges or silences an alarm. A shake stops only non-alarm
  sounds (a voice note playing). Alarm beeps through the speaker are never stopped by a shake.
- If checking for alarms ever fails, the add-on assumes an alarm is on and does nothing.
- One thing to know: shaking your wrist is movement, so the man-down monitor sees it as you
  moving (that was already true before this add-on). A very hard shake (over 2.5 g) can also
  look like a jolt to man-down, which then expects you to keep moving. That errs toward an
  alarm, never away from one.

## Mould warning (H view)

The Sense HAT samples humidity every 30 s. If every reading over the last 20 minutes is high
**and** steady (within 6 % RH, temperature within 2 °C), the air is still and damp, like a
closed room.

| Level | When | What you get |
|---|---|---|
| Possible | every reading at or above 70 % RH | amber 2×2 block, top right of the H view |
| Likely | every reading at or above 80 % RH | blinking green block, one long double buzz (haptic only, no speaker), a `MOULD_RISK` marker in `markers.csv` |

It drops a level once the 20-minute average falls 5 % below it. If you walk in and out, or the
reading swings, it never triggers.

The HAT's humidity sensor sits on a warm board, so it reads low. With `MOULD_CORRECT_RH = True`
the add-on corrects it using the sensor's own temperature and the calibrated room temperature
(`TEMP_CAL_FACTOR`). If the warning comes on too easily or not at all, check the temperature
calibration first, or set `MOULD_CORRECT_RH = False`.

This is a hint that the room can grow mould, not a test for mould. Damp, closed rooms with
visible growth are a reason to wear a P2/P3 (N95/P100) respirator and limit your time there.

## Auto-rotate

When you tilt the screen to read it (a lean of about 27° or more, held for 1 s), the picture
turns so its bottom edge is the low edge. By default it only flips 180° (`AUTO_ROTATE_ANGLES =
(0, 180)`), which covers reading the bracer from the other side or wearing it on the other arm.
Add 90 and 270 to the tuple to allow sideways turns too.

- Laid flat, it keeps whatever it last chose.
- The joystick turns with the picture: on a flipped screen, pushing towards the top of the
  letter still means UP.
- The navigation view (B), compass (C), level (D), waypoint (P), camera (V) and games (G) always use your mounted
  `DISPLAY_ROTATION`, because they read tilt or heading against the board.

**Check on the real wrist once:** open the H view and tip the screen so you read it from the
other side. If the picture turns upside down instead of upright, set
`AUTO_ROTATE_FLIP_SENSE = True`. (The direction is taken from the Marble Maze's tilt sense,
which was not tested against a real board here.)

## Wrist gestures

| Gesture | How | Does |
|---|---|---|
| Flick | Look at the screen (face up, ½ s), roll your wrist over past ~75° and back within 0.9 s | drops a `POINT_OF_INTEREST` marker (same as UP in the M view), with a short double buzz and a magenta flash |
| Shake | Shake side to side fast: 5 swings in 1.2 s | stops a voice note that is playing |

Gestures are off in the level view and while a game is open. There are 1.5 s between two
gestures. A slow turn, a wobble, a single bump, walking with the arm hanging, or a slow
sway do nothing. To turn gestures off, set `GESTURES_ENABLED = False`.

## Tests (no hardware)

```
python3 tests/test_env_motion.py urbex_wrist_computer_v10_6.py    # 83 checks
python3 tests/smoke_env_motion.py urbex_wrist_computer_v10_6.py   # main loop, about 15 s
```

`test_env_motion.py` covers the humidity correction, each mould level and its hysteresis,
unsteady and drifting rooms, rotation hold times and locked views, the joystick maps, flick and
shake with their false-trigger cases, every safety alarm blocking gestures (and the 10 s after),
shake never stopping an alarm beep, and errors staying inside the add-on. The smoke run tilts
the fake wrist, checks the screen flips and the joystick follows, and flicks for a marker.
All earlier v10.6 tests still pass, with and without the add-on file present.
