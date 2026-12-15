# Urbex Wrist Computer v10.6 — setup notes

**Current program:** `urbex_wrist_computer_v10_6.py` (v10.5 and earlier are kept unchanged). **Gateway sketch:** v11.2 (`/v11.2/urbex_gateway_espnow/`)  
**Operating system:** Raspberry Pi OS **Trixie** (not Bookworm)  
**Main hardware target:** Raspberry Pi 5 with Sense HAT; ESP32 tripwire node with an ESP32 gateway on USB (ESP-NOW; nRF24L01 still supported), camera, haptic motor and active buzzer. (The universal plug for interchangeable sensor modules is switched off for now, see below.)

These notes describe the v10.6 Python program and the ESP32 sketches that go with it: `urbex_tripwire_node_espnow.ino` (flashed on each of two tripwire boards, with a laser, a **BPW77NA phototransistor** beam receiver and an RC522 RFID reader) and `urbex_gateway_espnow.ino` (a third ESP32 plugged into the Pi). The Raspberry Pi cannot speak ESP-NOW itself, so the gateway relays between the nodes (ESP-NOW) and the Pi (USB serial).

### Interchangeable sensor modules: removed for now (2026-12-14)

The sensor-module ports (menu letters **`S`** and **`2`**, the docks, adapters and hot-swap) are **switched off**. One line does it: `MODULE_PORT_ENABLED = False` near the top of the program. With it off:

* The menu has no `S` or `2` view, no module port starts, and there are no module alerts or `modules.csv`.
* None of the module GPIOs are touched: **GPIO17, 27, 22, 4, 26** (port 1) and **GPIO10, 9, 11, 8, 7** (port 2) are free.
* `--write-id` / `--read-id` just say the modules are switched off.
* Nothing else changes. The cat's gas moods simply never fire (no gas board), and the LCD, journal, navigation and alarms work as before.

**Hardware you can skip:** the box headers, the adapters, the ADS7830, both 2N3906 switches and their resistors, the 10 µF header capacitors and the dock wiring (Pi pins 7, 11, 13, 15, 37 and 19, 21, 23, 24, 26). The LCD still needs its own four wires (GND, 5 V through the 2N3904 diode, SDA, SCL) as in section 3c, which no longer have to pass through the hub board.

**Bringing them back:** set `MODULE_PORT_ENABLED = True`. All the module code, its settings and every section below about it are kept unchanged. The last commit with modules switched on is `faec136` on main. The module tests still run against a copy with the switch on (`tests/fakes/modules_switch.py`), so that code stays tested; `tests/smoke_no_modules.py` checks the switched-off default.

### Added on top of v10.6: auto boot (2026-12-15)

The wrist computer can now **start by itself every time the Pi powers on**, with no screen, keyboard or network. Plug in the battery, wait for the Pi to boot and the cat logo appears. One script in `autoboot/` sets it up; section 1a has the steps. It also restarts the program by itself if it ever crashes (a saved check-in deadline carries on), and `sudo systemctl stop urbex-wrist` (or a Pi shutdown) now saves and closes things the same way Ctrl+C does. Only one copy can run at a time: starting it by hand while the auto-boot copy is running prints how to stop that one and quits.

### Added on top of v10.6: second screen, a 16x2 LCD (2026-12-13)

Your **1602 character LCD with the I2C backpack** (the 4 pins sticking out of its end: GND, VCC, SDA, SCL) now works as a text screen next to the 8x8 matrix. It lives in its own file, `urbex_lcd.py`, next to the program. If the file is missing or no LCD answers, everything runs as before. It uses **no GPIO pins**: it shares the I2C bus with the Sense HAT, the ADS7830 and the DAC. Wiring and set-up are in section 3c.

What it shows:

1. **At the menus**, the top line says which menu and letter (`Menu > T`) and the bottom line says what it is (`Temperature`). The time-tools and games menus work the same way.
2. **In a view**, its readings in words. Examples: temperature `22.4°C`, humidity with a mould note, elevation in metres and hPa, compass `273° W`, waypoint `turn +35°`, steps, tripwire nodes and battery, module readings (`P1 Gas` / `1.23x clean air`; with two boards, both). It also shows the check-in time left, how long man-down has seen you still, the last 31 characters you typed in `Y`, and the cat's name and mood in `Z`.
3. **Status icons** in the top-right corner, in every view: a bell when the tripwire is armed, a clock while a check-in timer runs, and a person while man-down is armed.
4. **Alarms take over the LCD in the same order as the matrix** (man-down and check-in, then tripwire, then module alerts, then the check-in heads-up), with words such as `!! MAN DOWN !!` / `Press = I'm OK`, or `!! P1 GAS !!` with the reading. The backlight blinks. The LCD only shows text: the first press still goes to the alarm exactly as before, and nothing in `urbex_lcd.py` can press, silence or acknowledge anything.
5. **The backlight follows the matrix:** it goes off when the matrix sleeps after 30 s, and the text stays (readable in daylight). `LCD_BACKLIGHT_WITH_MATRIX = False` keeps it on.
6. **It never slows the main loop.** Text is worked out twice a second and written by a background thread, which only rewrites the characters that changed. You can unplug the LCD and plug it back in while the program runs: it is found again within about 5 s and redrawn.
7. **Safe shutdown** leaves `Shutting down` on it with the backlight off.

Settings are at the top of `urbex_lcd.py` (`LCD_ENABLED`, `LCD_ADDRESS`, `LCD_REFRESH_SECONDS`, `LCD_ALARM_BLINK` and so on).

**Tested (no hardware):** `tests/test_lcd.py` (131 checks) runs the driver against a fake PCF8574 + HD44780. It covers start-up, the custom icons, rewriting only changed characters, every menu name fitting on the LCD, every view's text, the split module view, the keyboard text, status icons, alarm order and blinking, backlight sleep, unplug and replug, the 0x27 and 0x3F addresses, no LCD at all, the background thread and the shutdown text. `tests/smoke_lcd.py` runs the real main loop with the fake LCD: menu names, the T view, a flame alert (the first press still only silences it), and unplug and replug. Every earlier test passes. **Not tested on hardware.**

**Bracer:** the LCD sits in a slim wing that clips onto the box's port-side wall, beside the Sense HAT, with its top flush with the HAT so both screens face up side by side. The box keeps its 27 mm. Files are in `enclosure/v5/` (README "Second screen: LCD wing beside the Sense HAT"). The older hood and flush-lid versions are still in the .scad as `lcd_mode = "hood"` and `"flush"`.

### Built with the parts on hand: ADS7830 ADC and ID jumpers (2026-12-12)

The module ports now default to the parts you have: the **Freenove ADS7830 board** as the analog converter, and **ID jumpers** (or picking the board by hand) instead of 24C02 ID chips. The ADS1115 and the ID EEPROM still work if you fit them later: set `MODULE_ADC_CHIP = "ADS1115"` or `MODULE_EEPROM_ENABLED = True`.

1. **ADS7830 wiring (on the port hub board):** VCC to **3.3 V** (never 5 V: its inputs and its I2C pull-ups follow VCC), GND to GND, SDA and SCL to the shared bus, **A0 to port 1's pin 8, A1 to port 2's pin 8**. Leave D0 and D1 open. Before wiring, power the board from 3.3 V and measure **REF** and **COM**: REF must read 3.3 V and COM 0 V. If REF floats, wire it to VCC; if COM floats, wire it to GND. A2-A7 stay free.
2. **Address:** the Freenove board answers at **0x4B**. The program also tries 0x48-0x4A, so changed address pads still work. No clash with the Sense HAT (0x1C, 0x29, 0x46, 0x5C, 0x5F, 0x6A) or the PCM5122 DAC (0x4C/0x4D).
3. **What changes in the readings:** 8 bits over 3.3 V, so one step is about 13 mV (about 0.3 °C on the thermistor near room temperature, 0.4 % on flame and water). The MQ boards' 10k/20k divider gives 3.33 V at 5 V, so the top 1 % of their range clips. Alerts and graphs work as before.
4. **ID jumpers:** each adapter grounds ID0/ID1/ID2 by wire jumpers (table in section 3a, "Old ID pins"). That names 7 boards: thermistor, flame, gas, water, hall, slot and MQ-135. Sound, knock, IR obstacle, tilt, reed and rain have no jumper code, so for those set the S view to the board by hand (LEFT/RIGHT; port 2 in the `2` view). The choice is saved per port.
5. **Port 2's pin 4 pull-up** is only for EEPROM adapters. With jumpers it can be left off; port 2's pin 4 can stay unconnected or go to GND.
6. **Capacitors:** the 10 µF across 5 V-GND on each header board can wait until your capacitors arrive. Fit it before running an MQ heater board.

**Tested (no hardware):** 17 new checks in `tests/test_ads7830.py` (the command bytes for all 8 channels, finding the chip at 0x4B or 0x48, A0 for port 1 and A1 for port 2, the 3.3 V clip, 25 °C at mid-scale, ID-jumper detection on both ports, digital-only without an ADC, the ADS1115 still selectable). All earlier tests pass, run with the ADS1115 and EEPROM switched on. **Not tested on hardware:** the ADS7830 code was checked only against a fake chip.

### Added on top of v10.6: two sensor modules at once

**A second module port.** Plug two boards in at the same time (any two, including two of the same kind). Same program file and version; new menu letter **`2`** right after `S`.

1. **Port 2** is a second 2x6 box header with exactly the same pin order as port 1, so every adapter fits either port. It has its own DO, three ID pins and switched 3.3 V on GPIO10, 9, 11, 8 and 7 (Pi pins 19, 21, 23, 24, 26), and its AO goes to the ADS1115's A1. Power, GND, SDA/SCL and the ADS1115 are shared. Wiring in section 3a, "Port 2".
2. **Two ID chips on one bus, no extra parts.** Both ports share the I2C bus, so the two adapters' ID EEPROMs must answer at different addresses. The port sets the address: **every EEPROM adapter now wires the 24C02's A0 (chip pin 1) to port pin 4** instead of GND. Port 1's pin 4 is GND, so the chip answers at **0x50** as before. Port 2's pin 4 is pulled to 3.3 V through 1 kΩ, so the same adapter answers at **0x51**. Neither clashes with anything else on the bus (Sense HAT 0x1C, 0x29, 0x46, 0x5C, 0x5F, 0x6A; ADS1115 0x48; PCM5122 DAC 0x4C/0x4D). The ID jumpers and the hand choice work in port 2 as in port 1. Only 24C02 (or 24C01) chips work like this; bigger 24Cxx chips use A0 for memory. An older adapter with A0 still on GND answers at 0x50 in either port, so in port 2 it would look like port 1's board: move its A0 wire to pin 4.
3. **Hot-swap.** Plug in or pull out a board mid-trip and the wrist notices within about a second (half a second of settling for ID pins, two missed EEPROM reads for a chip), buzzes once and **opens the S view by itself**, waking the screen. It leaves you alone in a game, the keyboard (`Y`), camera (`V`), voice notes (`N`), navigation (`B`) and the time tools, and it does nothing in the first 5 s after start-up. `MODULE_SWAP_OPENS_VIEW = False` turns the jump off; detection itself never needs a reboot.
4. **Split screen.** With a board in port 2, the S view shows **port 1 in the top half and port 2 in the bottom half**, each with its own colour row and a 3-row, 8-second history (section 5b). The `2` view shows port 2 full-screen and takes its joystick controls; the S view's controls stay on port 1. `MODULE_SPLIT_SCREEN = False` keeps the S view port 1 only.
5. **Alerts from either port** take the whole screen as before. A port 2 alert also has dark corners. One press silences both ports. Port 2 markers end in `_P2` (`MODULE_FLAME_P2`). Safety alerts, the check-in countdown and tripwire alarms still beat any module alert, and the split screen is only ever drawn inside the S view.
6. **Logs:** `modules.csv` gains a `Port` column (1 or 2); site reports name port 2 boards as "flame (port 2)". Port 2's hand choice and settings are in `module_settings_2.json`. The ID tool takes `--port 2` for an adapter plugged into port 2: `python3 urbex_wrist_computer_v10_6.py --write-id gas --port 2`.
7. **Clashes checked:** port 2's GPIOs are SPI0's pins, so **keep SPI off** (the default; nothing else here uses it). That also means port 2 stays off with `TRIPWIRE_TRANSPORT = "nrf24"` (the red X in the `2` view). The ESP-NOW gateway is unaffected. GPIO7-11 clash with nothing else: DAC 18/19/21 (20 kept free), Sense HAT 2/3/23/24, ISD1820 5/6/13, motor 12, buzzer 16, port 1 2/3/4/17/22/26/27.
8. **Power:** two MQ heater boards at once draw about 300 mA from 5 V (about 1.5 W). Fine from the Pi's 5 V rail on a good supply, but it halves the gas-board battery time.

**Tested (no hardware):** every earlier test and main-loop run still passes; the main-loop log is the same as before apart from the new `Port` column. 53 new checks in `tests/test_two_ports.py`: port 2 pins and its separate settings, two boards at once (also two of the same kind), A0 vs A1 readings, two EEPROM adapters at once (0x50 and 0x51), pulling and swapping a port 2 EEPROM adapter, `--read-id`/`--write-id --port 2`, port 2 alerts, overlay, acknowledge, the `Port` log column, the split S view (warm-up and alert history too), hot-swap view switching and the views it never interrupts, the nRF24 lock-out and the site report label. **Not tested on hardware:** the second port and the 0x51 address strap.

**Bracer:** the second dock, a new port-side pod for the port hub and motor/buzzer boards, and a snap-in audio lid are in `enclosure/v5/` (README "Two modules at once").

**Parts:** everything for port 2 is the same kinds of parts port 1 already uses (2x6 header, 2N3906, 1 kΩ and 10 kΩ resistors, 10 µF, jumper wires); see the parts list.

### What is new in v10.6

**A pixel cat lives on the LED matrix.** New menu letter **`Z`**, plus a cat logo when the wrist starts. **No new parts, no wiring.** Picture of every mood: `cat_moods_v10_6.png`.

