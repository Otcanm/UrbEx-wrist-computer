# Protoboard parts list (one board; build two, one for each end of the beam)

| Qty | Part | Notes |
|-----|------|-------|
| 1 | ESP32 DevKit V1, 30-pin | plus 2x 1x15 female headers |
| 1 | RC522 RFID module | 1x8 female header |
| 1 | KY-008 laser module | 1x3 female header, 5 V |
| 1 | BPW77NA phototransistor | 1x3 female header |
| 1 | MT3608 boost module | set to 5.0 V with a meter before connecting |
| 1 | Protected 18650 Li-ion cell + holder | charged outside the board in a separate 18650 charger; no on-board charging |
| 1 | Slide switch | |
| 1-2 | 2N3904 NPN | 2nd one only for the buzzer |
| 3 | 1 k resistor | laser base, buzzer base |
| 1 | 10 k resistor | phototransistor load |
| 2 | 100 k resistor | battery meter divider |
| 1 | SS14 diode (optional) | in series with the boost output if you ever plug in the ESP32 USB; then set boost to 5.4 V. The ESP32 USB port does NOT charge the cell |
| 1 | Perfboard, ~7 x 9 cm | |
| - | Hookup wire, female headers, M3 standoffs | |
| opt | 5 V active buzzer | |

# Wrist sensor-module port parts list (v10.4, one wrist; unchanged from v10.3)

> **Removed for now (2026-12-14):** the sensor modules are switched off (`MODULE_PORT_ENABLED = False`), so you can skip every part in this table except the three LCD rows (1602 LCD, the 2N3904 used as a diode, the 1x4 header and jumpers). Kept for when the modules come back.

The v10.4 check-in timer and man-down alert need no new parts. They use the Sense HAT, plus the optional active buzzer and vibration motor (`BUZZER_PIN`, `HAPTIC_PIN`) if you have wired them.

