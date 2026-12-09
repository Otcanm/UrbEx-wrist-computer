# Urbex Wrist Computer v5 — setup notes

**Current program:** `urbex_wrist_computer_v5.py`  
**Operating system:** Raspberry Pi OS **Trixie** (not Bookworm)  
**Main hardware target:** Raspberry Pi 5 with Sense HAT; optional TTP223B touch pad, nRF24L01 radio/ESP32 tripwire node, camera, haptic motor, and active buzzer.

These notes describe the supplied v5 Python program. The ESP32 wiring and behaviour notes below are carried forward from the earlier setup document; the ESP32 sketch itself was not included with the v5 Python file, so verify that its firmware matches the radio protocol before relying on it.

## 1. Install and run on Raspberry Pi OS Trixie

1. Enable SPI if you are using the nRF24L01: `sudo raspi-config` → **Interface Options** → **SPI**.
2. Install the system packages needed by the hardware and camera support. On Trixie, use the Raspberry Pi OS/Debian package manager for system-managed libraries rather than trying to replace them with `pip` packages:

```bash
sudo apt update
sudo apt install python3-venv python3-sense-hat python3-gpiozero python3-picamera2 python3-numpy
```

3. Create a virtual environment that can see the system-installed Sense HAT, GPIO Zero, and Picamera2 packages, then install the radio driver:

```bash
python3 -m venv --system-site-packages ~/urbexenv
~/urbexenv/bin/pip install pyrf24
```

4. Put `urbex_wrist_computer_v5.py` in your working directory and run:

```bash
~/urbexenv/bin/python urbex_wrist_computer_v5.py
```

The script imports `sense_hat` at startup, so the Sense HAT package and hardware must be available. The camera is imported lazily and can fail without preventing the other modes from starting. The radio, touch pad, haptic motor, and buzzer are optional/configurable; failures are written to the error log where possible. Confirm package names and availability for your exact Trixie image if `apt` reports that a package cannot be found.

## 2. Hardware configuration in v5

Edit the constants near the top of `urbex_wrist_computer_v5.py`:

| Constant | Default | Purpose |
|---|---:|---|
| `TOUCH_PIN` | `17` | TTP223B touch-pad output, BCM GPIO numbering; set to `None` to disable |
| `HAPTIC_PIN` | `None` | Optional vibration motor control; set a BCM GPIO number to enable |
| `BUZZER_PIN` | `None` | Optional **active buzzer** on/off output; set a BCM GPIO number to enable |
| `RADIO_ENABLED` | `True` | Enables the nRF24L01 link |
| `RADIO_CE_PIN` | `25` | nRF24L01 CE pin, BCM numbering |
| `RADIO_CSN` | `0` | SPI CE0 (`/dev/spidev0.0`) |
| `RADIO_CHANNEL` | `108` | Must match the ESP32 node |
| `RADIO_ADDRESS` | `b"URBX1"` | Must match the ESP32 node |
| `TRIPWIRE_NETWORK_KEY` | `0x5A` | CRC seed/key; **not encryption** |
| `TRIPWIRE_LINK_TIMEOUT` | `15.0` | Seconds without packets before link-lost handling |
| `TRIPWIRE_LOW_BATT_MV` | `3500` | Low-battery warning threshold for the node |
| `TEMP_CAL_FACTOR` | `1.9` | Sense HAT temperature correction factor; compare against a thermometer |
| `MAG_DECLINATION_DEG` | `0.0` | Local magnetic declination; east is positive |
| `DATA_DIR` | `~/urbex_data` | Root folder for logs, calibration, photos, and videos |

**Important:** v5 does **not** contain rotary-encoder support. It uses the Sense HAT joystick for navigation. The optional `BUZZER_PIN` drives an on/off active buzzer through GPIO Zero; it is not a general-purpose audio speaker/music system. Both `HAPTIC_PIN` and `BUZZER_PIN` default to disabled (`None`).

## 3. Raspberry Pi wiring

All GPIO numbers in the program are **BCM** numbers. Check the Sense HAT and Pi 5 pinout before connecting anything.