1. **Boot animation.** At start-up a ginger cat fades in with its eyes shut, opens them, twitches each ear and blinks twice (about 3 s), then the clock appears as before. Presses made during the logo are thrown away. It is **skipped** when the wrist reboots with a check-in deadline that has passed or is less than 10 minutes away, so you go straight to the countdown. `BOOT_ANIMATION = False` turns it off; `BOOT_ANIMATION_SPEED = 2.0` plays it twice as fast.
2. **It sleeps when you're still.** After 20 s without wrist movement (`CAT_SLEEP_SECONDS`) it lowers its head, shuts its eyes, dims and "breathes", and a blue z drifts along the top row. Moving your wrist, or any press in the Z view, wakes it. This is the cat's own motion watch: it does not arm, feed or change man-down.
3. **It perks up on alerts.** Any man-down pre-alarm or alarm, check-in heads-up, countdown or OVERDUE, tripwire alarm or sensor-module alert makes it sit up with tall yellow eyes. It stays perked for 6 s after the alert is silenced (`CAT_ALERT_SECONDS`). Smaller events (tripwire armed or disarmed, RFID denied, node low battery, a module plugged in or out) perk it up for 3 s.
4. **It hisses when gas readings rise.** With the MQ gas or air-quality board plugged in, once the heater has warmed up and taken its clean-air baseline: at **1.15 × baseline** the cat flattens its ears and narrows its eyes; at **1.30 ×** it hisses (red eyes, fangs, shaking, turning redder as the reading climbs). It calms down only after the ratio falls 0.05 below each level. Both levels sit below the module's own 1.5 × alarm on purpose, so the cat is an early hint. The real gas alarm, buzz and marker are unchanged.
5. **Z view controls:** UP pets the cat (two pink hearts for 2 s), LEFT/RIGHT change its coat (ginger, grey, white, black; saved in `cat.json`, and the boot logo uses it too). Centre goes back to the menu as everywhere. The Z view stays lit at low brightness instead of blanking after 30 s (`CAT_VIEW_KEEPS_SCREEN_ON = False` lets it sleep like other views).

**Safety comes first, unchanged from v10.5:** the cat only draws in its own view. Every alarm, the check-in countdown, man-down and the module and tripwire alerts still take the whole screen and the first joystick press, from any menu, including Z. The press that silences an alert never reaches the cat. The cat code cannot stop the main loop: an error in it is written to `errors.log` and the safety code carries on.

**Tested for v10.6 (no hardware):** all earlier checks still pass (97 module checks, 93 safety checks, 65 voice checks, the three main-loop runs and the ID tool; the main-loop output matches v10.5 line for line apart from the version). 90 new checks are in `tests/test_cat.py`: falling asleep and waking, jitter under the threshold, each alert kind, the 6 s and 3 s perks, the gas levels and their hysteresis, mood priority, every frame valid, the coat setting, error handling, and the boot logo (two blinks, both ears, the saved coat, the check-in skip and both off switches). `tests/smoke_cat.py` runs the main loop with a scripted joystick: the boot logo plays, the Z view shows the cat, a flame alert takes over the whole screen while the cat is up, the silencing press does not pet the cat, and the cat sits up afterwards and settles again. The fake Sense HAT in `tests/fakes/` can now record frames and move the accelerometer.

**Not tested on hardware:** how the sprites look through the Sense HAT's diffuser at low light, and whether 0.08 g is the right "you moved" level on your wrist (raise `CAT_MOVE_G` if the cat never sleeps while you stand still).

### What was new in v10.5

**Voice notes, with the ISD1820 board as the recorder and the PCM5122 DAC as the output.** New menu letter **`N`**.

1. **Record:** in the N view, **hold UP** and speak (up to 10 s). The Pi holds the ISD1820's REC pin high, so the board records on its own mic. Let go to stop.
2. **Copy to the Pi:** the Pi asks the gateway ESP32 to listen, then makes the ISD1820 play the note back. The chip sends it out of its SP+ pin whether or not a speaker is fitted, so this step is **silent**. The gateway samples SP+ on its GPIO34 at 6.4 kHz and streams it to the Pi over the USB cable it already uses. The Pi checks that every chunk arrived and saves `~/urbex_data/voice_notes/note_<date>_<time>.wav`. A 10 s note takes about 11 s to save (yellow bar). The ISD1820 is then free, so you can keep as many notes as the SD card holds.
3. **Tied to your markers:** a note made within 5 minutes of a marker (menu `M`) belongs to that marker. Otherwise the wrist writes a new `VOICE_NOTE` marker for it, with your steps and heading. `voice_notes.csv` lists each note's file, length, marker and status.
4. **Play back through the DAC:** LEFT/RIGHT pick a note, DOWN plays it through the DAC, amp and speaker, and DOWN again stops it.
5. **Alarm beeps through the speaker:** tripwire, module, check-in and man-down alarms now also beep through the DAC speaker (`AUDIO_ALERT_TONES`, 2.7 kHz). Game beeps stay off the speaker.
6. **If the copy fails** (gateway unplugged, still on the old v11.1 sketch, or a damaged stream), nothing is lost straight away. The note stays on the ISD1820 until your next recording, the mic flashes orange, and `voice_notes.csv` says `recorder only (reason)`. DOWN on that note plays it on the ISD1820 itself, which you only hear if a speaker is clipped onto its SP+/SP- pins.
7. **Gateway sketch v11.2** (in `/v11.2/`): the same ESP-NOW bridge plus the capture code. Flash it on the gateway ESP32. Audio is only sent while the Pi asks for a note, and tripwire packets keep flowing between audio lines, so the tripwire works exactly as before.

**New parts, all from your stock:** the ISD1820 board, 6 × 1 kΩ resistors and 1 × 100 nF ceramic capacitor (a second 100 nF in parallel is better if you have one). The DAC, amp and speaker are wired as in `v12/dac_audio_wiring.png`. Drawing: `voice_notes_wiring_v10_5.png`; details in section 3b.

**Tested for v10.5 (no hardware):** all earlier checks still pass (97 module checks, 93 safety checks, and the main-loop runs, whose output matches v10.4 line for line). 65 new checks are in `tests/test_voice.py`: mu-law decoding, the ISD1820 pin sequence, capture parsing, WAV files, marker links, the 10 s cap, too-short presses, each failure mode (no gateway, no answer, a lost chunk, gateway busy), the recorder-only fallback, aplay playback and stop, alarm tones, and a 1.5 kB burst of audio in one serial read. `tests/smoke_voice.py` runs the main loop with a scripted joystick: opens N, holds UP for 1.5 s, falls back to the recorder, and plays it there. The gateway's own audio code was compiled for a PC and fed a simulated 440 Hz tone through a simulated 115200-baud link: the Pi's parser rebuilt it at the right pitch and level, and the link never fell behind. The gateway sketch compiles with esp32 core 3.3.13 and 4.0.0.

**Not tested on hardware:** the ISD1820's real SP+ level and wave shape, the ESP32 ADC noise, and the sound quality. Expect phone-like quality at best. First bring-up: flash v11.2, open a serial monitor at 115200, type `R0BB8` (a 3 s capture) and check that `AS6400,19200`, about 400 `A` lines and `AE...` come back. Then record a note on the wrist. If notes come out too quiet or distorted, change `AUDIO_GAIN` in the sketch (16 by default; the Pi also raises quiet notes up to 8 times).

### What was new in v10.4

Two safety features for solo exploring. **No new parts:** both run on the Sense HAT you already have. The optional buzzer and vibration motor (`BUZZER_PIN`, `HAPTIC_PIN`) make them much harder to miss, so wire at least the buzzer if you can.

1. **Check-in timer (new menu letter `I`).** Set "back in" time (default 2 h, LEFT/RIGHT change it in 15-minute steps, 15 min to 12 h), then UP to start. Starting it also arms man-down. Ten minutes before the deadline you get one short buzz and a 3-second yellow blink. At the deadline a **yellow countdown** (60 s; row 0 shrinks) asks for a press: any joystick press checks you in and restarts the full time. If nobody presses, the **OVERDUE alarm** goes off (red/blue flashing at full brightness, long buzzes every 2 s) until a press. The deadline is saved in `checkin.json`, so a reboot or battery swap keeps it. If the clock gets set while it runs (network time arriving), the time left stays the same.
2. **Man-down alert (new menu letter `F`).** UP arms it (it is off at power-up so a Pi on a desk does not alarm). It watches the accelerometer for:
   - **a possible fall:** a jolt of 2.5 g or more, or about 0.1 s of free fall, followed by 15 s without movement;
   - **no movement** for 3 minutes (LEFT/RIGHT set 1-15 minutes; saved).

   Either one starts an **orange pre-alarm** (30 s; row 0 shrinks). A press or moving the wrist cancels it. Otherwise the **full alarm** runs: a white SOS strobe at full brightness and long buzzes, until a joystick press. Moving does not stop the full alarm. After a press it stays armed.
3. **Where you were.** On an OVERDUE or man-down alarm the wrist writes a marker and an `alert_<kind>_<date>_<time>.txt` report listing the time, the check-in start and deadline, steps, heading, relative elevation, temperature, and your **last 10 markers and breadcrumbs**. Every safety event goes to `safety_events.csv`.
4. **Avoiding false alarms:** pre-alarms always come first and any press answers them. Stopping the check-in timer or disarming man-down takes **DOWN twice within 2 s** (the status pixels blink red after the first press), so one bump of the joystick can't turn them off. Every threshold is a constant at the top of the program (section 2).
5. **What they cannot do:** **neither one can call anyone.** The wrist has no phone or internet link, and the tripwire nodes can't send a message either. The alarms only help if someone can hear or see you, or finds the report afterwards. Leave your plan and return time with a real person as well.

**Tested for v10.4 (no hardware):** all 97 earlier checks still pass, plus 93 new checks in `tests/test_safety.py` and a 40-second main-loop run (`tests/smoke_safety.py`, scripted joystick) that arms man-down, sets off the test pre-alarm, lets it become the full alarm, silences it with a press (the press does nothing else), then starts and double-DOWN-stops the check-in timer. The unit checks cover the heads-up, the grace countdown, check-in, +15 min, overdue, saving and resuming after a reboot (including a reboot after the deadline passed), the clock being set, still/fall/free-fall detection, a fall followed by getting up (no alarm), movement cancelling the pre-alarm but not the alarm, alert priority, the reports and the logs.

**Not tested on hardware:** the movement and fall thresholds are first guesses. A wrist on a person and a wrist on a desk both need checking, and a fall at the main loop's ~20 readings a second can miss a short impact spike (the free-fall check and the 3-minute still check cover that). Try it before you rely on it: arm it, put the wrist down, and time the pre-alarm. Then drop it onto a cushion from about 1 m. Read `safety_events.csv` and adjust `MANDOWN_MOVE_G`, `MANDOWN_IMPACT_G` and `MANDOWN_FREEFALL_G` if needed.

### What was new in v10.3

1. **Gas is now the blue 4-pin MQ-2 board** (AO, DO, GND, VCC, with a threshold knob). Its DO raises the alarm, so **gas no longer needs the ADS1115**. With the ADS1115 fitted you also get the level graph and the "x clean air" reading. The red 3-pin Keyes MQ-2 is now a spare. To use it, set `GAS_HAS_DO = False`: it then needs the ADS1115 again, and its adapter should tie port pin 7 to port pin 1 so DO can't float.
2. **MQ-135 "bad air" module** (Flying-Fish, AO/DO/GND/VCC). It's wired and handled exactly like the blue MQ-2: 5 V heater, 2-minute warm-up, alarm on DO, and a graph with the ADS1115. It's shown in gold with a "bad air" alert. Like the MQ-2, it is **not a safety device**.
3. **New ID scheme with room for any number of boards.** Each new adapter carries a tiny **24C02 I2C EEPROM** (an 8-pin chip, a few cents each) holding the board's name. The Pi reads it over the I2C wires the port already has (pins 5/6). It needs no extra GPIO and **no ADS1115**, just `python3-smbus2`. Names are up to 16 letters, so the number of boards is effectively unlimited.
4. **Your existing adapters keep working unchanged.** With no EEPROM fitted, the Pi falls back to the old ID pins. The last free pin code (all three grounded) is now the MQ-135. If an adapter has both, the EEPROM wins.
5. **Ready-made entries for the DO boards in your bin:** sound, knock, IR obstacle, tilt, reed and raindrop. Each just needs an EEPROM adapter (see section 3a). Sound and knock pulses shorter than one poll are caught by an edge latch, so a single clap or tap still counts.
6. Drawing: `module_port_wiring_v10_3.png` (unchanged in v10.4).

**Programming an EEPROM** (once per adapter): plug the adapter into the wrist with its board, stop the wrist program, then run:

```bash
~/urbexenv/bin/python urbex_wrist_computer_v10_5.py --write-id air
~/urbexenv/bin/python urbex_wrist_computer_v10_5.py --read-id
```

Valid names: `temp, flame, gas, water, hall, slot, air, sound, knock, obstacle, tilt, reed, rain`. A blank or unknown EEPROM shows a yellow **?** in the S view.

**Why an EEPROM rather than an ADS1115 resistor ID:** it works without the ADS1115 (now optional for everything except water), isn't fooled by resistor tolerance or battery voltage, and gives names instead of a short list of codes. Its I2C address (0x50) doesn't clash with the Sense HAT (0x1C, 0x29, 0x46, 0x5C, 0x5F, 0x6A) or the ADS1115 (0x48). Check the DAC board from the audio plan doesn't use 0x50 too (most I2S DACs use 0x4C-0x4F or no I2C at all).

**I2C modules** such as the AHT10, MPU-6050 and BMP180 could later plug straight onto the port's I2C pins and be found by their own address, no EEPROM needed. They need their own driver code, which isn't written yet. The HC-SR04 needs two pins and a 5 V-to-3.3 V divider on Echo, so it doesn't fit this port as it is.

**Tested for v10.3 (no hardware):** 97 checks in total (all earlier ones plus 31 new) and the full main-loop run, all pass. The new checks cover:
- the blue MQ-2: DO ignored during warm-up, DO alarm after it, DO alarm and graph without the ADS1115, and Keyes mode ignoring DO and asking for the ADC;
- the EEPROM: write and read back, the `--write-id` / `--read-id` commands, a blank or unknown chip showing "?", the EEPROM winning over the ID pins, a one-off I2C glitch not counting as an unplug, and removing the chip falling back to the ID pins;
- the MQ-135 through the EEPROM and through pin code 7, a short sound pulse caught, and the rain board's wetness reading.

**Not tested:** nothing has run on real hardware, including a real 24C02. I worked out the 15 kΩ DO pull-down on the 5 V MQ boards on paper. Check port pin 7 with a meter: it must stay under 3.3 V.

### What was new in v10.2

1. **Two more modules**, both blue "MH" boards with AO, DO, GND and VCC pins and an LM393 comparator:
   - **Hall-effect magnet sensor (A3144):** a purple "magnet" alert when a magnet comes near.
   - **Slot-type photo interrupter:** an aqua "slot" alert when something blocks the slot.
