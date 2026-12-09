# Urbex wrist computer v3: setup notes

**Operating system:** Raspberry Pi OS Trixie (these notes previously identified Bookworm). The commands below are the intended Trixie setup; hardware bring-up and peripheral compatibility still need to be verified on the actual Pi.

Files: `urbex_wrist_computer_v3.py` (Pi 5), `urbex_tripwire_node.ino` (ESP32). Your original script is unchanged.

**Tested:** the Pi file compiles, runs its main loop against a fake Sense HAT, and passes tests of packet parsing, the alarm state machine, touch gestures, and CRC parity with C. **Not tested on hardware:** the nRF24 link, the TTP223B, and the whole ESP32 sketch (not compiled). Expect a bring-up session.

## 1. Install

Pi (Raspberry Pi OS **Trixie**): enable SPI (`sudo raspi-config` > Interface Options > SPI), then
```
python3 -m venv --system-site-packages ~/urbexenv    # keeps apt's sense_hat visible
~/urbexenv/bin/pip install pyrf24                    # nRF24 driver (aarch64 wheels on PyPI)
~/urbexenv/bin/python urbex_wrist_computer_v3.py
```
`gpiozero` ships with Pi OS. Without `pyrf24` or `gpiozero` the script still runs; the R view shows a red X and the reason is written to `~/urbex_errors.log`.

ESP32 (Arduino IDE): install board support "esp32", then libraries **RF24** (TMRh20) and **MFRC522**. Put your card UIDs in `AUTH_UIDS`; unknown cards print their UID on the serial monitor.

## 2. Wiring: Pi side (BCM numbers; check conflicts against the Sense HAT pinout)

| Part | Pin | Pi |
|---|---|---|
| nRF24L01 | CE | GPIO25 (`RADIO_CE_PIN`) |
| | CSN | GPIO8 (CE0) |
| | SCK / MOSI / MISO | GPIO11 / 10 / 9 |
| | VCC / GND | see power note |
| TTP223B | VCC / GND / I/O | 3V3 / GND / GPIO17 (`TOUCH_PIN`) |
| Haptic motor (optional) | via NPN or MOSFET + flyback diode | set `HAPTIC_PIN`; never drive a motor from a GPIO |

**Radio power:** the PA/LNA modules in your photo can draw ~100+ mA on transmit. Feed them 5 V through the small adapter boards (the 3.3 V regulator boards under them, if that's what they are), and put a 10-100 uF capacitor across VCC/GND at each module. Brown-outs look like "radio.begin() failed" or random packet loss. The signal lines are 3.3 V.

TTP223B: leave both solder jumpers open (momentary, active-high), which is what the code assumes. Keep your hand off it while the Pi boots, since it self-calibrates at power-up.

## 3. Wiring: ESP32 node

| Part | Pin | ESP32 |
|---|---|---|
| Shared SPI | SCK / MISO / MOSI | 18 / 19 / 23 |
| nRF24 | CE / CSN | 16 / 17 |
| RC522 RFID | SDA(SS) / RST | 5 / 27 |
| Laser (KY-008) | switch | 25, through an NPN/MOSFET (the module can pull ~30 mA) |
| Beam receiver | analog out | 34 (ADC1, input-only); must read HIGH when the beam hits it |
| Battery sense | divider midpoint | 35 (100k + 100k from the cell) |
| Aux analog module | analog out | 32; **3.3 V max**. MQ modules put out up to 5 V, so use a divider |
| Status LED / siren | | 2 / 26 |

Beam receiver: an LDR is slow and drifts with ambient light. A photodiode module (or laser-receiver module) inside a short black tube works much better. The node measures the beam at arm time and trips when it falls below 50% of that, so a bit of drift is fine.

## 4. How it behaves

- **Arming** (RFID card, wrist command, or hold on the touch pad) starts an 8 s exit delay with the laser on, then measures the beam. If the beam is weak or blocked the node goes to FAULT and re-tries automatically once the beam is good for 1 s.
- **Trip:** red strobe on the wrist in any menu, haptic if fitted, marker + CSV log line (`~/urbex_tripwire_events.csv`). Any joystick press or touch gesture silences it and tells the node to re-arm.
- **Link lost:** if an armed node goes silent for 15 s the wrist alarms (walked out of range, jammed, or the node died).
- **Gas/flame/aux** readings and low node battery are reported too. The aux channel is a convenience: MQ-type modules are hobby sensors with a long warm-up. **Do not rely on them for confined-space safety.** Use a certified multi-gas monitor.

## 5. Touch pad gestures (TTP223B)

| Gesture | Action |
|---|---|
| Tap | drop a `TOUCH_MARKER` in `~/urbex_markers.csv` |
| Double tap | torch on/off (uses the current flashlight colour) |
| Triple tap | SOS strobe on/off |
| Hold 1.2 s | arm/disarm the tripwire |
| Any gesture during an alarm | silence it |
| Touch while the screen sleeps | wakes it only |

## 6. Joystick additions

- **R** menu entry: UP arm, DOWN disarm, LEFT silence alarm, RIGHT identify (node blinks). Centre block = node state (green armed, yellow disarmed, red tripped, magenta fault/link lost, cyan arming), left column = signal freshness, right column = node battery.
- **Compass (C):** UP starts a 20 s hard-iron calibration (rotate the wrist through every orientation); the result is saved to `~/urbex_mag_cal.json`.

## 7. Review findings on your original script

Fixed in v3:
1. **No crash guard:** one I2C glitch killed the whole program. The main loop now catches errors, logs them to `~/urbex_errors.log` and carries on.
2. **Raise-to-wake** re-fired every 30 s whenever the wrist lay flat on a desk. It now needs a transition into the face-up pose.
3. **Elevation log** read 0.0 until you opened the E view. A baseline is now taken at startup (opening E still re-zeroes it).
4. A file handle in `update_snake` was never closed.
5. The temperature factor (1.9) and compass declination are now named constants at the top.

Left as is, worth knowing:
- **Temperature correction:** 1.9 is far more aggressive than the usual Astro Pi value (5.466) and may over-correct. Compare against a reference thermometer. A Sense HAT stacked on a Pi 5 reads hot; an extension header helps a lot.
- **Compass:** untested sign conventions between the accelerometer and magnetometer axes. Check against a phone compass. Metal buildings will distort it whatever you do.
- **Blocking `show_message`** in Snake/Marble freezes the loop for a few seconds. The radio runs in its own thread so no packets are lost, but an alarm display waits until the message finishes.
- **Photos** are saved at 1280x720 from the video stream. A separate still configuration would give full sensor resolution, at the cost of a short pipeline restart.
- All 15 Marble Maze levels are solvable (checked by search).

## 8. Security note

The CRC key only rejects garbage and stray packets. nRF24 traffic is **not encrypted or authenticated**, and RC522 card UIDs can be cloned. That's fine for a hobby alert system; don't use it to protect anything valuable.

## 9. Ideas for later

GPS over UART for real breadcrumbs (step-counting drifts), a UPS/fuel-gauge HAT with a battery readout, node deep-sleep with a wake-on-beam-break circuit for much longer battery life, and multiple nodes (the packet already carries `NODE_ID`, but the Pi code currently tracks a single node).