| Qty | Part | Notes |
|-----|------|-------|
| 1 | 2x6 shrouded box header, 2.54 mm, straight | the wrist socket; the shroud's notch is the key (v10.1: was 2x5) |
| 1 per board | 2x6 IDC female plug + 12-way ribbon (or 2x6 female header on scrap protoboard) | one adapter per sensor board |
| (not on hand, skipped) | 24C02 I2C EEPROM + 100 nF per adapter | optional; the program defaults to ID jumpers now (`MODULE_EEPROM_ENABLED = False`) |
| (have) 1 | Freenove ADS7830 ADC board (8-bit, 8-channel, I2C, 0x4B) | the module ADC (default `MODULE_ADC_CHIP = "ADS7830"`): VCC to 3.3 V, GND, SDA, SCL, A0 = port 1 pin 8, A1 = port 2 pin 8; check REF reads 3.3 V and COM 0 V. Needed only for the water board (and the spare Keyes gas board); gives graphs/levels for the others |
| (alternative) | ADS1115 breakout | not on hand; still supported with `MODULE_ADC_CHIP = "ADS1115"` |
| (have) 1 | 1602 16x2 character LCD with PCF8574 I2C backpack | second screen (`urbex_lcd.py`): GND, VCC, SDA, SCL to the hub board; address 0x27 or 0x3F. Setup notes section 3c |
| (have) 1 | 2N3904 | wired as a diode (base + collector to 5 V, emitter to the LCD's VCC): about 4.3 V for the LCD |
| (have) 1 | 1x4 pin header + 4 female-female jumper wires | LCD connection on the hub board (or solder the wires) |
| 1 | 1 kΩ resistor | in series between port pin 7 (DO) and GPIO17 |
| 2 | 10 kΩ resistor | MQ-2 and MQ-135 adapters, AO to port pin 8 |
| 2 | 20 kΩ resistor | MQ-2 and MQ-135 adapters, port pin 8 to GND (5 V becomes 3.33 V) |
| 2 | 15 kΩ resistor | MQ-2 and MQ-135 adapters, port pin 7 to GND (5 V DO becomes about 3.0 V) |
| 1 | 10 µF capacitor | across 5V-GND at the box header (gas heater surge); capacitors arriving soon, fit before using an MQ board |
| 1 | Small protoboard, ~3 x 4 cm | the port board: box header, ADC board, resistor, capacitor, SDA/SCL pass-through pins |
| 2 | Male header pins | SDA/SCL pass-through for the Sense HAT jumpers |
| ~11 | Female-female jumper wires | Pi pins 3, 4, 5, 7, 9, 11, 13, 14, 15, 17, 37 to the port board |
| 1 | 2N3906 PNP transistor | switched 3.3 V for port pin 12 (water board); emitter to 3V3, collector to pin 12 |
| 1 | 1 kΩ resistor | 2N3906 base to GPIO26 |
| 1 | 10 kΩ resistor | 2N3906 base to emitter, keeps it off at boot |
| 1 | 15 kΩ resistor | hall adapter: port pin 7 to GND (brings the 5 V board's DO down to about 3.0 V) |
| - | Short wire for ID jumpers (adapters without an EEPROM) | thermistor: ID0; flame: ID1; gas: ID0 + ID1; water: ID2; hall: ID0 + ID2; slot: ID1 + ID2; MQ-135: all three |
| **Second port (two modules at once): same kinds of parts as port 1, nothing new to buy** | | |
| 1 | 2x6 box header, 2.54 mm | port 2, in dock 2. A shrouded one if you have a second; otherwise cut a 2x6 block from male header strip (the sled's plug pocket keeps the plug the right way round) |
| (skip for now) | 1 kΩ resistor | port 2 pin 4 to 3.3 V: EEPROM address strap (0x51), only needed with EEPROM adapters |
| 1 | 1 kΩ resistor | in series between port 2 pin 7 (DO) and GPIO10 |
| 1 | 2N3906 PNP transistor + 1 kΩ + 10 kΩ | port 2's switched 3.3 V (pin 12): base via 1 kΩ to GPIO7, 10 kΩ base to emitter |
| 1 | 10 µF capacitor | across 5V-GND at port 2's header (when the capacitors arrive) |
| 5 | Female-female jumper wires | Pi pins 19, 21, 23, 24, 26 to the hub board |
| - | Protoboard offcuts | two header boards (one per dock, about 30 x 20 mm) and the hub board (about 62 x 36 mm, in the port-side pod) |
| (have) | thermistor, flame/IR, blue 4-pin MQ-2, MQ-135 (Flying-Fish), water level, A3144 hall, slot photo interrupter | modules supported now; the red Keyes MQ-2 is a spare; the water board is a consumable |
| (have) | sound, knock, IR obstacle, tilt, reed, raindrop boards | supported in software; with no EEPROMs, pick them by hand in the S view (or `2` view for port 2) |

# Voice notes and audio out parts list (v10.5)

All from parts you already have. See section 3b of the setup notes and `voice_notes_wiring_v10_5.png`.

| Qty | Part | Notes |
|-----|------|-------|
| 1 | ISD1820 voice recorder board | powered from 3.3 V; no speaker on it |
| 3 | 1 kΩ resistor | in series in REC, P-E and P-L (Pi GPIO5, 6, 13) |
| 3 | 1 kΩ resistor | SP+ network at the gateway: SP+ to GPIO34, GPIO34 to 3V3, GPIO34 to GND |
| 1–2 | 100 nF ceramic capacitor | GPIO34 to GND (filter); two in parallel is better |
| ~6 | Female-female jumper wires | Pi pins 29, 31, 33 and GND to the ISD1820; SP+ and GND to the gateway |
| (have) | PCM5122 DAC, audio amp module, 8 Ω speaker | wired as in `v12/dac_audio_wiring.png`; the speaker goes on the amp |
| (have) | Gateway ESP32 | reflash with the v11.2 sketch |

# Pixel cat (v10.6)

No new parts. The cat and the boot logo use only the Sense HAT LED matrix, joystick and accelerometer. Its gas moods use the MQ gas or air board you already plug into the module port.