2. **Automatic detection with the third ID pin:** hall = ID0 + ID2 grounded, slot = ID1 + ID2. The only free code left is all three grounded.
3. **Door/hatch alarm use:** press DOWN in the S view to invert the alert. Hall then alerts when the magnet moves away (magnet on the door, board on the frame), and slot alerts when the slot clears (a flag on the hatch sits in the slot while it's closed).
4. **No plug or program pin changes:** the port, GPIO26 and the planned DAC pins (GPIO18, 19, 21) are untouched. The drawing is `module_port_wiring_v10_2.png`.

**Both boards use DO only.** The hall chip is an on/off switch, and the slot sensor is effectively on/off too, so AO is left unconnected and the S view graphs DO. They work without the ADS1115.

**Hall board power:** the A3144 is rated for 4.5 V and up, so its adapter powers the board from 5 V. Its DO then needs to come down: these boards have their own 10 kΩ pull-up to VCC on DO, so a 15 kΩ resistor from port pin 7 to GND makes "high" about 3.0 V. **Check with a meter before plugging in:** with no magnet near, port pin 7 must read under 3.3 V. If yours reads higher, use 10 kΩ instead (about 2.5 V). Some of these boards do work on 3.3 V. If yours switches reliably there (try it on its own first), you can wire it like the slot board and skip the resistor.

**Tested for v10.2 (no hardware):** all earlier checks plus 12 new ones (66 in total), and the full main-loop run, all pass. The new checks cover detection of both boards, the magnet and slot alerts, inverting hall for "magnet gone", DO graphing even with the ADS1115 present, the free code 7 reading as no module, and picking either board by hand. **Not tested:** nothing has run on real hardware. Which way DO goes on your two boards (hall: low near a magnet; slot: high when blocked) is the usual behaviour, not checked on yours. The DOWN invert fixes it if it's backwards.

### What was new in v10.1

1. **Water level sensor** (the red 3-pin board marked `-`, `+`, `S`) is a fourth interchangeable module. It's detected automatically, shown in blue in the S view, and raises a flashing blue "water" alert when its traces get wet.
2. **The port grows from 2x5 to 2x6 (12 pins).** Pins 1-10 are exactly as in v10, so the thermistor, flame and gas adapters are wired the same way and keep their ID codes. They just need a 2x6 plug instead of a 2x5. The two new pins are:
   - **pin 11, ID2 (GPIO4):** a third ID line. Three ID pins give 7 board codes, so after the water sensor 3 codes are still free.
   - **pin 12, switched 3.3 V (GPIO26 through a 2N3906 PNP transistor):** a power pin the Pi turns on only while it takes a reading.
3. **The water board is powered only while reading.** Every 2 seconds the Pi switches pin 12 on, waits 50 ms, reads S through the ADS1115 and switches it off again. The traces are under power about 3 % of the time, which slows the corrosion these boards are known for. It is still a consumable part, so rinse and dry it after use.
4. Wiring drawing: `module_port_wiring_v10_1.png`. The v10 drawing is kept.

**Why not power the water board straight from a GPIO?** When wet, these boards can draw up to about 20 mA through their transistor and LED. That is more than a Pi GPIO pin should supply, so the GPIO switches a small transistor instead.

**Tested for v10.1 (no hardware):** all of the v10 checks again, plus 12 new ones (54 in total). The new checks cover detection through ID2, power on only during a reading and off between readings, the reading kept between reads, the water alert, switching away cutting the power, running without the ADS1115 (yellow X, board never powered), and old adapters still detected with ID2 open. The full main loop run also passed again. **Not tested:** nothing has run on real hardware. Whether 50 ms is long enough for the board to settle, and where the 25 % "wet" threshold lands, are educated guesses (section 5b).

### What was new in v10

1. **Universal sensor-module port.** A keyed 2x5 (10-pin) box header on the wrist takes any of the small red sensor boards: the thermistor (KY-028 style), the flame/IR sensor and the MQ gas sensor. Each board gets its own little adapter with the matching plug. Wiring, adapters and the diagram are in section 3a; the diagram is `module_port_wiring.png`.
2. **Automatic detection.** Two ID pins on the plug tell the Pi which board is in. Swap boards and the wrist notices within half a second, logs it and gives a short buzz.
3. **New menu letter `S` (sensor module).** Shows which board is in, its alarm output and the last 8 seconds of readings on the matrix. You can also pick the board by hand there (section 5b).
4. **Module alerts.** Flame, gas or "hot" (the thermistor's trip point) flash the whole matrix in any menu, buzz the haptic/buzzer if fitted, and drop a marker. A joystick press silences it, as with the tripwire.
5. **Optional ADS1115 analog converter.** The Pi has no analog inputs. Without the ADS1115 the port still works on the boards' digital output (threshold set by each board's blue pot). With it you also get a temperature in °C, a flame strength and a gas reading relative to clean air. The gas board needs the ADS1115, because the 3-pin Keyes gas board in your photo only has an analog OUT pin.
6. **Log file** `~/urbex_data/modules.csv` (section 9).

One extra package for the ADS1115: `sudo apt install python3-smbus2` (the program also accepts the older `python3-smbus`).

**What has been tested for v10 (no hardware):** a fake Sense HAT, fake GPIO pins and a fake ADS1115 drove 42 checks: detection and the half-second settle, swapping boards, the thermistor maths (25 °C at mid-scale), offset calibration, flame and "hot" alerts, silencing, no re-alarm until the condition clears for 2 s, DO inversion, gas warm-up and clean-air baseline, gas alert at 1.5x baseline, the hand-picked choice and its saved file, running without the ADS1115, a GPIO failure, the CSV log, and every S-view screen. A run of the full main loop also passed: menu to S, LEFT/RIGHT choice, a flame alert taking over the screen, a press silencing it without doing anything else, and clean shutdown. **Not tested:** nothing has run on a real Pi, ADS1115 or sensor board. The ADS1115 code was checked only against my fake chip. Which way each board's DO and AO swing (see section 5b) is from typical boards and may be the other way on yours. Treat the first run as a bring-up session.

### What was new in v9

1. **Two-board protoboard tripwire.** The tripwire is now two identical protoboard units standing vertically, facing each other across the opening. Each has a laser and a phototransistor side by side at the top, so each board's laser hits the other board's sensor, and either board can raise the alarm. The lasers are on from boot and never switch off, even when disarmed. Flash the boards with `NODE_ID 1` and `NODE_ID 2` (section 4).
2. **Gateway handles two nodes.** `NODE_MACS[2]` replaces the single `NODE_MAC`. Packets from either node reach the Pi, and arm/disarm/acknowledge/identify commands go to both nodes.
3. **Per-node tracking on the Pi.** Each node has its own state, battery, link timer and trip latch. A trip on either board raises its own alarm (once per trip), losing one board's link raises a link-lost alarm for that board only, and an arm/disarm/acknowledge command counts as finished only when every node has confirmed it. The R view splits the centre block into two halves, one per board (section 8).
4. **Keyboard mode (`Y`).** The matrix becomes a coloured keyboard that types into the Pi, with an on-wrist text display and save-to-file on exit (section 5a).

Install one extra package for the keyboard: `sudo apt install python3-evdev`.

**What has been tested:** the Pi side runs against a fake gateway (packets, corrupt lines, commands, resending, unplugging), a two-node test covers independent trips, per-node link loss and command completion, a fake-evdev test covers the keyboard (typing, digits, caps, text display, saving), and the sketches' own C code was run on a PC against stand-in headers: a packet built by the node passed through the gateway into the Pi's parser, a Pi command went through the gateway to both nodes, and an unknown device was ignored. **Not tested:** the sketches have not been compiled with the real ESP32 core or the real MFRC522v2 library, and nothing has run on hardware, so treat the first run as a bring-up session. The older nRF24 sketch `urbex_tripwire_node.ino` still works with `TRIPWIRE_TRANSPORT = "nrf24"`.

## 1. Install and run on Raspberry Pi OS Trixie

1. Enable SPI only if you use the optional nRF24L01 transport: `sudo raspi-config` → **Interface Options** → **SPI**. For the ESP-NOW gateway, allow serial access with `sudo usermod -aG dialout $USER`, then log out and back in.
2. Install the system packages needed by the hardware and camera support. On Trixie, use the Raspberry Pi OS/Debian package manager for system-managed libraries rather than trying to replace them with `pip` packages:

```bash
sudo apt update
sudo apt install python3-venv python3-sense-hat python3-gpiozero python3-picamera2 python3-numpy python3-serial python3-evdev python3-smbus2
```

3. Create a virtual environment that can see the system-installed Sense HAT, GPIO Zero, Picamera2 and pyserial packages. Installing the nRF24 radio driver is only needed for the `nrf24` transport:

```bash
python3 -m venv --system-site-packages ~/urbexenv
~/urbexenv/bin/pip install pyrf24
```

4. Put `urbex_wrist_computer_v10_6.py` in your working directory and run:

```bash
~/urbexenv/bin/python urbex_wrist_computer_v10_6.py
```

The script imports `sense_hat` at startup, so the Sense HAT package and hardware must be available. The camera is imported lazily and can fail without preventing the other modes from starting. The radio, haptic motor, and buzzer are optional/configurable; failures are written to the error log where possible. Confirm package names and availability for your exact Trixie image if `apt` reports that a package cannot be found.

## 1a. Start automatically at power on (auto boot)

Do section 1 first and check the program runs by hand. Then, on the Pi, from inside the `urbex_wrist_computer_v10_6` folder:

```bash
chmod +x autoboot/install_autoboot.sh
sudo ./autoboot/install_autoboot.sh
```

That's it. It starts the program straight away and at every power on from now on. What the script does:

* Installs a system service, `urbex-wrist`, that runs the program as **you** (not root), so data still goes in your `~/urbex_data`. It uses `~/urbexenv/bin/python` if you made that venv, otherwise the system `python3`.
* Never waits for Wi-Fi or a network, so it starts just as fast underground.
* Restarts the program 3 s after it stops for any reason, and keeps trying if the Sense HAT is slow to appear at boot.
* Adds you to the groups the hardware needs (`video`, `input`, `i2c`, `gpio`, `spi`, `dialout`, `audio`, where they exist).
* Lets keyboard mode (`Y`) open `/dev/uinput` without root.
* Lets the 3-second joystick hold shut the Pi down without a password (one sudo rule for `shutdown` only).

It warns you if I2C is off or the Sense HAT library is missing, but installs anyway; fix the warning and reboot.

**Everyday commands:**

| To | Run |
|---|---|
| See if it is running | `systemctl status urbex-wrist` |
| Watch its output live | `journalctl -u urbex-wrist -f` |
| Stop it (to run it by hand or edit it) | `sudo systemctl stop urbex-wrist` |
| Start it again | `sudo systemctl start urbex-wrist` |
| Load a changed program file | `sudo systemctl restart urbex-wrist` |
| Turn auto boot off for good | `sudo ./autoboot/install_autoboot.sh --remove` |
| Check what it would install, changing nothing | `./autoboot/install_autoboot.sh --dry-run` |

If you move the program folder or make the venv later, run the install script again so the service points at the new place. Stopping the service is like Ctrl+C: keyboard text is saved and the camera, radio, audio and LCD are closed. It is still "stopped" by a shutdown, so a check-in deadline you set stays saved and carries on at the next boot.

**Faster boot (optional):** the wrist does not need the desktop. `sudo raspi-config` → **System Options** → **Boot / Auto Login** → **Console** saves several seconds and some battery. Keyboard mode then types into the console instead of a desktop window.

**Tested (no hardware):** `tests/test_autoboot.py` checks the installer's dry run (every value filled in, `systemd-analyze verify` accepts the service), that SIGTERM runs the clean exit with code 0 and no error logged, and that a second copy is refused while one runs and can start once it stops. The installer was also run end to end with `systemctl` stubbed out, then removed. It has not been run on the real Pi yet, so check `systemctl status urbex-wrist` after the first reboot.

## 2. Hardware and game configuration in v10.6

Edit the constants near the top of `urbex_wrist_computer_v10_6.py`:

| Constant | Default | Purpose |
|---|---:|---|
| `HAPTIC_PIN` | `None` | Optional vibration motor control; set a BCM GPIO number to enable |
| `BUZZER_PIN` | `None` | Optional **active buzzer** on/off output; set a BCM GPIO number to enable |
| `RADIO_ENABLED` | `True` | Master switch for the tripwire link (either transport) |
| `TRIPWIRE_TRANSPORT` | `"espnow"` | `"espnow"` = gateway ESP32 on USB serial; `"nrf24"` = nRF24L01 on SPI0 |
| `GATEWAY_SERIAL_PORT` | `"auto"` | Or a path such as `/dev/ttyUSB0`; `auto` takes the first `/dev/serial/by-id`, `ttyUSB` or `ttyACM` device |
| `GATEWAY_BAUD` | `115200` | Must match the gateway sketch |
| `GATEWAY_SILENCE_SECONDS` | `6.0` | No line from the gateway for this long shows the red corner pixel ("gateway silent") |
| `RADIO_CE_PIN` | `25` | nRF24L01 CE pin, BCM numbering (nRF24 transport only) |
| `RADIO_CSN` | `0` | SPI CE0 (`/dev/spidev0.0`) (nRF24 transport only) |
| `RADIO_CHANNEL` | `108` | nRF24 transport only: must match the ESP32 node |
| `RADIO_ADDRESS` | `b"URBX1"` | nRF24 transport only: must match the ESP32 node |
| `TRIPWIRE_NETWORK_KEY` | `0x5A` | CRC seed/key; **not encryption** |
| `TRIPWIRE_LINK_TIMEOUT` | `15.0` | Seconds without packets before link-lost handling |
| `TRIPWIRE_LOW_BATT_MV` | `3500` | Low-battery warning threshold for the node |
| `TEMP_CAL_FACTOR` | `1.9` | Sense HAT temperature correction factor; compare against a thermometer |
| `MAG_DECLINATION_DEG` | `0.0` | Local magnetic declination; east is positive |
| `DATA_DIR` | `~/urbex_data` | Root folder for logs, calibration, photos, and videos |

Sensor-module port constants (v10):

| Constant | Default | Purpose |
|---|---:|---|
| `MODULE_PORT_ENABLED` | `True` | Master switch for the module port |
| `MODULE_DO_PIN` | `17` | Board's digital output (DO) through 1 kΩ; 3.3 V maximum |
| `MODULE_EEPROM_ENABLED` | `False` | Read the adapter's 24C02 ID EEPROM (v10.3). Off: no 24C02 on hand, adapters use ID jumpers |
| `MODULE_EEPROM_ADDRESS` | `0x50` | 24C02 with A0-A2 tied to GND |
| `MODULE_ID_PINS` | `(27, 22, 4)` | ID0, ID1, ID2 for adapters without an EEPROM (internal pull-ups). `None` = EEPROM or by hand only |
| `MODULE_POWER_PIN` | `26` | Drives the PNP switch for port pin 12 (LOW = on). `None` = no switched rail |
| `MODULE_SELECT` | `"auto"` | First-run choice: `auto`, `none`, or any module name (`temp, flame, gas, water, hall, slot, air, sound, knock, obstacle, tilt, reed, rain`). After that the S view's choice is saved and wins |
| `MODULE_ADC_ENABLED` | `True` | Look for the ADC; if none answers, the port runs digital-only |
| `MODULE_ADC_CHIP` | `"ADS7830"` | `"ADS7830"` (Freenove 8-channel 8-bit board) or `"ADS1115"` |
| `MODULE_ADC_ADDRESS` | `None` | `None` = try the usual addresses (ADS7830: 0x4B, then 0x48-0x4A; ADS1115: 0x48) |
| `MODULE_ADC_VREF` | `3.3` | ADS7830 full scale (its REF/VCC) |
| `MODULE_AO_CHANNEL` | `0` | ADC input wired to port pin 8 |
| `MODULE_PORT2_ENABLED` | `True` | Second module port (menu `2`). Off by itself with the nRF24 transport |
| `MODULE2_DO_PIN`, `MODULE2_ID_PINS`, `MODULE2_POWER_PIN` | `10`, `(9, 11, 8)`, `7` | Port 2's DO, ID0-ID2 and switched-3.3 V GPIOs (Pi pins 19; 21, 23, 24; 26) |
| `MODULE2_AO_CHANNEL` | `1` | ADC input wired to port 2's pin 8 |
| `MODULE2_EEPROM_ADDRESS` | `0x51` | Port 2's adapter EEPROM (A0 pulled high by port 2's pin 4) |
| `MODULE_SPLIT_SCREEN` | `True` | With a board in port 2 the S view shows both ports (top = 1, bottom = 2) |
| `MODULE_SWAP_OPENS_VIEW`, `MODULE_SWAP_GRACE_SECONDS` | `True`, `5.0` | Plugging a board in or out opens the S view (not in the first 5 s after start-up) |
| `MODULE_LOG_SECONDS` | `5.0` | Reading log interval while a board is in |
| `MODULE_ALERT_CLEAR_SECONDS` | `2.0` | The condition must clear this long before the same alert can fire again |
| `THERM_SERIES_OHMS`, `THERM_R25_OHMS`, `THERM_BETA` | `10000`, `10000`, `3950` | Thermistor board values (typical KY-028) |
| `THERM_NTC_TO_GND` | `True` | Flip to `False` if the °C reading goes down when you warm the thermistor with your fingers |
| `MODULE_TEMP_ALERT_C` | `50.0` | Analog "hot" alert (ADS1115 only); the board's pot sets the DO trip point |
| `GAS_DIVIDER_SCALE` | `1.5` | Must match the 10 kΩ / 20 kΩ divider on the gas adapter |
| `GAS_HAS_DO` | `True` | Blue 4-pin MQ-2 (DO alarm). `False` for the spare red 3-pin Keyes board (analog only, needs the ADS1115) |
| `GAS_WARMUP_SECONDS` | `120` | Gas readings and alerts are held off while the heater warms |
| `GAS_ALERT_RATIO` | `1.5` | Gas alert when OUT reaches this multiple of the clean-air baseline |
| `WATER_READ_SECONDS` | `2.0` | Time between water readings (the board is powered only during each one) |
| `WATER_SETTLE_SECONDS` | `0.05` | Power-on time before the reading; raise it if readings look low or jumpy |
| `WATER_ALERT_LEVEL` | `0.25` | Water alert when S reaches this fraction of 3.3 V |