| Part | Signal | Raspberry Pi connection |
|---|---|---|
| nRF24L01 | CE | GPIO25 (`RADIO_CE_PIN`) |
| nRF24L01 | CSN | GPIO8 / SPI0 CE0 (`RADIO_CSN = 0`) |
| nRF24L01 | SCK / MOSI / MISO | GPIO11 / GPIO10 / GPIO9 (SPI0) |
| nRF24L01 | VCC / GND | Follow the module/adapter-board voltage requirements; see power note below |
| TTP223B | VCC / GND / I/O | 3V3 / GND / GPIO17 (`TOUCH_PIN`) |
| Haptic motor (optional) | switched supply | Configured `HAPTIC_PIN` through a suitable transistor/MOSFET driver and flyback protection where applicable |
| Active buzzer (optional) | switched supply | Configured `BUZZER_PIN` through a suitable driver if required by the buzzer current |
| CSI camera (optional) | camera ribbon | Raspberry Pi CSI camera connector; use the correct ribbon orientation |

**Never drive a motor or a high-current buzzer directly from a GPIO.** Use a suitable transistor/MOSFET driver and a separate supply as required. Share ground with the Pi.

**nRF24 power:** PA/LNA radio modules can draw substantial current during transmission. Use a suitable regulated supply/adapter for the specific module, add local decoupling (for example, a 10–100 µF capacitor across its supply near the module), and keep logic signals at 3.3 V. Do not assume every adapter board accepts 5 V; check its markings and documentation. Brown-outs can look like radio initialization failures or packet loss.

**TTP223B:** v5 configures GPIO Zero `Button` with `pull_up=False`, so it expects an active-high output. The touch handling assumes momentary behaviour. Avoid touching the pad while it powers up/calibrates.

## 4. ESP32 tripwire node (carried forward; verify against its firmware)

The Pi v5 radio protocol expects an ESP32 node that sends status packets and receives commands in nRF24 ACK payloads. The earlier notes specify this ESP32 wiring:

| Part | Signal | ESP32 GPIO |
|---|---|---:|
| Shared SPI | SCK / MISO / MOSI | 18 / 19 / 23 |
| nRF24L01 | CE / CSN | 16 / 17 |
| RC522 RFID | SDA/SS / RST | 5 / 27 |
| Laser module switch | control through NPN/MOSFET | 25 |
| Beam receiver | analog output | 34 (ADC1, input-only) |
| Battery divider | midpoint | 35 |
| Auxiliary analog module | analog output | 32; never exceed 3.3 V at the ESP32 input |
| Status LED / siren | control | 2 / 26 |

The prior hardware notes describe the beam receiver as HIGH when the beam is present and recommend a photodiode/laser receiver in a short black tube rather than a slow LDR. Confirm the actual sensor polarity, voltage levels, divider values, and firmware thresholds before powering the node. If using an MQ-type module, its output may exceed 3.3 V and needs appropriate level reduction. Hobby gas sensors are **not** suitable for confined-space safety; use a certified multi-gas monitor.

The Pi's radio settings (`RADIO_CHANNEL`, `RADIO_ADDRESS`, data rate, and CRC settings) must agree with the ESP32 firmware. The Pi packet parser expects a 13-byte packet with magic byte `0xA7`; the Pi sends 4-byte commands. The CRC check is an error check, not cryptographic authentication.

## 5. Complete feature and menu list in v5

The main menu uses the Sense HAT joystick to move through these 16 modes. The letter shown is the menu shortcut displayed on the LED matrix.