Safety timer constants (v10.4):

| Constant | Default | Purpose |
|---|---:|---|
| `CHECKIN_DEFAULT_MINUTES` | `120` | First-run "back in" time; after that your last choice is saved |
| `CHECKIN_STEP_MINUTES` | `15` | LEFT/RIGHT step in the I view, and how much RIGHT adds while running |
| `CHECKIN_MAX_MINUTES` | `720` | Longest check-in time (12 h) |
| `CHECKIN_HEADSUP_MINUTES` | `10` | Short buzz and yellow blink this long before the deadline; `0` = off |
| `CHECKIN_GRACE_SECONDS` | `60` | Yellow countdown at the deadline before the OVERDUE alarm |
| `MANDOWN_START_ARMED` | `False` | `True` = man-down is armed at power-up |
| `MANDOWN_ARM_WITH_CHECKIN` | `True` | Starting a check-in timer also arms man-down |
| `MANDOWN_STILL_MINUTES` | `3` | First-run no-movement time (1-15; the F view's choice is saved) |
| `MANDOWN_MOVE_G` | `0.10` | How far (in g) the wrist must move from where it rested to count as movement. Raise it if it never alarms on a desk, lower it if it alarms while you walk |
| `MANDOWN_IMPACT_G` | `2.5` | Jolt that counts as a possible fall |
| `MANDOWN_FREEFALL_G`, `MANDOWN_FREEFALL_SECONDS` | `0.4`, `0.10` | Free fall that counts as a possible fall |
| `MANDOWN_FALL_SETTLE_SECONDS` | `3.0` | Movement this soon after the jolt is the fall itself, not you getting up |
| `MANDOWN_FALL_STILL_SECONDS` | `15.0` | Stillness after a possible fall before the pre-alarm |
| `MANDOWN_WARN_SECONDS` | `30` | Pre-alarm countdown before the full alarm |
| `MANDOWN_MOVE_CANCELS_WARN` | `True` | Moving the wrist cancels the pre-alarm; `False` = only a press does |

Game tuning constants (in the `v8 GAMES` block of the program, just above `draw_game_screen`):

| Constant | Default | Purpose |
|---|---:|---|
| `GAME_TILT_CONTROL` | `True` | Pong and Breakout paddles also follow wrist tilt; `False` = joystick only |
| `GAME_TILT_THRESHOLD` | `0.30` | Tilt (in g) needed to move a paddle |
| `PONG_WIN_SCORE` | `5` | Points needed to win a Pong match |
| `PONG_CPU_SKILL` | `0.70` | Chance per tick that the CPU paddle tracks the ball (higher = harder) |
| `BREAKOUT_LIVES` | `3` | Starting lives in Breakout |
| `MINESWEEPER_MINES` | `8` | Mines on the 8×8 board |
| `MINESWEEPER_FLAG_HOLD_SECONDS` | `0.8` | Centre-hold length (under 2.5 s) that flags a square |
| `TTT_CPU_MISTAKE_CHANCE` | `0.15` | Chance the Tic-Tac-Toe CPU plays a random move; `0` = it never errs |
| `CAT_ENABLED` | `True` | v10.6 pixel cat (Z view) and boot logo; `False` = blank Z view, no logo |
| `CAT_SLEEP_SECONDS` | `20.0` | Seconds without wrist movement before the cat falls asleep |
| `CAT_MOVE_G` | `0.08` | Wrist movement (in g) that wakes the cat. Separate from `MANDOWN_MOVE_G` |
| `CAT_ALERT_SECONDS` | `6.0` | How long the cat stays perked up after an alarm or alert is silenced |
| `CAT_PERK_SECONDS` | `3.0` | Perk-up for small events (tripwire armed/disarmed, module plugged in) |
| `CAT_WARY_RATIO` | `1.15` | Gas/air ratio where the cat flattens its ears |
| `CAT_HISS_RATIO` | `1.30` | Gas/air ratio where the cat hisses (the module's own alarm stays at `GAS_ALERT_RATIO`, 1.5) |
| `CAT_GAS_HYSTERESIS` | `0.05` | How far the ratio must fall below a level before the cat calms down |
| `CAT_VIEW_KEEPS_SCREEN_ON` | `True` | Z view stays lit (low light) instead of blanking after 30 s |
| `BOOT_ANIMATION` | `True` | Cat logo at start-up (about 3 s); skipped if a saved check-in is due or within 10 min |
| `BOOT_ANIMATION_SPEED` | `1.0` | Logo speed; `2.0` = twice as fast |
| `CAT_SENSE_SECONDS` | `5.0` | How often the cat reads temperature, pressure and light |
| `CAT_COLD_C` | `8.0` | Below this the cat curls up (uncurls 1.5 °C above) |
| `CAT_DARK_LEVEL` | `6` | Sense HAT v2 light level (0-255) below which it is "dark" |
| `CAT_DUSTY_RATIO` | `1.06` | Gas/air ratio from which the cat sneezes (up to `CAT_WARY_RATIO`) |
| `CAT_SOUNDS` | `True` | Cat sounds through the DAC speaker (mute on the speaker page) |
| `CAT_SOUND_VOLUME` | `0.25` | Cat sound volume, 0..1 (the alarm beep is `AUDIO_TONE_VOLUME`) |
| `CAT_SOUND_GAP_SECONDS` | `20.0` | Least time between cat sounds (petting excepted) |
| `CAT_PURR_HAPTIC` | `True` | Soft all-OK purr on the vibration motor |
| `CAT_PURR_OK_MINUTES` | `15` | All-OK purr this often during a check-in run (0 = off) |
| `CAT_FLOOR_METERS` | `3.0` | Height of one floor for the floors badge |
| `CAT_PERSONALITY` | `"curious"` | Starting personality: lazy, curious or brave |
| `CAT_NAME` | `"PIXEL"` | Starting name (`--cat-name NAME` sets your own) |

**Important:** v9 does **not** contain rotary-encoder support. It uses the Sense HAT joystick for navigation. The optional `BUZZER_PIN` drives an on/off active buzzer through GPIO Zero; it is not a general-purpose audio speaker/music system. Both `HAPTIC_PIN` and `BUZZER_PIN` default to disabled (`None`).

## 3. Raspberry Pi wiring

All GPIO numbers in the program are **BCM** numbers. Check the Sense HAT and Pi 5 pinout before connecting anything.

| Part | Signal | Raspberry Pi connection |
|---|---|---|
| Gateway ESP32 (ESP-NOW transport) | USB | Any Pi USB port; no GPIO wiring |
| nRF24L01 (nRF24 transport only) | CE | GPIO25 (`RADIO_CE_PIN`) |
| nRF24L01 (nRF24 only) | CSN | GPIO8 / SPI0 CE0 (`RADIO_CSN = 0`) |
| nRF24L01 (nRF24 only) | SCK / MOSI / MISO | GPIO11 / GPIO10 / GPIO9 (SPI0) |
| nRF24L01 (nRF24 only) | VCC / GND | Follow the module/adapter-board voltage requirements; see power note below |
| Haptic motor (optional) | switched supply | Configured `HAPTIC_PIN` through a suitable transistor/MOSFET driver and flyback protection where applicable |
| Active buzzer (optional) | switched supply | Configured `BUZZER_PIN` through a suitable driver if required by the buzzer current |
| CSI camera (optional) | camera ribbon | Raspberry Pi CSI camera connector; use the correct ribbon orientation |
| Sensor-module port (v10.1/v10.2) | 12-pin port board | Pins 17 (3V3), 4 (5V), 9 and 14 (GND), 3/5 (I2C, shared with the Sense HAT), 11 (GPIO17), 13 (GPIO27), 15 (GPIO22), 7 (GPIO4), 37 (GPIO26). See section 3a |
| Sensor-module port 2 | same port board | Pins 19 (GPIO10, DO2), 21 (GPIO9, ID0), 23 (GPIO11, ID1), 24 (GPIO8, ID2), 26 (GPIO7, switch 2). Keep SPI off. See section 3a, "Port 2" |
| 16x2 LCD with I2C backpack (second screen) | GND, VCC, SDA, SCL | From the hub board: GND, 5 V through a 2N3904 wired as a diode (about 4.3 V), and the shared SDA/SCL (Pi pins 3/5). No GPIO. See section 3c |

**Never drive a motor or a high-current buzzer directly from a GPIO.** Use a suitable transistor/MOSFET driver and a separate supply as required. Share ground with the Pi.

**Gateway:** plug the gateway ESP32 into one of the Pi's USB ports; it is powered from there. Opening the serial port can reset the ESP32 on some boards, so the first packets may arrive a second or two late. If the gateway is unplugged or reboots the Pi program reconnects by itself.

**nRF24 power (nRF24 transport only):** PA/LNA radio modules can draw substantial current during transmission. Use a suitable regulated supply/adapter for the specific module, add local decoupling (for example, a 10–100 µF capacitor across its supply near the module), and keep logic signals at 3.3 V. Do not assume every adapter board accepts 5 V; check its markings and documentation. Brown-outs can look like radio initialization failures or packet loss.


## 3a. Universal sensor-module port (v10.3)

> **Removed for now (2026-12-14):** skip this section while `MODULE_PORT_ENABLED = False`. Kept for when the modules come back.

See `module_port_wiring_v10_3.png` for the drawing. The idea: one fixed socket on the wrist, and every sensor board carries its own tiny adapter that turns its pins into the same 10-pin plug. The adapter also tells the Pi which board it is, and keeps anything above 3.3 V away from the Pi.

**Port pinout** (2x6 shrouded box header, 2.54 mm, key notch toward the outside of the wrist):

| Port pin | Signal | Goes to | Pi header pin |
|---:|---|---|---:|
| 1 | 3.3 V | Pi 3V3 | 17 |
| 2 | 5 V | Pi 5V (only the gas heater uses it) | 4 (or 2) |
| 3 | GND | Pi GND | 9 |
| 4 | GND (also the EEPROM A0 strap: GND here = 0x50) | Pi GND | 14 |
| 5 | SDA | I2C data, shared with the Sense HAT | 3 |
| 6 | SCL | I2C clock, shared with the Sense HAT | 5 |
| 7 | DO | 1 kΩ series resistor, then GPIO17 | 11 |
| 8 | AO | ADC input A0 (ADS7830 board) | (none, via ADC) |
| 9 | ID0 | GPIO27 | 13 |
| 10 | ID1 | GPIO22 | 15 |
| 11 | ID2 (new in v10.1) | GPIO4 | 7 |
| 12 | switched 3.3 V (new in v10.1) | 2N3906 collector; base via 1 kΩ to GPIO26 | 37 (GPIO26) |

Pins 11, 13 and 15 sit next to each other, which keeps the jumper bundle tidy. Pi pin 7 (GPIO4) and pin 37 (GPIO26) are new in v10.1. Nothing else in the program uses them, and they stay clear of the planned DAC audio pins (GPIO18, 19, 21) and the ISD1820 pins (GPIO5, 6, 13). Check them against your Sense HAT jumpers first: the HAT needs 3V3, 5V, GND, SDA (pin 3), SCL (pin 5) and, going by the script's own pin notes, GPIO23 (pin 16) for the joystick; the program also treats GPIO24 as taken. If your HAT wires already use pin 4 or 17, use the other 5V pin (2) or 3V3 pin (1). If a power pin is taken on both, splice.

**Port board.** (With the parts on hand the ADC is the Freenove ADS7830 board instead of the ADS1115: wiring at the top, "Built with the parts on hand".) A small piece of protoboard on the wrist holds the box header, the ADS1115 breakout, a 1 kΩ resistor in the DO line, a 10 µF capacitor across 5V-GND near the header, and the switch for pin 12. **Switch for pin 12:** a 2N3906 PNP with its emitter on 3.3 V and its collector on port pin 12. Its base goes through 1 kΩ to GPIO26, and a 10 kΩ resistor from base to emitter keeps it off while the Pi boots. GPIO26 LOW = on. It can supply about 30 mA, plenty for the water board. The Pi's SDA/SCL wires come to this board, and the Sense HAT's SDA/SCL jumpers plug into two pass-through pins on it, so one Pi pin feeds both. The ADS1115 (address 0x48) does not clash with the Sense HAT's I2C chips (0x1C, 0x29, 0x46, 0x5C, 0x5F, 0x6A). ADS1115 wiring: VDD to 3.3 V (never 5 V, or its inputs could pass 5 V on), GND, SDA, SCL, ADDR to GND, A0 to port pin 8. A1-A3 stay free for later boards.

**ID EEPROM (v10.3, recommended for every new adapter).** Put a 24C02 (DIP-8) on the adapter: pin 1 (A0) to **port pin 4** (GND in port 1, pulled high in port 2, so the chip answers at 0x50 or 0x51); pins 2, 3 (A1, A2), 4 (GND) and 7 (WP) to port pin 3 (GND); pin 5 (SDA) to port pin 5; pin 6 (SCL) to port pin 6; pin 8 (VCC) to port pin 1 (3.3 V); a 100 nF capacitor between pins 8 and 4. No pull-up resistors are needed, because the bus already has them. Leave the ID pins open. Program it once with `--write-id <name>` (section "What was new in v10.3"). The Pi checks for it every half second, so plugging an EEPROM adapter in is noticed within about a second.

**Old ID pins (adapters without an EEPROM).** The Pi pulls ID0, ID1 and ID2 up internally. An adapter grounds them with wire jumpers:

| ID0 | ID1 | ID2 | Board |
|---|---|---|---|
| open | open | open | nothing plugged in |
| GND | open | open | thermistor |
| open | GND | open | flame / IR |
| GND | GND | open | gas |
| open | open | GND | water level (v10.1) |
| GND | open | GND | hall-effect magnet sensor (v10.2) |
| open | GND | GND | slot photo interrupter (v10.2) |
| GND | GND | GND | MQ-135 bad air (v10.3) |

**Adapters.** Each one is a 2x6 IDC plug (or a 2x6 header on a scrap of protoboard) with short leads to the board's own pins. Port pins an adapter doesn't use stay open:

| Board | Board pin -> port pin | Extra parts on the adapter |
|---|---|---|
| Thermistor (KY-028 style, 4 pins: AO G + DO) | + -> 1 (3.3 V), G -> 3, DO -> 7, AO -> 8 | ID0 jumper to GND |
| Flame / IR (4 pins: AO G + DO) | + -> 1 (3.3 V), G -> 3, DO -> 7, AO -> 8 | ID1 jumper to GND |
| MQ-2 gas, blue 4-pin (AO DO GND VCC) | VCC -> 2 (5 V), GND -> 3, DO -> 7, AO -> 10 kΩ -> 8 | 15 kΩ from port 7 to GND; 20 kΩ from port 8 to GND; ID0 and ID1 jumpers to GND (or an EEPROM "gas") |
| MQ-135 bad air, Flying-Fish (AO DO GND VCC) | same as the blue MQ-2 | same resistors; all three ID jumpers to GND (or an EEPROM "air") |
| Spare red Keyes MQ-2, 3-pin (GND VCC OUT) | VCC -> 2 (5 V), GND -> 3, OUT -> 10 kΩ -> 8 | 20 kΩ from port 8 to GND; port 7 tied to port 1; set `GAS_HAS_DO = False` |
| Water level, 3-pin (- + S) | + -> 12 (switched 3.3 V), - -> 3, S -> 8 | ID2 jumper to GND |
| Hall effect A3144, MH board (AO DO GND VCC) | VCC -> 2 (5 V), GND -> 3, DO -> 7, AO open | 15 kΩ from port 7 to GND; ID0 and ID2 jumpers to GND |
| Slot photo interrupter, MH board (AO DO GND VCC) | VCC -> 1 (3.3 V), GND -> 3, DO -> 7, AO open | ID1 and ID2 jumpers to GND |
| Sound, knock, IR obstacle, tilt, reed (LM393 DO boards) | VCC -> 1 (3.3 V), GND -> 3, DO -> 7, AO open | EEPROM named `sound`, `knock`, `obstacle`, `tilt` or `reed` |
| Raindrop board (with its separate sensing plate) | VCC -> 1 (3.3 V), GND -> 3, DO -> 7, AO -> 8 | EEPROM named `rain` |

Why the difference: most boards work from 3.3 V, so powering them from 3.3 V keeps DO and AO safe for the Pi. The MQ boards' heaters need 5 V (about 150 mA each, roughly 0.75 W, so they shorten battery life), and their AO and DO can reach 5 V. On AO, the 10 kΩ / 20 kΩ divider brings 5 V down to 3.33 V. On DO, the board already has its own 10 kΩ pull-up to 5 V, so the 15 kΩ resistor to ground makes "high" about 3.0 V. **Measure port pin 7 with no gas present before plugging into the Pi: it must be under 3.3 V.** If it isn't, use 10 kΩ instead (about 2.5 V).

**Swapping boards.** Unplug and plug with care, or power down first. The keyed header stops a reversed plug, which would put 5 V onto a signal pin. Never wire a 5 V-powered board's DO or AO straight to the port.

### Port 2 (two modules at once)

**Port 2 pinout:** the same 2x6 box header, same key direction, same pin numbers as port 1. Pins 1-3 (3.3 V, 5 V, GND) and 5-6 (SDA, SCL) are wired in parallel with port 1. **Pin 4 is different:** on port 2 it is the EEPROM address strap, not a second GND.

| Port 2 pin | Signal | Goes to | Pi header pin |
|---:|---|---|---:|
| 1-3 | 3.3 V, 5 V, GND | same rails as port 1 | (shared) |
| 4 | ADDR | **1 kΩ to 3.3 V**, only for EEPROM adapters (port 1's pin 4 stays on GND); with ID jumpers leave it open | (none) |
| 5, 6 | SDA, SCL | same bus as port 1 | 3, 5 (shared) |
| 7 | DO | 1 kΩ series resistor, then GPIO10 | 19 |
| 8 | AO | ADC input A1 (ADS7830 board) | (none, via ADC) |
| 9 | ID0 | GPIO9 | 21 |
| 10 | ID1 | GPIO11 | 23 |
| 11 | ID2 | GPIO8 | 24 |
| 12 | switched 3.3 V | second 2N3906 collector; base via 1 kΩ to GPIO7 (10 kΩ base to emitter) | 26 |

Pi pins 19, 21, 23, 24 and 26 sit together, so port 2's five jumpers are one tidy bundle. They are SPI0's pins: leave SPI turned off in `raspi-config` (the default). Nothing else in this build uses SPI unless you go back to the nRF24 radio, which then takes port 2's pins (the program switches port 2 off).

**EEPROM adapters: one wire changes.** The 24C02's A0 (chip pin 1) goes to **port pin 4** instead of GND; A1, A2, GND and WP (chip pins 2, 3, 4, 7) stay on port pin 3. In port 1 that makes 0x50 (pin 4 is GND there), in port 2 it makes 0x51 (pin 4 is pulled high there). Nothing on an adapter is wired to pin 4 otherwise, and the 1 kΩ means a board that did ground pin 4 only draws 3.3 mA. ID-jumper adapters don't change.

**Where the boards go (bracer v5):** each dock compartment takes a small header board (the 2x6 header, its 1 kΩ DO resistor and 10 µF). Port 1's sits in the dock on the port side, port 2's in the new dock on the audio side. The hub board (the ADS7830 board, both 2N3906 switches, the pin 4 strap if you use EEPROMs, and the SDA/SCL pass-through) and the motor/buzzer board sit in the new port-side pod. Sizes are in `enclosure/v5/README_bracer_v5.md`.

**Adapters stay interchangeable.** The same adapter works in either port. A sled goes into dock 2 the same way up as into dock 1 (board facing out), and the sled's plug pocket fixes the plug's orientation, so it can't go in reversed.

**Hot-swapping.** The program is built for it, but the plug is not hot-plug rated: push the sled in straight and fully. For the 5 V MQ boards, plug in with the S view open and watch the warm-up start.

**Without an ADC.** Leave it out and the port still works: detection, the DO alerts for thermistor and flame, the S view and the log. Gas and MQ-135 alarm on DO without it, but have no level graph. The water board (and the spare Keyes gas board) shows a yellow X in the S view, because its only output is analog. The water board is then never powered.

## 3c. Second screen: 16x2 I2C LCD

The LCD is a standard 1602 (HD44780) with a PCF8574 I2C backpack soldered on the back. Its 16 pads along the top edge stay empty; only the backpack's 4 pins are used.

| Backpack pin | Goes to | Why |
|---|---|---|
| GND | GND | |
| VCC | **5 V through a 2N3904 wired as a diode**: base and collector joined to 5 V, emitter to VCC. That gives about 4.3 V. | See "Why 4.3 V" below |
| SDA | the shared SDA (Pi pin 3), on the hub board's pass-through | same bus as the Sense HAT |
| SCL | the shared SCL (Pi pin 5) | |

The wires: four female-female jumper wires from the backpack's pins (they point to the wrist end of the LCD wing), out of the wing's open bottom, along the top of the port pod lid and in through its notch at the elbow end to the hub board. On the hub board, a 1x4 pin header (GND, LCD VCC, SDA, SCL) takes them, with the 2N3904 beside it. Or solder the four wires straight to the board. Unplug the four wires at the backpack when you open the Pi lid.

**Why 4.3 V and not 5 V.** The Pi's I2C bus runs at 3.3 V. At 5 V, the PCF8574 counts a "high" only from 3.5 V (0.7 x VCC), so the Pi's 3.3 V is slightly too low and the backpack can miss bits. At about 4.3 V its threshold drops to about 3.0 V, so 3.3 V reads cleanly. The LCD itself works at 4.3 V; just turn the contrast pot a little further. At 3.3 V most of these LCDs show nothing, so don't power it from 3.3 V. The 2N3904 is the same "spare transistor as a diode" trick the motor driver uses, and the backpack draws only about 20-30 mA, well inside its rating.

**The backpack's own pull-up resistors.** Most backpacks have two pull-ups from SDA and SCL to their VCC. With VCC at about 4.3 V, they would lift the whole bus (and the Sense HAT's chips) a little above 3.3 V. Check before wiring it to the Pi, with the backpack unpowered: measure the resistance from its SDA pin to its VCC pin, and from SCL to VCC.
- **About 10 kΩ or more, or nothing:** leave them. The bus stays at about 3.45 V or less, within what the chips accept.
- **About 4.7 kΩ (marked 472) or less:** take those two resistors off (desolder them, or lift one end with the iron). The Pi has its own 1.8 kΩ pull-ups to 3.3 V, so the bus doesn't need them.

**Address.** The backpack answers at **0x27** (PCF8574T) or **0x3F** (PCF8574AT). The program tries both, then the rest of 0x20-0x27 and 0x38-0x3F, so changed address jumpers still work. Nothing else on the bus uses those addresses: Sense HAT 0x1C, 0x29, 0x46, 0x5C, 0x5F, 0x6A; ADS7830 0x4B (tries 0x48-0x4A); DAC 0x4C/0x4D; ID EEPROMs 0x50/0x51 (off by default). `i2cdetect -y 1` should list it once it's wired.

**First power-up.** You should see the backlight. If the text is missing, turn the blue contrast pot on the backpack slowly until characters appear. If the backlight stays off, check the backpack's backlight jumper (a 2-pin jumper next to the pins) is fitted. If `errors.log` never says `lcd: found at 0x..`, run `i2cdetect -y 1` and check SDA/SCL aren't swapped.

**Power:** about 25 mA with the backlight on, about 3 mA with it off.

## 3b. Voice notes: ISD1820 board and gateway capture (v10.5)

Drawing: `voice_notes_wiring_v10_5.png`. The DAC, amp and speaker are unchanged from `v12/dac_audio_wiring.png` (GPIO18 BCK, GPIO19 LRCK, GPIO21 DIN; `dtoverlay=hifiberry-dacplus-std`).

**ISD1820 board to the Pi** (power it from **3.3 V**, so its pins match the Pi's 3.3 V logic; the board is sold for 3–5 V):

| ISD1820 pin | Connect to | Through |
|---|---|---|
| VCC | 3V3 rail on the port board | direct |
| GND | GND rail on the port board | direct |
| REC | Pi pin 29 (GPIO5, `ISD_REC_PIN`) | **1 kΩ** |
| P-E (PLAYE) | Pi pin 31 (GPIO6, `ISD_PLAYE_PIN`) | **1 kΩ** |
| P-L (PLAYL) | Pi pin 33 (GPIO13, `ISD_PLAYL_PIN`) | **1 kΩ** |
| SP+ | the gateway network below | **1 kΩ** |
| SP- | **nothing** | never connect SP- (or SP+) straight to GND: the outputs are driven |
| FT | nothing | |

The three 1 kΩ resistors protect the Pi: the board's own REC/PLAY buttons connect those pins to VCC, so pressing one while the Pi holds the pin low would short the GPIO. With 1 kΩ it is only 3.3 mA. Pins 29, 31 and 33 are on the same side of the header, two rows apart. Pi pin 30, 34 or 39 is a handy GND.

**SP+ to the gateway ESP32** (a scrap of protoboard on the gateway's headers, or on the ISD1820 board):

```
ISD1820 SP+ ── 1k ──┬────────────── ESP32 GPIO34 (D34)
                    ├── 1k ──────── ESP32 3V3
                    ├── 1k ──────── ESP32 GND
                    └── 100 nF ──── ESP32 GND     (two 100 nF in parallel if you have them)
ISD1820 GND ─────────────────────── ESP32 GND     (a ground wire next to the signal keeps it quiet)
```

- The three 1 kΩ resistors hold GPIO34 at 1.65 V and scale SP+ down to a third: SP+ from 0 to 3.3 V gives 1.1 to 2.2 V at GPIO34. That stays well inside 3.3 V even if the ISD1820 were ever powered from 5 V (1.1 to 2.8 V).
- The 100 nF capacitor is the anti-alias filter: about 4.8 kHz with one, 2.4 kHz with two. The ISD1820 itself only carries about 2.6 kHz.
- GPIO34 is input-only and on ADC1. **Don't move it to an ADC2 pin** (GPIO0, 2, 4, 12–15, 25–27): ADC2 can't be read while ESP-NOW is running.
- The gateway still needs nothing else. It is powered by the Pi's USB port as before.
- **Speaker:** none on the ISD1820. Your speaker goes on the amp after the DAC.

**Pin check:** GPIO5, 6 and 13 are free. Module port: GPIO2, 3, 4, 17, 22, 26, 27; port 2: GPIO7, 8, 9, 10, 11. DAC: GPIO18, 19, 21 (keep GPIO20 free). Sense HAT: GPIO2, 3, 23, 24. nRF24 (only if used): GPIO8–11, 25, which switches port 2 off. No other clashes.

**Software:** `aplay` comes from `alsa-utils`, which Raspberry Pi OS normally has. If not: `sudo apt install alsa-utils`. After adding the overlay and rebooting, `aplay -l` should list `sndrpihifiberry`. Test the speaker with `speaker-test -D plughw:CARD=sndrpihifiberry,DEV=0 -c 1 -t sine -f 800 -l 1`. If your card has a different name, set `AUDIO_DEVICE`.

## 4. ESP-NOW tripwire: node and gateway

Three ESP32 boards are used. The **two nodes** (`urbex_tripwire_node_espnow.ino`, flashed once with `NODE_ID 1` and once with `NODE_ID 2`) are the two identical protoboard units that face each other across the opening: each carries a laser and a phototransistor side by side at the top, so each node's laser hits the other node's sensor and either node can raise the alarm. The **gateway** (`urbex_gateway_espnow.ino`) stays plugged into the Pi, receives both nodes' ESP-NOW packets and prints them to the Pi as text lines, and forwards the Pi's commands (arm, disarm, acknowledge, identify) to both nodes. Both need the Arduino IDE with the **esp32** board package, version **3.x**. The nodes also need the **MFRC522v2** library (GithubCommunity) from the Library Manager. In the Arduino IDE each sketch must sit in a folder of the same name, as delivered. No nRF24 radios are needed in this setup.

**Pairing (once).**
1. Upload the gateway sketch and open its serial monitor at 115200 baud. It prints `I GATEWAY MAC aa:bb:cc:dd:ee:ff`.
2. Put that MAC in `GATEWAY_MAC` in the node sketch and upload the node. Its serial monitor prints `This node's MAC: ...`.
3. Flash node 1 (`NODE_ID 1`) and node 2 (`NODE_ID 2`) with the gateway's MAC in `GATEWAY_MAC`, read each node's MAC from its serial monitor, put them in `NODE_MACS` (first and second entry) in the gateway sketch and upload the gateway again.
4. Keep `ESPNOW_CHANNEL`, `ESPNOW_LONG_RANGE` and the encryption settings identical in both sketches. The gateway prints `I rx=... tx=... txfail=...` every 10 seconds, which shows whether frames are getting through. The Pi's R view then shows the node's state.

**ESP-NOW notes.**
- **Range and options:** ESP-NOW runs on the 2.4 GHz Wi-Fi radio. `ESPNOW_LONG_RANGE = true` switches both boards to the ESP32's long-range mode (more range and wall penetration, lower speed); leave it off until the plain link works. `ESPNOW_ENCRYPT = true` turns on ESP-NOW encryption; change the 16-byte keys from the defaults in both sketches, and enable it only after the link works.
- **Power:** with Wi-Fi on, a node draws roughly 80-120 mA continuously (my estimate, not measured), so a 2500 mAh cell lasts about a day. Use a bigger battery or a power bank for long deployments. This is a real cost compared with the nRF24 version.
- **Pins:** analog inputs must stay on ADC1 pins (32-39) because ADC2 does not work while Wi-Fi is on. The pins in this document already follow that.

| Part | Signal | ESP32 GPIO |
|---|---|---:|
| RC522 RFID (default SPI bus) | SCK / MISO / MOSI | 18 / 19 / 23 |
| RC522 RFID | SDA(SS) / RST | 5 / 27 |
| Laser module | GPIO25 via 1 kOhm and a 2N3904 NPN (laser `S` and middle pins to 5 V, `-` pin to the collector, emitter to GND) | **on all the time** |
| BPW77NA phototransistor | emitter node (analog) | 34 (ADC1, input-only) |
| Battery divider | midpoint | 35 |
| Auxiliary analog module (optional) | analog output | 32 |
| Status LED / siren (optional) | control | 2 / 26 |

**RC522 RFID reader.** With no radio on the SPI bus, the reader simply uses the ESP32's default SPI pins and shares nothing. Power it from **3.3 V only** (never 5 V). Pins: 3.3V to 3V3, GND to GND, SCK to GPIO18, MISO to GPIO19, MOSI to GPIO23, SDA (SS) to GPIO5, RST to GPIO27; leave IRQ unconnected. MFRC522v2 does not drive the RST pin, so the sketch pulses it itself. Tap a card and the serial monitor prints its UID; copy it into `AUTH_UIDS`. MIFARE card UIDs can be cloned, so this only keeps honest people honest.

**Laser (on each board).** The laser is switched on at boot and never turned off, even while the node is DISARMED, because the OTHER board's phototransistor needs the beam. Wire GPIO25 through 1 kOhm to the base of a 2N3904, emitter to GND, collector to the laser's `-` pin, and the laser's `S` pin (and the middle pin, if your module needs it) to the 5 V rail from the boost converter (labels vary between boards, so verify yours). It draws about 30 mA, which the 18650 and boost converter handle easily.

Because the lasers are always on, arming just checks that the beam is arriving, and a dead laser on the other board looks like a broken beam and raises a trip alarm (a fail-safe, not a bug). Mount both boards rigidly and aim them carefully; a small movement can drop the beam off the phototransistor's narrow field of view. Each board also sees stray light from its own laser only if something reflects it back, so keep reflective surfaces away from the beam path.

Layout: stand the boards vertically, one on each side of the opening and facing each other, with the second board turned around so that its laser is opposite the first board's sensor (laser on the right of one board lines up with the sensor on the left of the other).

It is a roughly 5 mW 650 nm laser: never aim it at eyes or into spaces where people or reflective surfaces may be.

**BPW77NA phototransistor (beam receiver).** Wire it as an emitter follower so the voltage on GPIO34 **rises** when the laser hits it:

```
3V3 --- collector [BPW77NA] emitter ---+--- GPIO34
                                       +--[10 kOhm]--- GND      (base lead left unconnected)
```

- The datasheet text does not state the lead order; check the package drawing in the datasheet. A swapped collector/emitter is harmless at 3.3 V but gives almost no signal. Set `DEBUG_BEAM` to `true` and watch the serial monitor while you aim the laser at it.
- It switches in a few microseconds, so the 30 ms trip debounce is the limiting factor, not the sensor. It is most sensitive to 850 nm infrared but responds well to the 650 nm red laser.
- The lens only accepts light from about +/-10 degrees ahead, so aim it carefully and put it in a short black tube to cut ambient light (sunlight and other IR sources count too).
- `TRIP_FRACTION` (default 0.50) trips when the reading falls below 50% of the baseline measured at arming. If strong ambient light means the laser adds little to the reading, raise it toward 0.85. Try 4.7 kOhm instead of 10 kOhm if the reading saturates.

**Battery sense.** Two 100 kOhm resistors in series from the battery `+` to GND, midpoint to GPIO35. The sketch doubles the reading, so keep the divider 1:1.

**Auxiliary analog module.** Disabled by default (`ENABLE_AUX = false`) because a floating ADC pin reads noise and would raise false alerts. If you wire one, set it to `true`, keep its output at or below 3.3 V (MQ-type modules can output up to 5 V, so use a divider), and tune `AUX_ALERT_LEVEL`. Hobby gas sensors are **not** suitable for confined-space safety; use a certified multi-gas monitor.

**Sketch settings worth knowing**

| Constant | Default | Purpose |
|---|---:|---|
| `NODE_ID` | `1` | Sent in every packet |
| `GATEWAY_MAC` / `NODE_MACS` | zeros | Set during pairing (node sketch / gateway sketch). A zero MAC in the gateway is skipped |
| `ESPNOW_CHANNEL` / `ESPNOW_LONG_RANGE` / `ESPNOW_ENCRYPT` | `1` / `false` / `false` | Must be identical in both sketches |
| `NETWORK_KEY` | `0x5A` | Must equal `TRIPWIRE_NETWORK_KEY` in v9 (a checksum seed, not encryption) |
| `EXIT_DELAY_MS` | `8000` | Walk-away time after arming, laser on |
| `MIN_BEAM_LEVEL` | `600` | Below this at arming the node reports an alignment fault |
| `TRIP_FRACTION` | `0.50` | Trip threshold as a fraction of the armed baseline |
| `TRIP_DEBOUNCE_MS` | `30` | The beam must stay broken this long |
| `PIN_LASER` | `25` | Laser driver pin; the laser stays on from boot |
| `ENABLE_LOCAL_SIREN` | `false` | `false` = silent, alert goes to the wrist only |
| `ENABLE_AUX` / `DEBUG_BEAM` | `false` / `false` | Optional analog module / serial beam readout |

**Link details.** The node sends 13-byte packets (magic byte `0xA7`, a checksum at the end) to the gateway: a heartbeat every 2 seconds, faster while tripped, and an event packet that is retried every 100 ms until ESP-NOW reports it delivered. The Pi sends 4-byte commands, which it repeats about once a second until the node reports the requested state. Serial lines between the gateway and the Pi are plain text: `P` plus 26 hex characters for a packet, `C` plus 8 hex characters for a command, `G` once a second as a heartbeat, and `I ...` for information. You can watch them in any serial monitor (close it before starting the Pi program, since only one program can use the port). The checksum detects errors; it is not authentication.

**Bring-up order.** Power the pieces up one at a time: the gateway first (check its serial monitor and pair it), then the node, then RFID, then the phototransistor with the laser unit switched on across the gap. Check the beam reading with `DEBUG_BEAM`, then arm from the wrist (R menu, UP) and watch the node state on the LED matrix. If the R view stays blank, check that the gateway prints `P...` lines when the node is powered, and that the Pi user is in the `dialout` group.

**Using nRF24 instead.** The older sketch `urbex_tripwire_node.ino` and the nRF24 modules still work: set `TRIPWIRE_TRANSPORT = "nrf24"` in the Pi program, install `pyrf24`, enable SPI, and follow the wiring in the sketch's comments (radio CE/CSN on GPIO16/17, shared SPI 18/19/23, RC522 on its own pins). That path is unchanged and unaffected by the gateway.

## 5. Complete feature and menu list in v10.6

The main menu uses the Sense HAT joystick to move through these 22 modes. The letter shown is the menu shortcut displayed on the LED matrix.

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
| **B** | Navigation | Way back out (trail), silent compass, node finder and exit beacon. LEFT/RIGHT pick the page. See `NAVIGATION_v10_6.md` |
| **M** | Exploration markers | UP records point of interest, RIGHT caution, LEFT discovery, DOWN general note |
| **R** | Tripwire remote/status | Displays both ESP32 nodes' state/link/battery (one half of the centre block each); UP arm, DOWN disarm, LEFT acknowledge/silence, RIGHT identify |
| **S** | Sensor module | Shows the plugged-in sensor board, its alarm output and the last 8 s of readings; LEFT/RIGHT choose the board by hand, UP calibrates, DOWN inverts DO. See section 5b |
| **Y** | Keyboard | Coloured 8x8 keyboard that types into the Pi and saves what you typed; see section 5a |
| **N** | Voice notes (v10.5) | Hold UP to record on the ISD1820; saved to the Pi as a WAV tied to your last marker; DOWN plays through the DAC; see section 5d |
| **Z** | Pixel cat (v10.6) | A cat that sleeps when you're still, perks up on alerts and hisses when gas readings rise; UP pets, LEFT/RIGHT coat; see section 5e |
| **A** | Environmental threshold alert | Warns when configured temperature or humidity thresholds are exceeded; advisory only, not a safety monitor |
| **I** | Check-in timer (v10.4) | "Back in" countdown with a heads-up, a yellow countdown at the deadline and an OVERDUE alarm; see section 5c |
| **F** | Man-down (v10.4) | Fall and no-movement watch with a pre-alarm and an SOS alarm; see section 5c |
| **G** | Games | Opens a submenu of 11 games: Snake, Marble Maze, Chess, Pong, Tetris, Breakout, Minesweeper, Tic-Tac-Toe, Simon Says, Flappy Bird and 2048 |

### K — Time tools submenu

| Tool | Controls / behaviour |
|---|---|
| Clock | Displays local system time in the LED matrix's BCD-style layout |
| Stopwatch | UP starts/pauses; DOWN resets |
| Countdown timer | Starts with a 5-minute preset. UP starts/pauses; DOWN resets; LEFT/RIGHT adjust by one minute while stopped (1–99 minutes) |
| Interval timer | Alternates WORK and REST phases; defaults to 25 minutes work and 5 minutes rest. UP starts/pauses; DOWN resets to WORK; LEFT/RIGHT adjust work duration while stopped |

### G — Games submenu

The submenu letters are: **S** Snake, **M** Marble Maze, **C** Chess, **P** Pong, **T** Tetris, **O** Breakout, **N** Minesweeper, **X** Tic-Tac-Toe, **I** Simon Says, **F** Flappy Bird, **2** 2048, **B** Back. Joystick directions move through the list; centre starts the selected game. A short centre press leaves a game for the submenu, except in the games marked "hold centre" below.

| Game | Controls | Notes |
|---|---|---|
| **Snake** | Joystick steers; UP restarts after game over | Best score in `snake_high_score.txt` |
| **Marble Maze** | Tilt the Sense HAT; UP after a win advances | 15 levels, wraps to level 1 after the last; holes send the marble back to the start |
| **Chess** | Joystick moves the red cursor; centre selects/moves; **hold centre 2.5 to under 3 s to leave** | You are White vs a basic one-ply CPU (Black). Check, checkmate, stalemate, castling, en passant, auto-queen. Yellow = selected square |
| **Pong** | LEFT/RIGHT or tilt moves your cyan paddle (bottom); UP restarts | You vs the red CPU paddle (top). First to 5 wins. Ball speeds up with each hit and angles off the paddle's end cells. Scores show as dots (red row 2 = CPU, green row 5 = you) during the pause after each point |
| **Tetris** | LEFT/RIGHT move, UP rotate (with small wall kicks), DOWN drops one row; UP restarts after game over | 8×8 well with the seven standard pieces. Settled blocks are dimmer than the falling piece. Clearing lines scores more and speeds up the drop. Red X = game over |
| **Breakout** | LEFT/RIGHT or tilt moves the paddle; UP launches the ball (and restarts after game over) | 3 rows of bricks (red, orange, yellow), 3 lives (blue dots shown before launch). Each cleared wall starts a faster one |
| **Minesweeper** | Joystick moves the blinking white cursor; short centre = reveal; **hold centre 0.8–2.5 s = flag/unflag**; **hold centre 2.5 to under 3 s to leave** | 8 mines. The first reveal is always safe. Blue = hidden, magenta = flag, dark grey = empty, 1 green, 2 yellow, 3 orange, 4 red. After a win or loss, centre starts a new game |
| **Tic-Tac-Toe** | Joystick moves the blinking cursor; centre places your X (red); **hold centre 2.5 to under 3 s to leave** | CPU plays O (cyan) with minimax plus occasional deliberate slips. The starting player alternates. The winning line flashes. After a result, centre starts a new game |
| **Simon Says** | Watch the sequence, then repeat it: UP green, RIGHT red, DOWN yellow, LEFT blue; UP restarts after a miss | A faint white X appears when it is your turn. Sequences grow by one each round and play faster as they lengthen |
| **Flappy Bird** | UP flaps (first flap starts the game; UP restarts after a crash) | The yellow bird must pass through 3-row gaps in the green pipes. Hitting a pipe or the floor ends the game |
| **2048** | Joystick slides all tiles; UP restarts after game over | Each 2×2 block is one tile: blue 2, cyan 4, green 8, lime 16, yellow 32, orange 64, red 128, pink 256, purple 512, rose 1024, white 2048. Scrolls "2048!" once on reaching it and keeps going |

Game-over screens scroll `SCORE n BEST m` once (this briefly blocks the display) and then show a red X where relevant. Best scores for Tetris, Breakout, Simon, Flappy Bird and 2048 are saved automatically (see section 9). If `HAPTIC_PIN` or `BUZZER_PIN` is configured, the wrist buzzes on game-over, scoring and other key events.

### Q — Colour test controls

- RIGHT cycles through `steps`, `ramp`, and `sweep` modes.
- In `steps`, UP/DOWN change the animation speed; LEFT restarts the pass.
- In `ramp` or `sweep`, UP/DOWN select the named colour; LEFT scrolls its name.

### V — Camera controls

- UP captures a JPEG photo.
- RIGHT starts/stops video recording.
- DOWN stops an active recording.
- The LED matrix shows a coarse 8×8 live colour preview. Video is written as MP4 when the FFmpeg output is available, otherwise raw H.264. Camera support requires compatible camera hardware and the Trixie Picamera2/libcamera stack.

## 5a. Keyboard mode (menu letter `Y`)

The 8x8 matrix becomes a keyboard: 26 letters, each its own colour, plus **Tab** (grey), **Caps Lock** (pink, bright when on) and **Enter** (white). Layout in QWERTY order, 8 per row:

```
Q W E R T Y U I
O P A S D F G H
J K L Z X C V B
N M Tab Caps Enter Space Bksp
```

- Joystick moves the blinking cursor (wraps around). Tap the middle button to type the key.
- Hold the middle button for 0.6 s on one of the first ten letters (Q W E R T Y U I O P) and release: it types `1 2 3 4 5 6 7 8 9 0`. The cursor turns white once the hold is long enough.
- The four key rows are drawn on the lower half of the matrix. The top four rows show what you typed as colour dots, one per character in its key's colour (digits paler, space dark, Enter starts a new line, Backspace removes the last dot), 8 per line, scrolling after four lines.
- Hold the middle button 2.5-3 s to go back to the menu (3 s still shuts down). On exit (and on shutdown) the typed text is saved to `~/urbex_data/typed_<date>_<time>.txt`, the screen flashes green, and the buffer clears. Letters are saved in upper case while the pink Caps key is bright.
- The keys are sent to the Pi itself as a virtual USB keyboard (works in a desktop window or at the console). A red pixel in the bottom-right corner means typing is unavailable; see `~/urbex_data` error log.
- Setup: `sudo apt install python3-evdev`, then `sudo modprobe uinput` (add `uinput` to `/etc/modules-load.d/uinput.conf` to keep it). The script needs write access to `/dev/uinput`: run it as root, or add a udev rule `KERNEL=="uinput", GROUP="input", MODE="0660"` and put your user in the `input` group.
- Caps Lock sends the real Caps Lock key; the pink key only tracks presses, so it can differ from the OS if you toggle caps elsewhere.
- Leaving the mode needs the 2.5-3 s middle hold because a normal middle press types the key. To test without a desktop, run the program from a console: the keys type into that console.

## 5b. Sensor-module view (menu letter `S`)

> **Removed for now (2026-12-14):** no `S` or `2` view while `MODULE_PORT_ENABLED = False`.

**Screen:**

- **Top row:** columns 0-5 show the board's colour (orange = thermistor, red-orange = flame, yellow-green = gas, blue = water, purple = hall, aqua = slot, grey = nothing). Column 6 is green when the ADS1115 answered, dim red when not. Column 7 is white when the ID pins chose the board, blue when you picked it by hand.
- **Second row:** the board's digital output. Red = active (over the pot's threshold), dim green = idle, dark = the board has no DO. A magenta pixel at the right end means you inverted DO.
- **Rows 3-8:** the last 8 seconds, one column per second, newest on the right. With the ADS1115 each column is a bar: thermistor 0-60 °C, flame strength 0-100 %, water 0-100 % of 3.3 V (dry = empty; it rises as more of the traces are wet), gas from 1x to 3x the clean-air baseline (red bar = DO was active that second). Without the ADS1115, and always for the hall and slot boards, a column turns fully red for each second that DO was active.
- **Gas warm-up:** blue fills the lower area over 2 minutes while the heater warms, with a blinking cyan corner. The last 10 seconds of warm-up become the clean-air baseline.
- **Grey dash:** no board. **Red X:** the GPIO pins could not be opened (see `errors.log`). **Yellow X:** water board (or the spare Keyes gas board) without the ADS1115. **Yellow ?:** an EEPROM that is blank or holds a name this version doesn't know.

**Joystick:**

- **LEFT / RIGHT:** step through `auto` (EEPROM / ID pins), then every module, then `none`. The letter shown for a second: A auto, T thermistor, F flame, G gas, W water, H hall, I slot, Q MQ-135, S sound, K knock, O obstacle, L tilt, D reed, R rain, N none. The choice is saved in `module_settings.json`. Use `auto` once your adapters have their ID jumpers.
- **UP:** calibrate. For the thermistor, it sets an offset so the reading matches the Sense HAT temperature (let both settle first). For gas and MQ-135, it takes a new clean-air baseline (only in fresh air, after warm-up). Green flash = done, red = nothing to calibrate.
- **DOWN:** invert this board's DO (magenta flash = inverted, white = normal). These boards' DO usually goes low when their second LED lights; if the S view shows red when the board's LED is off, press DOWN.

**Alerts** (in any menu): flame = flashing red-orange, gas = flashing yellow-green, "hot" = flashing orange, water = flashing blue, magnet = flashing purple, slot = flashing aqua, bad air = flashing gold, and each newer board flashes its own colour from the top row, each with a dark 2x2 centre so it can't be mistaken for a tripwire alarm. A tripwire alarm still beats a module alert. A joystick press silences it. It fires again only after the condition has cleared for 2 seconds. Each alert also writes a marker (`MODULE_FLAME`, `MODULE_GAS`, `MODULE_HOT`, `MODULE_WATER`, `MODULE_MAGNET`, `MODULE_SLOT`) to `markers.csv`.

- Flame: the board's DO (pot sets the sensitivity).
- Thermistor: the board's DO (pot sets the trip temperature), or the ADS1115 reading at or above `MODULE_TEMP_ALERT_C`.
- Hall: DO active (a magnet near the chip; DOWN inverts to "magnet gone"). The board's pot barely matters, because the A3144 itself switches on or off.
- Slot: DO active (slot blocked; DOWN inverts to "slot cleared").
- Water: S at or above `WATER_ALERT_LEVEL` (25 % of 3.3 V by default). The reading updates every 2 seconds, so the alert can come up to 2 seconds late.
- Gas and MQ-135: after warm-up only, DO active (the knob sets the threshold), or with the ADS1115 AO at or above `GAS_ALERT_RATIO` x the baseline.
- Sound, knock, IR obstacle, tilt, reed, rain: DO active (each board's knob sets its threshold). Sound and knock also count any short pulse.

**Two ports (split screen).** With a board in port 2 the S view splits: **rows 1-4 = port 1, rows 5-8 = port 2**. In each half the first row is the board colour (columns 0-5), ADC (column 6) and ID/hand (column 7), as above, and the next three rows are the last 8 seconds: bar height 0-3 for analog readings, a full red column for each second DO was active, a dim green floor while DO is idle. Warm-up fills the half's three rows with blue. Grey dash = no board, yellow dash = unknown or blank EEPROM, three yellow dots = the board needs the ADS1115, a red row = that port's GPIO failed. In the split view, LEFT/RIGHT/UP/DOWN still act on **port 1**; open the **`2`** view (next menu letter) to see port 2 full-screen and use the same controls on it. An empty port 2 gives the full port 1 view back.

**Hot-swap.** Plugging a board in or pulling one out from any other view (not a game, the keyboard, camera, voice notes, navigation or the time tools) opens the S view by itself, after one short buzz.

**Bring-up check:** plug each board in with the S view open. The top row should change colour within half a second. Then warm the thermistor with your fingers (the bars should rise; if they fall, set `THERM_NTC_TO_GND = False`), and wave a lighter flame at the flame sensor from a safe distance (the bars should rise and DO turn red; if the bars fall, tell me and I'll flip the flame maths). Dip the tip of the water board in a glass of water: the blue bars should rise and the alert should fire. Check with a meter that port pin 12 is at 0 V between readings. Bring a magnet to the hall board (it may need the right pole facing the chip's flat, labelled face): the second row should turn red. Put a card in the slot board's slot: the second row should turn red. If either is backwards, press DOWN.

**The gas board is not a safety device.** MQ sensors respond to many gases at once, drift with temperature and humidity, need a long first burn-in (typically 24-48 hours powered) to settle, and give no real ppm figure here, only "higher than when you started". If you power it up in bad air, the baseline is wrong. Carry a certified gas monitor for confined spaces.

## 5c. Check-in timer (`I`) and man-down (`F`) (v10.4)

**I view controls**

| State | UP | RIGHT | LEFT | DOWN |
|---|---|---|---|---|
| Stopped | start | preset +15 min | preset -15 min | - |
| Running | check in (full time again) | +15 min | - | press twice within 2 s to stop |

The screen shows the time like the K timer (binary-coded hours, minutes, seconds: the preset when stopped, the time left when running). Row 0 is a green bar of the time left. The two status pixels are yellow when stopped, green when running, orange in the last 10 minutes, and blink red after the first DOWN.

**F view controls:** UP arms it (when armed, UP runs a test pre-alarm so you can check the buzzer). LEFT/RIGHT change the still time by 1 minute (1-15). DOWN twice within 2 s turns it off.

The screen: row 0 is green when armed, dim red when off. Rows 1-2 have one white dot per minute of the still time. Rows 4-7 fill left to right (green, yellow, orange) as you stay still, reaching the end at the pre-alarm. The bottom-right pixel blinks red while it is watching a possible fall.

**Alerts, most urgent first** (each one takes over the screen in any menu, and the first press of any direction answers the top one and does nothing else):

| Alert | Looks like | A press |
|---|---|---|
| Man-down alarm | white SOS strobe, full brightness, long buzzes | silences it (man-down stays armed) |
| Check-in OVERDUE | red/blue flashing, long buzzes | silences it and stops the timer |
| Man-down pre-alarm | orange blink, row 0 = time left | cancels it |
| Check-in countdown | yellow blink, row 0 = time left | checks you in (full time again) |

These beat a tripwire alarm or a module alert on screen. Those still run underneath and show again after you answer. The 3-second heads-up blink sits below the tripwire and module alerts and does not take a press.


## 5d. Voice notes (menu letter `N`) (v10.5)

| Control | Action |
|---|---|
| **Hold UP** | Record on the ISD1820 (red mic, row 6 fills over 10 s). Let go to stop and save. At 10 s it stops by itself |
| LEFT / RIGHT | Older / newer note |
| DOWN | Play the selected note through the DAC (cyan, row 6 shows progress). DOWN again stops it |
| Centre | Back to the menu, as everywhere |

**Display:** gold mic = ready, red = recording, yellow = saving (row 6 = how much has arrived), cyan = playing, green flash = saved, orange flash = kept on the recorder only (or a press under 0.4 s, which is ignored). Row 7 shows up to 8 notes: teal = saved WAV, orange = recorder only, white = selected. Top-left **magenta** pixel: no gateway, so a new note would stay on the recorder only. Top-right **red** pixel: `aplay` was not found.

Recording is refused (short red flash) while a note is still saving. Starting a recording stops a note that is playing. An alarm beep replaces a playing note.

**Settings** (section 2): `VOICE_ENABLED`, `ISD_REC_PIN`, `ISD_PLAYE_PIN`, `ISD_PLAYL_PIN`, `VOICE_MAX_SECONDS` (10), `VOICE_MIN_SECONDS` (0.4), `VOICE_LINK_MARKER_SECONDS` (300), `AUDIO_ENABLED`, `AUDIO_DEVICE`, `AUDIO_ALERT_TONES`, `AUDIO_TONE_HZ`, `AUDIO_TONE_VOLUME`.

## 5e. Pixel cat (menu letter `Z`) (v10.6)

| Control | Action |
|---|---|
| UP | Pet the cat: two pink hearts for 2 s, and it wakes up |
| LEFT / RIGHT | Change coat: ginger, grey, white, black (saved in `cat.json`; the boot logo uses it too) |
| DOWN | Next page: cat, badges, speaker, personality, name (see 5f) |
| Centre | Back to the menu, as everywhere |

**Moods, strongest first:**

| Mood | Looks like | When |
|---|---|---|
| Hiss | Ears flat, red eyes, white fangs, shaking, coat turns redder | Gas or air board, warmed up, ratio ≥ 1.30 × clean air (calms below 1.25) |
| Alert | Ears up, tall yellow eyes | Any alarm or alert is on, and for 6 s after it is silenced; 3 s for small events |
| Wary | Ears back, brows down, yellow-green eyes | Gas or air ratio ≥ 1.15 × clean air (calms below 1.10) |
| Idle | Green eyes, blinks every few seconds, twitches an ear now and then | Awake, nothing going on |
| Asleep | Head down, eyes shut, dim and breathing, a blue z drifts along the top row | No wrist movement for 20 s |

The cat keeps track of its mood in every menu, so it can already be awake (or hissing) when you open Z. It only draws in the Z view: alarms and alerts always take the whole screen and the first press, exactly as in v10.5. The cat is not a gas detector: it only repeats what the MQ board says, and it says nothing while the heater warms up. Picture: `cat_moods_v10_6.png`.

## 5f. More cat: site moods, tricks, sounds, purr, name, badges and the tail timer

**No new parts.** Sounds use the DAC speaker from v10.5, the purr uses the vibration motor (`HAPTIC_PIN`) if you fitted one, and "dark" uses the light sensor on a Sense HAT **v2** (on a v1 board, the torch being on counts as dark).

**Moods from the site** (they sit under the gas and alert moods, which still win):

| Mood | Looks like | When |
|---|---|---|
| Nervous | Ears back, wide blue eyes, trembles every few seconds; too jumpy to fall asleep | Dark: light sensor "clear" below `CAT_DARK_LEVEL` (6), or the torch is on. Brave cats don't get nervous |
| Cold | Curled up low with the tail wrapped round, eyes shut, bluish coat, shivers now and then | Below `CAT_COLD_C` (8 °C, calibrated); uncurls at 9.5 °C |
| Sneezing | Head tips up "ah... ah...", then a shaking "achoo" with mouth open | Dusty air: gas or air board between 1.06 × and 1.15 × clean air. There is no dust sensor, so this is the MQ board picking up a little more than clean air |

**Idle tricks** (only when awake and nothing else is going on): chasing a grey pixel mouse along the bottom row (its eyes follow it, then it pounces), licking a paw, and looking left and right. No mouse while the tail timer is showing, since they share the bottom row.

**Personality** (personality page, LEFT/RIGHT): **lazy** naps after 10 s instead of 20 s and mostly grooms; **curious** does tricks most often; **brave** isn't nervous in the dark. The gas warnings are the same for every personality.

**Name** (name page, LEFT/RIGHT): PIXEL, MOCHI, SOOT, NOVA, RUST, ECHO, GHOST or BISCUIT. For your own name run `python3 urbex_wrist_computer_v10_6.py --cat-name Shadow` once (letters, digits and spaces, up to 10). `--cat-personality brave` sets the personality the same way. UP on either page scrolls the word across the screen.

**Sounds** through the DAC speaker, at `CAT_SOUND_VOLUME` (0.25, half the alarm beep): a meow for small events (tripwire armed, module plugged in), a soft "mrrp" once an alarm or alert has been silenced, a purr when you pet it, a chirp for a new badge, and a sneeze. At most one every 20 s, petting excepted. **Mute** on the speaker page (UP, LEFT or RIGHT toggles it; green waves = on, red cross = muted; saved). Cat sounds **never** play while any alarm, alert, check-in heads-up, countdown, man-down warning or SOS is on, or while another sound or a voice note is playing or recording. An alarm beep stops a cat sound at once.

**Purr on the wrist** (vibration motor only, never the buzzer): ten very short pulses in one second, nothing like an alarm buzz. It means **all OK**: when you pet the cat, and every 15 minutes during a check-in run while nothing is wrong (`CAT_PURR_OK_MINUTES`, 0 = off). It still purrs when muted. If an alarm wants the motor during a purr, the purr stops within about 50 ms and the alarm buzzes.

**Tail timer:** while a check-in run is on (menu I), the bottom row is the cat's tail. It starts full and gets shorter as the deadline comes closer, one pixel left near the end; the dark tip flicks in the last quarter. The check-in heads-up, countdown and OVERDUE alarm are unchanged and still take the whole screen.

**Badges** (badges page): three rows, each with four tiers that turn gold.

| Row | Counts | Tiers |
|---|---|---|
| Blue: floors | Climbs of 3 m (`CAT_FLOOR_METERS`) within 5 minutes, from the pressure sensor | 10, 50, 100, 500 |
| Green: sites | Each check-in run you start | 1, 5, 10, 25 |
| Purple: notes | Voice notes plus typed notes (Y view) | 1, 10, 25, 50 |

UP on the badges page scrolls the counts ("FLOORS 12 SITES 3 NOTES 7"). On the first start, notes you already have count. Slow weather changes and pressure noise don't add floors. A new tier makes gold sparkles in the corners and a chirp. Counts are saved in `cat.json`.

Info pages go back to the cat after 20 s without a press. Text scrolls without blocking the main loop, so alarms work as usual while it scrolls.

## 6. Joystick navigation and global controls

- In the main menu, RIGHT/DOWN move forward and LEFT/UP move backward through the menu.
- Press the joystick centre briefly to enter the selected mode. Press centre briefly again to return to the menu.
- In the Time Tools or Games submenu, directions move the selection; centre enters the selected item or chooses Back.
- **Games that use the centre button in play (Chess, Minesweeper, Tic-Tac-Toe):** a short centre press is the in-game action, so leave them by holding centre for 2.5 to under 3 seconds. All other games leave with a short centre press. Holding for 3 seconds always triggers the shutdown behaviour.
- **Chess controls:** while playing, UP/DOWN/LEFT/RIGHT move the red cursor one square. A short centre press selects a White piece, then selects its destination. Press centre on the selected square to cancel. Illegal moves are ignored; selecting another White piece changes the selection. After each legal White move, the computer replies automatically. After checkmate or stalemate, press centre to start a fresh game. Leave Chess by holding centre for 2.5 to under 3 seconds.
- Hold the joystick centre for about **3 seconds** to initiate shutdown. A hold shorter than 2.5 seconds is treated as a normal centre press when released.
- The screen automatically sleeps after 30 seconds of inactivity. A joystick press wakes it. Tilting in tilt-controlled games (Marble Maze, Pong, Breakout) counts as activity, so the screen no longer sleeps mid-game; the other games pause while the screen sleeps. Raise-to-wake also triggers when the device transitions into the face-up pose.
- During an active tripwire alarm or sensor-module alert, the first joystick press is consumed to acknowledge/silence it rather than operate the menu.
- The same goes for the v10.4 safety alerts (section 5c), and they come first. Every joystick press also counts as movement for man-down.

## 7. Touch pad (removed)

The TTP223B touch pad was removed in v9: there is no touch input code and no `TOUCH_PIN` setting. (In v10, GPIO17 is reused as the sensor-module port's DO line.) Everything the touch gestures used to do now has to come from the joystick:

- Alarm acknowledgement: any joystick press during an alarm.
- Arm/disarm: the R view (UP arm, DOWN disarm).
- Waking a sleeping screen: any joystick press.
- Quick exploration marker: mode M. 
- The torch overlay and SOS strobe were started only by double/triple tap, so **they currently cannot be started** (the code is still there, ready to be given a joystick trigger).

## 8. Tripwire behaviour and alerts

The Pi listens for node packets in a background thread (through the USB gateway, or directly with nRF24, where commands ride in the ACK payload of the node's next packet). With the two-board build it keeps a separate record for each node ID.

- **Node states:** DISARMED, ARMING, ARMED, TRIPPED, and FAULT.
- **Events:** trip, alignment fault, auxiliary alert, RFID denied, low battery, link lost, and link restored/state changes.
- **Link lost:** after 15 seconds without a packet from a node, that node's link is marked lost. If that node is armed (not disarmed) it raises a wrist alarm; the alarm clears when no node is lost any more.
- **Two nodes:** the overall state shown is the most urgent of the two (tripped, fault, arming, armed, disarmed). Each board trips and latches independently, so two boards tripping gives two alarms. Commands (arm, disarm, acknowledge) go to both boards and stay pending until both report the requested state.
- **Low battery:** warning threshold is 3500 mV by default.
- **Alarm display:** full-matrix flashing colour; trip is red, auxiliary alert orange, alignment fault yellow, and link lost magenta.
- **Acknowledgement:** a joystick press acknowledges the alarm. A trip acknowledgement sends the node an ACK command.
- **Optional haptic/buzzer:** configured outputs are pulsed with alert patterns. They are disabled by default.

The R view uses the centre block for node state (split into a left half for the lower node ID and a right half for the higher one once both have been heard), the left edge for link freshness, and the right edge for node battery. A red X indicates radio startup failure; a red corner pixel indicates a radio error.

## 9. Files and logs created by v10.6

The program creates `~/urbex_data` and stores its data there:

| Path | Contents |
|---|---|
| `~/urbex_data/wrist_log.csv` | Timestamp, temperature, humidity, pressure, relative elevation, step count, estimated distance; appended about every 5 seconds |
| `~/urbex_data/markers.csv` | Timestamp, marker label, step count, compass heading |
| `~/urbex_data/breadcrumbs.csv` | Timestamp, compass heading, cumulative steps; recorded about every 5 seconds while enabled |
| `~/urbex_data/nav.json`, `nav_trail.csv`, `nav_events.csv` | Navigation trail (breadcrumb positions in metres from the start) and its events: TRAIL_START, LEAD_OUT, SCAN results |
| `~/urbex_data/tripwire_events.csv` | Tripwire event, node state/battery/sensor values, steps, and heading |
| `~/urbex_data/modules.csv` | Sensor-module events (INSERTED, REMOVED, ALERT_x, ACK_x, CLEAR_x, BASELINE) and a READING row every 5 s: board, how it was chosen, raw DO, DO active, AO volts, value (°C, flame strength 0-1, water wet fraction 0-1, or gas x baseline), steps, port (1 or 2; older files have no Port column) |
| `~/urbex_data/module_settings.json` | Sensor-module hand choice, DO inversions and thermistor offset (port 1) |
| `~/urbex_data/module_settings_2.json` | The same for port 2 |
| `~/urbex_data/safety_events.csv` | v10.4 check-in and man-down events (CHECKIN_START, HEADSUP, DUE, CHECKED_IN, EXTENDED, STOPPED, OVERDUE, ACK, RESUMED, CLOCK_STEP; MANDOWN_ARMED, DISARMED, FALL_SUSPECT, FALL_CLEARED, WARN_STILL / WARN_FALL / WARN_TEST, CANCEL, ALARM, ACK) with detail, steps and heading |
| `~/urbex_data/alert_<kind>_<date>_<time>.txt` | Written on an OVERDUE or man-down alarm: time, deadline, steps, heading, elevation, temperature, last 10 markers and breadcrumbs |
| `~/urbex_data/checkin.json`, `mandown.json` | Check-in preset and running deadline; man-down still time |
| `~/urbex_data/.running.lock` | Empty file held while the program runs, so a second copy can't start (auto boot); safe to ignore |
| `~/urbex_data/errors.log` | Timestamped runtime, hardware, and radio errors |
| `~/urbex_data/mag_cal.json` | Magnetometer hard-iron calibration offsets |
| `~/urbex_data/typed_<date>_<time>.txt` | Text typed in keyboard mode, saved when you leave the mode or shut down |
| `~/urbex_data/snake_high_score.txt` | Snake high score |
| `~/urbex_data/tetris_high_score.txt`, `breakout_high_score.txt`, `simon_high_score.txt`, `flappy_high_score.txt`, `game2048_high_score.txt` | Best score for each of those games (plain-text integer; delete a file to reset it) |
| `~/urbex_data/voice_notes/note_<date>_<time>.wav` | Voice notes (v10.5): 16-bit mono WAV, 6400 samples/s |
| `~/urbex_data/voice_notes.csv` | One row per note: time, file, seconds, marker time, marker, status (`saved` or `recorder only (reason)`) |
| `~/urbex_data/cat.json` | Pixel cat: coat, personality, name, mute, badge counts |
| `~/urbex_data/photos/` | Captured JPEG photographs |
| `~/urbex_data/videos/` | MP4 or H.264 recordings |

## 10. Calibration, limitations, and safety notes

- **Compass calibration:** open C and press UP, then slowly rotate the wrist through a wide range of orientations for 20 seconds. Calibration is saved in `mag_cal.json`. Metal structures and nearby magnetic objects can still distort compass readings. Set `MAG_DECLINATION_DEG` for local magnetic declination if desired.
- **Temperature:** `TEMP_CAL_FACTOR = 1.9` is a tuning value, not a universal correction. Compare readings against a reference thermometer. A Sense HAT mounted directly above a Pi can read warm due to CPU heat.
- **Elevation:** this is a relative pressure-based estimate, not a GPS altitude measurement; weather changes affect pressure.
- **Pedometer/distance:** step detection is based on accelerometer magnitude, and estimated distance uses 0.75 m per step. Treat both as rough estimates.
- **Check-in and man-down (v10.4) cannot call for help.** They only make the wrist loud and bright and write a report. Always leave your route and return time with a person who will act if you don't check in. Man-down can miss a fall (a short impact between readings, or a fall where your arm keeps moving), and it will go off when you sit still. Test the thresholds on yourself first.
- **Safety alerts:** mode A checks temperature and humidity thresholds only. It does not detect hazardous gases, oxygen deficiency, structural hazards, or other dangers. Do not use this device as life-safety equipment.
- **Laser:** the tripwire laser is a roughly 5 mW 650 nm module. Never aim it at eyes, and keep it away from reflective surfaces and anywhere people may walk unaware.
- **Radio security:** the checksum key only detects accidental or foreign packet data. ESP-NOW traffic is unencrypted unless you set `ESPNOW_ENCRYPT = true` in both sketches (and change the keys); the nRF24 transport can never be encrypted. The nodes only accept commands from the paired gateway's MAC address, but MAC addresses can be spoofed. RFID card UIDs can be cloned. Do not rely on this hobby system to secure valuable property or protect people.
- **Camera:** the code configures a 1280×720 main stream and a 320×240 low-resolution preview stream. Still photos are captured from the configured camera pipeline; this is not a full-resolution still-specific pipeline.
- **Blocking displays:** some `SenseHat.show_message()` calls (for example, game result/level messages and colour names) block the main loop briefly. The radio runs in its own thread, but screen handling can be delayed while a message scrolls.
- **Graceful shutdown:** centre-hold invokes the shutdown animation and `sudo shutdown -h now`. Run with the permissions needed for that command, or adjust the shutdown method if you do not want the program to power off the Pi.

## 11. Features not currently implemented in v10.6

- Sensor modules: one board at a time; 13 board types are known (adding one takes a few lines in `MODULE_TYPES` plus an EEPROM name). I2C boards (AHT10, MPU-6050, BMP180) and the HC-SR04 are not supported yet. No ppm or calibrated gas values, and the thermistor is only as accurate as its assumed 10 kΩ / B3950 values plus the offset.
- Check-in / man-down relay: alerts are not sent over ESP-NOW. The tripwire nodes have no way to reach a phone or a person, so relaying would only make a node at the entrance beep. That needs a new command in both sketches.
- Rotary encoder input: **not present**; navigation is through the Sense HAT joystick.
- Voice notes: 10 s each (the ISD1820 board's limit), phone-like quality, no delete from the wrist (delete WAV files over SSH). Speech-to-text is not done. Notes can't be sent anywhere from the wrist.
- Audio playback is limited to voice notes and alarm beeps through the DAC. There is no volume control on the wrist (use `alsamixer` or the amp).
- GPS position logging: not present. Breadcrumbs use compass heading and step count, not geographic coordinates.
- Per-node commands: arm, disarm and acknowledge always go to both tripwire boards; you cannot arm just one from the wrist.
- Keyboard mode types only into the Pi itself (no Bluetooth/USB output to other devices), shows typed text as colour dots rather than letters, and has no cursor movement inside the typed text, only Backspace.
- Game limitations: all games run on the 8×8 LED matrix, so Tetris has an 8-column well and no next-piece preview, there is no hard drop, and Minesweeper/2048 have no move counter. Minesweeper has no timer or high score. Pong/Breakout paddles are 3 pixels wide. Game-over and level messages scroll with `show_message()`, which briefly blocks the display; joystick presses made during that scroll are discarded.
- Pixel cat: one cat, Z view only (no corner icon in other views). Its gas and dust moods only work with the MQ gas or air board through the ADS1115 (there is no real dust sensor). Dark needs a Sense HAT v2 or the torch. Floors come from pressure, so a lift counts as climbing. Sites = check-in runs started. It cannot be fed.
- Chess is a simple local opponent, not a full-strength engine; pawn promotion is automatically to a queen, and there is no move-history/undo screen.