| Letter | Feature | What it does |
|---|---|---|
| **K** | Time tools | Opens a submenu containing clock, stopwatch, countdown timer, and interval timer |
| **T** | Temperature | Displays the calibrated Sense HAT temperature |
| **H** | Humidity | Displays relative humidity as an LED bar |
| **E** | Elevation | Estimates relative elevation change from pressure; entering the view resets the pressure baseline |
| **L** | Flashlight | Full-matrix light with Red Night-Vision, Low Red Stealth, and Full White modes |
| **Q** | Colour test | Tests the named colour palette in steps, brightness ramp, or fade/sweep mode |
| **C** | Compass | Tilt-compensated heading display; UP starts 20-second magnetometer calibration |
| **V** | Camera | Live low-resolution LED preview; captures photos and records video when a compatible camera is available |
| **W** | Pedometer | Counts wrist-motion steps and displays progress; DOWN resets the count |
| **D** | Digital level | Uses the accelerometer to show wrist/device tilt and a level indication |
| **P** | Waypoint | UP stores the current compass heading; DOWN clears it; display points toward the stored heading |
| **X** | Breadcrumbs | UP toggles breadcrumb recording; DOWN stops it; logs heading and cumulative step count |
| **M** | Exploration markers | UP records point of interest, RIGHT caution, LEFT discovery, DOWN general note |
| **R** | Tripwire remote/status | Displays ESP32 node state/link/battery; UP arm, DOWN disarm, LEFT acknowledge/silence, RIGHT identify |
| **A** | Environmental threshold alert | Warns when configured temperature or humidity thresholds are exceeded; advisory only, not a safety monitor |
| **G** | Games | Opens Snake and Marble Maze |

### K — Time tools submenu

| Tool | Controls / behaviour |
|---|---|
| Clock | Displays local system time in the LED matrix's BCD-style layout |
| Stopwatch | UP starts/pauses; DOWN resets |
| Countdown timer | Starts with a 5-minute preset. UP starts/pauses; DOWN resets; LEFT/RIGHT adjust by one minute while stopped (1–99 minutes) |
| Interval timer | Alternates WORK and REST phases; defaults to 25 minutes work and 5 minutes rest. UP starts/pauses; DOWN resets to WORK; LEFT/RIGHT adjust work duration while stopped |

### G — Games submenu

- **Snake:** joystick steers the snake; eating food increases the score. Wall/body collision ends the game. UP restarts after game over. The best score is stored in `snake_high_score.txt`.
- **Marble Maze:** tilt the Sense HAT to move the marble through walls/holes to the goal. Falling into a hole returns the marble to the start. There are 15 built-in levels; after a win, UP advances to the next level and wraps to level 1 after the final level.

### Q — Colour test controls

- RIGHT cycles through `steps`, `ramp`, and `sweep` modes.
- In `steps`, UP/DOWN change the animation speed; LEFT restarts the pass.
- In `ramp` or `sweep`, UP/DOWN select the named colour; LEFT scrolls its name.

### V — Camera controls

- UP captures a JPEG photo.
- RIGHT starts/stops video recording.
- DOWN stops an active recording.
- The LED matrix shows a coarse 8×8 live colour preview. Video is written as MP4 when the FFmpeg output is available, otherwise raw H.264. Camera support requires compatible camera hardware and the Trixie Picamera2/libcamera stack.

## 6. Joystick navigation and global controls

- In the main menu, RIGHT/DOWN move forward and LEFT/UP move backward through the menu.
- Press the joystick centre briefly to enter the selected mode. Press centre briefly again to return to the menu.
- In the Time Tools or Games submenu, directions move the selection; centre enters the selected item or chooses Back.
- Hold the joystick centre for about **3 seconds** to initiate shutdown. A hold shorter than 2.5 seconds is treated as a normal centre press when released.
- The screen automatically sleeps after 30 seconds of inactivity. A joystick press wakes it. Raise-to-wake also triggers when the device transitions into the face-up pose.
- During an active tripwire alarm, the first joystick press is consumed to acknowledge/silence the alarm rather than operate the menu.
- Full-screen overlays take priority in this order: tripwire alarm, SOS, then torch.

## 7. Touch pad gestures (optional TTP223B)

| Gesture | Action |
|---|---|
| Tap | Writes a `TOUCH_MARKER` exploration marker and gives a short confirmation pulse |
| Double tap | Toggles the torch overlay using the selected flashlight colour |
| Triple tap | Starts the SOS strobe; another touch gesture stops it |
| Hold for 1.2 seconds | Toggles tripwire arm/disarm when the radio is available |
| Any gesture during an active tripwire alarm | Acknowledges/silences the alarm; a trip event also requests node re-arm |
| Touch while screen sleeps | Wakes the screen only; that touch is consumed |

The touch pad uses active-high GPIO input on `TOUCH_PIN`. If it is not connected, the rest of the program can still run.

## 8. Tripwire behaviour and alerts

The Pi listens for ESP32 node packets in a background thread. Commands are placed in the ACK payload for the node's next packet, allowing the Pi to remain in receive mode.

- **Node states:** DISARMED, ARMING, ARMED, TRIPPED, and FAULT.
- **Events:** trip, alignment fault, auxiliary alert, RFID denied, low battery, link lost, and link restored/state changes.
- **Link lost:** after 15 seconds without a received packet, the link is marked lost. An armed/non-disarmed node raises a wrist alarm.
- **Low battery:** warning threshold is 3500 mV by default.
- **Alarm display:** full-matrix flashing colour; trip is red, auxiliary alert orange, alignment fault yellow, and link lost magenta.
- **Acknowledgement:** joystick press or touch acknowledges the alarm. A trip acknowledgement sends the node an ACK command.
- **Optional haptic/buzzer:** configured outputs are pulsed with alert patterns. They are disabled by default.

The R view uses the centre block for node state, the left edge for link freshness, and the right edge for node battery. A red X indicates radio startup failure; a red corner pixel indicates a radio error.

## 9. Files and logs created by v5

The program creates `~/urbex_data` and stores its data there:

| Path | Contents |
|---|---|
| `~/urbex_data/wrist_log.csv` | Timestamp, temperature, humidity, pressure, relative elevation, step count, estimated distance; appended about every 5 seconds |
| `~/urbex_data/markers.csv` | Timestamp, marker label, step count, compass heading |
| `~/urbex_data/breadcrumbs.csv` | Timestamp, compass heading, cumulative steps; recorded about every 5 seconds while enabled |
| `~/urbex_data/tripwire_events.csv` | Tripwire event, node state/battery/sensor values, steps, and heading |
| `~/urbex_data/errors.log` | Timestamped runtime, hardware, and radio errors |
| `~/urbex_data/mag_cal.json` | Magnetometer hard-iron calibration offsets |
| `~/urbex_data/snake_high_score.txt` | Snake high score |
| `~/urbex_data/photos/` | Captured JPEG photographs |
| `~/urbex_data/videos/` | MP4 or H.264 recordings |

## 10. Calibration, limitations, and safety notes

- **Compass calibration:** open C and press UP, then slowly rotate the wrist through a wide range of orientations for 20 seconds. Calibration is saved in `mag_cal.json`. Metal structures and nearby magnetic objects can still distort compass readings. Set `MAG_DECLINATION_DEG` for local magnetic declination if desired.
- **Temperature:** `TEMP_CAL_FACTOR = 1.9` is a tuning value, not a universal correction. Compare readings against a reference thermometer. A Sense HAT mounted directly above a Pi can read warm due to CPU heat.
- **Elevation:** this is a relative pressure-based estimate, not a GPS altitude measurement; weather changes affect pressure.
- **Pedometer/distance:** step detection is based on accelerometer magnitude, and estimated distance uses 0.75 m per step. Treat both as rough estimates.
- **Safety alerts:** mode A checks temperature and humidity thresholds only. It does not detect hazardous gases, oxygen deficiency, structural hazards, or other dangers. Do not use this device as life-safety equipment.
- **Radio security:** the CRC key only detects accidental/foreign packet data. nRF24 traffic is not encrypted or authenticated. RFID card UIDs can be cloned. Do not rely on this hobby system to secure valuable property or protect people.
- **Camera:** the code configures a 1280×720 main stream and a 320×240 low-resolution preview stream. Still photos are captured from the configured camera pipeline; this is not a full-resolution still-specific pipeline.
- **Blocking displays:** some `SenseHat.show_message()` calls (for example, game result/level messages and colour names) block the main loop briefly. The radio runs in its own thread, but screen handling can be delayed while a message scrolls.
- **Graceful shutdown:** centre-hold invokes the shutdown animation and `sudo shutdown -h now`. Run with the permissions needed for that command, or adjust the shutdown method if you do not want the program to power off the Pi.

## 11. Features not currently implemented in v5

- Rotary encoder input: **not present**; navigation is through the Sense HAT joystick.
- General-purpose speaker/audio playback: **not present**. `BUZZER_PIN` is only a simple optional active-buzzer on/off output.
- GPS position logging: not present. Breadcrumbs use compass heading and step count, not geographic coordinates.
- Multi-node tripwire management: the Pi code currently tracks one node.

