from sense_hat import SenseHat, ACTION_PRESSED, ACTION_RELEASED
import csv
import datetime
import json
import colorsys
import math
import os
import queue
import random
import struct
import subprocess
import threading
import time
import base64
import shutil
import array
import wave

sense = SenseHat()
sense.clear()

# --- WRIST MOUNTING CONFIGURATION ---
DISPLAY_ROTATION = 0
sense.set_rotation(DISPLAY_ROTATION)
sense.low_light = True
sense.set_imu_config(True, False, True)  # Magnetometer + accelerometer

# Define RGB colors
blue = (0, 0, 255)
red = (255, 0, 0)
green = (0, 255, 0)
yellow = (255, 255, 0)
magenta = (255, 0, 255)
cyan = (0, 255, 255)
white = (255, 255, 255)
black = (0, 0, 0)

# Standard CSS/HTML named colors (snake_case). The eight colors defined above keep
# their original values, so the full-brightness `green` (0, 255, 0) is unchanged;
# the CSS 'Green' (0, 128, 0) is therefore not redefined here. Use `lime` for
# (0, 255, 0) or `css_green` for (0, 128, 0).
css_green = (0, 128, 0)
alice_blue = (240, 248, 255)
antique_white = (250, 235, 215)
aqua = (0, 255, 255)
aquamarine = (127, 255, 212)
azure = (240, 255, 255)
beige = (245, 245, 220)
bisque = (255, 228, 196)
blanched_almond = (255, 235, 205)
blue_violet = (138, 43, 226)
brown = (165, 42, 42)
burly_wood = (222, 184, 135)
cadet_blue = (95, 158, 160)
chartreuse = (127, 255, 0)
chocolate = (210, 105, 30)
coral = (255, 127, 80)
cornflower_blue = (100, 149, 237)
cornsilk = (255, 248, 220)
crimson = (220, 20, 60)
dark_blue = (0, 0, 139)
dark_cyan = (0, 139, 139)
dark_golden_rod = (184, 134, 11)
dark_gray = (169, 169, 169)
dark_green = (0, 100, 0)
dark_khaki = (189, 183, 107)
dark_magenta = (139, 0, 139)
dark_olive_green = (85, 107, 47)
dark_orange = (255, 140, 0)
dark_orchid = (153, 50, 204)
dark_red = (139, 0, 0)
dark_salmon = (233, 150, 122)
dark_sea_green = (143, 188, 143)
dark_slate_blue = (72, 61, 139)
dark_slate_gray = (47, 79, 79)
dark_turquoise = (0, 206, 209)
dark_violet = (148, 0, 211)
deep_pink = (255, 20, 147)
deep_sky_blue = (0, 191, 255)
dim_gray = (105, 105, 105)
dodger_blue = (30, 144, 255)
fire_brick = (178, 34, 34)
floral_white = (255, 250, 240)
forest_green = (34, 139, 34)
fuchsia = (255, 0, 255)
gainsboro = (220, 220, 220)
ghost_white = (248, 248, 255)
gold = (255, 215, 0)
golden_rod = (218, 165, 32)
gray = (128, 128, 128)
green_yellow = (173, 255, 47)
honey_dew = (240, 255, 240)
hot_pink = (255, 105, 180)
indian_red = (205, 92, 92)
indigo = (75, 0, 130)
ivory = (255, 255, 240)
khaki = (240, 230, 140)
lavender = (230, 230, 250)
lavender_blush = (255, 240, 245)
lawn_green = (124, 252, 0)
lemon_chiffon = (255, 250, 205)
light_blue = (173, 216, 230)
light_coral = (240, 128, 128)
light_cyan = (224, 255, 255)
light_golden_rod_yellow = (250, 250, 210)
light_gray = (211, 211, 211)
light_green = (144, 238, 144)
light_pink = (255, 182, 193)
light_salmon = (255, 160, 122)
light_sea_green = (32, 178, 170)
light_sky_blue = (135, 206, 250)
light_slate_gray = (119, 136, 153)
light_steel_blue = (176, 196, 222)
light_yellow = (255, 255, 224)
lime = (0, 255, 0)
lime_green = (50, 205, 50)
linen = (250, 240, 230)
maroon = (128, 0, 0)
medium_aqua_marine = (102, 205, 170)
medium_blue = (0, 0, 205)
medium_orchid = (186, 85, 211)
medium_purple = (147, 112, 219)
medium_sea_green = (60, 179, 113)
medium_slate_blue = (123, 104, 238)
medium_spring_green = (0, 250, 154)
medium_turquoise = (72, 209, 204)
medium_violet_red = (199, 21, 133)
midnight_blue = (25, 25, 112)
mint_cream = (245, 255, 250)
misty_rose = (255, 228, 225)
moccasin = (255, 228, 181)
navajo_white = (255, 222, 173)
navy = (0, 0, 128)
old_lace = (253, 245, 230)
olive = (128, 128, 0)
olive_drab = (107, 142, 35)
orange = (255, 165, 0)
orange_red = (255, 69, 0)
orchid = (218, 112, 214)
pale_golden_rod = (238, 232, 170)
pale_green = (152, 251, 152)
pale_turquoise = (175, 238, 238)
pale_violet_red = (219, 112, 147)
papaya_whip = (255, 239, 213)
peach_puff = (255, 218, 185)
peru = (205, 133, 63)
pink = (255, 192, 203)
plum = (221, 160, 221)
powder_blue = (176, 224, 230)
purple = (128, 0, 128)
rebecca_purple = (102, 51, 153)
rosy_brown = (188, 143, 143)
royal_blue = (65, 105, 225)
saddle_brown = (139, 69, 19)
salmon = (250, 128, 114)
sandy_brown = (244, 164, 96)
sea_green = (46, 139, 87)
sea_shell = (255, 245, 238)
sienna = (160, 82, 45)
silver = (192, 192, 192)
sky_blue = (135, 206, 235)
slate_blue = (106, 90, 205)
slate_gray = (112, 128, 144)
snow = (255, 250, 250)
spring_green = (0, 255, 127)
steel_blue = (70, 130, 180)
tan = (210, 180, 140)
teal = (0, 128, 128)
thistle = (216, 191, 216)
tomato = (255, 99, 71)
turquoise = (64, 224, 208)
violet = (238, 130, 238)
wheat = (245, 222, 179)
white_smoke = (245, 245, 245)
yellow_green = (154, 205, 50)

PROGRAM_VERSION = "v10.6"

# =============================================================================
# HARDWARE / TUNING CONFIGURATION  (BCM GPIO numbers; None disables a feature)
# Treat GPIO 2/3 (I2C) and 23/24 as used by the Sense HAT; SPI0 is used by the radio.
# =============================================================================
HAPTIC_PIN = None       # Optional vibration motor, through a transistor/MOSFET + flyback diode
BUZZER_PIN = None       # Optional active buzzer, through a transistor
RADIO_ENABLED = True
TRIPWIRE_TRANSPORT = "espnow"     # "espnow" = gateway ESP32 on USB serial (recommended); "nrf24" = nRF24L01 on SPI0
GATEWAY_SERIAL_PORT = "auto"      # or e.g. "/dev/ttyUSB0"; "auto" takes the first /dev/serial/by-id, ttyUSB or ttyACM device
GATEWAY_BAUD = 115200
GATEWAY_SILENCE_SECONDS = 6.0     # no line from the gateway for this long = "gateway silent" (red corner pixel)
RADIO_CE_PIN = 25       # nRF24L01 CE. CSN is SPI0 CE0 (GPIO8); SCK 11, MOSI 10, MISO 9
RADIO_CSN = 0           # 0 = /dev/spidev0.0
RADIO_CHANNEL = 108     # 2.508 GHz, above most Wi-Fi channels. Must match the ESP32 node.
RADIO_ADDRESS = b"URBX1"
TRIPWIRE_NETWORK_KEY = 0x5A       # Mixed into the packet CRC. NOT encryption.
TRIPWIRE_LINK_TIMEOUT = 15.0      # Seconds of silence before LINK_LOST
TRIPWIRE_LOW_BATT_MV = 3500       # Node battery warning level (single LiPo cell)
TEMP_CAL_FACTOR = 1.9             # CPU-heat correction. Astro Pi's usual value is 5.466; tune against a reference.
MAG_DECLINATION_DEG = 0.0         # Add your local magnetic declination (east positive)

# --- INTERCHANGEABLE SENSOR MODULE PORT (v10, extended in v10.1) ---
# One keyed 2x6 (12-pin) box header on the wrist takes any sensor board through its own small adapter.
# Port pins: 1 3V3 | 2 5V | 3 GND | 4 GND | 5 SDA | 6 SCL | 7 DO (GPIO17) | 8 AO (ADC A0) |
#            9 ID0 (GPIO27) | 10 ID1 (GPIO22) | 11 ID2 (GPIO4) | 12 SW3V3 (3.3 V switched by GPIO26).
# DO, AO, ID and I2C are 3.3 V signals: never 5 V. Pins 1-10 are the same as the v10 2x5 port.
# Each adapter grounds a different combination of ID0/ID1/ID2, so the wrist knows what is plugged in.
# REMOVED FOR NOW (2026-12-14): the interchangeable modules are switched off. With this False there is no S or 2
# view, no module port is started, none of the module GPIOs (17, 27, 22, 4, 26 and 10, 9, 11, 8, 7) are touched,
# no module alerts, and --write-id / --read-id refuse. All the code below is kept: set True to bring them back.
MODULE_PORT_ENABLED = False
MODULE_DO_PIN = 17                # Module digital output (comparator). 3.3 V max at this pin!
MODULE_ID_PINS = (27, 22, 4)      # (ID0, ID1, ID2) with internal pull-ups; None = pick the module by hand only
MODULE_POWER_PIN = 26             # Drives the PNP switch for port pin 12 (LOW = on); None = no switched rail
MODULE_SELECT = "auto"            # Start-up choice: "auto" (ID EEPROM / ID pins), "none" or any MODULE_TYPES key
MODULE_ADC_ENABLED = True         # Optional ADC on the Sense HAT's I2C bus; missing = digital-only
MODULE_ADC_CHIP = "ADS7830"       # "ADS7830" (Freenove 8-channel 8-bit board, the one on hand) or "ADS1115"
MODULE_ADC_BUS = 1
MODULE_ADC_ADDRESS = None         # None = try the chip's usual addresses (ADS7830: 0x4B, 0x48-0x4A; ADS1115: 0x48)
MODULE_ADC_VREF = 3.3             # ADS7830 full scale: its VCC/REF. Power the Freenove board from 3.3 V, never 5 V
MODULE_AO_CHANNEL = 0             # ADC input that the port's AO pin goes to (A0)
MODULE_EEPROM_ENABLED = False     # 24C02 ID EEPROM on the adapter (I2C, port pins 5/6). Off: no 24C02 on hand,
                                  # so adapters use the ID pin jumpers (or pick the module by hand in the S view)
MODULE_EEPROM_ADDRESS = 0x50      # 24C02 with A0 (via port 1 pin 4), A1, A2 on GND
MODULE_EEPROM_SECONDS = 0.5       # How often the port looks for an ID EEPROM
MODULE_ID_SETTLE_SECONDS = 0.5    # ID pins must hold still this long before a swap is accepted
MODULE_LOG_SECONDS = 5.0          # Reading log interval while a module is plugged in
MODULE_ALERT_CLEAR_SECONDS = 2.0  # Condition must clear this long before the same alert can fire again
# --- SECOND MODULE PORT (two modules at once) ---
# Port 2 is a second, identical 2x6 header with the same pin order as port 1, so any adapter fits either.
# Port 2 pins: 4 ADDR (3.3 V through 1 kOhm, not GND) | 7 DO (GPIO10, Pi pin 19) | 8 AO (ADC A1) |
#              9 ID0 (GPIO9, Pi pin 21) | 10 ID1 (GPIO11, Pi pin 23) | 11 ID2 (GPIO8, Pi pin 24) |
#              12 SW3V3 (GPIO7, Pi pin 26). SDA/SCL, 3V3, 5V, GND (pin 3) and the ADC are shared.
# Pin 4's 1k pull-up only matters for EEPROM adapters (MODULE_EEPROM_ENABLED); with ID jumpers it can be left off.
# GPIO7-11 are the SPI0 pins: keep SPI turned off (the default), which also means port 2 can't be used
# with TRIPWIRE_TRANSPORT = "nrf24" (port 2 then stays off).
# Both ports share one I2C bus, so the two adapters' ID EEPROMs must answer at different addresses. Each
# EEPROM adapter wires its 24C02's A0 (chip pin 1) to port pin 4: port 1's pin 4 is GND (0x50), port 2's
# pin 4 is pulled to 3.3 V (0x51). An older adapter with A0 on GND answers at 0x50 in either port.
MODULE_PORT2_ENABLED = True       # Only counts while MODULE_PORT_ENABLED is True
MODULE2_DO_PIN = 10
MODULE2_ID_PINS = (9, 11, 8)      # (ID0, ID1, ID2), same codes as port 1
MODULE2_POWER_PIN = 7             # Second 2N3906 switch for port 2's pin 12 (LOW = on)
MODULE2_AO_CHANNEL = 1            # ADC A1
MODULE2_EEPROM_ADDRESS = 0x51     # 24C02 with A0 high (port 2's pin 4), A1, A2 low
MODULE_SPLIT_SCREEN = True        # With a board in port 2, the S view shows port 1 on top and port 2 below
MODULE_SWAP_OPENS_VIEW = True     # Plugging in / pulling out a board mid-trip opens the S view (hot-swap)
MODULE_SWAP_GRACE_SECONDS = 5.0   # No view switching for boards found while the program starts
# Thermistor board (KY-028 style: 10k NTC + 10k fixed resistor + LM393 comparator), powered from 3.3 V
THERM_VCC = 3.3
THERM_SERIES_OHMS = 10000.0
THERM_R25_OHMS = 10000.0
THERM_BETA = 3950.0
THERM_NTC_TO_GND = True           # Flip if the reading goes DOWN when you warm the thermistor with a finger
MODULE_TEMP_ALERT_C = 50.0        # Analog alert (needs the ADC); the board's pot sets the DO alert
# Flame / IR board (LM393 comparator), powered from 3.3 V
FLAME_VCC = 3.3
# Gas board (MQ-2), heater on 5 V. On the adapter: AO through a 10k/20k divider, DO with 15k to GND
GAS_VCC = 5.0
GAS_DIVIDER_SCALE = 1.5           # (10k + 20k) / 20k: AO volts at the ADC x 1.5 = module AO/OUT volts
                                  # (5 V in gives 3.33 V: the ADS7830 tops out at 3.3 V, so the last ~1 % clips)
GAS_HAS_DO = True                 # v10.3: blue 4-pin MQ-2 board (AO DO GND VCC). Its DO (pot = threshold) raises
                                  # the alarm, so the ADC is optional. Set False for the spare red 3-pin Keyes
                                  # board, which has only an analog OUT and then needs the ADC.
GAS_WARMUP_SECONDS = 120          # Readings and alerts are held off while the heater warms up
GAS_ALERT_RATIO = 1.5             # Alert when OUT rises to this multiple of the clean-air baseline
# MQ-135 "bad air" board (Flying-Fish, AO DO GND VCC): wired and handled exactly like the blue MQ-2,
# with the same warm-up, baseline and ratio settings above. Not a safety device either.
RAIN_VCC = 3.3                    # Raindrop board (v10.3 entry), powered from 3.3 V
# Water level board (3-pin "-, +, S", analog only), powered from the switched 3.3 V pin 12 only while reading,
# so its exposed traces are not under voltage all the time (slows corrosion). Needs the ADC.
WATER_VCC = 3.3
WATER_READ_SECONDS = 2.0          # One reading every this many seconds
WATER_SETTLE_SECONDS = 0.05       # Power-on time before the reading
WATER_ALERT_LEVEL = 0.25          # Alert when S reaches this fraction of 3.3 V (wet traces)

# --- SAFETY TIMERS (v10.4): check-in timer (menu I) and man-down alert (menu F) ---
# Neither can call anyone: the wrist has no phone or internet link. They make the wrist loud and bright
# (buzzer / vibration motor if fitted, full-brightness LEDs) and write down where you were.
CHECKIN_DEFAULT_MINUTES = 120     # "Back in" time the I view starts with (your last choice is saved)
CHECKIN_STEP_MINUTES = 15         # LEFT/RIGHT step in the I view (and RIGHT = add this much while running)
CHECKIN_MAX_MINUTES = 12 * 60
CHECKIN_HEADSUP_MINUTES = 10      # A short buzz and a 3 s yellow blink this long before the deadline (0 = off)
CHECKIN_GRACE_SECONDS = 60        # At the deadline: yellow countdown, any press checks in; then the OVERDUE alarm
MANDOWN_START_ARMED = False       # Off at power-up so a Pi left on a desk doesn't alarm; UP in the F view arms it
MANDOWN_ARM_WITH_CHECKIN = True   # Starting a check-in timer also arms man-down
MANDOWN_STILL_MINUTES = 3         # No movement this long = pre-alarm (LEFT/RIGHT in the F view, 1-15; saved)
MANDOWN_MOVE_G = 0.10             # How far (in g) the wrist must move from where it rested to count as movement
MANDOWN_IMPACT_G = 2.5            # A jolt this hard = possible fall
MANDOWN_FREEFALL_G = 0.4          # Below this ...
MANDOWN_FREEFALL_SECONDS = 0.10   # ... for this long = possible fall (falling)
MANDOWN_FALL_SETTLE_SECONDS = 3.0 # Movement this soon after the jolt is the fall itself, not you getting up
MANDOWN_FALL_STILL_SECONDS = 15.0 # After a possible fall, this long without movement = pre-alarm
MANDOWN_WARN_SECONDS = 30         # Pre-alarm countdown before the full alarm
MANDOWN_MOVE_CANCELS_WARN = True  # Moving the wrist during the pre-alarm cancels it (a press always does)

# --- VOICE NOTES (v10.5, menu letter "N"): the ISD1820 board records, the gateway ESP32 copies, the DAC plays ---
# Hold UP in the N view to record (up to 10 s, on the ISD1820's own mic). On release the Pi plays the clip on the
# ISD1820 (silently, no speaker needed) while the gateway ESP32 samples its SP+ pin and streams it over USB, and the
# Pi saves it as a WAV in ~/urbex_data/voice_notes/, tied to your last marker. Play saved notes through the DAC.
VOICE_ENABLED = True
ISD_REC_PIN = 5                   # Pi pin 29 -> 1k -> ISD1820 REC   (high = record)
ISD_PLAYE_PIN = 6                 # Pi pin 31 -> 1k -> ISD1820 PLAYE (pulse = play to the end; recorder-only fallback)
ISD_PLAYL_PIN = 13                # Pi pin 33 -> 1k -> ISD1820 PLAYL (high = play; used for the copy)
VOICE_MAX_SECONDS = 10.0          # The ISD1820 board with its 100k ROSC resistor holds 10 s
VOICE_MIN_SECONDS = 0.4           # Shorter presses are ignored (a bump of the joystick)
VOICE_EOM_SETTLE_SECONDS = 0.3    # Pause after REC goes low so the chip finishes writing
VOICE_CAPTURE_EXTRA_SECONDS = 0.4 # Copy a little longer than you recorded
VOICE_LINK_MARKER_SECONDS = 300   # A note within 5 min of a marker belongs to it; otherwise it writes a VOICE_NOTE marker
# --- AUDIO OUT (v10.5): PCM5122 DAC -> amp -> speaker. dtoverlay=hifiberry-dacplus-std in /boot/firmware/config.txt
AUDIO_ENABLED = True
AUDIO_DEVICE = "plughw:CARD=sndrpihifiberry,DEV=0"   # `aplay -L` lists the names; "default" also works if the DAC is the only card
AUDIO_ALERT_TONES = True          # Alarms (tripwire, module, check-in, man-down) also beep through the DAC speaker
AUDIO_TONE_HZ = 2700
AUDIO_TONE_VOLUME = 0.5           # 0..1 of full scale; the amp's own knob (if it has one) and alsamixer set the rest
# --- PIXEL CAT (v10.6): a companion in the Z view, and a boot animation. It never touches the alarms:
# every alert and overlay still takes the whole screen and the first press, exactly as in v10.5.
CAT_ENABLED = True
CAT_SLEEP_SECONDS = 20.0          # No wrist movement this long = the cat curls up and sleeps
CAT_MOVE_G = 0.08                 # How far (in g) the wrist must move to wake it (its own watch; man-down is separate)
CAT_ALERT_SECONDS = 6.0           # After an alarm or alert clears, the cat stays perked up this long
CAT_PERK_SECONDS = 3.0            # Smaller events (tripwire armed/disarmed, module plugged in) perk it up this long
CAT_WARY_RATIO = 1.15             # Gas/air module ratio (clean air = 1.0) where the cat flattens its ears
CAT_HISS_RATIO = 1.30             # ... and where it hisses. Below GAS_ALERT_RATIO (1.5) on purpose: an early warning
CAT_GAS_HYSTERESIS = 0.05         # The ratio must fall this far below a level before the cat calms down again
CAT_VIEW_KEEPS_SCREEN_ON = True   # The Z view stays lit (dim) instead of blanking after AUTO_SLEEP_SECONDS
BOOT_ANIMATION = True             # Cat logo (ears twitch, two blinks) at start-up, about 3 s
BOOT_ANIMATION_SPEED = 1.0        # 2.0 = twice as fast. Skipped anyway if a check-in deadline is due or close
# --- CAT, MORE (moods from the site, tricks, sounds, purr, name, badges, tail timer). Same rule: the cat
# never draws, sounds or buzzes over an alarm, and an alarm cuts a cat sound or purr off at once.
CAT_SENSE_SECONDS = 5.0           # How often the cat reads temperature, pressure and light for itself
CAT_COLD_C = 8.0                  # Below this (calibrated) the cat curls up; it uncurls 1.5 C above it
CAT_DARK_LEVEL = 6                # Sense HAT v2 light sensor ("clear", 0-255) below this = dark. v1 boards: torch on = dark
CAT_DUSTY_RATIO = 1.06            # Gas/air module ratio from here up to CAT_WARY_RATIO = dusty air: the cat sneezes
CAT_SOUNDS = True                 # Meow / purr / chirp / sneeze through the DAC speaker (DOWN to the speaker page to mute)
CAT_SOUND_VOLUME = 0.25           # 0..1, quieter than the alarm beeps (AUDIO_TONE_VOLUME) on purpose
CAT_SOUND_GAP_SECONDS = 20.0      # At least this long between cat sounds (petting excepted)
CAT_PURR_HAPTIC = True            # Soft buzz pattern on the vibration motor (HAPTIC_PIN) = "all OK"
CAT_PURR_OK_MINUTES = 15          # During a check-in run, an all-OK purr this often while nothing is wrong (0 = off)
CAT_FLOOR_METERS = 3.0            # Height of one floor for the "floors climbed" badge
CAT_PERSONALITY = "curious"       # Starting personality: "lazy", "curious" or "brave" (change it in the Z view)
CAT_NAME = "PIXEL"                # Starting name. --cat-name NAME sets your own (letters, digits, spaces)

# Everything the program writes (logs, markers, photos, videos) lives under this one folder.
DATA_DIR = os.path.expanduser("~/urbex_data")
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except OSError:
    pass
MAG_CAL_FILE = os.path.join(DATA_DIR, "mag_cal.json")
ERROR_LOG_FILE = os.path.join(DATA_DIR, "errors.log")
mag_offset = [0.0, 0.0, 0.0]      # Hard-iron offsets (uT); set by compass calibration

tripwire = None                   # TripwireLink instance, created at startup


def log_error(message):
    """Append a timestamped line to the error log. Never raises."""
    try:
        with open(ERROR_LOG_FILE, "a") as file:
            file.write("{} {}\n".format(
                datetime.datetime.now().isoformat(timespec="seconds"), message))
    except OSError:
        pass


# --- Wrist, Clock & Stopwatch State ---
baseline_pressure = None
step_count = 0
last_step_time = 0.0
last_interaction_time = time.time()
screen_asleep = False
last_az_value = 0.0
last_accel = None
AUTO_SLEEP_SECONDS = 30

# Nested time-tools submenu: clock, stopwatch, timer, or back
in_time_menu = False
time_tool_index = 0
in_games_menu = False
game_menu_index = 0
active_game = None
TIME_TOOL_ITEMS = [
    ("K", white, "Clock"),
    ("S", green, "Stopwatch"),
    ("T", yellow, "Timer"),
    ("I", cyan, "Interval Timer"),
    ("B", red, "Back"),
]

# Stopwatch state
sw_running = False
sw_start_time = 0.0
sw_accumulated = 0.0

# Countdown timer state (starts at five minutes)
timer_preset_seconds = 5 * 60
timer_remaining_seconds = timer_preset_seconds
timer_running = False
timer_start_time = 0.0
timer_finished = False

# Interval timer: alternating work/rest periods
interval_work_minutes = 25
interval_rest_minutes = 5
interval_phase = "WORK"
interval_remaining_seconds = interval_work_minutes * 60
interval_running = False
interval_start_time = 0.0

# Navigation, logging, and safety state
waypoint_heading = None
breadcrumb_recording = False
last_breadcrumb_time = 0.0
breadcrumb_samples = 0
last_marker_time = 0.0
marker_count = 0
last_marker_label = None          # v10.5: voice notes are tied to the most recent marker
last_marker_stamp = None

# These are advisory environmental thresholds, not hazardous-gas detection.
SAFETY_HIGH_TEMP_C = 40.0
SAFETY_LOW_TEMP_C = -10.0
SAFETY_HIGH_HUMIDITY_PCT = 85.0

# Camera state. Picamera2 is imported lazily so the rest of the wrist computer
# still works when no camera or camera software is installed.
CAMERA_PHOTO_DIR = os.path.join(DATA_DIR, "photos")
CAMERA_VIDEO_DIR = os.path.join(DATA_DIR, "videos")
camera = None
camera_error = None
camera_last_preview = 0.0
camera_recording = False
camera_video_path = None
camera_encoder = None
camera_output = None
CAMERA_PREVIEW_FPS = 4.0

# --- Mini-games ---
# Snake is played with the joystick. Marble Maze uses the Sense HAT accelerometer.
SNAKE_TICK_SECONDS = 0.28
snake_body = []
snake_direction = (1, 0)
snake_next_direction = (1, 0)
snake_food = (6, 3)
snake_last_tick = 0.0
snake_score = 0
snake_game_over = False
snake_result_shown = False
snake_high_score_file = os.path.join(DATA_DIR, "snake_high_score.txt")

# Each maze is an 8x8 board. # = wall, H = hole, G = goal.
# The player starts at (1, 1) in every level. Later levels add tighter routes
# and more hazards while keeping a safe route to the goal.
MARBLE_MAZES = [
    [
        '########',
        '#....#.#',
        '###..#.#',
        '#...##.#',
        '#H#....#',
        '#.#.##.#',
        '#.....G#',
        '########'
    ],
    [
        '########',
        '#...#..#',
        '#.#.#H.#',
        '#.#....#',
        '#...##.#',
        '###....#',
        '#.....G#',
        '########'
    ],
    [
        '########',
        '#...#..#',
        '#.#.#..#',
        '#.#.##.#',
        '#...H..#',
        '###.##.#',
        '#......#',
        '######G#'
    ],
    [
        '########',
        '#...#..#',
        '#.#.#H.#',
        '#.#....#',
        '#...##.#',
        '#.H....#',
        '#.....G#',
        '########'
    ],
    [
        '########',
        '#...#..#',
        '#.#.#H.#',
        '#.#....#',
        '#...##.#',
        '###.H..#',
        '#......#',
        '######G#'
    ],
    [
        '########',
        '#.#...##',
        '#.#.#.##',
        '#...#.##',
        '#####.##',
        '#H...G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.#H..##',
        '#.###.##',
        '#.....##',
        '#####.##',
        '#....G##',
        '########',
        '########'
    ],
    [
        '########',
        '#...#H##',
        '###.#.##',
        '#.#...##',
        '#.###.##',
        '#....G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.#H..##',
        '#.###.##',
        '#.#...##',
        '#.#.#.##',
        '#...#G##',
        '########',
        '########'
    ],
    [
        '########',
        '#...#.##',
        '###.#.##',
        '#H#...##',
        '#.###.##',
        '#....G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.....##',
        '#####.##',
        '#...#.##',
        '#.#.#.##',
        '#H#..G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.#...##',
        '#.###.##',
        '#.....##',
        '#####.##',
        '#H...G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.#...##',
        '#.###.##',
        '#...#.##',
        '###.#.##',
        '#H...G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.....##',
        '#####.##',
        '#..H#.##',
        '#.###.##',
        '#....G##',
        '########',
        '########'
    ],
    [
        '########',
        '#.#..H##',
        '#.#.####',
        '#.#...##',
        '#.###.##',
        '#....G##',
        '########',
        '########'
    ]
]
marble_level = 0
MARBLE_LEVEL_COUNT = len(MARBLE_MAZES)
MARBLE_MAZE = MARBLE_MAZES[marble_level]
marble_position = (1, 1)
marble_last_move = 0.0
marble_won = False
marble_falls = 0
marble_level_message_shown = False

flashlight_modes = [
    ("Red Night-Vision", red),
    ("Low Red Stealth", (60, 0, 0)),
    ("Full White", white),
]
flashlight_index = 0

# Colour test mode. Default "steps" view: every named colour, sorted dark to light, is fed
# in one pass across the matrix from the right edge and moves out to the right, so you see
# one clean dark-to-light transition. Right = switch view (steps / ramp / sweep).
# Steps view: up/down = faster/slower, left = restart. Ramp/sweep: up/down = next/previous colour.
COLOR_TEST_HUES = [
    ("AliceBlue", (240, 248, 255)),
    ("AntiqueWhite", (250, 235, 215)),
    ("Aqua", (0, 255, 255)),
    ("Aquamarine", (127, 255, 212)),
    ("Azure", (240, 255, 255)),
    ("Beige", (245, 245, 220)),
    ("Bisque", (255, 228, 196)),
    ("Black", (0, 0, 0)),
    ("BlanchedAlmond", (255, 235, 205)),
    ("Blue", (0, 0, 255)),
    ("BlueViolet", (138, 43, 226)),
    ("Brown", (165, 42, 42)),
    ("BurlyWood", (222, 184, 135)),
    ("CadetBlue", (95, 158, 160)),
    ("Chartreuse", (127, 255, 0)),
    ("Chocolate", (210, 105, 30)),
    ("Coral", (255, 127, 80)),
    ("CornflowerBlue", (100, 149, 237)),
    ("Cornsilk", (255, 248, 220)),
    ("Crimson", (220, 20, 60)),
    ("DarkBlue", (0, 0, 139)),
    ("DarkCyan", (0, 139, 139)),
    ("DarkGoldenRod", (184, 134, 11)),
    ("DarkGray", (169, 169, 169)),
    ("DarkGreen", (0, 100, 0)),
    ("DarkKhaki", (189, 183, 107)),
    ("DarkMagenta", (139, 0, 139)),
    ("DarkOliveGreen", (85, 107, 47)),
    ("DarkOrange", (255, 140, 0)),
    ("DarkOrchid", (153, 50, 204)),
    ("DarkRed", (139, 0, 0)),
    ("DarkSalmon", (233, 150, 122)),
    ("DarkSeaGreen", (143, 188, 143)),
    ("DarkSlateBlue", (72, 61, 139)),
    ("DarkSlateGray", (47, 79, 79)),
    ("DarkTurquoise", (0, 206, 209)),
    ("DarkViolet", (148, 0, 211)),
    ("DeepPink", (255, 20, 147)),
    ("DeepSkyBlue", (0, 191, 255)),
    ("DimGray", (105, 105, 105)),
    ("DodgerBlue", (30, 144, 255)),
    ("FireBrick", (178, 34, 34)),
    ("FloralWhite", (255, 250, 240)),
    ("ForestGreen", (34, 139, 34)),
    ("Fuchsia", (255, 0, 255)),
    ("Gainsboro", (220, 220, 220)),
    ("GhostWhite", (248, 248, 255)),
    ("Gold", (255, 215, 0)),
    ("GoldenRod", (218, 165, 32)),
    ("Gray", (128, 128, 128)),
    ("Green", (0, 128, 0)),
    ("GreenYellow", (173, 255, 47)),
    ("HoneyDew", (240, 255, 240)),
    ("HotPink", (255, 105, 180)),
    ("IndianRed", (205, 92, 92)),
    ("Indigo", (75, 0, 130)),
    ("Ivory", (255, 255, 240)),
    ("Khaki", (240, 230, 140)),
    ("Lavender", (230, 230, 250)),
    ("LavenderBlush", (255, 240, 245)),
    ("LawnGreen", (124, 252, 0)),
    ("LemonChiffon", (255, 250, 205)),
    ("LightBlue", (173, 216, 230)),
    ("LightCoral", (240, 128, 128)),
    ("LightCyan", (224, 255, 255)),
    ("LightGoldenRodYellow", (250, 250, 210)),
    ("LightGray", (211, 211, 211)),
    ("LightGreen", (144, 238, 144)),
    ("LightPink", (255, 182, 193)),
    ("LightSalmon", (255, 160, 122)),
    ("LightSeaGreen", (32, 178, 170)),
    ("LightSkyBlue", (135, 206, 250)),
    ("LightSlateGray", (119, 136, 153)),
    ("LightSteelBlue", (176, 196, 222)),
    ("LightYellow", (255, 255, 224)),
    ("Lime", (0, 255, 0)),
    ("LimeGreen", (50, 205, 50)),
    ("Linen", (250, 240, 230)),
    ("Maroon", (128, 0, 0)),
    ("MediumAquaMarine", (102, 205, 170)),
    ("MediumBlue", (0, 0, 205)),
    ("MediumOrchid", (186, 85, 211)),
    ("MediumPurple", (147, 112, 219)),
    ("MediumSeaGreen", (60, 179, 113)),
    ("MediumSlateBlue", (123, 104, 238)),
    ("MediumSpringGreen", (0, 250, 154)),
    ("MediumTurquoise", (72, 209, 204)),
    ("MediumVioletRed", (199, 21, 133)),
    ("MidnightBlue", (25, 25, 112)),
    ("MintCream", (245, 255, 250)),
    ("MistyRose", (255, 228, 225)),
    ("Moccasin", (255, 228, 181)),
    ("NavajoWhite", (255, 222, 173)),
    ("Navy", (0, 0, 128)),
    ("OldLace", (253, 245, 230)),
    ("Olive", (128, 128, 0)),
    ("OliveDrab", (107, 142, 35)),
    ("Orange", (255, 165, 0)),
    ("OrangeRed", (255, 69, 0)),
    ("Orchid", (218, 112, 214)),
    ("PaleGoldenRod", (238, 232, 170)),
    ("PaleGreen", (152, 251, 152)),
    ("PaleTurquoise", (175, 238, 238)),
    ("PaleVioletRed", (219, 112, 147)),
    ("PapayaWhip", (255, 239, 213)),
    ("PeachPuff", (255, 218, 185)),
    ("Peru", (205, 133, 63)),
    ("Pink", (255, 192, 203)),
    ("Plum", (221, 160, 221)),
    ("PowderBlue", (176, 224, 230)),
    ("Purple", (128, 0, 128)),
    ("RebeccaPurple", (102, 51, 153)),
    ("Red", (255, 0, 0)),
    ("RosyBrown", (188, 143, 143)),
    ("RoyalBlue", (65, 105, 225)),
    ("SaddleBrown", (139, 69, 19)),
    ("Salmon", (250, 128, 114)),
    ("SandyBrown", (244, 164, 96)),
    ("SeaGreen", (46, 139, 87)),
    ("SeaShell", (255, 245, 238)),
    ("Sienna", (160, 82, 45)),
    ("Silver", (192, 192, 192)),
    ("SkyBlue", (135, 206, 235)),
    ("SlateBlue", (106, 90, 205)),
    ("SlateGray", (112, 128, 144)),
    ("Snow", (255, 250, 250)),
    ("SpringGreen", (0, 255, 127)),
    ("SteelBlue", (70, 130, 180)),
    ("Tan", (210, 180, 140)),
    ("Teal", (0, 128, 128)),
    ("Thistle", (216, 191, 216)),
    ("Tomato", (255, 99, 71)),
    ("Turquoise", (64, 224, 208)),
    ("Violet", (238, 130, 238)),
    ("Wheat", (245, 222, 179)),
    ("White", (255, 255, 255)),
    ("WhiteSmoke", (245, 245, 245)),
    ("Yellow", (255, 255, 0)),
    ("YellowGreen", (154, 205, 50)),
]
COLOR_TEST_MODES = ["steps", "ramp", "sweep"]
COLOR_TEST_STEP_SPEEDS = [0.25, 0.12, 0.06]   # Seconds per step (one colour per step)
COLOR_TEST_PASS_PAUSE = 1.5                    # Dark pause between passes (seconds)
COLOR_TEST_SWEEP_SECONDS = 8.0    # Time for one dark-to-bright sweep
# Eight brightness steps, dark to bright (roughly perceptual, not linear).
# The ramp is drawn right to left: first (darkest) level on the right edge.
COLOR_TEST_LEVELS = [0.0, 0.02, 0.05, 0.12, 0.25, 0.45, 0.70, 1.0]
color_test_hue_index = 0
color_test_mode_index = 0
color_test_sweep_start = time.time()
color_test_speed_index = 1


def _color_test_order(named):
    """Sort key: greys first (dark to light), then hue from purple round to red,
    and within each hue band dark to light."""
    r, g, b = [channel / 255.0 for channel in named[1]]
    hue, lightness, sat = colorsys.rgb_to_hls(r, g, b)
    if sat < 0.12 or lightness < 0.04 or lightness > 0.97:     # greys, black, near-white
        return (-1, lightness, named[0])
    if hue > 0.88:
        hue = 0.0                         # crimson / pinks count as red (dark red .. light pink)
    position = (0.85 - hue) % 1.0         # 0 = magenta/purple ... around via blue, cyan, green, yellow ... red
    return (round(position * 20), lightness, named[0])


# All named colours: greys dark to light, then purple to red (dark to light within each hue)
COLOR_TEST_SORTED = [c for _, c in sorted(COLOR_TEST_HUES, key=_color_test_order)]

LOG_FILE = os.path.join(DATA_DIR, "wrist_log.csv")
last_log_time = 0.0


def init_logger():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([
                "Timestamp", "Ambient_C", "Humidity_Pct", "Pressure_hPa",
                "Rel_Elevation_m", "Steps", "Est_Dist_m",
            ])


def get_calibrated_temp():
    raw_temp = sense.get_temperature()
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as file:
            cpu_temp = float(file.read().strip()) / 1000.0
        return raw_temp - ((cpu_temp - raw_temp) / TEMP_CAL_FACTOR)
    except (OSError, ValueError):
        return raw_temp


def get_stopwatch_elapsed():
    if sw_running:
        return sw_accumulated + (time.time() - sw_start_time)
    return sw_accumulated


def update_wrist_motion():
    global step_count, last_step_time, screen_asleep, last_interaction_time, last_az_value, last_accel

    accel = sense.get_accelerometer_raw()
    ax, ay, az = accel["x"], accel["y"], accel["z"]
    last_accel = (ax, ay, az)             # v10.4: the man-down monitor reuses this sample
    magnitude = math.sqrt(ax**2 + ay**2 + az**2)
    now = time.time()
    previous_az, last_az_value = last_az_value, az

    if magnitude > 1.35 and (now - last_step_time) > 0.35:
        step_count += 1
        last_step_time = now

    # Raise-to-wake: only on a transition into the "face up" pose, so a wrist
    # resting flat on a desk doesn't wake the screen every 30 seconds.
    if (screen_asleep and az > 0.80 and previous_az <= 0.60
            and abs(ax) < 0.45 and abs(ay) < 0.45):
        screen_asleep = False
        last_interaction_time = now
        if not in_sensor_view:
            update_menu_letter()


def get_tilt_compensated_heading():
    accel = sense.get_accelerometer_raw()
    mag = sense.get_compass_raw()

    ax, ay, az = accel["x"], accel["y"], accel["z"]
    mx = mag["x"] - mag_offset[0]
    my = mag["y"] - mag_offset[1]
    mz = mag["z"] - mag_offset[2]

    norm = math.sqrt(ax**2 + ay**2 + az**2)
    if norm == 0:
        return sense.get_compass()

    ax, ay, az = ax / norm, ay / norm, az / norm
    pitch = math.asin(max(-1.0, min(1.0, -ax)))
    cos_pitch = math.cos(pitch)
    roll_ratio = ay / cos_pitch if abs(cos_pitch) > 0.01 else 0.0
    roll = math.asin(max(-1.0, min(1.0, roll_ratio)))

    xh = mx * math.cos(pitch) + mz * math.sin(pitch)
    yh = (
        mx * math.sin(roll) * math.sin(pitch)
        + my * math.cos(roll)
        - mz * math.sin(roll) * math.cos(pitch)
    )

    heading = math.degrees(math.atan2(yh, xh))
    return (heading + 360 + DISPLAY_ROTATION + MAG_DECLINATION_DEG) % 360


def log_sensor_data():
    global last_log_time
    now = time.time()
    if now - last_log_time < 5.0:
        return
    last_log_time = now

    temp = round(get_calibrated_temp(), 1)
    humidity = round(sense.get_humidity(), 1)
    pressure = round(sense.get_pressure(), 2)
    rel_alt = (
        round((baseline_pressure - pressure) * 8.43, 1)
        if baseline_pressure is not None and pressure > 0
        else 0.0
    )
    est_dist = round(step_count * 0.75, 1)

    with open(LOG_FILE, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            datetime.datetime.now().isoformat(timespec="seconds"),
            temp, humidity, pressure, rel_alt, step_count, est_dist,
        ])


def render_bcd_time(hours, minutes, seconds, h_col, m_col, s_col, status_color, top_row=None):
    digits = [
        (0, (hours // 10) % 10, h_col),
        (1, hours % 10, h_col),
        (3, minutes // 10, m_col),
        (4, minutes % 10, m_col),
        (6, seconds // 10, s_col),
        (7, seconds % 10, s_col),
    ]

    pixels = [black] * 64
    for col, value, color in digits:
        for bit in range(4):
            if value & (1 << bit):
                row = 7 - bit
                pixels[row * 8 + col] = color

    pixels[2 * 8 + 2] = status_color
    pixels[2 * 8 + 5] = status_color
    if top_row is not None:                       # v10.4: optional 8-pixel bar on row 0
        pixels[0:8] = list(top_row)[:8]
    sense.set_pixels(pixels)


def draw_time_tools():
    """Display the selected clock, stopwatch, countdown, or interval timer."""
    if time_tool_index == 0:  # Real-time clock
        now = datetime.datetime.now()
        render_bcd_time(now.hour, now.minute, now.second,
                        red, green, cyan, (40, 40, 40))
    elif time_tool_index == 1:  # Stopwatch
        elapsed = int(get_stopwatch_elapsed())
        hours = (elapsed // 3600) % 100
        minutes = (elapsed % 3600) // 60
        seconds = elapsed % 60
        status = green if sw_running else red
        render_bcd_time(hours, minutes, seconds, red, green, yellow, status)
    elif time_tool_index == 2:  # Countdown timer
        draw_timer()
    elif time_tool_index == 3:  # Interval timer
        draw_interval_timer()

def get_timer_remaining():
    if timer_running:
        return max(0.0, timer_remaining_seconds - (time.time() - timer_start_time))
    return max(0.0, float(timer_remaining_seconds))


def draw_timer():
    global timer_running, timer_remaining_seconds, timer_finished
    remaining = get_timer_remaining()
    if timer_running and remaining <= 0:
        timer_running = False
        timer_remaining_seconds = 0
        timer_finished = True

    total = int(math.ceil(remaining))
    hours = (total // 3600) % 100
    minutes = (total % 3600) // 60
    seconds = total % 60
    status = red if timer_finished else (green if timer_running else yellow)
    render_bcd_time(hours, minutes, seconds, red, green, cyan, status)



def get_interval_remaining():
    if interval_running:
        return max(0.0, interval_remaining_seconds - (time.time() - interval_start_time))
    return max(0.0, float(interval_remaining_seconds))


def draw_interval_timer():
    global interval_running, interval_remaining_seconds, interval_start_time, interval_phase
    remaining = get_interval_remaining()
    if interval_running and remaining <= 0:
        # Advance through any elapsed phase boundaries without losing time.
        now = time.time()
        overflow = max(0.0, now - interval_start_time - interval_remaining_seconds)
        if interval_phase == "WORK":
            interval_phase = "REST"
            interval_remaining_seconds = interval_rest_minutes * 60
        else:
            interval_phase = "WORK"
            interval_remaining_seconds = interval_work_minutes * 60
        interval_start_time = now - overflow
        remaining = max(0.0, interval_remaining_seconds - overflow)
    total = int(math.ceil(remaining))
    hours = (total // 3600) % 100
    minutes = (total % 3600) // 60
    seconds = total % 60
    status = green if interval_phase == "WORK" else yellow
    if not interval_running:
        status = red
    render_bcd_time(hours, minutes, seconds, red, green, cyan, status)


def draw_digital_level():
    accel = sense.get_accelerometer_raw()
    ax = max(-1.0, min(1.0, accel["x"]))
    ay = max(-1.0, min(1.0, accel["y"]))
    x = max(0, min(7, int(round(3.5 + ax * 3.0))))
    y = max(0, min(7, int(round(3.5 + ay * 3.0))))
    level = abs(ax) < 0.08 and abs(ay) < 0.08
    pixels = [black] * 64
    # A simple crosshair gives the bubble a stable visual reference.
    for col in range(8):
        pixels[3 * 8 + col] = (25, 25, 25)
    for row in range(8):
        pixels[row * 8 + 3] = (25, 25, 25)
    pixels[y * 8 + x] = green if level else yellow
    sense.set_pixels(pixels)


def draw_waypoint():
    if waypoint_heading is None:
        sense.set_pixels([yellow if i in (19, 20, 26, 27, 28, 29, 35, 36, 43, 44) else black
                          for i in range(64)])
        return
    current = get_tilt_compensated_heading()
    relative = (waypoint_heading - current + 360.0) % 360.0
    angle = math.radians(relative)
    x = max(0, min(7, int(round(3.5 + 3.0 * math.sin(angle)))))
    y = max(0, min(7, int(round(3.5 - 3.0 * math.cos(angle)))))
    pixels = [black] * 64
    pixels[3 * 8 + 3] = cyan
    pixels[3 * 8 + 4] = cyan
    pixels[4 * 8 + 3] = cyan
    pixels[4 * 8 + 4] = cyan
    pixels[y * 8 + x] = green
    sense.set_pixels(pixels)


def draw_safety_alert():
    temp = get_calibrated_temp()
    humidity = sense.get_humidity()
    high_temp = temp >= SAFETY_HIGH_TEMP_C
    low_temp = temp <= SAFETY_LOW_TEMP_C
    high_humidity = humidity >= SAFETY_HIGH_HUMIDITY_PCT
    if high_temp or low_temp or high_humidity:
        alert_color = red if high_temp else cyan if low_temp else yellow
        pixels = [alert_color] * 64
        # Leave a black center marker when multiple readings need attention.
        if sum((high_temp, low_temp, high_humidity)) > 1:
            pixels[27] = black
        sense.set_pixels(pixels)
    else:
        # Green indicates only that these configured temperature/humidity
        # thresholds are not currently exceeded; it is not an all-clear for safety.
        sense.set_pixels([green if i < 48 else black for i in range(64)])


def write_exploration_marker(label="POINT_OF_INTEREST"):
    global marker_count, last_marker_time, last_marker_label, last_marker_stamp
    marker_file = os.path.join(DATA_DIR, "markers.csv")
    new_file = not os.path.exists(marker_file)
    heading = round(get_tilt_compensated_heading(), 1)
    with open(marker_file, "a", newline="") as file:
        writer = csv.writer(file)
        if new_file:
            writer.writerow(["Timestamp", "Marker", "Steps", "Heading_deg"])
        stamp = datetime.datetime.now().isoformat(timespec="seconds")
        writer.writerow([stamp, label, step_count, heading])
    marker_count += 1
    last_marker_time, last_marker_label, last_marker_stamp = time.time(), label, stamp


def update_breadcrumb_log():
    global last_breadcrumb_time, breadcrumb_samples
    now = time.time()
    if not breadcrumb_recording or now - last_breadcrumb_time < 5.0:
        return
    last_breadcrumb_time = now
    breadcrumb_file = os.path.join(DATA_DIR, "breadcrumbs.csv")
    new_file = not os.path.exists(breadcrumb_file)
    heading = round(get_tilt_compensated_heading(), 1)
    with open(breadcrumb_file, "a", newline="") as file:
        writer = csv.writer(file)
        if new_file:
            writer.writerow(["Timestamp", "Heading_deg", "Cumulative_Steps"])
        writer.writerow([datetime.datetime.now().isoformat(timespec="seconds"),
                         heading, step_count])
    breadcrumb_samples += 1


def draw_breadcrumb():
    heading = get_tilt_compensated_heading()
    angle = math.radians(-heading)
    x = max(0, min(7, int(round(3.5 + 3.0 * math.sin(angle)))))
    y = max(0, min(7, int(round(3.5 - 3.0 * math.cos(angle)))))
    pixels = [black] * 64
    pixels[3 * 8 + 3] = cyan
    pixels[3 * 8 + 4] = cyan
    pixels[4 * 8 + 3] = cyan
    pixels[4 * 8 + 4] = cyan
    pixels[y * 8 + x] = green if breadcrumb_recording else yellow
    sense.set_pixels(pixels)


def draw_temp():
    temp = get_calibrated_temp()
    if temp < 0:
        cold_leds = min(64, int(abs(temp) * 2))
        pixels = [cyan if i < cold_leds else black for i in range(64)]
    else:
        pixels = [red if i < temp else blue for i in range(64)]
    sense.set_pixels(pixels)


def draw_humidity():
    humidity = sense.get_humidity()
    humidity_leds = max(0, min(64, int(64 * humidity / 100)))
    pixels = [green if i < humidity_leds else white for i in range(64)]
    if extras is not None:
        extras.decorate_humidity(pixels)      # mould warning block, top right (urbex_env_motion.py)
    sense.set_pixels(pixels)


def draw_elevation():
    global baseline_pressure
    current_pressure = sense.get_pressure()
    if current_pressure <= 0:
        return
    if baseline_pressure is None:
        baseline_pressure = current_pressure

    delta_meters = (baseline_pressure - current_pressure) * 8.43
    led_offset = int(round((delta_meters / 3.0) * 8))
    level = max(0, min(64, 32 + led_offset))

    if delta_meters >= 0:
        pixels = [yellow if i < level else black for i in range(64)]
    else:
        pixels = [cyan if i < level else blue for i in range(64)]

    for col in range(8):
        pixels[3 * 8 + col] = magenta
    sense.set_pixels(pixels)


def draw_flashlight():
    sense.low_light = False
    _, color = flashlight_modes[flashlight_index]
    sense.set_pixels([color] * 64)


def scale_color(color, factor):
    """Scale an (r, g, b) tuple by factor (0.0 - 1.0)."""
    return tuple(max(0, min(255, int(round(channel * factor)))) for channel in color)


def draw_color_test():
    """Dark-to-light colour test (low_light off, so values show at true brightness).

    steps - all named colours (greys dark to light, then purple to red) enter at the left
            edge one per step and move out to the right: a single clean left-to-right
            transition, then a short pause and it repeats.
    ramp  - eight columns, right (off) to left (full brightness), one named colour.
    sweep - the whole matrix fades from dark to full brightness (one named colour).
    """
    sense.low_light = False
    mode = COLOR_TEST_MODES[color_test_mode_index]
    if mode == "steps":
        step_seconds = COLOR_TEST_STEP_SPEEDS[color_test_speed_index]
        total_steps = len(COLOR_TEST_SORTED) + 7           # last colour travels off the right edge
        cycle = total_steps * step_seconds + COLOR_TEST_PASS_PAUSE
        elapsed = (time.time() - color_test_sweep_start) % cycle
        step = int(elapsed / step_seconds)
        columns = []
        for col in range(8):                               # col 0 = left, col 7 = right
            idx = step - col                               # newest colour on the left
            columns.append(COLOR_TEST_SORTED[idx] if 0 <= idx < len(COLOR_TEST_SORTED) else black)
        if step >= total_steps:
            columns = [black] * 8
        sense.set_pixels([columns[i % 8] for i in range(64)])
        return
    _, hue = COLOR_TEST_HUES[color_test_hue_index]
    if mode == "ramp":
        columns = [scale_color(hue, level) for level in COLOR_TEST_LEVELS]
        sense.set_pixels([columns[7 - (i % 8)] for i in range(64)])    # dark on the right, bright on the left
    else:
        progress = ((time.time() - color_test_sweep_start) % COLOR_TEST_SWEEP_SECONDS) \
            / COLOR_TEST_SWEEP_SECONDS
        sense.set_pixels([scale_color(hue, progress ** 2)] * 64)    # squared: more time in the dark end


def draw_compass():
    heading = get_tilt_compensated_heading()
    angle = math.radians(-heading)

    x = max(0, min(7, int(round(3.5 + 3.2 * math.sin(angle)))))
    y = max(0, min(7, int(round(3.5 - 3.2 * math.cos(angle)))))

    pixels = [black] * 64
    pixels[3 * 8 + 3] = cyan
    pixels[3 * 8 + 4] = cyan
    pixels[4 * 8 + 3] = cyan
    pixels[4 * 8 + 4] = cyan
    pixels[y * 8 + x] = red
    sense.set_pixels(pixels)


def draw_pedometer():
    cycles = step_count // 1600
    remainder_leds = min(64, (step_count % 1600) // 25)
    fill_color = cyan if cycles % 2 == 1 else green
    bg_color = green if cycles % 2 == 1 else black
    pixels = [fill_color if i < remainder_leds else bg_color for i in range(64)]
    sense.set_pixels(pixels)


def random_snake_food():
    occupied = set(snake_body)
    choices = [(x, y) for y in range(8) for x in range(8) if (x, y) not in occupied]
    return random.choice(choices) if choices else None


def start_snake():
    global snake_body, snake_direction, snake_next_direction
    global snake_food, snake_last_tick, snake_score, snake_game_over, snake_result_shown
    snake_body = [(3, 4), (2, 4), (1, 4)]
    snake_direction = (1, 0)
    snake_next_direction = (1, 0)
    snake_score = 0
    snake_game_over = False
    snake_result_shown = False
    snake_food = random_snake_food()
    snake_last_tick = time.time()


def draw_snake():
    global snake_result_shown
    pixels = [black] * 64
    if snake_food is not None:
        fx, fy = snake_food
        pixels[fy * 8 + fx] = red
    for index, (x, y) in enumerate(snake_body):
        pixels[y * 8 + x] = green if index == 0 else (0, 70, 0)
    if snake_game_over:
        # Show the final score once as a scrolling message, then leave a red X
        # on screen until the player presses UP to play again.
        if not snake_result_shown:
            try:
                with open(snake_high_score_file, "r") as file:
                    best_score = int(file.read().strip())
            except (OSError, ValueError):
                best_score = snake_score
            sense.show_message(
                "SCORE {} BEST {}".format(snake_score, best_score),
                scroll_speed=0.07, text_colour=yellow, back_colour=black,
            )
            snake_result_shown = True
        for i in range(8):
            pixels[i * 8 + i] = red
            pixels[i * 8 + (7 - i)] = red
    sense.set_pixels(pixels)


def update_snake():
    global snake_body, snake_direction, snake_food, snake_last_tick
    global snake_score, snake_game_over
    now = time.time()
    if snake_game_over or now - snake_last_tick < SNAKE_TICK_SECONDS:
        return
    snake_last_tick = now
    snake_direction = snake_next_direction
    head_x, head_y = snake_body[0]
    dx, dy = snake_direction
    new_head = (head_x + dx, head_y + dy)
    eating = new_head == snake_food
    collision_body = snake_body if eating else snake_body[:-1]
    if (not 0 <= new_head[0] < 8 or not 0 <= new_head[1] < 8
            or new_head in collision_body):
        snake_game_over = True
        return
    snake_body.insert(0, new_head)
    if eating:
        snake_score += 1
        snake_food = random_snake_food()
        try:
            with open(snake_high_score_file, "r") as file:
                old = int(file.read().strip())
        except (OSError, ValueError):
            old = 0
        if snake_score > old:
            try:
                with open(snake_high_score_file, "w") as file:
                    file.write(str(snake_score))
            except OSError:
                pass
    else:
        snake_body.pop()


# --- Chess: local human-vs-computer game ---
# Board rows run from Black's back rank at y=0 to White's at y=7.
CHESS_GLYPHS = {
    "K": (255, 255, 255), "Q": (255, 170, 255), "R": (255, 210, 120),
    "B": (170, 255, 170), "N": (255, 255, 80), "P": (210, 210, 210),
    "k": (0, 220, 255), "q": (170, 80, 255), "r": (255, 100, 40),
    "b": (40, 180, 80), "n": (80, 120, 255), "p": (100, 150, 170),
}
CHESS_SHAPES = {
    "K": [(1,0),(0,1),(1,1),(2,1),(1,2)],
    "Q": [(0,0),(1,0),(2,0),(0,1),(1,1),(2,1),(0,2),(1,2),(2,2)],
    "R": [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2)],
    "B": [(0,0),(2,0),(1,1),(0,2),(2,2)],
    "N": [(0,0),(2,0),(1,1),(0,2),(2,2)],
    "P": [(1,0),(0,1),(1,1),(2,1),(1,2)],
}
chess_board = []
chess_cursor = [4, 6]
chess_selected = None
chess_turn = "w"
chess_castling = set()
chess_ep = None
chess_over = False
chess_message = "YOUR MOVE"
chess_last_move = None
chess_result_shown = False


def chess_new_game():
    global chess_board, chess_cursor, chess_selected, chess_turn
    global chess_castling, chess_ep, chess_over, chess_message, chess_last_move, chess_result_shown
    chess_board = [list("rnbqkbnr"), list("pppppppp"),
                   list("........"), list("........"),
                   list("........"), list("........"),
                   list("PPPPPPPP"), list("RNBQKBNR")]
    chess_cursor = [4, 6]
    chess_selected = None
    chess_turn = "w"
    chess_castling = {"K", "Q", "k", "q"}
    chess_ep = None
    chess_over = False
    chess_message = "YOUR MOVE"
    chess_last_move = None
    chess_result_shown = False


def chess_color(piece):
    if piece == ".":
        return None
    return "w" if piece.isupper() else "b"


def chess_find_king(board, side):
    target = "K" if side == "w" else "k"
    for y in range(8):
        for x in range(8):
            if board[y][x] == target:
                return (x, y)
    return None


def chess_attacked(board, x, y, by_side):
    # Pawn attacks
    pawn = "P" if by_side == "w" else "p"
    py = y + (1 if by_side == "w" else -1)
    for px in (x - 1, x + 1):
        if 0 <= px < 8 and 0 <= py < 8 and board[py][px] == pawn:
            return True
    # Knights
    knight = "N" if by_side == "w" else "n"
    for dx, dy in ((1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < 8 and 0 <= ny < 8 and board[ny][nx] == knight:
            return True
    # Kings
    king = "K" if by_side == "w" else "k"
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            nx, ny = x + dx, y + dy
            if (dx or dy) and 0 <= nx < 8 and 0 <= ny < 8 and board[ny][nx] == king:
                return True
    # Sliding attacks
    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        nx, ny, distance = x + dx, y + dy, 1
        while 0 <= nx < 8 and 0 <= ny < 8:
            piece = board[ny][nx]
            if piece != ".":
                if chess_color(piece) == by_side:
                    kind = piece.upper()
                    if kind == "Q" or (distance == 1 and kind == "K"):
                        return True
                    if (dx == 0 or dy == 0) and kind == "R":
                        return True
                    if (dx != 0 and dy != 0) and kind == "B":
                        return True
                break
            nx += dx
            ny += dy
            distance += 1
    return False


def chess_in_check(board, side):
    king = chess_find_king(board, side)
    return king is None or chess_attacked(board, king[0], king[1], "b" if side == "w" else "w")


def chess_pseudo_moves(board, x, y, castling, ep):
    piece = board[y][x]
    side = chess_color(piece)
    if side is None:
        return []
    kind = piece.upper()
    moves = []
    def add(nx, ny, promo=None, extra=None):
        if not (0 <= nx < 8 and 0 <= ny < 8):
            return False
        target = board[ny][nx]
        if target != "." and (chess_color(target) == side or target.upper() == "K"):
            return False
        moves.append((x, y, nx, ny, promo, extra))
        return target == "."
    if kind == "P":
        step = -1 if side == "w" else 1
        start = 6 if side == "w" else 1
        last = 0 if side == "w" else 7
        ny = y + step
        if 0 <= ny < 8 and board[ny][x] == ".":
            add(x, ny, "Q" if ny == last else None)
            if y == start and board[y + 2*step][x] == ".":
                add(x, y + 2*step, None, "double")
        for nx in (x-1, x+1):
            if 0 <= nx < 8 and 0 <= ny < 8:
                target = board[ny][nx]
                if target != "." and chess_color(target) != side and target.upper() != "K":
                    add(nx, ny, "Q" if ny == last else None)
                elif ep == (nx, ny):
                    add(nx, ny, None, "ep")
    elif kind == "N":
        for dx, dy in ((1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1)):
            add(x+dx, y+dy)
    elif kind == "K":
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                if dx or dy: add(x+dx, y+dy)
        home = 7 if side == "w" else 0
        enemy = "b" if side == "w" else "w"
        if (x, y) == (4, home) and not chess_in_check(board, side):
            short = "K" if side == "w" else "k"
            long = "Q" if side == "w" else "q"
            if short in castling and board[home][5] == board[home][6] == "." and board[home][7] == ("R" if side == "w" else "r") and not chess_attacked(board,5,home,enemy) and not chess_attacked(board,6,home,enemy):
                add(6, home, None, "castle_k")
            if long in castling and board[home][1] == board[home][2] == board[home][3] == "." and board[home][0] == ("R" if side == "w" else "r") and not chess_attacked(board,3,home,enemy) and not chess_attacked(board,2,home,enemy):
                add(2, home, None, "castle_q")
    else:
        directions = []
        if kind in ("R", "Q"): directions += [(1,0),(-1,0),(0,1),(0,-1)]
        if kind in ("B", "Q"): directions += [(1,1),(1,-1),(-1,1),(-1,-1)]
        for dx, dy in directions:
            nx, ny = x+dx, y+dy
            while 0 <= nx < 8 and 0 <= ny < 8:
                if not add(nx, ny): break
                nx += dx
                ny += dy
    return moves


def chess_apply(board, move, castling, ep):
    fx, fy, tx, ty, promo, extra = move
    new_board = [row[:] for row in board]
    piece = new_board[fy][fx]
    captured = new_board[ty][tx]
    new_board[fy][fx] = "."
    if extra == "ep":
        captured = new_board[ty + (1 if piece.isupper() else -1)][tx]
        new_board[ty + (1 if piece.isupper() else -1)][tx] = "."
    if extra == "castle_k":
        new_board[ty][5], new_board[ty][7] = new_board[ty][7], "."
    elif extra == "castle_q":
        new_board[ty][3], new_board[ty][0] = new_board[ty][0], "."
    if promo:
        piece = promo if piece.isupper() else promo.lower()
    new_board[ty][tx] = piece
    rights = set(castling)
    if piece.upper() == "K" or board[fy][fx].upper() == "K":
        rights.discard("K" if board[fy][fx].isupper() else "k")
        rights.discard("Q" if board[fy][fx].isupper() else "q")
    corner_rights = {
        (0, 7): ("Q", "w"), (7, 7): ("K", "w"),
        (0, 0): ("q", "b"), (7, 0): ("k", "b"),
    }
    for square, (right, rook_side) in corner_rights.items():
        if (fx, fy) == square or (tx, ty) == square:
            rights.discard(right)
    new_ep = (fx, (fy+ty)//2) if extra == "double" else None
    return new_board, rights, new_ep, captured


def chess_legal_moves(board, side, castling, ep):
    legal = []
    for y in range(8):
        for x in range(8):
            if chess_color(board[y][x]) == side:
                for move in chess_pseudo_moves(board, x, y, castling, ep):
                    nb, _, _, _ = chess_apply(board, move, castling, ep)
                    if not chess_in_check(nb, side):
                        legal.append(move)
    return legal


def chess_material(board):
    values = {"P":100, "N":320, "B":330, "R":500, "Q":900, "K":20000}
    score = 0
    for row in board:
        for piece in row:
            if piece != ".":
                score += values[piece.upper()] * (1 if piece.isupper() else -1)
    return score


def chess_computer_move():
    global chess_board, chess_castling, chess_ep, chess_last_move
    # A small one-ply material evaluator: legal, responsive, and dependency-free.
    moves = chess_legal_moves(chess_board, "b", chess_castling, chess_ep)
    if not moves:
        return False
    scored = []
    for move in moves:
        nb, rights, ep, captured = chess_apply(chess_board, move, chess_castling, chess_ep)
        score = -chess_material(nb)  # Black prefers a lower White-minus-Black score.
        # Prefer central squares and avoid leaving the king in check (already filtered).
        score += (3.5 - abs(move[2]-3.5) + 3.5 - abs(move[3]-3.5)) * 2
        score += random.random() * 0.5
        scored.append((score, move, nb, rights, ep))
    _, move, nb, rights, ep = max(scored, key=lambda item: item[0])
    chess_board, chess_castling, chess_ep = nb, rights, ep
    chess_last_move = move[:4]
    return True


def chess_finish_turn():
    global chess_turn, chess_over, chess_message
    chess_turn = "b" if chess_turn == "w" else "w"
    moves = chess_legal_moves(chess_board, chess_turn, chess_castling, chess_ep)
    if not moves:
        chess_over = True
        if chess_in_check(chess_board, chess_turn):
            chess_message = "CHECKMATE - YOU WIN" if chess_turn == "b" else "CHECKMATE - CPU WINS"
        else:
            chess_message = "STALEMATE"
    elif chess_in_check(chess_board, chess_turn):
        chess_message = "CHECK!"
    else:
        chess_message = "YOUR MOVE" if chess_turn == "w" else "CPU THINKING"


def chess_select_square():
    global chess_selected, chess_board, chess_castling, chess_ep, chess_turn
    global chess_over, chess_message, chess_last_move
    if chess_over:
        chess_new_game()
        return
    x, y = chess_cursor
    piece = chess_board[y][x]
    if chess_selected is None:
        if chess_color(piece) == "w":
            chess_selected = (x, y)
        return
    if (x, y) == chess_selected:
        chess_selected = None
        return
    legal = chess_legal_moves(chess_board, "w", chess_castling, chess_ep)
    chosen = next((m for m in legal if m[0:2] == chess_selected and m[2:4] == (x,y)), None)
    if chosen is None:
        if chess_color(piece) == "w":
            chess_selected = (x, y)
        else:
            chess_selected = None
        return
    chess_board, chess_castling, chess_ep, _ = chess_apply(chess_board, chosen, chess_castling, chess_ep)
    chess_last_move = chosen[:4]
    chess_selected = None
    chess_finish_turn()
    if not chess_over:
        chess_computer_move()
        chess_finish_turn()


def draw_chess():
    global chess_result_shown
    if chess_over and not chess_result_shown:
        sense.show_message(chess_message, scroll_speed=0.07,
                           text_colour=yellow, back_colour=black)
        chess_result_shown = True
    pixels = [black] * 64
    for y in range(8):
        for x in range(8):
            piece = chess_board[y][x]
            base = (24, 30, 38) if (x+y) % 2 == 0 else (5, 8, 12)
            color = CHESS_GLYPHS.get(piece, base) if piece != "." else base
            # A bright cursor is easy to spot even when it is on a piece.
            if chess_selected == (x,y):
                color = yellow
            if chess_cursor == [x,y]:
                color = red
            pixels[y*8+x] = color
    sense.set_pixels(pixels)


def draw_marble_maze():
    pixels = [black] * 64
    for y, row in enumerate(MARBLE_MAZE):
        for x, cell in enumerate(row):
            index = y * 8 + x
            if cell == "#":
                pixels[index] = (35, 35, 35)
            elif cell == "H":
                pixels[index] = red
            elif cell == "G":
                pixels[index] = green
    mx, my = marble_position
    pixels[my * 8 + mx] = yellow if not marble_won else green
    sense.set_pixels(pixels)


def start_marble_maze(level=None):
    global marble_position, marble_last_move, marble_won, marble_falls
    global marble_level, MARBLE_MAZE, marble_level_message_shown
    if level is not None:
        marble_level = max(0, min(MARBLE_LEVEL_COUNT - 1, level))
    MARBLE_MAZE = MARBLE_MAZES[marble_level]
    marble_position = (1, 1)
    marble_last_move = 0.0
    marble_won = False
    marble_falls = 0
    marble_level_message_shown = False


def update_marble_maze():
    global marble_position, marble_last_move, marble_won, marble_falls
    global marble_level, MARBLE_MAZE, marble_level_message_shown
    if marble_won:
        if not marble_level_message_shown:
            if marble_level + 1 < MARBLE_LEVEL_COUNT:
                sense.show_message(
                    "LEVEL {} CLEAR".format(marble_level + 1),
                    scroll_speed=0.07, text_colour=green, back_colour=black,
                )
            else:
                sense.show_message(
                    "ALL {} LEVELS CLEAR!".format(MARBLE_LEVEL_COUNT),
                    scroll_speed=0.07, text_colour=green, back_colour=black,
                )
            marble_level_message_shown = True
        return
    if time.time() - marble_last_move < 0.16:
        return
    accel = sense.get_accelerometer_raw()
    ax, ay = accel["x"], accel["y"]
    dx = 1 if ax > 0.32 else -1 if ax < -0.32 else 0
    dy = 1 if ay > 0.32 else -1 if ay < -0.32 else 0
    # Move one grid cell at a time; the stronger tilt axis takes priority.
    if abs(ax) >= abs(ay) and dx:
        dy = 0
    elif dy:
        dx = 0
    if not dx and not dy:
        return
    marble_last_move = time.time()
    game_activity()
    x, y = marble_position
    nx, ny = x + dx, y + dy
    if not (0 <= nx < 8 and 0 <= ny < 8):
        return
    cell = MARBLE_MAZE[ny][nx]
    if cell == "#":
        return
    if cell == "H":
        marble_falls += 1
        marble_position = (1, 1)
        return
    marble_position = (nx, ny)
    if cell == "G":
        marble_won = True


# =============================================================================
# v8 GAMES: Pong, Tetris, Breakout, Minesweeper, Tic-Tac-Toe, Simon Says,
# Flappy Bird and 2048.
#
# Every game follows one pattern:
#   start_X()        resets the game
#   update_X()       advances time-based logic (never blocks)
#   draw_X()         paints the 8x8 matrix (game-over text scrolls once)
#   X_press(dir)     receives joystick presses (registered in GAME_PRESS_HANDLERS)
# Games that need the centre button for an in-game action (Chess, Minesweeper,
# Tic-Tac-Toe) are registered in GAME_CENTRE_HANDLERS instead of the short-press
# "back to menu" behaviour, and are left by holding the centre button for
# 2.5 to under 3 seconds.
# =============================================================================
GAME_TILT_CONTROL = True       # Pong / Breakout paddles also follow wrist tilt
GAME_TILT_THRESHOLD = 0.30     # g of tilt needed to move a paddle
PONG_WIN_SCORE = 5             # First to this many points wins
PONG_CPU_SKILL = 0.70          # 0..1; chance per tick that the CPU paddle tracks the ball
BREAKOUT_LIVES = 3
MINESWEEPER_MINES = 8
MINESWEEPER_FLAG_HOLD_SECONDS = 0.8   # Hold centre this long (but under 2.5 s) to flag
TTT_CPU_MISTAKE_CHANCE = 0.15  # 0 = the CPU never errs (you can only draw)


# ---- shared helpers ---------------------------------------------------------
def game_activity():
    """Count tilt play as activity so the screen does not sleep mid-game."""
    global last_interaction_time
    last_interaction_time = time.time()


def flush_stick_events():
    """Discard joystick events queued while a blocking message scrolled.

    middle_press_time is cleared too, so a discarded centre-release can never
    leave the 3 second shutdown timer running.
    """
    global middle_press_time
    try:
        sense.stick.get_events()
    except Exception:
        pass
    middle_press_time = None


def high_score_path(name):
    return os.path.join(DATA_DIR, "{}_high_score.txt".format(name))


def load_high_score(name):
    try:
        with open(high_score_path(name), "r") as file:
            return int(file.read().strip())
    except (OSError, ValueError):
        return 0


def record_high_score(name, score):
    """Store the score if it beats the saved best; return the best score."""
    best = load_high_score(name)
    if score > best:
        best = score
        try:
            with open(high_score_path(name), "w") as file:
                file.write(str(score))
        except OSError as exc:
            log_error("could not save {} high score: {}".format(name, exc))
    return best


def game_over_feedback(name, score):
    """Buzz the wrist and scroll 'SCORE n BEST m' once (blocks briefly)."""
    best = record_high_score(name, score)
    alert_pattern(((0.2, 0.1), (0.2, 0.0)))
    sense.show_message("SCORE {} BEST {}".format(score, best), scroll_speed=0.07,
                       text_colour=yellow, back_colour=black)
    flush_stick_events()


def show_game_message(text, colour=yellow):
    sense.show_message(text, scroll_speed=0.07, text_colour=colour, back_colour=black)
    flush_stick_events()


def paint_red_x(pixels):
    for i in range(8):
        pixels[i * 8 + i] = red
        pixels[i * 8 + (7 - i)] = red


def tilt_direction():
    """-1 / 0 / +1 from the accelerometer X axis (same sense as Marble Maze)."""
    if not GAME_TILT_CONTROL:
        return 0
    ax = sense.get_accelerometer_raw()["x"]
    if ax > GAME_TILT_THRESHOLD:
        return 1
    if ax < -GAME_TILT_THRESHOLD:
        return -1
    return 0


# =============================================================================
# PONG - you (bottom, cyan) against the CPU (top, red). First to 5 wins.
# LEFT/RIGHT or tilt moves the paddle. UP restarts after the match.
# =============================================================================
PONG_PADDLE_WIDTH = 3
PONG_BASE_TICK = 0.22
pong_player_x = 2
pong_cpu_x = 2
pong_ball = [3, 3]
pong_vx = 1
pong_vy = 1
pong_player_score = 0
pong_cpu_score = 0
pong_tick = PONG_BASE_TICK
pong_last_tick = 0.0
pong_last_paddle = 0.0
pong_serve_until = 0.0
pong_over = False
pong_result_shown = False


def pong_serve(toward_player):
    global pong_ball, pong_vx, pong_vy, pong_serve_until, pong_last_tick, pong_tick
    pong_ball = [random.choice((3, 4)), 3 if toward_player else 4]
    pong_vx = random.choice((-1, 1))
    pong_vy = 1 if toward_player else -1
    pong_tick = PONG_BASE_TICK
    pong_serve_until = time.time() + 1.2
    pong_last_tick = pong_serve_until


def start_pong():
    global pong_player_x, pong_cpu_x, pong_player_score, pong_cpu_score
    global pong_over, pong_result_shown
    pong_player_x = 2
    pong_cpu_x = 2
    pong_player_score = 0
    pong_cpu_score = 0
    pong_over = False
    pong_result_shown = False
    pong_serve(random.choice((True, False)))


def _paddle_zone_vx(offset, current_vx):
    """Hitting the paddle's outer cells angles the ball; the middle keeps its course."""
    if offset == 0:
        return -1
    if offset == PONG_PADDLE_WIDTH - 1:
        return 1
    return current_vx


def update_pong():
    global pong_player_x, pong_cpu_x, pong_ball, pong_vx, pong_vy, pong_tick
    global pong_last_tick, pong_last_paddle, pong_player_score, pong_cpu_score, pong_over
    if pong_over:
        return
    now = time.time()
    if now - pong_last_paddle >= 0.09:
        pong_last_paddle = now
        tilt = tilt_direction()
        if tilt:
            pong_player_x = max(0, min(8 - PONG_PADDLE_WIDTH, pong_player_x + tilt))
            game_activity()
    if now < pong_serve_until or now - pong_last_tick < pong_tick:
        return
    pong_last_tick = now

    # CPU paddle: tracks the ball, but misses some ticks so it can be beaten.
    if random.random() < PONG_CPU_SKILL:
        centre = pong_cpu_x + PONG_PADDLE_WIDTH // 2
        if pong_ball[0] < centre:
            pong_cpu_x = max(0, pong_cpu_x - 1)
        elif pong_ball[0] > centre:
            pong_cpu_x = min(8 - PONG_PADDLE_WIDTH, pong_cpu_x + 1)

    x, y = pong_ball
    nx, ny = x + pong_vx, y + pong_vy
    if nx < 0 or nx > 7:
        pong_vx = -pong_vx
        nx = x + pong_vx
    scorer = None
    if ny >= 7:                                   # player's edge
        if pong_player_x <= nx < pong_player_x + PONG_PADDLE_WIDTH:
            pong_vy = -1
            pong_vx = _paddle_zone_vx(nx - pong_player_x, pong_vx)
            pong_tick = max(0.09, pong_tick - 0.008)
            ny = 7
        else:
            scorer = "cpu"
    elif ny <= 0:                                 # CPU's edge
        if pong_cpu_x <= nx < pong_cpu_x + PONG_PADDLE_WIDTH:
            pong_vy = 1
            pong_vx = _paddle_zone_vx(nx - pong_cpu_x, pong_vx)
            pong_tick = max(0.09, pong_tick - 0.008)
            ny = 0
        else:
            scorer = "player"
    if scorer is None:
        pong_ball = [nx, ny]
        return
    if scorer == "cpu":
        pong_cpu_score += 1
    else:
        pong_player_score += 1
    alert_pattern(((0.1, 0.0),))
    if pong_cpu_score >= PONG_WIN_SCORE or pong_player_score >= PONG_WIN_SCORE:
        pong_over = True
    else:
        pong_serve(toward_player=(scorer == "cpu"))


def draw_pong():
    global pong_result_shown
    if pong_over and not pong_result_shown:
        pong_result_shown = True
        alert_pattern(((0.2, 0.1), (0.2, 0.0)))
        show_game_message("YOU WIN" if pong_player_score > pong_cpu_score else "CPU WINS",
                          green if pong_player_score > pong_cpu_score else red)
    pixels = [black] * 64
    for i in range(PONG_PADDLE_WIDTH):
        pixels[7 * 8 + pong_player_x + i] = cyan
        pixels[0 * 8 + pong_cpu_x + i] = (255, 60, 60)
    if pong_over or time.time() < pong_serve_until:
        for i in range(pong_cpu_score):                # CPU score (red) on row 2
            pixels[2 * 8 + i] = red
        for i in range(pong_player_score):             # your score (green) on row 5
            pixels[5 * 8 + i] = green
    if not pong_over:
        pixels[pong_ball[1] * 8 + pong_ball[0]] = white
    sense.set_pixels(pixels)


def pong_press(direction):
    global pong_player_x
    if pong_over:
        if direction == "up":
            start_pong()
        return
    if direction == "left":
        pong_player_x = max(0, pong_player_x - 1)
    elif direction == "right":
        pong_player_x = min(8 - PONG_PADDLE_WIDTH, pong_player_x + 1)


def pong_frame():
    update_pong()
    draw_pong()


# =============================================================================
# BREAKOUT - clear the wall with the ball. LEFT/RIGHT or tilt moves the paddle,
# UP launches the ball (and restarts after game over). Three lives; each cleared
# wall brings a faster one.
# =============================================================================
BREAKOUT_PADDLE_WIDTH = 3
BREAKOUT_BASE_TICK = 0.20
BREAKOUT_ROW_COLORS = {0: red, 1: orange, 2: yellow}
breakout_bricks = set()
breakout_paddle_x = 2
breakout_ball = [3, 6]
breakout_vx = 1
breakout_vy = -1
breakout_launched = False
breakout_lives = BREAKOUT_LIVES
breakout_score = 0
breakout_level = 1
breakout_tick = BREAKOUT_BASE_TICK
breakout_last_tick = 0.0
breakout_last_paddle = 0.0
breakout_over = False
breakout_result_shown = False


def breakout_wall():
    return {(x, y) for y in range(3) for x in range(8)}


def breakout_reset_ball():
    global breakout_ball, breakout_launched, breakout_vx, breakout_vy
    breakout_ball = [breakout_paddle_x + 1, 6]
    breakout_launched = False
    breakout_vx = random.choice((-1, 1))
    breakout_vy = -1


def start_breakout():
    global breakout_bricks, breakout_paddle_x, breakout_lives, breakout_score
    global breakout_level, breakout_tick, breakout_over, breakout_result_shown
    breakout_bricks = breakout_wall()
    breakout_paddle_x = 2
    breakout_lives = BREAKOUT_LIVES
    breakout_score = 0
    breakout_level = 1
    breakout_tick = BREAKOUT_BASE_TICK
    breakout_over = False
    breakout_result_shown = False
    breakout_reset_ball()


def breakout_next_level():
    global breakout_level, breakout_bricks, breakout_tick
    breakout_level += 1
    breakout_bricks = breakout_wall()
    breakout_tick = max(0.08, BREAKOUT_BASE_TICK - 0.02 * (breakout_level - 1))
    breakout_reset_ball()
    alert_pattern(((0.1, 0.1), (0.1, 0.0)))
    show_game_message("LEVEL {}".format(breakout_level), green)


def update_breakout():
    global breakout_paddle_x, breakout_ball, breakout_vx, breakout_vy
    global breakout_last_tick, breakout_last_paddle, breakout_score, breakout_lives
    global breakout_over
    if breakout_over:
        return
    now = time.time()
    if now - breakout_last_paddle >= 0.09:
        breakout_last_paddle = now
        tilt = tilt_direction()
        if tilt:
            breakout_paddle_x = max(0, min(8 - BREAKOUT_PADDLE_WIDTH, breakout_paddle_x + tilt))
            game_activity()
    if not breakout_launched:
        breakout_ball = [breakout_paddle_x + 1, 6]     # ball rides the paddle
        return
    if now - breakout_last_tick < breakout_tick:
        return
    breakout_last_tick = now

    x, y = breakout_ball
    nx, ny = x + breakout_vx, y + breakout_vy
    if nx < 0 or nx > 7:
        breakout_vx = -breakout_vx
        nx = x + breakout_vx
    if ny < 0:
        breakout_vy = -breakout_vy
        ny = y + breakout_vy
    if (nx, ny) in breakout_bricks:
        breakout_bricks.discard((nx, ny))
        breakout_score += 1
        breakout_vy = -breakout_vy
        nx, ny = x, y                                  # bounce on the spot
        if not breakout_bricks:
            breakout_next_level()
            return
    elif ny >= 7:
        if breakout_paddle_x <= nx < breakout_paddle_x + BREAKOUT_PADDLE_WIDTH:
            breakout_vy = -1
            breakout_vx = _breakout_zone_vx(nx - breakout_paddle_x, breakout_vx)
            ny = 7
        else:
            breakout_lives -= 1
            alert_pattern(((0.15, 0.0),))
            if breakout_lives <= 0:
                breakout_over = True
            else:
                breakout_reset_ball()
            return
    breakout_ball = [nx, ny]


def _breakout_zone_vx(offset, current_vx):
    if offset == 0:
        return -1
    if offset == BREAKOUT_PADDLE_WIDTH - 1:
        return 1
    return current_vx


def draw_breakout():
    global breakout_result_shown
    if breakout_over and not breakout_result_shown:
        breakout_result_shown = True
        game_over_feedback("breakout", breakout_score)
    pixels = [black] * 64
    for (x, y) in breakout_bricks:
        pixels[y * 8 + x] = BREAKOUT_ROW_COLORS.get(y, white)
    for i in range(BREAKOUT_PADDLE_WIDTH):
        pixels[7 * 8 + breakout_paddle_x + i] = cyan
    if breakout_over:
        paint_red_x(pixels)
    else:
        pixels[breakout_ball[1] * 8 + breakout_ball[0]] = white
        if not breakout_launched:                      # lives, shown while waiting to launch
            for i in range(breakout_lives):
                pixels[5 * 8 + i] = (0, 90, 170)
    sense.set_pixels(pixels)


def breakout_press(direction):
    global breakout_paddle_x, breakout_launched, breakout_last_tick
    if breakout_over:
        if direction == "up":
            start_breakout()
        return
    if direction == "left":
        breakout_paddle_x = max(0, breakout_paddle_x - 1)
    elif direction == "right":
        breakout_paddle_x = min(8 - BREAKOUT_PADDLE_WIDTH, breakout_paddle_x + 1)
    elif direction == "up" and not breakout_launched:
        breakout_launched = True
        breakout_last_tick = time.time()


def breakout_frame():
    update_breakout()
    draw_breakout()


# =============================================================================
# TETRIS on the 8x8 matrix. LEFT/RIGHT move, UP rotates, DOWN drops one row.
# UP restarts after game over.
# =============================================================================
TETRIS_SHAPES = {
    "I": [(0, 0), (1, 0), (2, 0), (3, 0)],
    "O": [(0, 0), (1, 0), (0, 1), (1, 1)],
    "T": [(0, 0), (1, 0), (2, 0), (1, 1)],
    "S": [(1, 0), (2, 0), (0, 1), (1, 1)],
    "Z": [(0, 0), (1, 0), (1, 1), (2, 1)],
    "J": [(0, 0), (0, 1), (1, 1), (2, 1)],
    "L": [(2, 0), (0, 1), (1, 1), (2, 1)],
}
TETRIS_COLORS = {"I": cyan, "O": yellow, "T": magenta, "S": green,
                 "Z": red, "J": blue, "L": orange}
tetris_board = [[None] * 8 for _ in range(8)]
tetris_cells = []
tetris_color = white
tetris_px = 0
tetris_py = 0
tetris_score = 0
tetris_lines = 0
tetris_interval = 0.8
tetris_last_drop = 0.0
tetris_over = False
tetris_result_shown = False


def tetris_fits(cells, px, py):
    for cx, cy in cells:
        x, y = px + cx, py + cy
        if x < 0 or x >= 8 or y >= 8:
            return False
        if y >= 0 and tetris_board[y][x] is not None:
            return False
    return True


def tetris_spawn():
    global tetris_cells, tetris_color, tetris_px, tetris_py, tetris_over
    name = random.choice(list(TETRIS_SHAPES))
    tetris_cells = list(TETRIS_SHAPES[name])
    tetris_color = TETRIS_COLORS[name]
    width = max(cx for cx, _ in tetris_cells) + 1
    tetris_px = (8 - width) // 2
    tetris_py = 0
    if not tetris_fits(tetris_cells, tetris_px, tetris_py):
        tetris_over = True


def start_tetris():
    global tetris_board, tetris_score, tetris_lines, tetris_interval
    global tetris_last_drop, tetris_over, tetris_result_shown
    tetris_board = [[None] * 8 for _ in range(8)]
    tetris_score = 0
    tetris_lines = 0
    tetris_interval = 0.8
    tetris_last_drop = time.time()
    tetris_over = False
    tetris_result_shown = False
    tetris_spawn()


def tetris_lock():
    global tetris_board, tetris_score, tetris_lines, tetris_interval
    for cx, cy in tetris_cells:
        x, y = tetris_px + cx, tetris_py + cy
        if 0 <= x < 8 and 0 <= y < 8:
            tetris_board[y][x] = tetris_color
    kept = [row for row in tetris_board if any(cell is None for cell in row)]
    cleared = 8 - len(kept)
    if cleared:
        tetris_board = [[None] * 8 for _ in range(cleared)] + kept
        tetris_lines += cleared
        tetris_score += (0, 10, 30, 60, 100)[min(cleared, 4)]
        tetris_interval = max(0.25, 0.8 - 0.04 * tetris_lines)
        alert_pattern(((0.08, 0.0),))
    tetris_score += 1                                   # one point per piece
    tetris_spawn()


def tetris_rotated(cells):
    rotated = [(-cy, cx) for cx, cy in cells]
    min_x = min(x for x, _ in rotated)
    min_y = min(y for _, y in rotated)
    return [(x - min_x, y - min_y) for x, y in rotated]


def update_tetris():
    global tetris_py, tetris_last_drop
    if tetris_over:
        return
    now = time.time()
    if now - tetris_last_drop < tetris_interval:
        return
    tetris_last_drop = now
    if tetris_fits(tetris_cells, tetris_px, tetris_py + 1):
        tetris_py += 1
    else:
        tetris_lock()


def draw_tetris():
    global tetris_result_shown
    if tetris_over and not tetris_result_shown:
        tetris_result_shown = True
        game_over_feedback("tetris", tetris_score)
    pixels = [black] * 64
    for y in range(8):
        for x in range(8):
            cell = tetris_board[y][x]
            if cell is not None:
                pixels[y * 8 + x] = scale_color(cell, 0.5)   # settled blocks are dimmer
    if tetris_over:
        paint_red_x(pixels)
    else:
        for cx, cy in tetris_cells:
            x, y = tetris_px + cx, tetris_py + cy
            if 0 <= x < 8 and 0 <= y < 8:
                pixels[y * 8 + x] = tetris_color
    sense.set_pixels(pixels)


def tetris_press(direction):
    global tetris_px, tetris_py, tetris_cells, tetris_last_drop
    if tetris_over:
        if direction == "up":
            start_tetris()
        return
    if direction == "left":
        if tetris_fits(tetris_cells, tetris_px - 1, tetris_py):
            tetris_px -= 1
    elif direction == "right":
        if tetris_fits(tetris_cells, tetris_px + 1, tetris_py):
            tetris_px += 1
    elif direction == "down":
        if tetris_fits(tetris_cells, tetris_px, tetris_py + 1):
            tetris_py += 1
            tetris_last_drop = time.time()
    elif direction == "up":
        rotated = tetris_rotated(tetris_cells)
        for kick in (0, -1, 1, -2, 2):                  # small wall kicks
            if tetris_fits(rotated, tetris_px + kick, tetris_py):
                tetris_cells = rotated
                tetris_px += kick
                break


def tetris_frame():
    update_tetris()
    draw_tetris()


# =============================================================================
# MINESWEEPER - 8x8 board. Joystick moves the cursor (blinking white).
# Short centre press = reveal. Hold centre 0.8-2.5 s = flag/unflag.
# The first reveal is always safe. After the game, centre starts a new one.
# Colours: blue = hidden, magenta = flag, dark grey = empty, 1 green, 2 yellow,
# 3 orange, 4 red, 5+ other. Hold centre 2.5-3 s to leave.
# =============================================================================
MINE_NUMBER_COLORS = {1: (0, 160, 0), 2: (200, 200, 0), 3: (255, 110, 0), 4: (255, 0, 0),
                      5: (255, 0, 120), 6: (0, 200, 200), 7: (255, 255, 255), 8: (255, 255, 255)}
mine_set = set()
mine_revealed = set()
mine_flags = set()
mine_cursor = [0, 0]
mine_first = True
mine_over = False
mine_won = False
mine_result_shown = False


def minesweeper_new_game():
    global mine_set, mine_revealed, mine_flags, mine_cursor, mine_first
    global mine_over, mine_won, mine_result_shown
    mine_set = set()
    mine_revealed = set()
    mine_flags = set()
    mine_cursor = [3, 3]
    mine_first = True
    mine_over = False
    mine_won = False
    mine_result_shown = False


def _mine_neighbours(x, y):
    return [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            if (dx or dy) and 0 <= x + dx < 8 and 0 <= y + dy < 8]


def mine_count(x, y):
    return sum(1 for cell in _mine_neighbours(x, y) if cell in mine_set)


def _mine_place(safe_x, safe_y):
    """Lay the mines after the first reveal so that first click opens up."""
    global mine_set
    forbidden = {(safe_x, safe_y)} | set(_mine_neighbours(safe_x, safe_y))
    cells = [(x, y) for y in range(8) for x in range(8) if (x, y) not in forbidden]
    mine_set = set(random.sample(cells, min(MINESWEEPER_MINES, len(cells))))


def mine_reveal(x, y):
    global mine_first, mine_over, mine_won
    if (x, y) in mine_flags or (x, y) in mine_revealed:
        return
    if mine_first:
        _mine_place(x, y)
        mine_first = False
    if (x, y) in mine_set:
        mine_over = True
        mine_won = False
        return
    stack = [(x, y)]
    while stack:
        cx, cy = stack.pop()
        if (cx, cy) in mine_revealed or (cx, cy) in mine_flags:
            continue
        mine_revealed.add((cx, cy))
        if mine_count(cx, cy) == 0:
            stack.extend(n for n in _mine_neighbours(cx, cy) if n not in mine_revealed)
    if len(mine_revealed) == 64 - len(mine_set):
        mine_over = True
        mine_won = True


def minesweeper_centre(hold_duration):
    if mine_over:
        minesweeper_new_game()
        return
    x, y = mine_cursor
    if hold_duration >= MINESWEEPER_FLAG_HOLD_SECONDS:
        if (x, y) not in mine_revealed:
            if (x, y) in mine_flags:
                mine_flags.discard((x, y))
            else:
                mine_flags.add((x, y))
            alert_pattern(((0.06, 0.0),))
    else:
        mine_reveal(x, y)


def minesweeper_press(direction):
    if mine_over:
        return
    step = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}.get(direction)
    if step:
        mine_cursor[0] = max(0, min(7, mine_cursor[0] + step[0]))
        mine_cursor[1] = max(0, min(7, mine_cursor[1] + step[1]))


def draw_minesweeper():
    global mine_result_shown
    if mine_over and not mine_result_shown:
        mine_result_shown = True
        alert_pattern(((0.2, 0.1), (0.2, 0.0)))
        show_game_message("YOU WIN" if mine_won else "BOOM", green if mine_won else red)
    blink = int(time.time() * 3) % 2 == 0
    pixels = []
    for y in range(8):
        for x in range(8):
            cell = (x, y)
            if mine_over and cell in mine_set:
                colour = green if mine_won else red
            elif cell in mine_revealed:
                number = mine_count(x, y)
                colour = MINE_NUMBER_COLORS.get(number, (12, 12, 12)) if number else (12, 12, 12)
            elif cell in mine_flags:
                colour = magenta
            else:
                colour = (0, 0, 70)
            if not mine_over and mine_cursor == [x, y] and blink:
                colour = white
            pixels.append(colour)
    sense.set_pixels(pixels)


def minesweeper_frame():
    draw_minesweeper()


# =============================================================================
# TIC-TAC-TOE - you are X (red), the CPU is O (cyan). Joystick moves the blinking
# cursor, centre places your mark. The CPU plays near-perfect minimax with the
# occasional deliberate slip (TTT_CPU_MISTAKE_CHANCE). Who starts alternates.
# After a result, centre starts a new game. Hold centre 2.5-3 s to leave.
# =============================================================================
TTT_LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8),
             (0, 4, 8), (2, 4, 6))
TTT_X_COLOR = red
TTT_O_COLOR = cyan
ttt_board = [None] * 9
ttt_cursor = [1, 1]            # [column, row]
ttt_over = False
ttt_message = ""
ttt_win_line = ()
ttt_result_shown = False
ttt_games_started = 0


def ttt_winner(board):
    for a, b, c in TTT_LINES:
        if board[a] is not None and board[a] == board[b] == board[c]:
            return board[a], (a, b, c)
    return None, ()


def ttt_minimax(board, turn):
    """Score from O's point of view: +1 O wins, -1 X wins, 0 draw."""
    winner, _ = ttt_winner(board)
    if winner == "O":
        return 1
    if winner == "X":
        return -1
    if all(cell is not None for cell in board):
        return 0
    scores = []
    for i in range(9):
        if board[i] is None:
            board[i] = turn
            scores.append(ttt_minimax(board, "X" if turn == "O" else "O"))
            board[i] = None
    return max(scores) if turn == "O" else min(scores)


def ttt_cpu_move():
    empty = [i for i in range(9) if ttt_board[i] is None]
    if not empty:
        return
    if len(empty) == 9:
        choice = random.choice((0, 2, 4, 6, 8))          # corners/centre; skips the slow search
    elif random.random() < TTT_CPU_MISTAKE_CHANCE:
        choice = random.choice(empty)
    else:
        best_score = None
        best_moves = []
        for i in empty:
            ttt_board[i] = "O"
            score = ttt_minimax(ttt_board, "X")
            ttt_board[i] = None
            if best_score is None or score > best_score:
                best_score, best_moves = score, [i]
            elif score == best_score:
                best_moves.append(i)
        choice = random.choice(best_moves)
    ttt_board[choice] = "O"


def ttt_check_end():
    global ttt_over, ttt_message, ttt_win_line
    winner, line = ttt_winner(ttt_board)
    if winner:
        ttt_over = True
        ttt_win_line = line
        ttt_message = "YOU WIN" if winner == "X" else "CPU WINS"
    elif all(cell is not None for cell in ttt_board):
        ttt_over = True
        ttt_message = "DRAW"


def tictactoe_new_game():
    global ttt_board, ttt_cursor, ttt_over, ttt_message, ttt_win_line
    global ttt_result_shown, ttt_games_started
    ttt_board = [None] * 9
    ttt_cursor = [1, 1]
    ttt_over = False
    ttt_message = ""
    ttt_win_line = ()
    ttt_result_shown = False
    ttt_games_started += 1
    if ttt_games_started % 2 == 0:                       # CPU opens every second game
        ttt_cpu_move()


def ttt_centre(hold_duration):
    if ttt_over:
        tictactoe_new_game()
        return
    index = ttt_cursor[1] * 3 + ttt_cursor[0]
    if ttt_board[index] is not None:
        return
    ttt_board[index] = "X"
    ttt_check_end()
    if not ttt_over:
        ttt_cpu_move()
        ttt_check_end()


def ttt_press(direction):
    step = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}.get(direction)
    if step and not ttt_over:
        ttt_cursor[0] = max(0, min(2, ttt_cursor[0] + step[0]))
        ttt_cursor[1] = max(0, min(2, ttt_cursor[1] + step[1]))


def draw_tictactoe():
    global ttt_result_shown
    if ttt_over and not ttt_result_shown:
        ttt_result_shown = True
        alert_pattern(((0.2, 0.1), (0.2, 0.0)))
        show_game_message(ttt_message, green if ttt_message == "YOU WIN" else
                          yellow if ttt_message == "DRAW" else red)
    pixels = [black] * 64
    for i in range(8):                                   # grid lines on rows/columns 2 and 5
        for line in (2, 5):
            pixels[line * 8 + i] = (30, 30, 30)
            pixels[i * 8 + line] = (30, 30, 30)
    blink = int(time.time() * 3) % 2 == 0
    origins = (0, 3, 6)
    for index in range(9):
        row, col = divmod(index, 3)
        mark = ttt_board[index]
        colour = TTT_X_COLOR if mark == "X" else TTT_O_COLOR if mark == "O" else None
        if index in ttt_win_line and blink:
            colour = white
        if not ttt_over and ttt_cursor == [col, row] and blink:
            colour = white
        if colour is not None:
            for dy in (0, 1):
                for dx in (0, 1):
                    pixels[(origins[row] + dy) * 8 + origins[col] + dx] = colour
    sense.set_pixels(pixels)


def tictactoe_frame():
    draw_tictactoe()


# =============================================================================
# SIMON SAYS - watch the colours light up, then repeat them with the joystick:
#   UP = green (top)   RIGHT = red   DOWN = yellow   LEFT = blue
# A faint white X on the screen means it is your turn. UP restarts after a miss.
# =============================================================================
SIMON_DIRECTIONS = ("up", "right", "down", "left")
SIMON_COLORS = {"up": green, "right": red, "down": yellow, "left": blue}
simon_sequence = []
simon_phase = "pause"          # pause -> show -> input -> (pause ...) or over
simon_phase_start = 0.0
simon_input_index = 0
simon_flash_dir = None
simon_flash_until = 0.0
simon_result_shown = False


def simon_timing():
    on = max(0.22, 0.55 - 0.025 * len(simon_sequence))
    return on, 0.18


def start_simon():
    global simon_sequence, simon_phase, simon_phase_start, simon_input_index
    global simon_flash_dir, simon_flash_until, simon_result_shown
    simon_sequence = [random.choice(SIMON_DIRECTIONS)]
    simon_phase = "pause"
    simon_phase_start = time.time()
    simon_input_index = 0
    simon_flash_dir = None
    simon_flash_until = 0.0
    simon_result_shown = False


def simon_quadrant(x, y):
    dx, dy = x - 3.5, y - 3.5
    if abs(abs(dx) - abs(dy)) < 0.01:
        return None                                       # diagonal divider
    if abs(dy) > abs(dx):
        return "up" if dy < 0 else "down"
    return "left" if dx < 0 else "right"


def simon_lit_direction(now):
    if simon_flash_dir is not None and now < simon_flash_until:
        return simon_flash_dir
    if simon_phase == "show":
        on, gap = simon_timing()
        elapsed = now - simon_phase_start
        index = int(elapsed // (on + gap))
        if index < len(simon_sequence) and (elapsed % (on + gap)) < on:
            return simon_sequence[index]
    return None


def update_simon():
    global simon_phase, simon_phase_start, simon_input_index
    now = time.time()
    if simon_phase == "pause":
        if now - simon_phase_start >= 0.8:
            simon_phase = "show"
            simon_phase_start = now
    elif simon_phase == "show":
        on, gap = simon_timing()
        if now - simon_phase_start >= len(simon_sequence) * (on + gap):
            simon_phase = "input"
            simon_input_index = 0


def draw_simon():
    global simon_result_shown
    if simon_phase == "over":
        if not simon_result_shown:
            simon_result_shown = True
            game_over_feedback("simon", len(simon_sequence) - 1)
        pixels = [black] * 64
        paint_red_x(pixels)
        sense.set_pixels(pixels)
        return
    lit = simon_lit_direction(time.time())
    your_turn = simon_phase == "input"
    pixels = []
    for y in range(8):
        for x in range(8):
            quadrant = simon_quadrant(x, y)
            if quadrant is None:
                pixels.append((14, 14, 14) if your_turn else black)
            else:
                colour = SIMON_COLORS[quadrant]
                pixels.append(colour if quadrant == lit else scale_color(colour, 0.18))
    sense.set_pixels(pixels)


def simon_press(direction):
    global simon_phase, simon_phase_start, simon_input_index
    global simon_flash_dir, simon_flash_until
    if simon_phase == "over":
        if direction == "up":
            start_simon()
        return
    if simon_phase != "input" or direction not in SIMON_COLORS:
        return
    simon_flash_dir = direction
    simon_flash_until = time.time() + 0.25
    if direction == simon_sequence[simon_input_index]:
        simon_input_index += 1
        if simon_input_index >= len(simon_sequence):
            simon_sequence.append(random.choice(SIMON_DIRECTIONS))
            simon_phase = "pause"
            simon_phase_start = time.time() + 0.4        # a moment to see your last flash
    else:
        simon_phase = "over"


def simon_frame():
    update_simon()
    draw_simon()


# =============================================================================
# FLAPPY BIRD - UP flaps. Fly through the gaps (3 rows tall) between the green
# pipes. The first flap starts the game. UP restarts after a crash.
# =============================================================================
FLAPPY_BIRD_X = 2
FLAPPY_GAP = 3
FLAPPY_PIPE_SPACING = 4
FLAPPY_FLAP_VELOCITY = -0.55
flappy_y = 3.0
flappy_vy = 0.0
flappy_pipes = []              # each pipe: [column, gap_top_row, already_scored]
flappy_started = False
flappy_over = False
flappy_score = 0
flappy_last_phys = 0.0
flappy_last_step = 0.0
flappy_since_pipe = 0
flappy_last_gap_top = 2
flappy_result_shown = False


def start_flappy():
    global flappy_y, flappy_vy, flappy_pipes, flappy_started, flappy_over, flappy_score
    global flappy_since_pipe, flappy_last_gap_top, flappy_result_shown
    flappy_y = 3.0
    flappy_vy = 0.0
    flappy_pipes = []
    flappy_started = False
    flappy_over = False
    flappy_score = 0
    flappy_since_pipe = FLAPPY_PIPE_SPACING - 2
    flappy_last_gap_top = 2
    flappy_result_shown = False


def flappy_collided():
    row = int(round(flappy_y))
    if row >= 8:
        return True
    for pipe in flappy_pipes:
        if pipe[0] == FLAPPY_BIRD_X and not (pipe[1] <= row < pipe[1] + FLAPPY_GAP):
            return True
    return False


def update_flappy():
    global flappy_y, flappy_vy, flappy_pipes, flappy_over, flappy_score
    global flappy_last_phys, flappy_last_step, flappy_since_pipe, flappy_last_gap_top
    if flappy_over or not flappy_started:
        return
    now = time.time()
    if now - flappy_last_phys >= 0.1:                    # bird physics
        flappy_last_phys = now
        flappy_vy += 0.10
        flappy_y += flappy_vy
        if flappy_y < 0:
            flappy_y = 0.0
            flappy_vy = 0.0
    if now - flappy_last_step >= 0.45:                   # pipes advance one column
        flappy_last_step = now
        for pipe in flappy_pipes:
            pipe[0] -= 1
        flappy_pipes = [pipe for pipe in flappy_pipes if pipe[0] >= 0]
        flappy_since_pipe += 1
        if flappy_since_pipe >= FLAPPY_PIPE_SPACING:
            flappy_since_pipe = 0
            gap_top = flappy_last_gap_top + random.choice((-2, -1, 0, 1, 2))
            gap_top = max(0, min(8 - FLAPPY_GAP, gap_top))
            flappy_last_gap_top = gap_top
            flappy_pipes.append([7, gap_top, False])
        for pipe in flappy_pipes:
            if pipe[0] < FLAPPY_BIRD_X and not pipe[2]:
                pipe[2] = True
                flappy_score += 1
    if flappy_collided():
        flappy_over = True


def draw_flappy():
    global flappy_result_shown
    if flappy_over and not flappy_result_shown:
        flappy_result_shown = True
        game_over_feedback("flappy", flappy_score)
    pixels = [black] * 64
    for column, gap_top, _scored in flappy_pipes:
        for y in range(8):
            if not (gap_top <= y < gap_top + FLAPPY_GAP):
                pixels[y * 8 + column] = green
    row = max(0, min(7, int(round(flappy_y))))
    blink = flappy_started or int(time.time() * 2) % 2 == 0   # bird blinks until first flap
    if blink:
        pixels[row * 8 + FLAPPY_BIRD_X] = yellow
    if flappy_over:
        paint_red_x(pixels)
    sense.set_pixels(pixels)


def flappy_press(direction):
    global flappy_vy, flappy_started, flappy_last_phys, flappy_last_step
    if direction != "up":
        return
    if flappy_over:
        start_flappy()
        return
    if not flappy_started:
        flappy_started = True
        flappy_last_phys = flappy_last_step = time.time()
    flappy_vy = FLAPPY_FLAP_VELOCITY


def flappy_frame():
    update_flappy()
    draw_flappy()


# =============================================================================
# 2048 - slide the tiles with the joystick; equal tiles merge. Each 2x2 block is
# one tile (blue 2, cyan 4, green 8, lime 16, yellow 32, orange 64, red 128,
# pink 256, purple 512, rose 1024, white 2048+). UP restarts after game over.
# =============================================================================
G2048_COLORS = {
    0: (6, 6, 10), 2: (0, 0, 170), 4: (0, 170, 170), 8: (0, 170, 0), 16: (140, 210, 0),
    32: (230, 210, 0), 64: (255, 120, 0), 128: (255, 0, 0), 256: (255, 0, 200),
    512: (150, 0, 255), 1024: (255, 150, 200), 2048: (255, 255, 255),
}
g2048_board = [[0] * 4 for _ in range(4)]
g2048_score = 0
g2048_over = False
g2048_win_shown = False
g2048_result_shown = False


def g2048_spawn():
    empty = [(r, c) for r in range(4) for c in range(4) if g2048_board[r][c] == 0]
    if empty:
        r, c = random.choice(empty)
        g2048_board[r][c] = 4 if random.random() < 0.1 else 2


def start_game2048():
    global g2048_board, g2048_score, g2048_over, g2048_win_shown, g2048_result_shown
    g2048_board = [[0] * 4 for _ in range(4)]
    g2048_score = 0
    g2048_over = False
    g2048_win_shown = False
    g2048_result_shown = False
    g2048_spawn()
    g2048_spawn()


def g2048_slide_row(row):
    """Slide/merge one row toward index 0. Returns (new_row, points_gained)."""
    tiles = [value for value in row if value]
    merged = []
    gained = 0
    i = 0
    while i < len(tiles):
        if i + 1 < len(tiles) and tiles[i] == tiles[i + 1]:
            merged.append(tiles[i] * 2)
            gained += tiles[i] * 2
            i += 2
        else:
            merged.append(tiles[i])
            i += 1
    return merged + [0] * (4 - len(merged)), gained


def g2048_can_move():
    for r in range(4):
        for c in range(4):
            if g2048_board[r][c] == 0:
                return True
            if c < 3 and g2048_board[r][c] == g2048_board[r][c + 1]:
                return True
            if r < 3 and g2048_board[r][c] == g2048_board[r + 1][c]:
                return True
    return False


def g2048_move(direction):
    global g2048_board, g2048_score, g2048_over
    board = g2048_board
    if direction == "left":
        lines = [row[:] for row in board]
    elif direction == "right":
        lines = [row[::-1] for row in board]
    elif direction == "up":
        lines = [[board[r][c] for r in range(4)] for c in range(4)]
    elif direction == "down":
        lines = [[board[r][c] for r in range(3, -1, -1)] for c in range(4)]
    else:
        return False
    slid = [g2048_slide_row(line) for line in lines]
    new_lines = [line for line, _ in slid]
    gained = sum(points for _, points in slid)
    if direction == "left":
        new_board = new_lines
    elif direction == "right":
        new_board = [line[::-1] for line in new_lines]
    elif direction == "up":
        new_board = [[new_lines[c][r] for c in range(4)] for r in range(4)]
    else:
        new_board = [[new_lines[c][3 - r] for c in range(4)] for r in range(4)]
    if new_board == board:
        return False
    g2048_board = new_board
    g2048_score += gained
    g2048_spawn()
    if not g2048_can_move():
        g2048_over = True
    return True


def g2048_press(direction):
    if g2048_over:
        if direction == "up":
            start_game2048()
        return
    g2048_move(direction)


def draw_game2048():
    global g2048_win_shown, g2048_result_shown
    if not g2048_win_shown and any(value >= 2048 for row in g2048_board for value in row):
        g2048_win_shown = True
        alert_pattern(((0.1, 0.1), (0.1, 0.1), (0.1, 0.0)))
        show_game_message("2048!", green)
    if g2048_over and not g2048_result_shown:
        g2048_result_shown = True
        game_over_feedback("game2048", g2048_score)
    pixels = [black] * 64
    for r in range(4):
        for c in range(4):
            value = g2048_board[r][c]
            colour = G2048_COLORS.get(value, white)
            for dy in (0, 1):
                for dx in (0, 1):
                    pixels[(r * 2 + dy) * 8 + c * 2 + dx] = colour
    if g2048_over:
        paint_red_x(pixels)
    sense.set_pixels(pixels)


def game2048_frame():
    draw_game2048()


# ---- registries used by the menu and main loop ------------------------------
GAME_BY_LETTER = {"S": "snake", "M": "marble", "C": "chess", "P": "pong", "T": "tetris",
                  "O": "breakout", "N": "minesweeper", "X": "tictactoe", "I": "simon",
                  "F": "flappy", "2": "game2048"}
GAME_STARTERS = {"snake": start_snake, "marble": start_marble_maze, "chess": chess_new_game,
                 "pong": start_pong, "tetris": start_tetris, "breakout": start_breakout,
                 "minesweeper": minesweeper_new_game, "tictactoe": tictactoe_new_game,
                 "simon": start_simon, "flappy": start_flappy, "game2048": start_game2048}
GAME_FRAMES = {"pong": pong_frame, "tetris": tetris_frame, "breakout": breakout_frame,
               "minesweeper": minesweeper_frame, "tictactoe": tictactoe_frame,
               "simon": simon_frame, "flappy": flappy_frame, "game2048": game2048_frame}
GAME_PRESS_HANDLERS = {"pong": pong_press, "tetris": tetris_press, "breakout": breakout_press,
                       "minesweeper": minesweeper_press, "tictactoe": ttt_press,
                       "simon": simon_press, "flappy": flappy_press, "game2048": g2048_press}
# Games whose short centre press is an in-game action (so they are left with a 2.5-3 s hold).
GAME_CENTRE_HANDLERS = {"chess": lambda hold_duration: chess_select_square(),
                        "minesweeper": minesweeper_centre, "tictactoe": ttt_centre}


def draw_game_screen():
    if active_game == "snake":
        update_snake()
        draw_snake()
    elif active_game == "marble":
        update_marble_maze()
        draw_marble_maze()
    elif active_game == "chess":
        draw_chess()
    else:
        frame = GAME_FRAMES.get(active_game)
        if frame is not None:
            frame()


def ensure_camera_started():
    """Start the CSI camera once, without requiring it for other menu modes."""
    global camera, camera_error
    if camera is not None:
        return True
    try:
        from picamera2 import Picamera2
        camera = Picamera2()
        # A moderate stream size keeps capture, recording, and the 8x8 preview
        # responsive on a wearable Pi 5. Still images are saved at this size.
        config = camera.create_video_configuration(
            main={"size": (1280, 720), "format": "YUV420"},
            lores={"size": (320, 240), "format": "RGB888"},
            controls={"FrameRate": 24.0},
        )
        camera.configure(config)
        camera.start()
        time.sleep(0.4)  # Allow auto-exposure/white-balance to settle.
        camera_error = None
        return True
    except Exception as exc:
        camera_error = str(exc)
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass
        camera = None
        return False


def stop_camera_recording():
    """Finish the current video file cleanly."""
    global camera_recording, camera_encoder, camera_output, camera_video_path
    if camera is not None and camera_recording:
        try:
            camera.stop_recording()
        finally:
            camera_recording = False
            camera_encoder = None
            camera_output = None


def shutdown_camera():
    """Stop video capture and release the camera when leaving Camera mode."""
    global camera, camera_last_preview
    if camera is None:
        return
    try:
        stop_camera_recording()
    except Exception:
        pass
    try:
        camera.stop()
    except Exception:
        pass
    try:
        camera.close()
    except Exception:
        pass
    camera = None
    camera_last_preview = 0.0


def capture_camera_photo():
    """Save a JPEG photograph in ~/urbex_photos."""
    if not ensure_camera_started():
        return False
    if camera_recording:
        return False
    os.makedirs(CAMERA_PHOTO_DIR, exist_ok=True)
    filename = datetime.datetime.now().strftime("urbex_%Y%m%d_%H%M%S.jpg")
    path = os.path.join(CAMERA_PHOTO_DIR, filename)
    try:
        camera.capture_file(path)
        return True
    except Exception as exc:
        global camera_error
        camera_error = str(exc)
        return False


def toggle_camera_video():
    """Start or stop H.264 video recording, preferring MP4 when ffmpeg exists."""
    global camera_recording, camera_encoder, camera_output, camera_video_path, camera_error
    if not ensure_camera_started():
        return False
    if camera_recording:
        try:
            stop_camera_recording()
            return True
        except Exception as exc:
            camera_error = str(exc)
            camera_recording = False
            return False

    os.makedirs(CAMERA_VIDEO_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("urbex_%Y%m%d_%H%M%S")
    try:
        from picamera2.encoders import H264Encoder
        encoder = H264Encoder(bitrate=4_000_000)
        try:
            from picamera2.outputs import FfmpegOutput
            output_path = os.path.join(CAMERA_VIDEO_DIR, stamp + ".mp4")
            output = FfmpegOutput(output_path)
        except Exception:
            # Fall back to a raw H.264 stream if the MP4/FFmpeg output
            # backend is not available on this Raspberry Pi OS installation.
            from picamera2.outputs import FileOutput
            output_path = os.path.join(CAMERA_VIDEO_DIR, stamp + ".h264")
            output = FileOutput(output_path)
        camera.start_recording(encoder, output)
        camera_encoder = encoder
        camera_output = output
        camera_video_path = output_path
        camera_recording = True
        camera_error = None
        return True
    except Exception as exc:
        camera_error = str(exc)
        camera_recording = False
        return False


def draw_camera():
    """Show a coarse live 8x8 colour preview on the Sense HAT LED matrix."""
    global camera_last_preview
    sense.low_light = False
    if not ensure_camera_started():
        # A red X pattern indicates that the camera could not be initialized.
        pixels = [black] * 64
        for i in range(8):
            pixels[i * 8 + i] = red
            pixels[i * 8 + (7 - i)] = red
        sense.set_pixels(pixels)
        return

    now = time.time()
    if now - camera_last_preview < 1.0 / CAMERA_PREVIEW_FPS:
        return
    camera_last_preview = now
    try:
        frame = camera.capture_array("lores")
        height, width = frame.shape[:2]
        pixels = []
        # Average a small patch for each LED. Numpy is already a Picamera2
        # dependency; the LED matrix is deliberately a tiny, abstract preview.
        import numpy as np
        for row in range(8):
            y0, y1 = int(row * height / 8), max(int((row + 1) * height / 8), int(row * height / 8) + 1)
            for col in range(8):
                x0, x1 = int(col * width / 8), max(int((col + 1) * width / 8), int(col * width / 8) + 1)
                sample = frame[y0:y1, x0:x1, :3]
                rgb = np.mean(sample, axis=(0, 1)).astype(int)
                # Keep the low-resolution preview bright enough for the LEDs.
                rgb = np.clip(rgb * 1.35, 0, 255).astype(int)
                pixels.append(tuple(int(channel) for channel in rgb))
        if camera_recording:
            pixels[0] = red  # Recording indicator in the top-left LED.
        sense.set_pixels(pixels)
    except Exception as exc:
        global camera_error
        camera_error = str(exc)
        sense.set_pixels([red if i in (0, 7, 56, 63) else black for i in range(64)])



# =============================================================================
# COMPASS CALIBRATION (hard-iron). Compass view: press UP, then slowly rotate the
# wrist through every orientation (figure-eights) for 20 seconds.
# =============================================================================
def load_mag_calibration():
    global mag_offset
    try:
        with open(MAG_CAL_FILE, "r") as file:
            data = json.load(file)
        mag_offset = [float(v) for v in data["offset"]][:3]
    except (OSError, ValueError, KeyError, TypeError):
        mag_offset = [0.0, 0.0, 0.0]


def calibrate_magnetometer(duration=20.0):
    global mag_offset
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    end = time.time() + duration
    while time.time() < end:
        if tripwire is not None and tripwire.alarm_active:
            return False  # a tripwire alarm always wins
        mag = sense.get_compass_raw()
        for i, key in enumerate(("x", "y", "z")):
            mins[i] = min(mins[i], mag[key])
            maxs[i] = max(maxs[i], mag[key])
        progress = int(8 * (1 - (end - time.time()) / duration))
        sense.set_pixels([cyan if (i // 8) >= 8 - progress else black for i in range(64)])
        time.sleep(0.05)
    spans = [maxs[i] - mins[i] for i in range(3)]
    if min(spans) < 30.0:  # not enough rotation to trust the result
        sense.set_pixels([red] * 64)
        time.sleep(0.6)
        return False
    mag_offset = [(maxs[i] + mins[i]) / 2.0 for i in range(3)]
    try:
        with open(MAG_CAL_FILE, "w") as file:
            json.dump({"offset": mag_offset}, file)
    except OSError as exc:
        log_error("could not save compass calibration: {}".format(exc))
    sense.set_pixels([green] * 64)
    time.sleep(0.6)
    return True


# =============================================================================
# ALERT OUTPUTS (optional haptic motor / buzzer) - patterns run in a thread
# =============================================================================
alert_outputs = []
alert_lock = threading.Lock()
haptic_output = None              # the vibration motor alone (the cat's purr uses it, never the buzzer)


def init_alert_outputs():
    global haptic_output
    for pin in (HAPTIC_PIN, BUZZER_PIN):
        if pin is None:
            continue
        try:
            from gpiozero import OutputDevice
            alert_outputs.append(OutputDevice(pin))
            if pin == HAPTIC_PIN:
                haptic_output = alert_outputs[-1]
        except Exception as exc:
            log_error("alert output GPIO{} failed: {}".format(pin, exc))


def alert_pattern(pattern, sound=False):
    """pattern = ((on_seconds, off_seconds), ...). Ignored if one is already playing.
    sound=True (alarms only) also plays the pattern as beeps through the DAC speaker (v10.5)."""
    if sound and AUDIO_ALERT_TONES and audio_out is not None:
        audio_out.play_pattern(pattern)
    if not alert_outputs:
        return
    if not alert_lock.acquire(False):
        # A cat purr gives way at once (it checks between 40 ms pulses); anything else keeps its turn.
        if not (cat_purr_yield() and alert_lock.acquire(timeout=0.3)):
            return

    def runner():
        try:
            for on_s, off_s in pattern:
                for device in alert_outputs:
                    device.on()
                time.sleep(on_s)
                for device in alert_outputs:
                    device.off()
                time.sleep(off_s)
        finally:
            alert_lock.release()

    threading.Thread(target=runner, daemon=True).start()


torch_overlay = False
sos_active = False
sos_last_state = None
last_alarm_haptic = 0.0


def wake_screen():
    global screen_asleep, last_interaction_time
    screen_asleep = False
    last_interaction_time = time.time()
    if not in_sensor_view:
        update_menu_letter()


def flash_confirm(color):
    sense.low_light = False
    sense.set_pixels([color] * 64)
    time.sleep(0.08)
    sense.low_light = True


# --- SOS strobe (international Morse S-O-S, white full-screen flashes) ---
def _build_sos_sequence():
    sequence = []
    for letter in ("S", "O", "S"):
        length = 1 if letter == "S" else 3
        for _ in range(3):
            sequence.append((True, length))
            sequence.append((False, 1))
        sequence.append((False, 2))        # letter gap (3 units in total)
    sequence.append((False, 4))            # word gap (7 units in total)
    return sequence


SOS_SEQUENCE = _build_sos_sequence()
SOS_UNIT_SECONDS = 0.18
SOS_TOTAL_UNITS = sum(length for _, length in SOS_SEQUENCE)


def sos_is_on(now):
    position = (now / SOS_UNIT_SECONDS) % SOS_TOTAL_UNITS
    elapsed = 0
    for lit, length in SOS_SEQUENCE:
        elapsed += length
        if position < elapsed:
            return lit
    return False


# =============================================================================
# TRIPWIRE LINK - ESP32 tripwire node  <-- ESP-NOW -->  gateway ESP32  <-- USB serial -->  this Pi
# (or, with TRIPWIRE_TRANSPORT = "nrf24":  node  <-- nRF24L01 -->  this Pi).
# ESP-NOW transport: the gateway prints each node packet as one text line "P" + 26 hex characters,
#   forwards our commands (a line "C" + 8 hex characters) to the node, and prints "G" once a second.
# nRF24 transport: the Pi stays in listening mode and commands ride back to the node inside the
#   ACK payload of its next packet.
# Packet (node -> Pi, 13 bytes, little-endian):
#   magic 0xA7 | type | node_id | state | seq u16 | batt_mV u16 | beam u16 | aux u16 | crc8
# Command (Pi -> node, 4 bytes): magic | cmd | arg | crc8
# =============================================================================
PKT_MAGIC = 0xA7
PKT_FMT = "<BBBBHHHHB"
PKT_SIZE = struct.calcsize(PKT_FMT)
EVT_HEARTBEAT, EVT_TRIP, EVT_STATE, EVT_ALIGN_FAULT, EVT_AUX_ALERT, EVT_RFID_DENIED = 1, 2, 3, 4, 5, 6
STATE_DISARMED, STATE_ARMED, STATE_TRIPPED, STATE_FAULT, STATE_ARMING = 0, 1, 2, 3, 4
STATE_NAMES = {STATE_DISARMED: "DISARMED", STATE_ARMED: "ARMED", STATE_TRIPPED: "TRIPPED",
               STATE_FAULT: "FAULT", STATE_ARMING: "ARMING"}
CMD_NOP, CMD_ARM, CMD_DISARM, CMD_ACK, CMD_IDENTIFY = 0, 1, 2, 3, 4
TRIPWIRE_LOG_FILE = os.path.join(DATA_DIR, "tripwire_events.csv")
ALARM_COLORS = {"TRIP": red, "AUX": (255, 90, 0), "ALIGN_FAULT": yellow, "LINK_LOST": magenta}
TRIPWIRE_STATE_COLORS = {STATE_ARMED: green, STATE_DISARMED: yellow, STATE_TRIPPED: red,
                         STATE_FAULT: magenta, STATE_ARMING: cyan}


def crc8(data, seed=TRIPWIRE_NETWORK_KEY):
    crc = seed
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def build_command(cmd, arg=0):
    body = struct.pack("<BBB", PKT_MAGIC, cmd, arg)
    return body + bytes([crc8(body)])


def parse_packet(raw):
    """Return a dict for a valid node packet, or None if it is corrupt/foreign."""
    if len(raw) != PKT_SIZE or raw[0] != PKT_MAGIC or crc8(raw[:-1]) != raw[-1]:
        return None
    _, ptype, node, state, seq, batt, beam, aux, _ = struct.unpack(PKT_FMT, raw)
    return {"type": ptype, "node": node, "state": state, "seq": seq,
            "batt_mv": batt, "beam": beam, "aux": aux}


def find_gateway_port():
    """Return the serial device of the gateway ESP32, or None if nothing is plugged in."""
    import glob
    for pattern in ("/dev/serial/by-id/*", "/dev/ttyUSB*", "/dev/ttyACM*"):
        found = sorted(glob.glob(pattern))
        if found:
            return found[0]
    return None


class TripwireLink:
    ALARM_PRIORITY = {"LINK_LOST": 1, "ALIGN_FAULT": 2, "AUX": 3, "TRIP": 4}

    def __init__(self):
        self.radio = None
        self.serial = None            # pyserial port when TRIPWIRE_TRANSPORT == "espnow"
        self.gateway_last = 0.0
        self.last_cmd_sent = 0.0
        self.error = None
        self.running = False
        self.thread = None
        self.lock = threading.RLock()
        self.nodes = {}               # node id -> per-node record (two boards face each other; either can trip)
        self.node_id = None
        self.state = None             # aggregate: the most urgent state of any node
        self.last_rx = 0.0            # newest packet from any node
        self.batt_mv = 0
        self.beam = 0
        self.aux = 0
        self.packets = 0
        self.low_batt = False
        self.link_lost = False
        self.alarm_active = False
        self.alarm_kind = None
        self.trip_latched = False
        self.fault_latched = False
        self.pending_cmd = CMD_NOP
        self.reload_ack = False
        self.events = queue.Queue()
        self._last_logged_error = None
        self.last_packet_node = None  # nav: the gateway's "Q<rssi>" line belongs to the packet just before it
        self.audio_sink = None        # v10.5: VoiceNotes gets the gateway's "A..." audio lines here
        self.write_lock = threading.Lock()

    # ---- lifecycle -------------------------------------------------------
    @property
    def ready(self):
        """True once a transport (the nRF24 radio or the USB-serial gateway) has been started."""
        return self.radio is not None or self.running

    def start(self):
        if not RADIO_ENABLED:
            self.error = "radio disabled in config"
            return False
        if TRIPWIRE_TRANSPORT == "espnow":
            return self._start_serial()
        try:
            from pyrf24 import RF24, RF24_PA_HIGH, RF24_250KBPS, RF24_CRC_16
            radio = RF24(RADIO_CE_PIN, RADIO_CSN)
            if not radio.begin():
                raise RuntimeError("nRF24L01 not responding (check wiring, power, SPI enabled)")
            radio.setChannel(RADIO_CHANNEL)
            radio.setDataRate(RF24_250KBPS)
            radio.setPALevel(RF24_PA_HIGH)
            radio.setCRCLength(RF24_CRC_16)
            radio.enableDynamicPayloads()
            radio.enableAckPayload()
            radio.openReadingPipe(1, RADIO_ADDRESS)
            radio.writeAckPayload(1, build_command(CMD_NOP))
            radio.startListening()
        except Exception as exc:
            self.error = str(exc)
            return False
        self.radio = radio
        self.error = None
        self.running = True
        self.thread = threading.Thread(target=self._run, name="tripwire-radio", daemon=True)
        self.thread.start()
        return True

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        if self.radio is not None:
            try:
                self.radio.powerDown()
            except Exception:
                pass
        if self.serial is not None:
            try:
                self.serial.close()
            except Exception:
                pass
            self.serial = None

    # ---- ESP-NOW gateway (USB serial) ---------------------------------------
    def _open_serial(self):
        import serial  # pyserial: sudo apt install python3-serial
        port = GATEWAY_SERIAL_PORT
        if port in (None, "auto"):
            port = find_gateway_port()
        if port is None:
            raise RuntimeError("no gateway found (plug the gateway ESP32 into a USB port)")
        ser = serial.Serial()
        ser.port = port
        ser.baudrate = GATEWAY_BAUD
        ser.timeout = 0.05
        ser.dtr = False  # keep DTR/RTS low: on many ESP32 boards they would reset the gateway
        ser.rts = False
        ser.open()
        return ser

    def _start_serial(self):
        try:
            import serial  # noqa: F401  (fail early with a clear message if pyserial is missing)
        except ImportError:
            self.error = "pyserial missing (sudo apt install python3-serial)"
            return False
        try:
            self.serial = self._open_serial()
            self.error = None
        except Exception as exc:  # gateway not plugged in yet: keep trying in the background
            self.serial = None
            self.error = str(exc)
        self.running = True
        self.thread = threading.Thread(target=self._run_serial, name="tripwire-gateway", daemon=True)
        self.thread.start()
        return True

    def _run_serial(self):
        buf = b""
        last_open_try = 0.0
        while self.running:
            try:
                if self.serial is None:
                    if time.time() - last_open_try < 2.0:
                        time.sleep(0.1)
                        continue
                    last_open_try = time.time()
                    self.serial = self._open_serial()
                    self.error = None
                    buf = b""
                    self.gateway_last = 0.0
                    self.reload_ack = True  # resend any outstanding command on the fresh link
                chunk = self.serial.read(max(1, self.serial.in_waiting))
                if chunk:
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        self._handle_gateway_line(line.strip())
                    if len(buf) > 512:      # a runaway line with no newline (checked after splitting: v10.5
                        buf = buf[-128:]    # voice-note audio arrives in bursts of many lines)
                now = time.time()
                if self.reload_ack:
                    self.reload_ack = False
                    self._send_pending()
                elif self.pending_cmd != CMD_NOP and now - self.last_cmd_sent > 1.0:
                    self._send_pending()    # unconfirmed after a second: send it again
                if self.gateway_last and now - self.gateway_last > GATEWAY_SILENCE_SECONDS:
                    self.error = "gateway silent"
                self._check_link()
            except Exception as exc:
                self.error = str(exc)
                if self.error != self._last_logged_error:
                    self._last_logged_error = self.error
                    log_error("tripwire gateway loop: {}".format(exc))
                if self.serial is not None:
                    try:
                        self.serial.close()
                    except Exception:
                        pass
                    self.serial = None
                time.sleep(0.5)

    def _handle_gateway_line(self, line):
        if not line:
            return
        self.gateway_last = time.time()
        if self.error == "gateway silent":
            self.error = None
        if line[:1] == b"P" and len(line) == 1 + 2 * PKT_SIZE:
            try:
                raw = bytes.fromhex(line[1:].decode("ascii"))
            except (ValueError, UnicodeDecodeError):
                return
            packet = parse_packet(raw)
            self.last_packet_node = packet["node"] if packet is not None else None
            if packet is not None:
                self._handle_packet(packet)
                self._send_pending(min_gap=0.3)  # a command may still be waiting for the node
        elif line[:1] == b"Q" and nav is not None and self.last_packet_node is not None:
            try:                                 # v11.3 gateway: RSSI (dBm) of the packet just above
                nav.rssi(int(line[1:].decode("ascii")), node=self.last_packet_node)
            except (ValueError, UnicodeDecodeError):
                pass
            self.last_packet_node = None
        elif line[:1] == b"A" and self.audio_sink is not None:
            try:
                self.audio_sink(line)
            except Exception as exc:
                log_error("voice audio line: {}".format(exc))

    # ---- v10.5: plain text lines to the gateway (voice-note capture) ------
    def gateway_ready(self):
        """True when the USB gateway is open and has spoken recently."""
        return (TRIPWIRE_TRANSPORT == "espnow" and self.serial is not None and self.gateway_last > 0
                and time.time() - self.gateway_last < GATEWAY_SILENCE_SECONDS)

    def send_line(self, text):
        with self.lock:
            port = self.serial
        if port is None:
            return False
        try:
            with self.write_lock:
                port.write(text.encode("ascii") + b"\n")
            return True
        except Exception as exc:
            log_error("gateway write: {}".format(exc))
            return False

    def _send_pending(self, min_gap=0.0):
        with self.lock:
            cmd = self.pending_cmd
            now = time.time()
            if cmd == CMD_NOP or self.serial is None or now - self.last_cmd_sent < min_gap:
                return
            if cmd == CMD_IDENTIFY:
                self.pending_cmd = CMD_NOP  # one-shot command
            self.last_cmd_sent = now
            port = self.serial
        with self.write_lock:
            port.write(b"C" + build_command(cmd).hex().encode("ascii") + b"\n")

    # ---- radio thread ----------------------------------------------------
    def _run(self):
        while self.running:
            try:
                if self.reload_ack:
                    self.reload_ack = False
                    self.radio.flush_tx()
                    self._load_ack()
                if self.radio.available():
                    size = self.radio.getDynamicPayloadSize()
                    if 0 < size <= 32:
                        raw = bytes(self.radio.read(size))
                    else:
                        self.radio.flush_rx()
                        raw = b""
                    self._load_ack()  # preload the ACK payload for the node's next packet
                    packet = parse_packet(raw)
                    if packet is not None:
                        self._handle_packet(packet)
                else:
                    time.sleep(0.005)
                self._check_link()
            except Exception as exc:
                self.error = str(exc)
                if self.error != self._last_logged_error:
                    self._last_logged_error = self.error
                    log_error("tripwire radio loop: {}".format(exc))
                time.sleep(0.5)

    def _load_ack(self):
        with self.lock:
            cmd = self.pending_cmd
            if cmd == CMD_IDENTIFY:
                self.pending_cmd = CMD_NOP  # one-shot command
        self.radio.writeAckPayload(1, build_command(cmd))

    def _raise(self, kind, pkt):
        now = time.time()
        current = self.ALARM_PRIORITY.get(self.alarm_kind, 0) if self.alarm_active else 0
        if self.ALARM_PRIORITY[kind] >= current:
            self.alarm_active = True
            self.alarm_kind = kind
        self.events.put((kind, now, pkt))

    STATE_URGENCY = {STATE_TRIPPED: 5, STATE_FAULT: 4, STATE_ARMING: 3, STATE_ARMED: 2, STATE_DISARMED: 1}

    def _update_aggregate(self):
        """Caller holds the lock. Fold the per-node records into the single-value fields."""
        recs = list(self.nodes.values())
        if not recs:
            return
        self.state = max((r["state"] for r in recs), key=lambda st: self.STATE_URGENCY.get(st, 0))
        newest = max(recs, key=lambda r: r["last_rx"])
        self.last_rx = newest["last_rx"]
        self.node_id = newest["id"]
        self.beam, self.aux = newest["beam"], newest["aux"]
        batts = [r["batt_mv"] for r in recs if r["batt_mv"]]
        self.batt_mv = min(batts) if batts else 0
        self.low_batt = any(r["low_batt"] for r in recs)
        self.link_lost = any(r["link_lost"] for r in recs)
        self.packets = sum(r["packets"] for r in recs)

    def _handle_packet(self, pkt):
        now = time.time()
        if nav is not None:               # navigation finder sees every node, beacons included
            nav.heard(pkt["node"], pkt["state"], pkt["batt_mv"], now)
        if pkt["state"] == STATE_BEACON:  # exit beacon (BEACON_ONLY node): navigation only, never an alarm
            return
        with self.lock:
            nid = pkt["node"]
            rec = self.nodes.get(nid)
            if rec is None:
                rec = {"id": nid, "state": None, "last_rx": 0.0, "batt_mv": 0, "beam": 0, "aux": 0,
                       "packets": 0, "low_batt": False, "link_lost": False,
                       "trip_latched": False, "fault_latched": False}
                self.nodes[nid] = rec
            previous = rec["state"]
            rec["state"] = pkt["state"]
            rec["batt_mv"], rec["beam"], rec["aux"] = pkt["batt_mv"], pkt["beam"], pkt["aux"]
            rec["last_rx"] = now
            rec["packets"] += 1
            if rec["link_lost"]:
                rec["link_lost"] = False
                self.events.put(("LINK_RESTORED", now, pkt))
                if self.alarm_kind == "LINK_LOST" and not any(r["link_lost"] for r in self.nodes.values()):
                    self.alarm_active = False
                    self.alarm_kind = None
            # A command is finished once EVERY node we have heard from reports the state we asked for.
            states = [r["state"] for r in self.nodes.values()]
            if ((self.pending_cmd == CMD_ARM and all(st in (STATE_ARMING, STATE_ARMED) for st in states))
                    or (self.pending_cmd == CMD_DISARM and all(st == STATE_DISARMED for st in states))
                    or (self.pending_cmd == CMD_ACK and all(st != STATE_TRIPPED for st in states))):
                self.pending_cmd = CMD_NOP
            if rec["state"] != STATE_TRIPPED:
                rec["trip_latched"] = False
            if rec["state"] != STATE_FAULT:
                rec["fault_latched"] = False
            # Latches make sure one trip raises one alarm per node, even if packets repeat.
            if (pkt["type"] == EVT_TRIP or rec["state"] == STATE_TRIPPED) and not rec["trip_latched"]:
                rec["trip_latched"] = True
                self._raise("TRIP", pkt)
            elif (pkt["type"] == EVT_ALIGN_FAULT or rec["state"] == STATE_FAULT) and not rec["fault_latched"]:
                rec["fault_latched"] = True
                self._raise("ALIGN_FAULT", pkt)
            if pkt["type"] == EVT_AUX_ALERT:
                self._raise("AUX", pkt)
            elif pkt["type"] == EVT_RFID_DENIED:
                self.events.put(("RFID_DENIED", now, pkt))
            if (previous is not None and previous != rec["state"]
                    and rec["state"] in (STATE_ARMED, STATE_DISARMED)):
                self.events.put((STATE_NAMES[rec["state"]], now, pkt))
            low = 0 < rec["batt_mv"] < TRIPWIRE_LOW_BATT_MV
            if low and not rec["low_batt"]:
                self.events.put(("LOW_BATT", now, pkt))
            rec["low_batt"] = low
            self._update_aggregate()

    def _check_link(self):
        with self.lock:
            now = time.time()
            for rec in self.nodes.values():
                if rec["last_rx"] == 0.0 or rec["link_lost"]:
                    continue
                if now - rec["last_rx"] > TRIPWIRE_LINK_TIMEOUT:
                    rec["link_lost"] = True
                    lost = {"type": 0, "node": rec["id"], "state": rec["state"], "seq": 0,
                            "batt_mv": rec["batt_mv"], "beam": rec["beam"], "aux": rec["aux"]}
                    if rec["state"] == STATE_DISARMED:
                        self.events.put(("LINK_LOST", now, lost))
                    else:
                        self._raise("LINK_LOST", lost)
            self._update_aggregate()

    # ---- commands from the Pi side ---------------------------------------
    def _set_command(self, cmd):
        with self.lock:
            self.pending_cmd = cmd
            self.reload_ack = True

    def arm(self):
        self._set_command(CMD_ARM)

    def disarm(self):
        self._set_command(CMD_DISARM)

    def identify(self):
        self._set_command(CMD_IDENTIFY)

    def toggle_arm(self):
        with self.lock:
            armed_like = any(r["state"] in (STATE_ARMED, STATE_ARMING, STATE_TRIPPED)
                             for r in self.nodes.values())
        if armed_like:
            self.disarm()
            return "DISARM"
        self.arm()
        return "ARM"

    def acknowledge(self):
        """Silence the alarm on the wrist; a TRIP also tells the node to re-arm."""
        with self.lock:
            was_active = self.alarm_active
            kind = self.alarm_kind
            self.alarm_active = False
            self.alarm_kind = None
        if kind == "TRIP":
            self._set_command(CMD_ACK)
        return was_active

    def snapshot(self):
        with self.lock:
            return {
                "state": self.state, "node": self.node_id, "batt_mv": self.batt_mv,
                "age": (max(time.time() - r["last_rx"] for r in self.nodes.values()) if self.nodes else None),
                "pending": self.pending_cmd != CMD_NOP, "error": self.error,
                "link_lost": self.link_lost, "low_batt": self.low_batt,
                "nodes": [{"id": r["id"], "state": r["state"], "link_lost": r["link_lost"],
                           "batt_mv": r["batt_mv"], "low_batt": r["low_batt"],
                           "age": time.time() - r["last_rx"]}
                          for r in sorted(self.nodes.values(), key=lambda r: r["id"])],
            }


def log_tripwire_event(kind, pkt):
    new_file = not os.path.exists(TRIPWIRE_LOG_FILE)
    try:
        heading = round(get_tilt_compensated_heading(), 1)
    except Exception:
        heading = ""
    try:
        with open(TRIPWIRE_LOG_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            if new_file:
                writer.writerow(["Timestamp", "Event", "Node", "State", "Battery_mV",
                                 "Beam", "Aux", "Steps", "Heading_deg"])
            writer.writerow([
                datetime.datetime.now().isoformat(timespec="seconds"), kind,
                pkt["node"] if pkt else "",
                STATE_NAMES.get(pkt["state"], "") if pkt else "",
                pkt["batt_mv"] if pkt else "", pkt["beam"] if pkt else "",
                pkt["aux"] if pkt else "", step_count, heading,
            ])
    except OSError as exc:
        log_error("tripwire log write failed: {}".format(exc))


def process_tripwire_events():
    """Log events, wake the screen and buzz the wrist. Call once per main-loop pass."""
    global screen_asleep, last_interaction_time, last_alarm_haptic
    if tripwire is None:
        return
    now = time.time()
    while True:
        try:
            kind, _stamp, pkt = tripwire.events.get_nowait()
        except queue.Empty:
            break
        log_tripwire_event(kind, pkt)
        if kind in ALARM_COLORS and tripwire.alarm_active:
            screen_asleep = False
            last_interaction_time = now
            last_alarm_haptic = 0.0
            if kind == "TRIP":
                write_exploration_marker("TRIPWIRE_TRIGGERED")
        elif kind in ("ARMED", "DISARMED"):
            alert_pattern(((0.08, 0.08), (0.08, 0.0)))
            cat_notify(now)
        elif kind in ("RFID_DENIED", "LOW_BATT"):
            alert_pattern(((0.15, 0.1), (0.15, 0.0)))
            cat_notify(now)
    if tripwire.alarm_active and now - last_alarm_haptic > 3.0:
        last_alarm_haptic = now
        if tripwire.alarm_kind == "TRIP":
            alert_pattern(((0.4, 0.15), (0.4, 0.15), (0.4, 0.0)), sound=True)
        else:
            alert_pattern(((0.15, 0.1), (0.15, 0.0)), sound=True)


def draw_alarm_overlay(now):
    sense.low_light = False
    color = ALARM_COLORS.get(tripwire.alarm_kind, red)
    rate = 8 if tripwire.alarm_kind == "TRIP" else 3
    sense.set_pixels([color if int(now * rate) % 2 == 0 else black] * 64)


def draw_overlay():
    """Full-screen overlays that beat every menu:
    safety alert (v10.4) > tripwire alarm > module alert > check-in heads-up > SOS > torch."""
    global sos_last_state
    now = time.time()
    if top_safety_alert() is not None:
        draw_safety_overlay(now)
    elif tripwire is not None and tripwire.alarm_active:
        draw_alarm_overlay(now)
    elif alerting_module_port() is not None:
        draw_module_alert_overlay(now)
    elif checkin is not None and checkin.headsup_active(now):
        draw_safety_overlay(now)
    elif sos_active:
        lit = sos_is_on(now)
        if lit != sos_last_state:
            sos_last_state = lit
            sense.low_light = False
            sense.set_pixels([white if lit else black] * 64)
    elif torch_overlay:
        draw_flashlight()


def draw_tripwire():
    """R view: centre block = node state, left column = link freshness, right column = node battery."""
    sense.low_light = True
    info = tripwire.snapshot()
    now = time.time()
    pixels = [black] * 64
    if not tripwire.ready:
        for i in range(8):                      # red X: radio did not start
            pixels[i * 8 + i] = red
            pixels[i * 8 + (7 - i)] = red
    elif info["state"] is None:
        if int(now * 2) % 2 == 0:               # listening, nothing heard yet
            for row in (3, 4):
                for col in (3, 4):
                    pixels[row * 8 + col] = cyan
    else:
        color = TRIPWIRE_STATE_COLORS.get(info["state"], white)
        if info["link_lost"]:
            color = magenta
        if info["state"] == STATE_ARMING and int(now * 2) % 2 == 0:
            color = (0, 60, 60)
        if info["pending"] and int(now * 4) % 2 == 0:
            color = (40, 40, 40)                # command sent, waiting for the node
        node_list = info["nodes"]
        for row in range(2, 6):
            for col in range(2, 6):
                pixels[row * 8 + col] = color
        if len(node_list) >= 2:                 # one half of the centre block per board
            for half, node in enumerate(node_list[:2]):
                ncolor = TRIPWIRE_STATE_COLORS.get(node["state"], white)
                if node["link_lost"]:
                    ncolor = magenta
                for row in range(2, 6):
                    for col in (2 + 2 * half, 3 + 2 * half):
                        pixels[row * 8 + col] = ncolor
        link_leds = max(0, 8 - int(info["age"] or 0))
        for i in range(link_leds):
            pixels[(7 - i) * 8] = cyan
        if info["batt_mv"]:
            span = max(1, 4200 - 3300)
            batt_leds = max(0, min(8, int(round((info["batt_mv"] - 3300) / span * 8))))
            for i in range(batt_leds):
                pixels[(7 - i) * 8 + 7] = red if info["low_batt"] else green
        if info["error"]:
            pixels[7] = red
    sense.set_pixels(pixels)


# =============================================================================
# INTERCHANGEABLE SENSOR MODULES (menu letter "S")
# Supported boards: "temp" = KY-028 style thermistor, "flame" = IR flame sensor, "gas" = MQ-series gas,
# "water" = 3-pin water level board (v10.1, powered from the switched pin only while reading),
# "hall" = A3144 hall-effect (magnet) board, "slot" = slot-type photo interrupter (both v10.2, DO only).
# Detection (v10.3): an adapter with a 24C02 EEPROM at 0x50 holds the module's name, so any number of
# boards can be told apart (write one with: python3 urbex_wrist_computer_v10_3.py --write-id <name>).
# Adapters without an EEPROM still work with the older ID pins (pulled up on the Pi):
#   nothing grounded = no module, ID0 = temp, ID1 = flame, ID0+ID1 = gas, ID2 = water,
#   ID0+ID2 = hall, ID1+ID2 = slot, all three = air (MQ-135). An EEPROM wins over the ID pins.
# Without ID wires, pick the module by hand in the S view (LEFT/RIGHT); the choice is saved.
# Two ports: ModulePort(2) is a second, identical port (menu letter "2"). With a board in port 2 the S view
# splits (port 1 on top, port 2 below). Plugging a board in or out mid-trip opens the S view (hot-swap).
# The Pi has no analog inputs. Without an ADC (ADS7830 or ADS1115) only the comparator output (DO, threshold set by the
# board's blue pot) is used; with one, AO gives a temperature, a flame strength or a gas ratio.
# The gas board is a hobby sensor: it is NOT a safety device and gives no ppm figures.
# =============================================================================
MODULE_SETTINGS_FILE = os.path.join(DATA_DIR, "module_settings.json")
MODULE_LOG_FILE = os.path.join(DATA_DIR, "modules.csv")
MODULE_ID_CODES = {0: "none", 1: "temp", 2: "flame", 3: "gas", 4: "water",
                   5: "hall", 6: "slot", 7: "air"}            # legacy ID pins; new boards use the EEPROM
MODULE_TYPES = {
    # do_active_low: these LM393 boards pull DO low when their LED2 lights (check yours in the S view)
    "temp": {"name": "Thermistor", "color": orange, "alert": "HOT", "has_do": True,
             "do_active_low": True},
    "flame": {"name": "Flame", "color": orange_red, "alert": "FLAME", "has_do": True,
              "do_active_low": True},
    "gas": {"name": "Gas", "color": yellow_green, "alert": "GAS", "has_do": GAS_HAS_DO,
            "do_active_low": True},
    "water": {"name": "Water", "color": dodger_blue, "alert": "WATER", "has_do": False,
              "do_active_low": False},
    # Hall board: DO goes low (LED on) when a magnet is near. Alert = magnet detected; press DOWN in the
    # S view to invert it into "magnet gone" (magnet on a door/hatch, board on the frame).
    "hall": {"name": "Magnet", "color": medium_purple, "alert": "MAGNET", "has_do": True,
             "do_active_low": True},
    # Slot board: DO is usually high when something blocks the slot. Alert = slot blocked; invert for
    # "slot cleared" (a flag on a hatch sits in the slot while it is closed).
    "slot": {"name": "Slot", "color": aqua, "alert": "SLOT", "has_do": True,
             "do_active_low": False},
    # --- v10.3 ---
    # MQ-135 air-quality board: same as the blue MQ-2 (5 V heater, DO low = over the pot's threshold)
    "air": {"name": "Bad air", "color": gold, "alert": "AIR", "has_do": True,
            "do_active_low": True},
    # Ready-made entries for common LM393 "DO" boards. They need an ID EEPROM adapter (no ID pin codes
    # left). Polarity is the usual one; press DOWN in the S view if a board works the wrong way round.
    "sound": {"name": "Sound", "color": hot_pink, "alert": "SOUND", "has_do": True,
              "do_active_low": True, "pulse": True},
    "knock": {"name": "Knock", "color": chocolate, "alert": "KNOCK", "has_do": True,
              "do_active_low": True, "pulse": True},
    "obstacle": {"name": "IR obstacle", "color": light_slate_gray, "alert": "OBSTACLE", "has_do": True,
                 "do_active_low": True},
    "tilt": {"name": "Tilt", "color": lime, "alert": "TILT", "has_do": True,
             "do_active_low": True},
    "reed": {"name": "Reed", "color": silver, "alert": "REED", "has_do": True,
             "do_active_low": True},
    "rain": {"name": "Rain", "color": steel_blue, "alert": "RAIN", "has_do": True,
             "do_active_low": True},
}
MQ_MODULES = ("gas", "air")               # heater boards: warm-up, clean-air baseline, ratio
MODULE_DIGITAL_ONLY = ("hall", "slot", "sound", "knock", "obstacle", "tilt", "reed")   # S view graphs DO
MODULE_CHOICES = ["auto"] + list(MODULE_TYPES) + ["none"]
MODULE_CHOICE_LETTERS = {"auto": ("A", white), "temp": ("T", orange), "flame": ("F", orange_red),
                         "gas": ("G", yellow_green), "water": ("W", dodger_blue),
                         "hall": ("H", medium_purple), "slot": ("I", aqua), "air": ("Q", gold),
                         "sound": ("S", hot_pink), "knock": ("K", chocolate),
                         "obstacle": ("O", light_slate_gray), "tilt": ("L", lime), "reed": ("D", silver),
                         "rain": ("R", steel_blue), "none": ("N", gray)}
MODULE_NEEDS_ADC = {"gas": not GAS_HAS_DO, "water": True}
MODULE_ALERT_COLORS = {t["alert"]: t["color"] for t in MODULE_TYPES.values()}
MODULE_EEPROM_MAGIC = b"UXM1"
MODULE_EEPROM_NAME_BYTES = 16     # layout: magic(4) | name (ASCII, zero padded, 16) | crc8 of the 20 bytes
MODULE_HISTORY_LENGTH = 8         # one matrix column per second


# Both module ports read the shared ADC and the I2C bus from their own threads: one lock keeps one
# conversion (command/config write, wait, read) from being interleaved with another.
MODULE_I2C_LOCK = threading.RLock()


class ADS1115:
    """Minimal single-shot reader for the ADS1115 (no extra library besides smbus2 / smbus)."""
    REG_CONVERSION = 0x00
    REG_CONFIG = 0x01
    FULL_SCALE = 4.096            # PGA +/-4.096 V (inputs must still stay below VDD + 0.3 V)

    def __init__(self, bus_number, address):
        try:
            from smbus2 import SMBus
        except ImportError:
            from smbus import SMBus
        self.bus = SMBus(bus_number)
        self.address = address
        self.read_volts(0)        # raises if nothing answers at this address

    def read_volts(self, channel):
        with MODULE_I2C_LOCK:
            return self._read_volts(channel)

    def _read_volts(self, channel):
        config = (0x8000                         # start a single conversion
                  | ((0x4 + channel) << 12)      # single-ended AINx vs GND
                  | 0x0200                       # PGA +/-4.096 V
                  | 0x0100                       # single-shot mode
                  | 0x0080                       # 128 samples/s
                  | 0x0003)                      # comparator off
        self.bus.write_i2c_block_data(self.address, self.REG_CONFIG, [config >> 8, config & 0xFF])
        time.sleep(0.009)
        for _ in range(5):
            status = self.bus.read_i2c_block_data(self.address, self.REG_CONFIG, 2)
            if status[0] & 0x80:                 # conversion finished
                break
            time.sleep(0.002)
        data = self.bus.read_i2c_block_data(self.address, self.REG_CONVERSION, 2)
        raw = (data[0] << 8) | data[1]
        if raw >= 0x8000:
            raw -= 0x10000
        return max(0.0, raw * self.FULL_SCALE / 32768.0)

    def close(self):
        try:
            self.bus.close()
        except Exception:
            pass


class ADS7830:
    """Single-ended reader for the ADS7830 (8 inputs, 8 bit), e.g. the Freenove ADC board (address 0x4B
    as shipped). Full scale = MODULE_ADC_VREF, so 1 step is about 13 mV at 3.3 V."""
    ADDRESSES = (0x4B, 0x48, 0x49, 0x4A)

    def __init__(self, bus_number, address=None):
        try:
            from smbus2 import SMBus
        except ImportError:
            from smbus import SMBus
        self.bus = SMBus(bus_number)
        last = None
        for candidate in ((address,) if address is not None else self.ADDRESSES):
            self.address = candidate
            try:
                self.read_volts(0)    # raises if nothing answers at this address
                return
            except OSError as exc:
                last = exc
        self.close()
        raise last or OSError("no ADS7830")

    @staticmethod
    def command(channel):
        # SD=1 (single-ended), PD=01 (reference from REF/VCC, converter on); the channel bits are
        # interleaved on this chip: CH0, CH2, CH4, CH6 are 0-3 and CH1, CH3, CH5, CH7 are 4-7.
        return 0x84 | ((((channel << 2) | (channel >> 1)) & 0x07) << 4)

    def read_volts(self, channel):
        with MODULE_I2C_LOCK:
            raw = self.bus.read_byte_data(self.address, self.command(channel))
        return raw * MODULE_ADC_VREF / 255.0

    def close(self):
        try:
            self.bus.close()
        except Exception:
            pass


def open_module_adc():
    """The module ports' shared ADC, per MODULE_ADC_CHIP. Raises when none answers."""
    if str(MODULE_ADC_CHIP).upper() == "ADS1115":
        return ADS1115(MODULE_ADC_BUS, MODULE_ADC_ADDRESS if MODULE_ADC_ADDRESS is not None else 0x48)
    return ADS7830(MODULE_ADC_BUS, MODULE_ADC_ADDRESS)


def thermistor_celsius(volts, offset=0.0):
    """KY-028 style divider -> degrees C (Beta equation). None if the reading is implausible."""
    ratio = volts / THERM_VCC
    if not 0.01 < ratio < 0.99:
        return None
    if THERM_NTC_TO_GND:
        resistance = THERM_SERIES_OHMS * ratio / (1.0 - ratio)
    else:
        resistance = THERM_SERIES_OHMS * (1.0 - ratio) / ratio
    kelvin = 1.0 / (1.0 / 298.15 + math.log(resistance / THERM_R25_OHMS) / THERM_BETA)
    celsius = kelvin - 273.15 + offset
    return celsius if -40.0 <= celsius <= 125.0 else None


class ModuleIdEeprom:
    """24C02 on the adapter: holds the module name. Shares the Sense HAT's I2C bus. Must be a 24C02
    (or 24C01): bigger 24Cxx chips use A0 as a memory-block bit, so port 2's 0x51 would not work."""

    def __init__(self, bus_number, address):
        try:
            from smbus2 import SMBus
        except ImportError:
            from smbus import SMBus
        self.bus = SMBus(bus_number)
        self.address = address

    def read_name(self):
        """None = no EEPROM answered; "" = EEPROM present but blank/garbled; else the stored name."""
        try:
            with MODULE_I2C_LOCK:
                data = bytes(self.bus.read_i2c_block_data(self.address, 0, 4 + MODULE_EEPROM_NAME_BYTES + 1))
        except OSError:
            return None
        body, check = data[:-1], data[-1]
        if body[:4] != MODULE_EEPROM_MAGIC or crc8(body) != check:
            return ""
        return body[4:].rstrip(b"\x00").decode("ascii", "replace")

    def write_name(self, name):
        raw = name.encode("ascii")[:MODULE_EEPROM_NAME_BYTES]
        body = MODULE_EEPROM_MAGIC + raw + bytes(MODULE_EEPROM_NAME_BYTES - len(raw))
        with MODULE_I2C_LOCK:
            for offset, value in enumerate(body + bytes([crc8(body)])):
                self.bus.write_byte_data(self.address, offset, value)
                time.sleep(0.006)                   # 24C02 write cycle is up to 5 ms per byte

    def close(self):
        try:
            self.bus.close()
        except Exception:
            pass


def module_port_pins(number):
    """Pins and channels of module port 1 or 2 (read at call time, so the settings above can be changed)."""
    if number == 2:
        return {"do": MODULE2_DO_PIN, "ids": MODULE2_ID_PINS, "power": MODULE2_POWER_PIN,
                "ao": MODULE2_AO_CHANNEL, "eeprom": MODULE2_EEPROM_ADDRESS,
                "settings": os.path.join(DATA_DIR, "module_settings_2.json")}
    return {"do": MODULE_DO_PIN, "ids": MODULE_ID_PINS, "power": MODULE_POWER_PIN,
            "ao": MODULE_AO_CHANNEL, "eeprom": MODULE_EEPROM_ADDRESS, "settings": MODULE_SETTINGS_FILE}


def module_port_eeprom(number):
    """The ID EEPROM reader for port 1 (0x50) or port 2 (0x51)."""
    return ModuleIdEeprom(MODULE_ADC_BUS, module_port_pins(number)["eeprom"])


class ModulePort:
    """Polls one module port in a background thread; the main loop reads snapshot() and events.
    ModulePort() is port 1; ModulePort(2) is the second port."""

    def __init__(self, number=1):
        self.number = number
        self.pins = module_port_pins(number)
        self.lock = threading.Lock()
        self.events = queue.Queue()
        self.running = False
        self.thread = None
        self.error = None
        self.do_dev = None
        self.id_devs = None
        self.eeprom = None
        self.eeprom_name = None           # None = no EEPROM, "" = blank, else the stored name
        self._last_eeprom = 0.0
        self._eeprom_misses = 0
        self._edge = False                # a pulse board's DO changed since the last poll
        self.power_dev = None
        self._last_water_read = 0.0
        self.adc = None
        self.settings = {"choice": MODULE_SELECT, "invert_do": {}, "temp_offset": 0.0}
        self.load_settings()
        self.detected = "none"           # what the ID pins say (settled)
        self._id_candidate = None
        self._id_since = 0.0
        self.module = None                # active module type or None
        self.source = ""                  # "id" or "manual"
        self.inserted_at = 0.0
        self.do_raw = None
        self.do_active = False
        self.ao_volts = None
        self.value = None                 # temp C / flame 0..1 / gas ratio
        self.gas_baseline = None
        self._baseline_samples = []
        self.history = []
        self._last_history = 0.0
        self.alert_active = False
        self.alert_kind = None
        self._condition = False
        self._condition_clear_since = None
        self._latched = False             # condition fired; waits to clear before firing again
        self._last_log = 0.0

    # --- settings -----------------------------------------------------------
    def load_settings(self):
        try:
            with open(self.pins["settings"]) as file:
                saved = json.load(file)
            if saved.get("choice") in MODULE_CHOICES:
                self.settings["choice"] = saved["choice"]
            if isinstance(saved.get("invert_do"), dict):
                self.settings["invert_do"] = {k: bool(v) for k, v in saved["invert_do"].items()}
            self.settings["temp_offset"] = float(saved.get("temp_offset", 0.0))
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def save_settings(self):
        try:
            with open(self.pins["settings"], "w") as file:
                json.dump(self.settings, file)
        except OSError as exc:
            log_error("module settings save failed: {}".format(exc))

    # --- hardware -----------------------------------------------------------
    def start(self):
        if not MODULE_PORT_ENABLED or (self.number == 2 and not MODULE_PORT2_ENABLED):
            self.error = "disabled"
            return False
        if self.number == 2 and TRIPWIRE_TRANSPORT == "nrf24":
            self.error = "port 2 shares GPIO7-11 with the nRF24 radio"
            log_error("module port 2 off: {}".format(self.error))
            return False
        pins = self.pins
        try:
            from gpiozero import DigitalInputDevice
            self.do_dev = DigitalInputDevice(pins["do"], pull_up=False)
            try:                              # catch short pulses (sound, knock) between polls
                self.do_dev.when_activated = self._on_edge
                self.do_dev.when_deactivated = self._on_edge
            except Exception as exc:
                log_error("module DO edge callbacks unavailable: {}".format(exc))
            if pins["ids"]:
                self.id_devs = [DigitalInputDevice(pin, pull_up=True) for pin in pins["ids"]]
            if pins["power"] is not None:
                from gpiozero import OutputDevice
                # PNP high-side switch: GPIO LOW = rail on. Start off.
                self.power_dev = OutputDevice(pins["power"], active_high=False, initial_value=False)
        except Exception as exc:
            self.error = "GPIO: {}".format(exc)
            log_error("module port {} GPIO failed: {}".format(self.number, exc))
        if MODULE_EEPROM_ENABLED:
            try:
                self.eeprom = module_port_eeprom(self.number)
            except Exception as exc:
                self.eeprom = None
                log_error("module ID EEPROM reader unavailable (I2C/smbus2), ID pins only: {}".format(exc))
        if MODULE_ADC_ENABLED:
            try:
                self.adc = open_module_adc()
            except Exception as exc:
                self.adc = None
                log_error("module ADC ({}) not found, digital-only: {}".format(MODULE_ADC_CHIP, exc))
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self.do_dev is not None

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        self.set_power(False)
        for dev in [self.do_dev, self.power_dev] + list(self.id_devs or []):
            try:
                if dev is not None:
                    dev.close()
            except Exception:
                pass
        if self.adc is not None:
            self.adc.close()
        if self.eeprom is not None:
            self.eeprom.close()

    def _on_edge(self, *args):
        self._edge = True

    def read_id_code(self):
        if not self.id_devs:
            return None
        # With pull_up=True, gpiozero reports value 1 when the pin is grounded
        code = 0
        for bit, dev in enumerate(self.id_devs):
            code |= int(dev.value) << bit
        return code

    def set_power(self, on):
        if self.power_dev is not None:
            try:
                self.power_dev.on() if on else self.power_dev.off()
            except Exception as exc:
                log_error("module power switch: {}".format(exc))

    def read_water(self, now):
        """Power the water board, wait, read S, power off. None between readings."""
        if self.adc is None or now - self._last_water_read < WATER_READ_SECONDS:
            return None
        self._last_water_read = now
        self.set_power(True)
        try:
            time.sleep(WATER_SETTLE_SECONDS)
            return self.adc.read_volts(self.pins["ao"])
        finally:
            self.set_power(False)

    def _run(self):
        while self.running:
            try:
                self.poll()
            except Exception as exc:
                log_error("module port {} poll: {}".format(self.number, exc))
                time.sleep(0.5)
            time.sleep(0.1)

    # --- logic --------------------------------------------------------------
    def wanted_module(self):
        choice = self.settings["choice"]
        if choice == "auto":
            return (None if self.detected == "none" else self.detected), "id"
        return (None if choice == "none" else choice), "manual"

    def read_detected_name(self, now):
        """EEPROM name if an EEPROM answers (checked every MODULE_EEPROM_SECONDS), else the ID pins."""
        if self.eeprom is not None and now - self._last_eeprom >= MODULE_EEPROM_SECONDS:
            self._last_eeprom = now
            name = self.eeprom.read_name()
            if name is None and self.eeprom_name is not None and self._eeprom_misses < 2:
                self._eeprom_misses += 1  # ride out a one-off I2C glitch instead of "unplugging"
            else:
                self._eeprom_misses = 0
                self.eeprom_name = name
        if self.eeprom_name:
            return self.eeprom_name if self.eeprom_name in MODULE_TYPES else "none"
        if self.eeprom_name == "":
            return "none"                 # blank EEPROM: write it with --write-id
        code = self.read_id_code()
        return None if code is None else MODULE_ID_CODES.get(code, "none")

    def poll(self, now=None):
        now = time.time() if now is None else now
        name = self.read_detected_name(now)
        if name is not None:
            if name != self._id_candidate:
                self._id_candidate, self._id_since = name, now
            elif name != self.detected and now - self._id_since >= MODULE_ID_SETTLE_SECONDS:
                self.detected = name
        do_raw = int(self.do_dev.value) if self.do_dev is not None else None
        edge, self._edge = self._edge, False
        ao = None
        try:
            if self.module == "water":
                ao = self.read_water(now)
            elif self.adc is not None and self.module not in MODULE_DIGITAL_ONLY:
                ao = self.adc.read_volts(self.pins["ao"])
        except Exception as exc:
            log_error("module port {} ADC read: {}".format(self.number, exc))
        with self.lock:
            module, source = self.wanted_module()
            if module != self.module:
                self._switch(module, source, now)
                ao = None                         # read before the swap: belongs to the old board
            self.source = source
            self.do_raw = do_raw
            self._update_reading(do_raw, ao, now, edge)
        self._maybe_log(now)

    def _switch(self, module, source, now):
        old = self.module
        self.module = module
        self.inserted_at = now
        self.set_power(False)
        self._last_water_read = 0.0
        self.history = []
        self.value = None
        self.ao_volts = None
        self.do_active = False
        self.gas_baseline = None
        self._baseline_samples = []
        self._condition = False
        self._condition_clear_since = None
        self._latched = False
        if self.alert_active:
            self.alert_active = False
        if old is not None:
            self.events.put(("REMOVED", old, now))
        if module is not None:
            self.events.put(("INSERTED", module, now))

    def warming(self, now=None):
        now = time.time() if now is None else now
        return self.module in MQ_MODULES and now - self.inserted_at < GAS_WARMUP_SECONDS

    def _update_reading(self, do_raw, ao, now, edge=False):
        if self.module is None:
            return
        info = MODULE_TYPES[self.module]
        active = False
        if info["has_do"] and do_raw is not None:
            low = info["do_active_low"] != self.settings["invert_do"].get(self.module, False)
            active = (do_raw == 0) if low else (do_raw == 1)
            if info.get("pulse") and edge:
                active = True             # a clap or knock shorter than one poll still counts
        self.do_active = active
        value = None
        if ao is not None:
            if self.module == "temp":
                self.ao_volts = ao
                value = thermistor_celsius(ao, self.settings["temp_offset"])
            elif self.module == "flame":
                self.ao_volts = ao
                value = max(0.0, min(1.0, 1.0 - ao / FLAME_VCC))     # AO falls as IR rises
            elif self.module in MQ_MODULES:
                self.ao_volts = ao * GAS_DIVIDER_SCALE
                if self.warming(now):
                    if now - self.inserted_at > GAS_WARMUP_SECONDS - 10:
                        self._baseline_samples.append(self.ao_volts)
                else:
                    if self.gas_baseline is None and self._baseline_samples:
                        self.gas_baseline = max(0.05, sum(self._baseline_samples) / len(self._baseline_samples))
                        self.events.put(("BASELINE", self.module, now))
                    if self.gas_baseline:
                        value = self.ao_volts / self.gas_baseline
            elif self.module == "water":
                self.ao_volts = ao
                value = max(0.0, min(1.0, ao / WATER_VCC))              # 0 = dry, rises with water
            elif self.module == "rain":
                self.ao_volts = ao
                value = max(0.0, min(1.0, 1.0 - ao / RAIN_VCC))         # AO falls as the board gets wet
        elif self.module == "water":
            value = self.value                                           # keep the last reading between reads
        self.value = value
        # Alert condition for this module
        condition = active
        if self.module == "temp" and value is not None and value >= MODULE_TEMP_ALERT_C:
            condition = True
        if self.module == "water" and value is not None and value >= WATER_ALERT_LEVEL:
            condition = True
        if self.module in MQ_MODULES:
            if self.warming(now):
                condition = False
            elif value is not None and value >= GAS_ALERT_RATIO:
                condition = True
        self._condition = condition
        if condition:
            self._condition_clear_since = None
            if not self._latched:
                self._latched = True
                self.alert_active = True
                self.alert_kind = info["alert"]
                self.events.put(("ALERT", self.module, now))
        elif self._latched:
            if self._condition_clear_since is None:
                self._condition_clear_since = now
            elif now - self._condition_clear_since >= MODULE_ALERT_CLEAR_SECONDS:
                self._latched = False
                self.events.put(("CLEAR", self.module, now))
        # One history column per second: (do_active, value)
        if now - self._last_history >= 1.0:
            self._last_history = now
            self.history.append((active, value))
            del self.history[:-MODULE_HISTORY_LENGTH]

    def _maybe_log(self, now):
        if self.module is None or now - self._last_log < MODULE_LOG_SECONDS:
            return
        self._last_log = now
        self.events.put(("READING", self.module, now))

    # --- actions from the joystick ------------------------------------------
    def acknowledge(self):
        with self.lock:
            if self.alert_active:
                self.alert_active = False
                self.events.put(("ACK", self.module, time.time()))

    def cycle_choice(self, step):
        with self.lock:
            index = MODULE_CHOICES.index(self.settings["choice"])
            self.settings["choice"] = MODULE_CHOICES[(index + step) % len(MODULE_CHOICES)]
        self.save_settings()
        return self.settings["choice"]

    def toggle_invert(self):
        with self.lock:
            if self.module is None:
                return None
            inverted = not self.settings["invert_do"].get(self.module, False)
            self.settings["invert_do"][self.module] = inverted
            self._latched = False
        self.save_settings()
        return inverted

    def calibrate(self, reference_c=None):
        """UP in the S view. temp: match the Sense HAT reading. gas: take clean-air baseline now."""
        with self.lock:
            if self.module == "temp" and self.ao_volts is not None and reference_c is not None:
                raw = thermistor_celsius(self.ao_volts, 0.0)
                if raw is None:
                    return False
                self.settings["temp_offset"] = round(reference_c - raw, 2)
            elif self.module in MQ_MODULES and self.ao_volts is not None and not self.warming():
                self.gas_baseline = max(0.05, self.ao_volts)
                self.events.put(("BASELINE", self.module, time.time()))
                return True
            else:
                return False
        self.save_settings()
        return True

    def snapshot(self):
        with self.lock:
            return {
                "port": self.number,
                "module": self.module, "source": self.source, "choice": self.settings["choice"],
                "detected": self.detected, "do_raw": self.do_raw, "do_active": self.do_active,
                "eeprom": self.eeprom_name,
                "ao": self.ao_volts, "value": self.value, "history": list(self.history),
                "adc": self.adc is not None, "gpio": self.do_dev is not None,
                "warming": self.warming(), "baseline": self.gas_baseline,
                "warm_left": max(0.0, GAS_WARMUP_SECONDS - (time.time() - self.inserted_at)),
                "inverted": self.settings["invert_do"].get(self.module, False) if self.module else False,
                "alert": self.alert_active, "alert_kind": self.alert_kind,
            }


module_port = None                # ModulePort instance (port 1), created at startup
module_port2 = None               # ModulePort(2), created at startup when MODULE_PORT2_ENABLED
module_choice_shown_until = 0.0
last_module_haptic = 0.0


def module_ports():
    """The module ports that exist, port 1 first."""
    return [port for port in (module_port, module_port2) if port is not None]


def alerting_module_port():
    """The first port with an unacknowledged alert, or None."""
    for port in module_ports():
        if port.alert_active:
            return port
    return None


def module_value_text(snap):
    value = snap["value"]
    if value is None:
        return "", ""
    if snap["module"] == "temp":
        return round(value, 1), "C"
    if snap["module"] == "flame":
        return round(value, 3), "strength"
    if snap["module"] in ("water", "rain"):
        return round(value, 3), "wet_fraction"
    return round(value, 3), "x_baseline"


def log_module_event(kind, module, port=None):
    port = module_port if port is None else port
    snap = port.snapshot()
    if kind in ("ALERT", "ACK", "CLEAR") and module in MODULE_TYPES:
        kind = "{}_{}".format(kind, MODULE_TYPES[module]["alert"])
    if snap["module"] != module:          # e.g. REMOVED: the reading belongs to another board
        snap = dict(snap, do_raw=None, do_active=False, ao=None, value=None, source="")
    value, unit = module_value_text(snap)
    new_file = not os.path.exists(MODULE_LOG_FILE)
    try:
        with open(MODULE_LOG_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            if new_file:
                writer.writerow(["Timestamp", "Event", "Module", "Source", "DO_raw", "DO_active",
                                 "AO_V", "Value", "Unit", "Steps", "Port"])
            writer.writerow([
                datetime.datetime.now().isoformat(timespec="seconds"), kind, module,
                snap["source"], "" if snap["do_raw"] is None else snap["do_raw"],
                int(snap["do_active"]), "" if snap["ao"] is None else round(snap["ao"], 3),
                value, unit, step_count, getattr(port, "number", 1),
            ])
    except OSError as exc:
        log_error("module log write failed: {}".format(exc))


def process_module_events():
    """Log module events, buzz and wake on alerts. Call once per main-loop pass."""
    global screen_asleep, last_interaction_time, last_module_haptic
    ports = module_ports()
    if not ports:
        return
    now = time.time()
    for port in ports:
        while True:
            try:
                kind, module, _stamp = port.events.get_nowait()
            except queue.Empty:
                break
            log_module_event(kind, module, port)
            if kind == "ALERT":
                screen_asleep = False
                last_interaction_time = now
                last_module_haptic = 0.0
                marker = "MODULE_{}".format(MODULE_TYPES[module]["alert"])
                write_exploration_marker(marker if port.number == 1 else "{}_P{}".format(marker, port.number))
            elif kind in ("INSERTED", "REMOVED"):
                alert_pattern(((0.06, 0.0),))
                cat_notify(now)
                module_swap_show(now)
    if alerting_module_port() is not None and now - last_module_haptic > 3.0:
        last_module_haptic = now
        alert_pattern(((0.25, 0.1), (0.25, 0.1), (0.25, 0.0)), sound=True)


MODULE_SWAP_KEEP_VIEWS = ("Y", "V", "N", "B")   # keyboard, camera, voice notes, navigation: never pulled away
module_started_at = time.time()


def module_swap_show(now):
    """Hot-swap: a board plugged in or pulled out mid-trip opens the S view (split when port 2 has a board),
    unless a game, the keyboard, the camera, voice notes, navigation or the time tools are open.
    Alarms and alerts are overlays, so they still own the screen over this."""
    global current_index, in_sensor_view, screen_asleep, last_interaction_time
    if not MODULE_SWAP_OPENS_VIEW or now - module_started_at < MODULE_SWAP_GRACE_SECONDS:
        return False
    try:
        if active_game is not None or in_games_menu or in_time_menu:
            return False
        letter = menu_items[current_index][0]
        if in_sensor_view and letter in MODULE_SWAP_KEEP_VIEWS:
            return False
        target = [item[0] for item in menu_items].index("S")
    except (NameError, ValueError, IndexError):
        return False                      # main loop not set up (tests) or no S view
    current_index = target
    in_sensor_view = True
    screen_asleep = False
    last_interaction_time = now
    sense.low_light = True
    return True


def draw_module_alert_overlay(now):
    sense.low_light = False
    port = alerting_module_port() or module_port
    color = MODULE_ALERT_COLORS.get(port.alert_kind, orange)
    pixels = [color if int(now * 5) % 2 == 0 else black] * 64
    # Dark 2x2 centre so a module alert never looks exactly like a tripwire alarm
    for row in (3, 4):
        for col in (3, 4):
            pixels[row * 8 + col] = black
    if port.number == 2:                  # port 2: the four corners stay dark as well
        for index in (0, 7, 56, 63):
            pixels[index] = black
    sense.set_pixels(pixels)


def module_bar_level(snap, value):
    """Map a reading to 0..6 lit rows for the history graph."""
    if value is None:
        return 0
    if snap["module"] == "temp":
        fraction = (value - 0.0) / 60.0                  # 0..60 C
    elif snap["module"] in ("flame", "water", "rain"):
        fraction = value
    else:
        fraction = (value - 1.0) / (GAS_ALERT_RATIO * 2 - 1.0)   # 1x..(2 x alert ratio)
    return max(0, min(6, int(round(fraction * 6))))


def draw_module(port=None):
    """S view (port 1); the "2" view draws port 2 the same way.
    Row 0: cols 0-5 = module colour (grey = none), col 6 = ADC (green ok / dim red none),
           col 7 = how it was chosen (white = ID pins, blue = by hand).
    Row 1: DO state (red = active, dim green = idle, dark = board has no DO). Magenta col 7 = DO inverted.
    Rows 2-7: last 8 seconds, newest on the right. With the ADC: bar height = reading.
              Without it: a full red column for each second DO was active.
    Gas warm-up: blue rows fill as the heater warms. LEFT/RIGHT shows the hand choice letter."""
    sense.low_light = True
    now = time.time()
    port = module_port if port is None else port
    if port is None:
        return
    snap = port.snapshot()
    if now < module_choice_shown_until:
        letter, color = MODULE_CHOICE_LETTERS[snap["choice"]]
        sense.show_letter(letter, text_colour=color, back_colour=black)
        return
    if MODULE_SPLIT_SCREEN and port is module_port and module_port2 is not None:
        snap2 = module_port2.snapshot()
        if snap2["module"] is not None:
            pixels = [black] * 64
            draw_module_half(pixels, snap, 0, now)
            draw_module_half(pixels, snap2, 4, now)
            sense.set_pixels(pixels)
            return
    pixels = [black] * 64
    if not snap["gpio"]:
        for i in range(8):                       # red X: GPIO did not start
            pixels[i * 8 + i] = red
            pixels[i * 8 + (7 - i)] = red
        sense.set_pixels(pixels)
        return
    module = snap["module"]
    info = MODULE_TYPES.get(module)
    head = info["color"] if info else (40, 40, 40)
    for col in range(6):
        pixels[col] = head
    pixels[6] = green if snap["adc"] else (60, 0, 0)
    pixels[7] = white if snap["source"] == "id" else blue
    if info is None and snap["eeprom"] is not None and snap["source"] == "id":
        unknown = [(2, 3), (2, 4), (3, 5), (4, 4), (6, 4)]   # "?" = EEPROM blank or name not known
        for row, col in unknown:
            pixels[row * 8 + col] = yellow
        sense.set_pixels(pixels)
        return
    if info is None:
        for col in (2, 3, 4, 5):                 # "no module": a grey dash
            pixels[4 * 8 + col] = gray
        sense.set_pixels(pixels)
        return
    if info["has_do"]:
        for col in range(7):
            pixels[8 + col] = red if snap["do_active"] else (0, 40, 0)
        if snap["inverted"]:
            pixels[15] = magenta
    if snap["warming"]:
        done = 1.0 - snap["warm_left"] / float(GAS_WARMUP_SECONDS)
        lit = int(done * 48)
        for i in range(48):
            if i < lit:
                pixels[16 + i] = (0, 0, 120)
        if int(now * 2) % 2 == 0:
            pixels[63] = cyan
        sense.set_pixels(pixels)
        return
    if MODULE_NEEDS_ADC.get(module) and not snap["adc"]:
        for i in range(6):                       # gas/water need the ADC: yellow X in the lower area
            pixels[(2 + i) * 8 + 1 + i] = yellow
            pixels[(2 + i) * 8 + 6 - i] = yellow
        sense.set_pixels(pixels)
        return
    history = snap["history"]
    start_col = 8 - len(history)
    for offset, (active, value) in enumerate(history):
        col = start_col + offset
        if snap["adc"] and module not in MODULE_DIGITAL_ONLY:
            level = module_bar_level(snap, value)
            color = red if active else info["color"]
            if value is None:
                pixels[7 * 8 + col] = (60, 60, 60)          # no plausible reading
            for k in range(level):
                pixels[(7 - k) * 8 + col] = color
        elif active:
            for row in range(2, 8):
                pixels[row * 8 + col] = red
    sense.set_pixels(pixels)


def draw_module_half(pixels, snap, top, now):
    """Split S view: one port in 4 rows from row `top` (0 = port 1, 4 = port 2).
    Row top: cols 0-5 module colour, col 6 ADC, col 7 white = ID / blue = by hand.
    Rows top+1..top+3: last 8 seconds, newest on the right (bar height = reading, red = DO active).
    Warm-up fills blue; grey dash = no board; yellow ? row = unknown EEPROM; yellow dots = needs the ADC."""
    base = top * 8
    if not snap["gpio"]:
        for col in range(8):
            pixels[base + 8 + col] = red          # red bar: this port's GPIO did not start
        return
    module = snap["module"]
    info = MODULE_TYPES.get(module)
    head = info["color"] if info else (40, 40, 40)
    for col in range(6):
        pixels[base + col] = head
    pixels[base + 6] = green if snap["adc"] else (60, 0, 0)
    pixels[base + 7] = white if snap["source"] == "id" else blue
    if info is None:
        dash = yellow if snap["eeprom"] is not None and snap["source"] == "id" else gray
        for col in (2, 3, 4, 5):
            pixels[base + 16 + col] = dash
        return
    if snap["warming"]:
        lit = int((1.0 - snap["warm_left"] / float(GAS_WARMUP_SECONDS)) * 24)
        for i in range(lit):
            pixels[base + 8 + i] = (0, 0, 120)
        return
    if MODULE_NEEDS_ADC.get(module) and not snap["adc"]:
        for col in (1, 3, 5):
            pixels[base + 16 + col] = yellow
        return
    history = snap["history"]
    start_col = 8 - len(history)
    for offset, (active, value) in enumerate(history):
        col = start_col + offset
        if snap["adc"] and module not in MODULE_DIGITAL_ONLY:
            level = (module_bar_level(snap, value) + 1) // 2      # 0..6 -> 0..3 rows
            color = red if active else info["color"]
            if value is None:
                pixels[base + 24 + col] = (60, 60, 60)
            for k in range(level):
                pixels[base + (3 - k) * 8 + col] = color
            if active and level == 0:
                pixels[base + 24 + col] = red
        elif active:
            for row in (1, 2, 3):
                pixels[base + row * 8 + col] = red
        elif info["has_do"]:
            pixels[base + 24 + col] = (0, 40, 0)                   # idle DO: dim green floor


def draw_module2():
    """The "2" view: module port 2."""
    if module_port2 is not None:
        draw_module(module_port2)


def module_view_press(direction, port=None):
    """Joystick in the S view (or the "2" view, port given): LEFT/RIGHT = choose module
    (auto/temp/flame/gas/none), UP = calibrate (temp: match the Sense HAT; gas: clean-air baseline),
    DOWN = invert DO."""
    global module_choice_shown_until
    port = module_port if port is None else port
    if port is None:
        return
    if direction in ("left", "right"):
        port.cycle_choice(1 if direction == "right" else -1)
        module_choice_shown_until = time.time() + 1.0
    elif direction == "up":
        reference = get_calibrated_temp() if port.module == "temp" else None
        flash_confirm(green if port.calibrate(reference) else red)
    elif direction == "down":
        result = port.toggle_invert()
        if result is not None:
            flash_confirm(magenta if result else white)


# =============================================================================
# SAFETY TIMERS (v10.4)
# Check-in timer (menu I): set "back in N hours". Ten minutes before the deadline: one short buzz and a
#   yellow blink. At the deadline: a yellow countdown (CHECKIN_GRACE_SECONDS) during which any joystick
#   press checks you in. If nobody presses: the OVERDUE alarm (red/blue flashing, buzzer), a marker and
#   an alert report listing your last markers and breadcrumbs. The deadline is saved, so a reboot or a
#   battery swap does not lose it.
# Man-down (menu F): with it armed, a hard jolt or free fall followed by 15 s without movement, or no
#   movement at all for MANDOWN_STILL_MINUTES, starts an orange pre-alarm countdown. A press (or moving
#   the wrist) cancels it. Otherwise the full alarm: white SOS strobe at full brightness and the buzzer,
#   until a joystick press.
# Neither of them can call anyone. They make the wrist loud and bright and they write down where you were.
# =============================================================================
SAFETY_LOG_FILE = os.path.join(DATA_DIR, "safety_events.csv")
CHECKIN_FILE = os.path.join(DATA_DIR, "checkin.json")
MANDOWN_FILE = os.path.join(DATA_DIR, "mandown.json")
CLOCK_STEP_SECONDS = 30.0         # Wall clock moved this far more than real time passed = clock was set
SAFETY_DOUBLE_PRESS_SECONDS = 2.0 # DOWN twice within this = stop the check-in timer / disarm man-down


def _load_json(path):
    try:
        with open(path) as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_json(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w") as file:
            json.dump(data, file)
        os.replace(tmp, path)
    except OSError as exc:
        log_error("could not save {}: {}".format(path, exc))


class CheckInTimer:
    """Check-in deadline. update(now, mono) moves it through IDLE > RUNNING > DUE > OVERDUE."""
    IDLE, RUNNING, DUE, OVERDUE = "IDLE", "RUNNING", "DUE", "OVERDUE"

    def __init__(self, path=None):
        self.path = path or CHECKIN_FILE
        self.events = queue.Queue()
        self.minutes = CHECKIN_DEFAULT_MINUTES
        self.state = self.IDLE
        self.deadline = None          # wall-clock time (so it survives a reboot)
        self.total = 0.0              # length of the current run, for the progress bar
        self.started = None
        self.due_since = None
        self.headsup_done = False
        self.headsup_until = 0.0
        self._last = None             # (wall, monotonic) at the previous update
        data = _load_json(self.path)
        try:
            self.minutes = max(CHECKIN_STEP_MINUTES, min(CHECKIN_MAX_MINUTES, int(data.get("minutes", self.minutes))))
        except (TypeError, ValueError):
            pass
        if isinstance(data.get("deadline"), (int, float)):
            self.deadline = float(data["deadline"])
            self.started = data.get("started")
            self.total = float(data.get("total") or self.minutes * 60)
            self.state = self.RUNNING
            self._emit("RESUMED", "deadline {}".format(self._clock(self.deadline)))

    @staticmethod
    def _clock(stamp):
        return datetime.datetime.fromtimestamp(stamp).isoformat(timespec="seconds")

    def _emit(self, kind, detail=""):
        self.events.put((kind, detail))

    def _save(self):
        data = {"minutes": self.minutes}
        if self.deadline is not None:
            data.update(deadline=self.deadline, total=self.total, started=self.started)
        _save_json(self.path, data)

    def remaining(self, now):
        if self.deadline is None:
            return float(self.minutes * 60)
        return max(0.0, self.deadline - now)

    def grace_left(self, now):
        if self.state != self.DUE:
            return 0.0
        return max(0.0, CHECKIN_GRACE_SECONDS - (now - self.due_since))

    def headsup_active(self, now):
        return self.state == self.RUNNING and now < self.headsup_until

    def change_minutes(self, step):
        """LEFT/RIGHT while stopped: change the preset."""
        if self.state != self.IDLE:
            return False
        self.minutes = max(CHECKIN_STEP_MINUTES, min(CHECKIN_MAX_MINUTES, self.minutes + step))
        self._save()
        return True

    def _run(self, now, seconds):
        self.deadline = now + seconds
        self.total = float(seconds)
        self.state = self.RUNNING
        self.due_since = None
        self.headsup_done = seconds <= CHECKIN_HEADSUP_MINUTES * 60
        self.headsup_until = 0.0
        self._save()

    def start(self, now):
        if self.state != self.IDLE:
            return False
        self.started = now
        self._run(now, self.minutes * 60)
        self._emit("START", "back in {} min, deadline {}".format(self.minutes, self._clock(self.deadline)))
        return True

    def check_in(self, now):
        """I am OK: restart the full time (while running, or during the yellow countdown)."""
        if self.state not in (self.RUNNING, self.DUE):
            return False
        was_due = self.state == self.DUE
        self._run(now, self.minutes * 60)
        self._emit("CHECKED_IN", "{}next deadline {}".format("at the deadline; " if was_due else "",
                                                             self._clock(self.deadline)))
        return True

    def extend(self, now, minutes=None):
        if self.state != self.RUNNING:
            return False
        minutes = CHECKIN_STEP_MINUTES if minutes is None else minutes
        left = self.remaining(now) + minutes * 60
        self.deadline = now + left
        self.total = max(self.total, left)
        if left > CHECKIN_HEADSUP_MINUTES * 60:
            self.headsup_done = False
        self._save()
        self._emit("EXTENDED", "+{} min, deadline {}".format(minutes, self._clock(self.deadline)))
        return True

    def stop(self, now):
        if self.state != self.RUNNING:
            return False
        self.state = self.IDLE
        self.deadline = None
        self._save()
        self._emit("STOPPED")
        return True

    def acknowledge(self, now):
        """A press on the OVERDUE alarm: silence it. The timer stops (start it again from the I view)."""
        if self.state != self.OVERDUE:
            return False
        late = int(now - self.deadline) if self.deadline is not None else 0
        self.state = self.IDLE
        self.deadline = None
        self._save()
        self._emit("ACK", "silenced {} s after the deadline".format(late))
        return True

    def press(self, now):
        """Any joystick press while the check-in alert is on top."""
        if self.state == self.DUE:
            return self.check_in(now)
        return self.acknowledge(now)

    def update(self, now, mono=None):
        mono = now if mono is None else mono
        if self._last is not None and self.deadline is not None:
            step = (now - self._last[0]) - (mono - self._last[1])
            if abs(step) > CLOCK_STEP_SECONDS:      # the clock was set (NTP / RTC): keep the same time left
                self.deadline += step
                if self.due_since is not None:
                    self.due_since += step
                self._save()
                self._emit("CLOCK_STEP", "clock moved {:+.0f} s; deadline kept".format(step))
        self._last = (now, mono)
        if self.state == self.RUNNING:
            left = self.deadline - now
            if (not self.headsup_done and CHECKIN_HEADSUP_MINUTES > 0
                    and 0 < left <= CHECKIN_HEADSUP_MINUTES * 60):
                self.headsup_done = True
                self.headsup_until = now + 3.0
                self._emit("HEADSUP", "{} min left".format(int(math.ceil(left / 60.0))))
            if left <= 0:
                self.state = self.DUE
                self.due_since = now
                self._emit("DUE", "deadline {}".format(self._clock(self.deadline)))
        elif self.state == self.DUE and now - self.due_since >= CHECKIN_GRACE_SECONDS:
            self.state = self.OVERDUE
            self._emit("OVERDUE", "deadline {}".format(self._clock(self.deadline)))


class ManDownMonitor:
    """Fall / no-movement watch on the Sense HAT accelerometer. update(now, (ax, ay, az)) once per loop."""
    OFF, WATCHING, WARNING, ALARM = "OFF", "WATCHING", "WARNING", "ALARM"

    def __init__(self, path=None):
        self.path = path or MANDOWN_FILE
        self.events = queue.Queue()
        self.state = self.OFF
        self.still_minutes = MANDOWN_STILL_MINUTES
        try:
            self.still_minutes = max(1, min(15, int(_load_json(self.path).get("still_minutes",
                                                                              self.still_minutes))))
        except (TypeError, ValueError):
            pass
        self.ref = None
        self.last_motion = None
        self.fall_at = None
        self.fall_peak = 0.0
        self.freefall_since = None
        self.warn_since = None
        self.reason = ""

    @property
    def armed(self):
        return self.state != self.OFF

    def _emit(self, kind, detail=""):
        self.events.put((kind, detail))

    def arm(self, now):
        if self.state != self.OFF:
            return False
        self.state = self.WATCHING
        self.ref = None
        self.last_motion = now
        self.fall_at = None
        self._emit("ARMED", "still alarm after {} min".format(self.still_minutes))
        return True

    def disarm(self, now):
        if self.state != self.WATCHING:   # a pre-alarm or alarm is answered with a press instead
            return False
        self.state = self.OFF
        self._emit("DISARMED")
        return True

    def change_minutes(self, step):
        self.still_minutes = max(1, min(15, self.still_minutes + step))
        _save_json(self.path, {"still_minutes": self.still_minutes})
        return self.still_minutes

    def still_seconds(self, now):
        if self.state == self.OFF or self.last_motion is None:
            return 0.0
        return max(0.0, now - self.last_motion)

    def warn_left(self, now):
        if self.state != self.WARNING:
            return 0.0
        return max(0.0, MANDOWN_WARN_SECONDS - (now - self.warn_since))

    def _warn(self, now, reason):
        self.state = self.WARNING
        self.warn_since = now
        self.reason = reason
        detail = {"FALL": "jolt {:.1f} g then still {:.0f} s".format(self.fall_peak, MANDOWN_FALL_STILL_SECONDS),
                  "STILL": "no movement for {} min".format(self.still_minutes),
                  "TEST": "test from the F view"}.get(reason, reason)
        self._emit("WARN_" + reason, detail)

    def _back_to_watching(self, now):
        self.state = self.WATCHING
        self.last_motion = now
        self.fall_at = None
        self.freefall_since = None
        self.ref = None

    def test(self, now):
        if self.state != self.WATCHING:
            return False
        self._warn(now, "TEST")
        return True

    def note_activity(self, now):
        """A joystick press: you are clearly awake."""
        if self.state == self.WATCHING:
            self.last_motion = now
            self.fall_at = None
        elif self.state == self.WARNING:
            self._back_to_watching(now)
            self._emit("CANCEL", "press")

    def press(self, now):
        """Any joystick press while the man-down alert is on top."""
        if self.state == self.WARNING:
            self.note_activity(now)
            return True
        if self.state == self.ALARM:
            reason = self.reason
            self._back_to_watching(now)
            self._emit("ACK", "{} alarm silenced; still armed".format(reason))
            return True
        return False

    def update(self, now, accel):
        if self.state == self.OFF or accel is None:
            return
        ax, ay, az = accel
        magnitude = math.sqrt(ax * ax + ay * ay + az * az)
        moved = False
        if self.ref is None:
            self.ref = accel
        elif math.sqrt(sum((a - b) ** 2 for a, b in zip(accel, self.ref))) > MANDOWN_MOVE_G:
            moved = True
            self.ref = accel
        if magnitude < MANDOWN_FREEFALL_G:
            if self.freefall_since is None:
                self.freefall_since = now
        else:
            self.freefall_since = None
        jolt = magnitude >= MANDOWN_IMPACT_G or (
            self.freefall_since is not None and now - self.freefall_since >= MANDOWN_FREEFALL_SECONDS)

        if self.state == self.WATCHING:
            if jolt:
                if self.fall_at is None:
                    self.fall_peak = magnitude
                    self._emit("FALL_SUSPECT", "{:.2f} g".format(magnitude))
                else:
                    self.fall_peak = max(self.fall_peak, magnitude)
                self.fall_at = now
            if moved:
                if self.fall_at is not None and now - self.fall_at > MANDOWN_FALL_SETTLE_SECONDS:
                    self.fall_at = None
                    self._emit("FALL_CLEARED", "moving again")
                self.last_motion = now
            if self.fall_at is not None and now - max(self.last_motion, self.fall_at) >= MANDOWN_FALL_STILL_SECONDS:
                self._warn(now, "FALL")
            elif now - self.last_motion >= self.still_minutes * 60:
                self._warn(now, "STILL")
        elif self.state == self.WARNING:
            if moved and MANDOWN_MOVE_CANCELS_WARN:
                self._back_to_watching(now)
                self._emit("CANCEL", "moved")
            elif now - self.warn_since >= MANDOWN_WARN_SECONDS:
                self.state = self.ALARM
                self._emit("ALARM", self.reason)


checkin = None                    # CheckInTimer, created at startup
mandown = None                    # ManDownMonitor, created at startup
safety_stop_pending_until = 0.0   # first DOWN press of a double press in the I or F view
last_safety_haptic = 0.0


def top_safety_alert():
    """The safety alert that owns the screen and the next joystick press, or None.
    Order: man-down alarm > overdue > man-down pre-alarm > check-in countdown."""
    if mandown is not None and mandown.state == ManDownMonitor.ALARM:
        return "MANDOWN_ALARM"
    if checkin is not None and checkin.state == CheckInTimer.OVERDUE:
        return "OVERDUE"
    if mandown is not None and mandown.state == ManDownMonitor.WARNING:
        return "MANDOWN_WARN"
    if checkin is not None and checkin.state == CheckInTimer.DUE:
        return "CHECKIN_DUE"
    return None


def safety_press(now):
    """A joystick press with a safety alert on top: answer it. Returns True if one was answered."""
    top = top_safety_alert()
    if top in ("MANDOWN_ALARM", "MANDOWN_WARN"):
        mandown.press(now)
    elif top in ("OVERDUE", "CHECKIN_DUE"):
        checkin.press(now)
    else:
        return False
    return True


def _tail_csv(path, count):
    try:
        with open(path, newline="") as file:
            rows = list(csv.reader(file))
    except OSError:
        return []
    return rows[1:][-count:] if rows else []


def write_alert_report(kind, detail):
    """A plain-text file with where you were: last markers, breadcrumbs, sensors. Returns its path."""
    stamp = datetime.datetime.now()
    path = os.path.join(DATA_DIR, "alert_{}_{}.txt".format(kind.lower(), stamp.strftime("%Y%m%d_%H%M%S")))
    lines = ["URBEX WRIST ALERT: {}".format(kind), "Time: {}".format(stamp.isoformat(timespec="seconds")),
             "Detail: {}".format(detail), "Program: {}".format(PROGRAM_VERSION)]
    if journal is not None and journal.current is not None:
        lines.append("Site: {} (trip started {})".format(journal.current["site"], journal.current["start"]))
    if checkin is not None and checkin.started:
        lines.append("Check-in timer started: {}".format(CheckInTimer._clock(checkin.started)))
    if checkin is not None and checkin.deadline is not None:
        lines.append("Check-in deadline: {}".format(CheckInTimer._clock(checkin.deadline)))
    lines.append("Steps since reset: {} (about {:.0f} m)".format(step_count, step_count * 0.75))
    try:
        lines.append("Heading: {:.0f} deg".format(get_tilt_compensated_heading()))
        pressure = sense.get_pressure()
        if baseline_pressure is not None and pressure > 0:
            lines.append("Relative elevation: {:+.1f} m (pressure estimate)".format((baseline_pressure - pressure) * 8.43))
        lines.append("Temperature: {:.1f} C, humidity {:.0f} %".format(get_calibrated_temp(), sense.get_humidity()))
    except Exception as exc:
        lines.append("Sensors unreadable: {}".format(exc))
    lines.append("")
    lines.append("Last markers (time, marker, steps, heading):")
    lines += ["  " + ", ".join(row) for row in _tail_csv(os.path.join(DATA_DIR, "markers.csv"), 10)] or ["  (none)"]
    lines.append("Last breadcrumbs (time, heading, steps):")
    lines += ["  " + ", ".join(row) for row in _tail_csv(os.path.join(DATA_DIR, "breadcrumbs.csv"), 10)] or ["  (none)"]
    try:
        with open(path, "w") as file:
            file.write("\n".join(lines) + "\n")
    except OSError as exc:
        log_error("alert report write failed: {}".format(exc))
        return None
    return path


def log_safety_event(kind, detail):
    new_file = not os.path.exists(SAFETY_LOG_FILE)
    try:
        heading = round(get_tilt_compensated_heading(), 1)
    except Exception:
        heading = ""
    try:
        with open(SAFETY_LOG_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            if new_file:
                writer.writerow(["Timestamp", "Event", "Detail", "Steps", "Heading_deg"])
            writer.writerow([datetime.datetime.now().isoformat(timespec="seconds"),
                             kind, detail, step_count, heading])
    except OSError as exc:
        log_error("safety log write failed: {}".format(exc))


def update_safety(now=None):
    """Run both safety timers once. Call once per main-loop pass."""
    now = time.time() if now is None else now
    if checkin is not None:
        checkin.update(now, time.monotonic())
    if mandown is not None:
        mandown.update(now, last_accel)


def process_safety_events():
    """Log safety events, wake the screen, buzz, write markers and reports. Call once per main-loop pass."""
    global screen_asleep, last_interaction_time, last_safety_haptic
    now = time.time()
    for prefix, source in (("CHECKIN_", checkin), ("MANDOWN_", mandown)):
        if source is None:
            continue
        while True:
            try:
                kind, detail = source.events.get_nowait()
            except queue.Empty:
                break
            name = prefix + kind
            if name in ("CHECKIN_OVERDUE", "MANDOWN_ALARM"):
                write_exploration_marker(name)
                report = write_alert_report(name, detail)
                if report:
                    detail = "{}; report {}".format(detail, os.path.basename(report))
            log_safety_event(name, detail)
            if name in ("CHECKIN_DUE", "CHECKIN_OVERDUE", "CHECKIN_HEADSUP", "MANDOWN_ALARM") \
                    or name.startswith("MANDOWN_WARN_"):
                screen_asleep = False
                last_interaction_time = now
                last_safety_haptic = 0.0
                if name == "CHECKIN_HEADSUP":
                    alert_pattern(((0.15, 0.1), (0.15, 0.0)), sound=True)
            elif name == "CHECKIN_START" and MANDOWN_ARM_WITH_CHECKIN and mandown is not None:
                mandown.arm(now)
    top = top_safety_alert()
    if top is None:
        return
    gap = 2.0 if top in ("MANDOWN_ALARM", "OVERDUE") else 4.0
    if now - last_safety_haptic > gap:
        last_safety_haptic = now
        if top in ("MANDOWN_ALARM", "OVERDUE"):
            alert_pattern(((0.5, 0.15), (0.5, 0.15), (0.5, 0.0)), sound=True)
        else:
            alert_pattern(((0.1, 0.15), (0.1, 0.0)), sound=True)


def safety_overlay_active(now):
    return top_safety_alert() is not None or (checkin is not None and checkin.headsup_active(now))


def _countdown_row(left, total, color):
    lit = int(math.ceil(8.0 * left / total)) if total > 0 else 0
    return [color if i < lit else black for i in range(8)]


def draw_safety_overlay(now):
    """Full screen, full brightness. Each alert looks different from the tripwire and module alarms."""
    sense.low_light = False
    top = top_safety_alert()
    if top == "MANDOWN_ALARM":                       # white SOS strobe: you're down, be seen
        sense.set_pixels([white if sos_is_on(now) else black] * 64)
    elif top == "OVERDUE":                           # red / blue alternating
        sense.set_pixels([red if int(now * 3) % 2 == 0 else blue] * 64)
    elif top in ("MANDOWN_WARN", "CHECKIN_DUE"):     # orange / yellow blink, row 0 = time left to answer
        if top == "MANDOWN_WARN":
            color, left, total = orange, mandown.warn_left(now), MANDOWN_WARN_SECONDS
        else:
            color, left, total = yellow, checkin.grace_left(now), CHECKIN_GRACE_SECONDS
        pixels = [color if int(now * 2) % 2 == 0 else black] * 64
        pixels[0:8] = _countdown_row(left, total, white)
        sense.set_pixels(pixels)
    else:                                            # 3 s heads-up: yellow blink
        sense.set_pixels([yellow if int(now * 4) % 2 == 0 else black] * 64)


def draw_checkin():
    """I view. BCD time like the K timer: the preset when stopped, the time left when running.
    Row 0 = time left as a green bar. Status pixels: yellow stopped, green running,
    orange in the last CHECKIN_HEADSUP_MINUTES, red blink after the first DOWN (press DOWN again to stop)."""
    sense.low_light = True
    if checkin is None:
        return
    now = time.time()
    total = int(math.ceil(checkin.remaining(now)))
    hours, minutes, seconds = (total // 3600) % 100, (total % 3600) // 60, total % 60
    if now < safety_stop_pending_until:
        status = red if int(now * 4) % 2 == 0 else black
    elif checkin.state == CheckInTimer.RUNNING:
        status = orange if total <= CHECKIN_HEADSUP_MINUTES * 60 else green
    else:
        status = yellow
    if checkin.state == CheckInTimer.RUNNING:
        top = _countdown_row(total, checkin.total, (0, 120, 0))
    else:
        top = [(40, 40, 0)] * 8
    render_bcd_time(hours, minutes, seconds, red, green, cyan, status, top_row=top)


def draw_mandown():
    """F view. Row 0: green = armed, dim red = off. Rows 1-2: one white dot per minute of the still setting.
    Rows 4-7: how long you have been still, filling left to right towards the pre-alarm.
    Bottom-right pixel blinks red while a possible fall is being watched."""
    sense.low_light = True
    if mandown is None:
        return
    now = time.time()
    pixels = [black] * 64
    armed = mandown.armed
    if now < safety_stop_pending_until:
        head = red if int(now * 4) % 2 == 0 else black
    else:
        head = green if armed else (60, 0, 0)
    pixels[0:8] = [head] * 8
    for i in range(mandown.still_minutes):
        pixels[8 + i] = white
    if not armed:
        for col in (2, 3, 4, 5):
            pixels[5 * 8 + col] = gray
        sense.set_pixels(pixels)
        return
    fraction = min(1.0, mandown.still_seconds(now) / (mandown.still_minutes * 60.0))
    lit = int(round(fraction * 32))
    color = green if fraction < 0.5 else yellow if fraction < 0.8 else orange
    for i in range(lit):
        col, row = i // 4, 7 - (i % 4)
        pixels[row * 8 + col] = color
    if mandown.fall_at is not None and int(now * 4) % 2 == 0:
        pixels[63] = red
    sense.set_pixels(pixels)


def checkin_view_press(direction, now=None):
    """I view: stopped: LEFT/RIGHT = preset -/+15 min, UP = start.
    Running: UP = check in (full time again), RIGHT = +15 min, DOWN twice = stop."""
    global safety_stop_pending_until
    now = time.time() if now is None else now
    if checkin is None:
        return
    if checkin.state == CheckInTimer.IDLE:
        if direction in ("left", "right"):
            checkin.change_minutes(CHECKIN_STEP_MINUTES if direction == "right" else -CHECKIN_STEP_MINUTES)
        elif direction == "up" and checkin.start(now):
            flash_confirm(green)
        return
    if direction == "up" and checkin.check_in(now):
        flash_confirm(green)
    elif direction == "right" and checkin.extend(now):
        flash_confirm(cyan)
    elif direction == "down":
        if now < safety_stop_pending_until:
            safety_stop_pending_until = 0.0
            if checkin.stop(now):
                flash_confirm(red)
        else:
            safety_stop_pending_until = now + SAFETY_DOUBLE_PRESS_SECONDS


def mandown_view_press(direction, now=None):
    """F view: UP = arm (when armed: test the pre-alarm), LEFT/RIGHT = still minutes -/+1, DOWN twice = off."""
    global safety_stop_pending_until
    now = time.time() if now is None else now
    if mandown is None:
        return
    if direction == "up":
        if mandown.armed:
            mandown.test(now)
        elif mandown.arm(now):
            flash_confirm(green)
    elif direction in ("left", "right"):
        mandown.change_minutes(1 if direction == "right" else -1)
    elif direction == "down" and mandown.armed:
        if now < safety_stop_pending_until:
            safety_stop_pending_until = 0.0
            if mandown.disarm(now):
                flash_confirm(red)
        else:
            safety_stop_pending_until = now + SAFETY_DOUBLE_PRESS_SECONDS


def draw_safety_marker():
    # Exploration marker mode: green when ready; press UP to record a marker.
    pixels = [black] * 64
    for row in range(2, 6):
        for col in range(2, 6):
            if row in (2, 5) or col in (2, 5):
                pixels[row * 8 + col] = magenta
    sense.set_pixels(pixels)


def safe_shutdown():
    keyboard_save()
    keyboard_close()
    shutdown_camera()
    if voice is not None:
        voice.stop()
    if audio_out is not None:
        audio_out.stop()
    if tripwire is not None:
        tripwire.stop()
    for port in module_ports():
        port.stop()
    if second_screen is not None:
        second_screen.goodbye()     # "Shutting down" stays on the LCD (backlight off) while the Pi halts
    sense.low_light = True
    for step in range(8, 0, -1):
        pixels = [red if i < (step * 8) else black for i in range(64)]
        sense.set_pixels(pixels)
        time.sleep(0.25)
    sense.clear()
    subprocess.run(["sudo", "shutdown", "-h", "now"], check=False)


# =============================================================================
# KEYBOARD MODE (menu letter "Y")
# The 8x8 matrix is a keyboard: 26 letters (each its own colour) plus Tab, Caps Lock and Enter.
# Joystick = move the cursor (wraps around). Tap the middle button = type the key.
# Hold the middle button for KEYBOARD_HOLD_SECONDS on one of the first ten letters (Q W E R T Y U I O P)
# and it types the digit instead: 1 2 3 4 5 6 7 8 9 0. Hold 2.5-3 s to leave (same as the games).
# Space and Backspace sit at the end of the last row. The top four matrix rows (32 cells) show what you
# typed as colour dots (each character in its key's colour, digits in a paler version, space = dark,
# Enter starts a new line). Leaving the mode (hold 2.5-3 s, or shutdown) saves the text to
# ~/urbex_data/typed_<date>_<time>.txt and clears the buffer.
# Keys are sent to the Pi itself as a virtual USB keyboard through uinput (python3-evdev).
# =============================================================================
KEYBOARD_HOLD_SECONDS = 0.6
KEYBOARD_LAYOUT = [               # 8 keys per row, QWERTY order so the top ten letters are Q..P
    ["Q", "W", "E", "R", "T", "Y", "U", "I"],
    ["O", "P", "A", "S", "D", "F", "G", "H"],
    ["J", "K", "L", "Z", "X", "C", "V", "B"],
    ["N", "M", "TAB", "CAPS", "ENTER", "SPACE", "BKSP", None],
]
KEYBOARD_DIGITS = {"Q": "1", "W": "2", "E": "3", "R": "4", "T": "5",
                   "Y": "6", "U": "7", "I": "8", "O": "9", "P": "0"}


def _keyboard_colours():
    colours = {}
    for i in range(26):                                  # 26 evenly spaced hues, A..Z
        r, g, b = colorsys.hsv_to_rgb(i / 26.0, 1.0, 1.0)
        colours[chr(ord("A") + i)] = (int(r * 255), int(g * 255), int(b * 255))
    colours["TAB"] = (110, 110, 110)
    colours["ENTER"] = (255, 255, 255)
    colours["SPACE"] = (150, 150, 255)
    colours["BKSP"] = (255, 140, 140)
    return colours


KEYBOARD_COLOURS = _keyboard_colours()
keyboard_cursor = [0, 0]          # column, row
keyboard_caps = False
keyboard_flash_until = 0.0
keyboard_uinput = None
keyboard_error = None
keyboard_text = []                # typed characters, as (character, colour) pairs; "\n" = Enter
KEYBOARD_TEXT_DIR = DATA_DIR


def _paler(colour):
    return tuple((c + 255) // 2 for c in colour)


def keyboard_record(key, from_digit_of=None):
    """Add what was just typed to the on-wrist text buffer (a Caps press changes nothing)."""
    if key == "CAPS":
        return
    if key == "BKSP":
        if keyboard_text:
            keyboard_text.pop()
        return
    if key == "ENTER":
        keyboard_text.append(("\n", black))
    elif key == "TAB":
        keyboard_text.append(("\t", KEYBOARD_COLOURS["TAB"]))
    elif key == "SPACE":
        keyboard_text.append((" ", black))
    elif key.isdigit():
        keyboard_text.append((key, _paler(KEYBOARD_COLOURS[from_digit_of])))
    else:
        keyboard_text.append((key.upper() if keyboard_caps else key.lower(), KEYBOARD_COLOURS[key]))


def keyboard_save():
    """Write the typed text to a new file and clear the buffer. Returns the path, or None."""
    global keyboard_text
    if not keyboard_text:
        return None
    text = "".join(ch for ch, _ in keyboard_text)
    keyboard_text = []
    path = os.path.join(KEYBOARD_TEXT_DIR, "typed_{}.txt".format(
        datetime.datetime.now().strftime("%Y%m%d_%H%M%S")))
    try:
        os.makedirs(KEYBOARD_TEXT_DIR, exist_ok=True)
        with open(path, "w") as file:
            file.write(text)
        return path
    except OSError as exc:
        log_error("keyboard text save failed: {}".format(exc))
        return None


def keyboard_text_rows():
    """Lay the buffer out on a 8-wide grid and return the last four lines as lists of colours."""
    lines = [[]]
    for ch, colour in keyboard_text:
        if ch == "\n":
            lines.append([])
            continue
        if len(lines[-1]) == 8:
            lines.append([])
        lines[-1].append(colour)
    rows = lines[-4:]
    return rows


def _keyboard_open():
    """Create the virtual keyboard on first use. Returns True when keys can be sent."""
    global keyboard_uinput, keyboard_error
    if keyboard_uinput is not None:
        return True
    try:
        from evdev import UInput, ecodes
        keys = [getattr(ecodes, "KEY_" + c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"]
        keys += [ecodes.KEY_TAB, ecodes.KEY_ENTER, ecodes.KEY_CAPSLOCK, ecodes.KEY_SPACE, ecodes.KEY_BACKSPACE]
        keyboard_uinput = UInput({ecodes.EV_KEY: keys}, name="urbex-wrist-keyboard")
        keyboard_error = None
        return True
    except Exception as exc:       # evdev missing, no /dev/uinput, or no permission
        if str(exc) != keyboard_error:
            log_error("keyboard mode: {}".format(exc))
        keyboard_error = str(exc)
        keyboard_uinput = None
        return False


def keyboard_send(key_name):
    """Press and release one key. key_name is a letter, a digit, TAB, ENTER or CAPS."""
    if not _keyboard_open():
        return False
    from evdev import ecodes
    code = {"TAB": ecodes.KEY_TAB, "ENTER": ecodes.KEY_ENTER, "CAPS": ecodes.KEY_CAPSLOCK,
            "SPACE": ecodes.KEY_SPACE, "BKSP": ecodes.KEY_BACKSPACE}.get(key_name) or getattr(ecodes, "KEY_" + key_name)
    try:
        keyboard_uinput.write(ecodes.EV_KEY, code, 1)
        keyboard_uinput.write(ecodes.EV_KEY, code, 0)
        keyboard_uinput.syn()
        return True
    except Exception as exc:
        log_error("keyboard send failed: {}".format(exc))
        keyboard_close()
        return False


def keyboard_close():
    global keyboard_uinput
    if keyboard_uinput is not None:
        try:
            keyboard_uinput.close()
        except Exception:
            pass
        keyboard_uinput = None


def keyboard_move(direction):
    dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(direction, (0, 0))
    if not (dx or dy):
        return
    # Step until we land on a real key (the last row has empty slots).
    for _ in range(8):
        keyboard_cursor[0] = (keyboard_cursor[0] + dx) % 8
        keyboard_cursor[1] = (keyboard_cursor[1] + dy) % len(KEYBOARD_LAYOUT)
        if KEYBOARD_LAYOUT[keyboard_cursor[1]][keyboard_cursor[0]] is not None:
            return
        if dx == 0:                                      # vertical move into a gap: jump to the nearest key
            for col in range(8):
                for cand in ((keyboard_cursor[0] + col) % 8, (keyboard_cursor[0] - col) % 8):
                    if KEYBOARD_LAYOUT[keyboard_cursor[1]][cand] is not None:
                        keyboard_cursor[0] = cand
                        return


def keyboard_press(hold_duration):
    """Middle button released after hold_duration seconds."""
    global keyboard_caps, keyboard_flash_until
    key = KEYBOARD_LAYOUT[keyboard_cursor[1]][keyboard_cursor[0]]
    if key is None:
        return
    letter = key
    if hold_duration >= KEYBOARD_HOLD_SECONDS and key in KEYBOARD_DIGITS:
        key = KEYBOARD_DIGITS[key]
    sent = keyboard_send(key)
    if sent and key == "CAPS":
        keyboard_caps = not keyboard_caps
    if sent:
        keyboard_record(key, letter)
    keyboard_flash_until = time.time() + 0.15


def draw_keyboard():
    sense.low_light = True
    now = time.time()
    pixels = [black] * 64
    for row, keys in enumerate(KEYBOARD_LAYOUT):
        for col, key in enumerate(keys):
            if key is None:
                continue
            if key == "CAPS":
                colour = (255, 150, 200) if keyboard_caps else (90, 40, 60)
            else:
                colour = KEYBOARD_COLOURS[key]
            pixels[(row + 4) * 8 + col] = colour
    for text_row, cells in enumerate(keyboard_text_rows()):
        for text_col, colour in enumerate(cells):
            pixels[text_row * 8 + text_col] = colour
    col, row = keyboard_cursor
    key = KEYBOARD_LAYOUT[row][col]
    holding = middle_press_time is not None and (now - middle_press_time) >= KEYBOARD_HOLD_SECONDS
    if now < keyboard_flash_until or (holding and key in KEYBOARD_DIGITS):
        pixels[(row + 4) * 8 + col] = white              # typed / "release now for the digit"
    elif int(now * 4) % 2 == 0:
        pixels[(row + 4) * 8 + col] = black              # blinking cursor
    if keyboard_error:
        pixels[63] = red                                 # typing unavailable (see the error log)
    sense.set_pixels(pixels)


# =============================================================================
# VOICE NOTES + AUDIO OUT (v10.5, menu letter "N")
# Recording: the ISD1820 board records on its own mic while the Pi holds REC high (UP held in the N view).
# Copying: the Pi asks the gateway ESP32 for a capture ("R" + 4 hex ms), waits for "AS", then holds the ISD1820's
#   PLAYL high for the note's length. The chip plays the note out of SP+ (no speaker needed), the gateway samples
#   SP+ on GPIO34 at 6.4 kHz and streams 8-bit mu-law in "A" lines; the Pi checks the chunk count and sum and
#   writes a 16-bit WAV. The ISD1820 is then free for the next note, so the number of saved notes is unlimited.
# If the copy fails (no gateway, old v11.1 sketch, bad data), the note is still on the ISD1820 until the next
#   recording, and voice_notes.csv says "recorder only". DOWN on that note plays it on the ISD1820 (only audible
#   if a speaker is clipped onto the ISD1820's SP+/SP- pins).
# Playback: saved WAVs play through the PCM5122 DAC with aplay. Alarm beeps can use the DAC too (AUDIO_ALERT_TONES).
# =============================================================================
VOICE_DIR = os.path.join(DATA_DIR, "voice_notes")
VOICE_LOG_FILE = os.path.join(DATA_DIR, "voice_notes.csv")
VOICE_LOG_HEADER = ["Timestamp", "File", "Seconds", "Marker_Timestamp", "Marker", "Status"]
VOICE_CHUNK = 48                  # samples per gateway "A" line (must match CHUNK in the gateway sketch)
audio_out = None                  # AudioOut instance, created at startup
voice = None                      # VoiceNotes instance, created at startup


def _ulaw_to_linear(u):
    """ITU-T G.711 mu-law byte -> 16-bit linear sample."""
    u = ~u & 0xFF
    t = ((u & 0x0F) << 3) + 0x84
    t <<= (u & 0x70) >> 4
    return (0x84 - t) if (u & 0x80) else (t - 0x84)


ULAW_TABLE = [_ulaw_to_linear(i) for i in range(256)]


def ulaw_encode(sample):
    """16-bit linear -> mu-law byte, the same maths as linearToUlaw() in the gateway sketch (used by the tests)."""
    sign = 0
    if sample < 0:
        sample, sign = -sample, 0x80
    sample = min(sample, 32635) + 0x84
    exponent, mask = 7, 0x4000
    while (sample & mask) == 0 and exponent > 0:
        exponent -= 1
        mask >>= 1
    mantissa = (sample >> (exponent + 3)) & 0x0F
    return ~(sign | (exponent << 4) | mantissa) & 0xFF


def ulaw_to_pcm(data, fade_in_seconds=0.06, rate=6400, peak_target=0.7, max_gain=8.0):
    """mu-law bytes -> array('h'). Fades in the first 60 ms (the DC step when the ISD1820 wakes up) and
    raises quiet notes towards 70 % of full scale (at most x8)."""
    pcm = [ULAW_TABLE[b] for b in data]
    fade = min(len(pcm), int(rate * fade_in_seconds))
    for i in range(fade):
        pcm[i] = int(pcm[i] * i / fade)
    peak = max((abs(v) for v in pcm), default=0)
    gain = min(max_gain, peak_target * 32767 / peak) if peak else 1.0
    return array.array("h", (max(-32768, min(32767, int(v * gain))) for v in pcm))


def write_wav(path, rate, samples):
    tmp = path + ".part"
    with wave.open(tmp, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        if array.array("h", [1]).tobytes()[0] != 1:   # WAV is little-endian
            samples = array.array("h", samples)
            samples.byteswap()
        wav.writeframes(samples.tobytes())
    os.replace(tmp, path)


def wav_seconds(path):
    try:
        with wave.open(path, "rb") as wav:
            return wav.getnframes() / float(wav.getframerate())
    except Exception:
        return 0.0


class AudioCapture:
    """Collects one capture from the gateway's "AS" / "A" / "AE" / "AF" lines (fed from the serial thread)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.begin()

    def begin(self):
        with self.lock:
            self.started = threading.Event()
            self.done = threading.Event()
            self.rate = 0
            self.total = 0
            self.sum = None
            self.error = None
            self.chunks = {}
            self.armed = True

    def received(self):
        with self.lock:
            return sum(len(c) for c in self.chunks.values())

    def feed(self, line):
        if isinstance(line, str):
            line = line.encode("ascii")
        with self.lock:
            if not self.armed:
                return
            tag = line[:2]
            if tag == b"AS":
                try:
                    rate, total = line[2:].decode("ascii").split(",")
                    self.rate, self.total = int(rate), int(total)
                except (ValueError, UnicodeDecodeError):
                    self.error = "bad AS line"
                    self.done.set()
                self.started.set()
            elif tag == b"AE":
                try:
                    total, check = line[2:].decode("ascii").split(",")
                    self.sum = int(check, 16)
                    if int(total) != self.total:
                        self.error = "sample count changed"
                except (ValueError, UnicodeDecodeError):
                    self.error = "bad AE line"
                self.armed = False
                self.done.set()
            elif tag == b"AF":
                self.error = "gateway: " + line[2:].decode("ascii", "replace")
                self.armed = False
                self.started.set()
                self.done.set()
            elif len(line) > 5:
                try:
                    seq = int(line[1:5].decode("ascii"), 16)
                    self.chunks[seq] = base64.b64decode(line[5:], validate=True)
                except (ValueError, UnicodeDecodeError):
                    pass                  # a damaged line shows up as a missing chunk below

    def cancel(self):
        with self.lock:
            self.armed = False

    def assemble(self):
        """All mu-law bytes in order, or ValueError naming what is wrong."""
        with self.lock:
            if self.error:
                raise ValueError(self.error)
            count = (self.total + VOICE_CHUNK - 1) // VOICE_CHUNK
            missing = [i for i in range(count) if (i & 0xFFFF) not in self.chunks]
            if missing:
                raise ValueError("{} of {} chunks missing".format(len(missing), count))
            data = b"".join(self.chunks[i & 0xFFFF] for i in range(count))
            if len(data) != self.total:
                raise ValueError("got {} samples, expected {}".format(len(data), self.total))
            if self.sum is not None and (sum(data) & 0xFFFF) != self.sum:
                raise ValueError("checksum mismatch")
            return data


class AudioOut:
    """Plays WAV files through the DAC with aplay. One sound at a time; an alarm beep replaces a voice note."""

    def __init__(self):
        self.proc = None
        self.kind = None
        self.started = 0.0
        self.length = 0.0
        self.error = None
        self.lock = threading.Lock()
        self._tones = {}
        self.available = bool(AUDIO_ENABLED and shutil.which("aplay"))
        if AUDIO_ENABLED and not self.available:
            self.error = "aplay not found (sudo apt install alsa-utils)"

    def playing(self, kind=None):
        with self.lock:
            busy = self.proc is not None and self.proc.poll() is None
            return busy and (kind is None or self.kind == kind)

    def play_file(self, path, kind="note"):
        if not self.available:
            return False
        self.stop()
        try:
            proc = subprocess.Popen(["aplay", "-q", "-D", AUDIO_DEVICE, path],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except Exception as exc:
            self.error = str(exc)
            log_error("aplay: {}".format(exc))
            return False
        with self.lock:
            self.proc, self.kind = proc, kind
            self.started, self.length = time.time(), wav_seconds(path)
        threading.Thread(target=self._watch, args=(proc,), daemon=True).start()
        return True

    def _watch(self, proc):
        try:
            _, err = proc.communicate()
        except Exception:
            return
        if proc.returncode not in (0, -15, -9) and err:   # -15/-9 = we stopped it
            self.error = err.decode("utf-8", "replace").strip()[:200]
            log_error("aplay: {}".format(self.error))

    def stop(self):
        with self.lock:
            proc, self.proc = self.proc, None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=1.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def progress(self, now):
        with self.lock:
            return min(1.0, (now - self.started) / self.length) if self.length > 0 else 0.0

    def play_pattern(self, pattern):
        """An alarm beep pattern ((on_s, off_s), ...) through the DAC. Skipped if a beep is still playing."""
        if not self.available or self.playing("tone"):
            return False
        key = tuple(pattern)
        path = self._tones.get(key)
        if path is None:
            path = os.path.join(VOICE_DIR, ".tone_{}.wav".format(abs(hash(key)) % 10 ** 8))
            try:
                os.makedirs(VOICE_DIR, exist_ok=True)
                rate = 16000
                amp = 32767 * max(0.0, min(1.0, AUDIO_TONE_VOLUME))
                samples = array.array("h")
                for on_s, off_s in pattern:
                    n = int(on_s * rate)
                    ramp = max(1, int(0.004 * rate))           # 4 ms ramps: no clicks
                    for i in range(n):
                        env = min(1.0, i / ramp, (n - i) / ramp)
                        samples.append(int(amp * env * math.sin(2 * math.pi * AUDIO_TONE_HZ * i / rate)))
                    samples.extend([0] * int(off_s * rate))
                write_wav(path, rate, samples)
            except Exception as exc:
                log_error("alarm tone: {}".format(exc))
                return False
            self._tones[key] = path
        return self.play_file(path, kind="tone")


class VoiceNotes:
    IDLE, RECORDING, SAVING = "IDLE", "RECORDING", "SAVING"

    def __init__(self, link):
        self.link = link
        self.capture = AudioCapture()
        self.state = self.IDLE
        self.error = None
        self.rec = self.playe = self.playl = None
        self.rec_started = 0.0
        self.saving_started = 0.0
        self.saving_seconds = 0.0
        self.flash_until = 0.0
        self.flash_colour = None
        self.on_recorder = None       # timestamp of the note the ISD1820 holds right now
        self.lock = threading.Lock()
        self.events = queue.Queue()
        self.notes = self._load_notes()
        self.selected = len(self.notes) - 1

    # ---- set-up -------------------------------------------------------------
    def start(self):
        if not VOICE_ENABLED:
            self.error = "disabled in config"
            return False
        try:
            from gpiozero import OutputDevice
            self.rec = OutputDevice(ISD_REC_PIN, initial_value=False)
            self.playe = OutputDevice(ISD_PLAYE_PIN, initial_value=False)
            self.playl = OutputDevice(ISD_PLAYL_PIN, initial_value=False)
        except Exception as exc:
            self.error = "ISD1820 pins: {}".format(exc)
            self.rec = self.playe = self.playl = None
            return False
        if link_has_audio(self.link):
            self.link.audio_sink = self.capture.feed
        return True

    def stop(self):
        for dev in (self.rec, self.playe, self.playl):
            if dev is not None:
                try:
                    dev.off()
                except Exception:
                    pass

    @property
    def ready(self):
        return self.rec is not None

    def busy(self):
        return self.state != self.IDLE

    def _load_notes(self):
        notes = []
        try:
            with open(VOICE_LOG_FILE, newline="") as file:
                for row in csv.DictReader(file):
                    notes.append(row)
        except (OSError, csv.Error):
            pass
        return notes[-200:]

    def _log_note(self, note):
        try:
            os.makedirs(VOICE_DIR, exist_ok=True)
            new_file = not os.path.exists(VOICE_LOG_FILE)
            with open(VOICE_LOG_FILE, "a", newline="") as file:
                writer = csv.writer(file)
                if new_file:
                    writer.writerow(VOICE_LOG_HEADER)
                writer.writerow([note[k] for k in VOICE_LOG_HEADER])
        except OSError as exc:
            log_error("voice log: {}".format(exc))

    def _flash(self, colour, seconds=1.2):
        self.flash_colour, self.flash_until = colour, time.time() + seconds

    # ---- recording ------------------------------------------------------------
    def start_recording(self, now=None):
        now = time.time() if now is None else now
        if not self.ready or self.state != self.IDLE:
            self._flash(red, 0.6)
            return False
        if audio_out is not None and audio_out.playing("note"):
            audio_out.stop()
        self.rec.on()
        self.state, self.rec_started = self.RECORDING, now
        return True

    def stop_recording(self, now=None):
        now = time.time() if now is None else now
        if self.state != self.RECORDING:
            return False
        self.rec.off()
        seconds = min(VOICE_MAX_SECONDS, now - self.rec_started)
        if seconds < VOICE_MIN_SECONDS:
            self.state = self.IDLE
            self.events.put(("TOO_SHORT", None))
            self._flash(orange, 0.6)
            return False
        # Tie the note to the last marker, or drop a VOICE_NOTE marker for it.
        if last_marker_stamp is None or time.time() - last_marker_time > VOICE_LINK_MARKER_SECONDS:
            write_exploration_marker("VOICE_NOTE")
        note = {"Timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "File": "",
                "Seconds": "{:.1f}".format(seconds), "Marker_Timestamp": last_marker_stamp,
                "Marker": last_marker_label, "Status": ""}
        self.on_recorder = note["Timestamp"]
        self.state, self.saving_started, self.saving_seconds = self.SAVING, now, seconds
        threading.Thread(target=self._save_worker, args=(note, seconds), name="voice-save", daemon=True).start()
        return True

    def update(self, now):
        if self.state == self.RECORDING and now - self.rec_started >= VOICE_MAX_SECONDS:
            self.stop_recording(now)          # the chip is full: save what it has

    # ---- copying the note off the ISD1820 ----------------------------------
    def _save_worker(self, note, seconds):
        try:
            path, reason = self._copy_note(note, seconds)
        except Exception as exc:              # never leave the view stuck in SAVING
            path, reason = None, "error: {}".format(exc)
        if path:
            note["File"] = os.path.basename(path)
            note["Status"] = "saved"
            self._flash(green)
            self.events.put(("SAVED", note))
        else:
            note["Status"] = "recorder only ({})".format(reason)
            self._flash(orange, 2.0)
            self.events.put(("RECORDER_ONLY", note))
            log_error("voice note kept on the ISD1820 only: {}".format(reason))
        self._log_note(note)
        with self.lock:
            self.notes.append(note)
            self.selected = len(self.notes) - 1
        self.state = self.IDLE

    def _copy_note(self, note, seconds):
        time.sleep(VOICE_EOM_SETTLE_SECONDS)
        if not link_has_audio(self.link):
            return None, "no gateway link (TRIPWIRE_TRANSPORT must be espnow)"
        if not self.link.gateway_ready():
            return None, "gateway not connected or silent"
        ms = int(min(15000, (seconds + VOICE_CAPTURE_EXTRA_SECONDS) * 1000))
        cap = self.capture
        cap.begin()
        if not self.link.send_line("R{:04X}".format(ms)):
            return None, "could not write to the gateway"
        if not cap.started.wait(1.5):
            cap.cancel()
            return None, "gateway did not answer (flash the v11.2 gateway sketch)"
        if cap.error:
            return None, cap.error
        self.playl.on()                       # the ISD1820 plays the note out of SP+ while this is high
        try:
            finished = cap.done.wait(ms / 1000.0 * 1.6 + 3.0)
        finally:
            self.playl.off()
        if not finished:
            cap.cancel()
            self.link.send_line("X")
            return None, "audio stream timed out ({} of {} samples)".format(cap.received(), cap.total)
        try:
            data = cap.assemble()
        except ValueError as exc:
            return None, str(exc)
        os.makedirs(VOICE_DIR, exist_ok=True)
        stamp = note["Timestamp"].replace(":", "").replace("-", "")
        path = os.path.join(VOICE_DIR, "note_{}.wav".format(stamp))
        write_wav(path, cap.rate, ulaw_to_pcm(data, rate=cap.rate))
        return path, None

    def saving_progress(self):
        total = self.capture.total
        return min(1.0, self.capture.received() / float(total)) if total else 0.0

    # ---- browsing and playback --------------------------------------------------
    def select(self, delta):
        with self.lock:
            if self.notes:
                self.selected = max(0, min(len(self.notes) - 1, self.selected + delta))

    def selected_note(self):
        with self.lock:
            if 0 <= self.selected < len(self.notes):
                return self.notes[self.selected]
        return None

    def play_selected(self):
        """DOWN: play (or stop) the selected note."""
        if audio_out is not None and audio_out.playing("note"):
            audio_out.stop()
            return True
        note = self.selected_note()
        if note is None or self.state != self.IDLE:
            self._flash(red, 0.6)
            return False
        path = os.path.join(VOICE_DIR, note.get("File") or "")
        if note.get("File") and os.path.exists(path):
            if audio_out is not None and audio_out.play_file(path):
                return True
            self._flash(red, 1.0)             # DAC missing or aplay failed: see errors.log
            return False
        if self.ready and note.get("Timestamp") == self.on_recorder:
            self.playe.on()                   # recorder-only note still on the chip: play it there
            time.sleep(0.05)
            self.playe.off()
            return True
        self._flash(orange, 0.8)              # recorder-only note that a later recording replaced
        return False


def link_has_audio(link):
    return link is not None and hasattr(link, "send_line") and TRIPWIRE_TRANSPORT == "espnow" and RADIO_ENABLED


def voice_view_up(pressed):
    if voice is None:
        return
    if pressed:
        voice.start_recording()
    else:
        voice.stop_recording()


def voice_view_press(direction):
    """N view: LEFT/RIGHT older/newer note, DOWN play/stop it through the DAC. (UP is handled as hold-to-record.)"""
    if voice is None:
        return
    if direction == "left":
        voice.select(-1)
    elif direction == "right":
        voice.select(+1)
    elif direction == "down":
        voice.play_selected()


VOICE_MIC_GLYPH = [(0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (1, 5), (2, 2), (2, 3), (2, 4), (2, 5),
                   (3, 1), (3, 2), (3, 3), (3, 4), (3, 5), (3, 6), (4, 2), (4, 5), (4, 3), (4, 4), (5, 3), (5, 4)]


def draw_voice():
    """Mic icon (gold idle, red recording, yellow saving, cyan playing; green/orange flash = saved/recorder only).
    Row 6: progress bar. Row 7: the last 8 notes (teal saved, orange recorder only, white = selected).
    Top-left magenta pixel: no gateway, notes would stay on the recorder only. Top-right red: no DAC/aplay."""
    now = time.time()
    pixels = [black] * 64
    if voice is None or not voice.ready:
        colour, bar = gray, 0.0
    elif voice.state == VoiceNotes.RECORDING:
        colour, bar = red, (now - voice.rec_started) / VOICE_MAX_SECONDS
    elif voice.state == VoiceNotes.SAVING:
        colour, bar = yellow, voice.saving_progress()
    elif audio_out is not None and audio_out.playing("note"):
        colour, bar = cyan, audio_out.progress(now)
    elif now < voice.flash_until:
        colour, bar = voice.flash_colour, 0.0
    else:
        colour, bar = gold, 0.0
    for row, col in VOICE_MIC_GLYPH:
        pixels[row * 8 + col] = colour
    for col in range(int(max(0.0, min(1.0, bar)) * 8 + 0.999) if bar > 0 else 0):
        pixels[6 * 8 + col] = colour
    if voice is not None:
        with voice.lock:
            first = max(0, min(voice.selected - 7, len(voice.notes) - 8))
            shown = voice.notes[first:first + 8]
            for i, note in enumerate(shown):
                if first + i == voice.selected:
                    dot = white
                elif note.get("Status") == "saved":
                    dot = teal
                else:
                    dot = orange
                pixels[7 * 8 + i] = dot
        if not (link_has_audio(tripwire) and tripwire.gateway_ready()):
            pixels[0] = magenta
    if audio_out is None or not audio_out.available:
        pixels[7] = red
    sense.set_pixels(pixels)


# =============================================================================
# PIXEL CAT COMPANION (v10.6) - menu letter Z, plus the start-up logo.
# The cat only ever draws in its own view (or at boot). Alarms, the check-in countdown,
# man-down, the tripwire and module alerts keep their full-screen overlays and the first
# joystick press: the main loop checks those before it ever asks the cat to draw.
# Moods, strongest first: HISS (gas high) > ALERT (alarm/alert now or just cleared) >
# WARY (gas rising) > IDLE (awake, blinking) / SLEEP (wrist still for CAT_SLEEP_SECONDS).
# =============================================================================
CAT_FILE = os.path.join(DATA_DIR, "cat.json")
CAT_COATS = [                     # (name, coat, dark coat for stripes / closed eyes)
    ("ginger", (255, 140, 0), (110, 45, 0)),
    ("grey", (150, 150, 165), (55, 55, 70)),
    ("white", (225, 225, 225), (95, 95, 95)),
    ("black", (55, 55, 80), (15, 15, 25)),
]
CAT_EYE_IDLE = (0, 210, 70)
CAT_EYE_ALERT = (255, 230, 0)
CAT_EYE_WARY = (200, 255, 0)
CAT_EYE_HISS = (255, 0, 0)
CAT_NOSE = (255, 105, 180)
CAT_INNER_EAR = (255, 150, 170)
CAT_WHISKER = (90, 90, 90)
CAT_FANG = (255, 255, 255)
CAT_MOUTH = (90, 0, 0)
CAT_ZZZ = (80, 120, 255)
CAT_HEART = (255, 20, 147)

# '.' off  o coat  d dark coat  e eye  i inner ear  n nose  w whisker  f fang  m mouth  h heart
CAT_SPRITES = {
    "open": [".o....o.",
             ".io..oi.",
             ".oooooo.",
             ".oeooeo.",
             "woooooow",
             ".oonnoo.",
             "w.oooo.w",
             "..oooo.."],
    "blink": [".o....o.",
              ".io..oi.",
              ".oooooo.",
              ".odoodo.",
              "woooooow",
              ".oonnoo.",
              "w.oooo.w",
              "..oooo.."],
    "ear_left": ["......o.",
                 "oio..oi.",
                 ".oooooo.",
                 ".oeooeo.",
                 "woooooow",
                 ".oonnoo.",
                 "w.oooo.w",
                 "..oooo.."],
    "ear_right": [".o......",
                  ".io..oio",
                  ".oooooo.",
                  ".oeooeo.",
                  "woooooow",
                  ".oonnoo.",
                  "w.oooo.w",
                  "..oooo.."],
    "alert": [".o....o.",
              ".io..oi.",
              ".oeooeo.",
              ".oeooeo.",
              "woooooow",
              ".oonnoo.",
              "w.oooo.w",
              "..oooo.."],
    "wary": ["........",
             "oo....oo",
             ".odoodo.",
             ".oeooeo.",
             "woooooow",
             ".oonnoo.",
             "w.oooo.w",
             "..oooo.."],
    "hiss": ["........",
             "oo....oo",
             ".ooddoo.",
             ".oeooeo.",
             "woooooow",
             ".oonnoo.",
             "wofmmfow",
             "..oooo.."],
    "sleep": ["........",
              ".o....o.",
              ".io..oi.",
              ".oooooo.",
              ".odoodo.",
              "woooooow",
              ".oonnoo.",
              "w.oooo.w"],
    "happy": [".o.hh.o.",
              ".io..oi.",
              ".oooooo.",
              ".odoodo.",
              "woooooow",
              ".oonnoo.",
              "w.oooo.w",
              "..oooo.."],
    # --- tricks, site moods, sneezes ---
    "look_left": [".o....o.",
                  ".io..oi.",
                  ".oooooo.",
                  ".eooeoo.",
                  "woooooow",
                  ".oonnoo.",
                  "w.oooo.w",
                  "..oooo.."],
    "look_right": [".o....o.",
                   ".io..oi.",
                   ".oooooo.",
                   ".ooeooe.",
                   "woooooow",
                   ".oonnoo.",
                   "w.oooo.w",
                   "..oooo.."],
    "groom_a": [".o....o.",
                ".io..oi.",
                ".oooooo.",
                ".odoodo.",
                "woooooow",
                ".oonnoo.",
                "w.onoddw",
                "..ooodd."],
    "groom_b": [".o....o.",
                ".io..oi.",
                ".oooooo.",
                ".odoodo.",
                "woooooow",
                ".oonnoo.",
                "w.oooo.w",
                "..ooodd."],
    "nervous": ["........",
                "oo....oo",
                ".oeooeo.",
                ".oeooeo.",
                "woooooow",
                ".oonnoo.",
                "w.oooo.w",
                "..oooo.."],
    "curl": ["........",
             "........",
             ".o....o.",
             ".oooooo.",
             ".odoodo.",
             "oooooooo",
             "ddddddoo",
             ".oooooo."],
    "sneeze": [".o....o.",
               ".io..oi.",
               ".oooooo.",
               ".odoodo.",
               "woooooow",
               ".oonnoo.",
               "w.ommo.w",
               "..oooo.."],
}


def cat_pixels(sprite, coat, dark, eye, scale=1.0, shift=0, drop=0):
    """One 64-pixel frame from a sprite name. scale dims everything; shift moves it sideways,
    drop moves it down (negative = up)."""
    palette = {".": black, "o": coat, "d": dark, "e": eye, "i": CAT_INNER_EAR, "n": CAT_NOSE,
               "w": CAT_WHISKER, "f": CAT_FANG, "m": CAT_MOUTH, "h": CAT_HEART}
    rows = CAT_SPRITES[sprite]
    pixels = []
    for y in range(8):
        src_y = y - drop
        row = rows[src_y] if 0 <= src_y < 8 else "........"
        for x in range(8):
            src = x - shift
            char = row[src] if 0 <= src < 8 else "."
            pixels.append(scale_color(palette[char], scale) if scale != 1.0 else palette[char])
    return pixels


def _cat_tint(color, toward, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(int(round(c + (t - c) * amount)) for c, t in zip(color, toward))


# --- Cat, more: personalities, names, badges, Z-view pages, sounds and the purr ---------------------
# The cat reads its own sensors (temperature, pressure, light) every CAT_SENSE_SECONDS. Its moods,
# tricks and badges are display only: the gas thresholds that make it wary or hiss are the same for
# every personality, and nothing here changes an alarm.
CAT_PERSONALITIES = {
    # sleep: x CAT_SLEEP_SECONDS before it naps; gap: seconds between idle tricks; nervous: frets in the dark
    "lazy": {"sleep": 0.5, "gap": (45.0, 90.0), "tricks": ("groom", "groom", "groom", "mouse"),
             "nervous": True, "color": (90, 120, 255)},
    "curious": {"sleep": 1.0, "gap": (12.0, 30.0), "tricks": ("mouse", "mouse", "look", "groom"),
                "nervous": True, "color": (255, 215, 0)},
    "brave": {"sleep": 1.0, "gap": (25.0, 50.0), "tricks": ("mouse", "groom", "look"),
              "nervous": False, "color": (255, 100, 0)},
}
CAT_PERSONALITY_ORDER = ("lazy", "curious", "brave")
CAT_NAMES = ["PIXEL", "MOCHI", "SOOT", "NOVA", "RUST", "ECHO", "GHOST", "BISCUIT"]
CAT_BADGES = {                    # stat: (tier thresholds, icon colour)
    "floors": ((10, 50, 100, 500), (0, 200, 255)),
    "sites": ((1, 5, 10, 25), (0, 220, 90)),
    "notes": ((1, 10, 25, 50), (200, 120, 255)),
}
CAT_BADGE_ORDER = ("floors", "sites", "notes")
CAT_PAGES = ("cat", "badges", "sound", "personality", "name")   # DOWN steps through them in the Z view
CAT_PAGE_TIMEOUT = 20.0           # An info page goes back to the cat after this long without a press
CAT_EYE_NERVOUS = (0, 190, 255)
CAT_COLD_TINT = (120, 160, 255)
CAT_MOUSE = (150, 150, 150)
CAT_MOUSE_TAIL = (255, 150, 170)
CAT_STAR = (255, 215, 0)
CAT_TRICK_SECONDS = {"mouse": 4.4, "groom": 3.0, "look": 2.4}
CAT_SNEEZE_SECONDS = 1.2
CAT_TICKER_SPEED = 12.0           # Scrolling text on the info pages, columns per second (never blocks the loop)
CAT_PURR_PATTERN = ((0.04, 0.06),) * 10   # 1 s of soft, quick pulses: nothing like an alarm buzz

CAT_FONT = {                      # 3x5 letters for the info pages
    "A": (".#.", "#.#", "###", "#.#", "#.#"), "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"), "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".##"), "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"), "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"), "L": ("#..", "#..", "#..", "#..", "###"),
    "M": ("#.#", "###", "###", "#.#", "#.#"), "N": ("##.", "#.#", "#.#", "#.#", "#.#"),
    "O": (".#.", "#.#", "#.#", "#.#", ".#."), "P": ("##.", "#.#", "##.", "#..", "#.."),
    "Q": (".#.", "#.#", "#.#", "##.", ".##"), "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."), "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"), "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "W": ("#.#", "#.#", "###", "###", "#.#"), "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."), "Z": ("###", "..#", ".#.", "#..", "###"),
    "0": ("###", "#.#", "#.#", "#.#", "###"), "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("##.", "..#", ".#.", "#..", "###"), "3": ("##.", "..#", ".#.", "..#", "##."),
    "4": ("#.#", "#.#", "###", "..#", "..#"), "5": ("###", "#..", "##.", "..#", "##."),
    "6": (".##", "#..", "###", "#.#", "###"), "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": ("###", "#.#", "###", "#.#", "###"), "9": ("###", "#.#", "###", "..#", "##."),
    " ": ("...", "...", "...", "...", "..."), "-": ("...", "...", "###", "...", "..."),
}
CAT_SPEAKER = ["........",
               "..#.....",
               ".##.....",
               "###.....",
               "###.....",
               ".##.....",
               "..#.....",
               "........"]
CAT_WAVES = ((2, 4), (5, 4), (1, 5), (3, 5), (4, 5), (6, 5), (2, 6), (5, 6))   # (row, col) of the sound waves
CAT_MUTE_X = ((2, 4), (2, 6), (3, 5), (4, 5), (5, 4), (5, 6))


def cat_clean_name(text):
    text = "".join(ch for ch in str(text).upper() if ch in CAT_FONT).strip()
    return " ".join(text.split())[:10]


def cat_draw_glyph(pixels, char, col, row, color):
    for dy, line in enumerate(CAT_FONT.get(char, CAT_FONT[" "])):
        for dx, bit in enumerate(line):
            x, y = col + dx, row + dy
            if bit == "#" and 0 <= x < 8 and 0 <= y < 8:
                pixels[y * 8 + x] = color


def cat_ticker_frame(text, color, offset):
    """Text scrolled `offset` columns to the left, 3x5 letters on rows 1-5. Returns (pixels, finished)."""
    columns = [None] * 8
    for char in text:
        glyph = CAT_FONT.get(char, CAT_FONT[" "])
        for dx in range(3):
            columns.append([glyph[dy][dx] == "#" for dy in range(5)])
        columns.append(None)
    columns.extend([None] * 8)
    pixels = [black] * 64
    for x in range(8):
        i = offset + x
        column = columns[i] if 0 <= i < len(columns) else None
        if column:
            for dy, lit in enumerate(column):
                if lit:
                    pixels[(1 + dy) * 8 + x] = color
    return pixels, offset >= len(columns) - 8


class CatCompanion:
    """Mood from wrist motion, alerts, the gas ratio and the site (cold, dark, dust).
    update() once per loop pass, frame(now) for the cat, view_frame(now) for the Z view with its pages.
    Pure logic: no Sense HAT calls, so it can't block or upset the main loop. Sounds and purrs it wants
    go into self.requests; update_cat() plays them only when nothing more important is going on."""
    SLEEP, IDLE, ALERT, WARY, HISS = "SLEEP", "IDLE", "ALERT", "WARY", "HISS"
    COLD, NERVOUS = "COLD", "NERVOUS"
    CALM = ("IDLE", "SLEEP", "COLD")

    def __init__(self, path=None):
        self.path = path or CAT_FILE
        data = _load_json(self.path)
        self.coat_index = 0
        try:
            self.coat_index = int(data.get("coat", 0)) % len(CAT_COATS)
        except (TypeError, ValueError):
            pass
        personality = data.get("personality", CAT_PERSONALITY)
        self.personality = personality if personality in CAT_PERSONALITIES else "curious"
        self.custom_name = cat_clean_name(data.get("custom_name", "")) or None
        self.name = cat_clean_name(data.get("name", CAT_NAME)) or "PIXEL"
        self.muted = bool(data.get("muted", False))
        stats = data.get("stats") if isinstance(data.get("stats"), dict) else {}
        self._stats_seeded = "notes" in stats
        self.stats = {}
        for key in CAT_BADGE_ORDER:
            try:
                self.stats[key] = max(0, int(stats.get(key, 0)))
            except (TypeError, ValueError):
                self.stats[key] = 0
        self.badges = {key: self._tier(key) for key in CAT_BADGE_ORDER}   # earned before: no fanfare
        self.requests = []
        self.mood = self.IDLE
        self.mood_since = 0.0
        self.ref = None
        self.last_motion = None
        self.alert_until = 0.0
        self._alert_prev = False
        self.gas_level = 0            # 0 calm, 1 wary, 2 hiss (with hysteresis)
        self.gas_ratio = None
        self.happy_until = 0.0
        self._next_blink = 0.0
        self._blink_until = 0.0
        self._ear_until = 0.0
        self._ear_side = "ear_left"
        # site moods
        self.cold = False
        self.dark = False
        self.dusty = False
        self.sneeze_at = None
        self._next_sneeze = 0.0
        # tricks
        self.trick = None             # (kind, started)
        self._next_trick = None
        # mission tail, badges
        self.mission = None           # (seconds left, total seconds) while a check-in run is on
        self._mission_prev = None
        self._next_ok_purr = None
        self._climb = []              # (time, metres) over the last 5 minutes, for floors
        self._notes_seen = None
        self.star_until = 0.0
        # Z view pages
        self.page = "cat"
        self.page_since = 0.0
        self.ticker = None            # (text, colour, started)

    # --- saved settings -----------------------------------------------------
    def _save(self):
        _save_json(self.path, {"coat": self.coat_index, "personality": self.personality, "name": self.name,
                               "custom_name": self.custom_name or "", "muted": self.muted,
                               "stats": dict(self.stats)})

    def traits(self):
        return CAT_PERSONALITIES[self.personality]

    def _tier(self, key):
        return sum(1 for level in CAT_BADGES[key][0] if self.stats[key] >= level)

    def add_stat(self, key, now, amount=1):
        """Count something for the badges (floors, sites, notes). A new tier: stars and a chirp."""
        if key not in self.stats or amount <= 0:
            return False
        self.stats[key] += int(amount)
        tier = self._tier(key)
        new = tier > self.badges[key]
        if new:
            self.badges[key] = tier
            self.star_until = now + 2.5
            self.requests.append(("sound", "chirp"))
        self._save()
        return new

    # --- inputs -----------------------------------------------------------
    def _note_motion(self, now, accel):
        if accel is None:
            if self.last_motion is None:
                self.last_motion = now
            return
        if self.ref is None:
            self.ref, self.last_motion = accel, now
            return
        if math.sqrt(sum((a - b) ** 2 for a, b in zip(accel, self.ref))) > CAT_MOVE_G:
            self.ref, self.last_motion = accel, now

    def _note_gas(self, ratio):
        self.gas_ratio = ratio
        if ratio is None:
            self.gas_level = 0
            return
        level = self.gas_level
        if ratio >= CAT_HISS_RATIO:
            level = 2
        elif level == 2 and ratio < CAT_HISS_RATIO - CAT_GAS_HYSTERESIS:
            level = 1
        if level < 2 and ratio >= CAT_WARY_RATIO:
            level = max(level, 1)
        if level == 1 and ratio < CAT_WARY_RATIO - CAT_GAS_HYSTERESIS:
            level = 0
        self.gas_level = level

    def _note_env(self, now, env):
        temp = env.get("temp_c")
        if isinstance(temp, (int, float)):
            if temp < CAT_COLD_C:
                self.cold = True
            elif temp >= CAT_COLD_C + 1.5:
                self.cold = False
        if "dark" in env:
            self.dark = bool(env["dark"])
        dusty = (self.gas_ratio is not None and self.gas_level == 0 and self.gas_ratio >= CAT_DUSTY_RATIO)
        if dusty and not self.dusty:
            self._next_sneeze = now + random.uniform(1.5, 5.0)
        self.dusty = dusty
        if "mission" in env:
            self.mission = env["mission"]
            running = self.mission is not None
            if running and self._mission_prev is False:
                self.add_stat("sites", now)          # a new check-in run = a new site
            if running and (self._mission_prev is not True or self._next_ok_purr is None):
                self._next_ok_purr = now + CAT_PURR_OK_MINUTES * 60.0
            if not running:
                self._next_ok_purr = None
            self._mission_prev = running
        alt = env.get("alt_m")
        if isinstance(alt, (int, float)):
            self._climb = [(t, a) for t, a in self._climb if now - t <= 300.0] + [(now, float(alt))]
            low = min(a for _, a in self._climb)
            if alt - low >= CAT_FLOOR_METERS:
                self.add_stat("floors", now)
                self._climb = [(now, float(alt))]
        notes = env.get("notes")
        if isinstance(notes, int):
            if self._notes_seen is None:
                if not self._stats_seeded:          # first run: notes taken before the cat could count
                    self._stats_seeded = True
                    self.stats["notes"] = max(self.stats["notes"], notes)
                    self.badges["notes"] = self._tier("notes")
                    self._save()
            elif notes > self._notes_seen:
                self.add_stat("notes", now, notes - self._notes_seen)
            self._notes_seen = notes

    def notify(self, now, seconds=None):
        """A small event (tripwire armed, module plugged in): perk up briefly, wake, and meow."""
        self.alert_until = max(self.alert_until, now + (CAT_PERK_SECONDS if seconds is None else seconds))
        self.last_motion = now
        self.requests.append(("sound", "meow"))

    def poke(self, now):
        """A joystick press in the Z view wakes the cat."""
        self.last_motion = now

    def pet(self, now):
        self.poke(now)
        self.happy_until = now + 2.0
        self.trick = None
        self.requests.append(("sound", "purr"))
        self.requests.append(("purr",))

    def cycle_coat(self, step):
        self.coat_index = (self.coat_index + step) % len(CAT_COATS)
        self._save()
        return CAT_COATS[self.coat_index][0]

    def cycle_personality(self, step):
        i = CAT_PERSONALITY_ORDER.index(self.personality)
        self.personality = CAT_PERSONALITY_ORDER[(i + step) % len(CAT_PERSONALITY_ORDER)]
        self._next_trick = None
        self._save()
        return self.personality

    def names(self):
        return ([self.custom_name] if self.custom_name and self.custom_name not in CAT_NAMES else []) + CAT_NAMES

    def cycle_name(self, step):
        names = self.names()
        i = names.index(self.name) if self.name in names else -1
        self.name = names[(i + step) % len(names)]
        self._save()
        return self.name

    def set_name(self, text):
        name = cat_clean_name(text)
        if not name:
            return None
        self.name = self.custom_name = name
        self._save()
        return name

    def toggle_mute(self):
        self.muted = not self.muted
        self._save()
        if not self.muted:
            self.requests.append(("sound", "mrrp"))   # "I can talk again"
        return self.muted

    def take_requests(self):
        out, self.requests = self.requests, []
        return out

    def update(self, now, accel=None, alert=False, gas_ratio=None, env=None):
        self._note_motion(now, accel)
        self._note_gas(gas_ratio)
        self._note_env(now, env or {})
        if alert:
            self.alert_until = max(self.alert_until, now + CAT_ALERT_SECONDS)
            self.last_motion = now
        elif self._alert_prev:
            self.requests.append(("sound", "mrrp"))   # all clear: a soft trill, never during the alarm
        self._alert_prev = bool(alert)
        traits = self.traits()
        if self.gas_level == 2:
            mood = self.HISS
        elif alert or now < self.alert_until:
            mood = self.ALERT
        elif self.gas_level == 1:
            mood = self.WARY
        elif self.dark and traits["nervous"]:
            mood = self.NERVOUS                       # too jumpy to nap
        elif (self.last_motion is not None
              and now - self.last_motion >= CAT_SLEEP_SECONDS * traits["sleep"]):
            mood = self.SLEEP
        elif self.cold:
            mood = self.COLD
        else:
            mood = self.IDLE
        if mood != self.mood:
            self.mood, self.mood_since = mood, now
            self._next_blink = now + random.uniform(2.0, 5.0)
            self.trick = None
            self._next_trick = None
        # sneezes (dusty air) in the calm-ish moods
        if self.sneezing(now):
            pass
        elif self.dusty and mood in (self.IDLE, self.COLD, self.NERVOUS) and now >= self._next_sneeze:
            self.sneeze_at = now
            self._next_sneeze = now + random.uniform(10.0, 25.0)
            self.requests.append(("sound", "sneeze"))
        # idle tricks
        if mood == self.IDLE:
            if self.trick is not None and now - self.trick[1] >= CAT_TRICK_SECONDS[self.trick[0]]:
                self.trick = None
            if self._next_trick is None:
                self._next_trick = now + random.uniform(*traits["gap"])
            elif (self.trick is None and now >= self._next_trick and now >= self.happy_until
                  and not self.sneezing(now)):
                kinds = [k for k in traits["tricks"] if not (k == "mouse" and self.mission is not None)]
                kind = random.choice(kinds or ["groom"])   # the mouse runs on the tail's row
                self.trick = (kind, now)
                self._next_trick = now + CAT_TRICK_SECONDS[kind] + random.uniform(*traits["gap"])
        # all-OK purr during a check-in run
        if (self._next_ok_purr is not None and CAT_PURR_OK_MINUTES > 0 and now >= self._next_ok_purr):
            if mood in self.CALM and not alert and self.gas_level == 0:
                self.requests.append(("purr",))
            self._next_ok_purr = now + CAT_PURR_OK_MINUTES * 60.0
        return mood

    def sneezing(self, now):
        return self.sneeze_at is not None and 0 <= now - self.sneeze_at < CAT_SNEEZE_SECONDS

    # --- drawing ------------------------------------------------------------
    def frame(self, now):
        _, coat, dark = CAT_COATS[self.coat_index]
        pixels = self._face(now, coat, dark)
        if self.mission is not None:
            self._draw_tail(pixels, now, coat, dark)
        if now < self.star_until:                     # a new badge: gold sparkles in the corners
            on = int(now * 6) % 2
            for i in ((0, 16) if on else (7, 23)):
                pixels[i] = CAT_STAR
        return pixels

    def _draw_tail(self, pixels, now, coat, dark):
        """Bottom row = the tail: full at the start of a check-in run, one pixel left near the deadline."""
        left, total = self.mission
        frac = max(0.0, min(1.0, left / total)) if total > 0 else 0.0
        length = int(math.ceil(8 * frac)) if left > 0 else 0
        scale = 0.35 if self.mood == self.SLEEP else 1.0
        for x in range(8):
            color = black
            if x < length:
                color = coat
                if x == length - 1 and (frac > 0.25 or int(now * 2) % 2):
                    color = dark                      # striped tip; it flicks in the last quarter
            pixels[56 + x] = scale_color(color, scale) if scale != 1.0 else color

    def _face(self, now, coat, dark):
        if self.mood == self.SLEEP:
            if self.cold:
                coat = _cat_tint(coat, CAT_COLD_TINT, 0.25)
            breathe = 0.30 + 0.08 * math.sin(now * 2 * math.pi / 4.0)
            pixels = cat_pixels("sleep", coat, dark, CAT_EYE_IDLE, scale=breathe)
            step = int((now - self.mood_since) / 0.6) % 6          # a "z" drifting along the top row
            if step < 5:
                pixels[3 + step] = scale_color(CAT_ZZZ, 0.6 - 0.1 * step)
            return pixels
        if self.mood == self.HISS:
            amount = 0.0 if self.gas_ratio is None else (self.gas_ratio - CAT_HISS_RATIO) / 0.4
            coat = _cat_tint(coat, red, 0.15 + 0.45 * amount)      # angrier = redder, eyes stay readable
            shake = (-1, 0, 1, 0)[int(now * 12) % 4]
            return cat_pixels("hiss", coat, dark, CAT_EYE_HISS, shift=shake)
        if self.mood == self.WARY:
            return cat_pixels("wary", coat, dark, CAT_EYE_WARY)
        if self.mood == self.ALERT:
            sprite = "alert" if int(now * 2.5) % 4 else "open"      # wide eyes, ears flick now and then
            return cat_pixels(sprite, coat, dark, CAT_EYE_ALERT)
        if self.mood == self.COLD:
            coat = _cat_tint(coat, CAT_COLD_TINT, 0.25)
        if self.sneezing(now):
            phase = now - self.sneeze_at
            if phase < 0.6:
                return cat_pixels("blink", coat, dark, CAT_EYE_IDLE, drop=-1)   # "ah... ah..."
            return cat_pixels("sneeze", coat, dark, CAT_EYE_IDLE, shift=(-1, 1)[int(now * 10) % 2])
        if self.mood == self.NERVOUS:
            shake = (-1, 1)[int(now * 14) % 2] if (now % 3.0) < 0.35 else 0
            return cat_pixels("nervous", coat, dark, CAT_EYE_NERVOUS, shift=shake)
        if self.mood == self.COLD:
            shiver = (-1, 1)[int(now * 16) % 2] if (now % 2.5) < 0.3 else 0
            return cat_pixels("curl", coat, dark, CAT_EYE_IDLE, shift=shiver)
        if now < self.happy_until:
            return cat_pixels("happy", coat, dark, CAT_EYE_IDLE)
        if self.trick is not None and now - self.trick[1] < CAT_TRICK_SECONDS[self.trick[0]]:
            return self._trick_frame(self.trick[0], now - self.trick[1], coat, dark)
        # IDLE: blink every few seconds, twitch an ear now and then
        if now >= self._next_blink:
            if random.random() < 0.3:
                self._ear_until = now + 0.25
                self._ear_side = random.choice(("ear_left", "ear_right"))
            else:
                self._blink_until = now + 0.15
            self._next_blink = now + random.uniform(2.5, 6.0)
        if now < self._blink_until:
            return cat_pixels("blink", coat, dark, CAT_EYE_IDLE)
        if now < self._ear_until:
            return cat_pixels(self._ear_side, coat, dark, CAT_EYE_IDLE)
        return cat_pixels("open", coat, dark, CAT_EYE_IDLE)

    def _trick_frame(self, kind, phase, coat, dark):
        if kind == "groom":                           # licks a paw
            return cat_pixels("groom_a" if int(phase / 0.35) % 2 == 0 else "groom_b", coat, dark, CAT_EYE_IDLE)
        if kind == "look":                            # looks left, then right
            sprite = ("look_left", "look_left", "open", "look_right", "look_right", "open")[min(5, int(phase / 0.4))]
            return cat_pixels(sprite, coat, dark, CAT_EYE_IDLE)
        # mouse: runs right along the bottom row, back again, the cat watches and pounces
        if phase < 1.6:
            mouse_x, facing = int(phase / 0.2), 1
        elif phase < 3.0:
            mouse_x, facing = 7 - int((phase - 1.6) / 0.2), -1
        else:
            mouse_x, facing = None, 0
        if mouse_x is not None:
            sprite = "look_left" if mouse_x < 3 else "look_right" if mouse_x > 4 else "open"
            pixels = cat_pixels(sprite, coat, dark, CAT_EYE_IDLE)
            pixels[56:64] = [black] * 8
            pixels[56 + max(0, min(7, mouse_x))] = CAT_MOUSE
            tail = mouse_x - facing
            if 0 <= tail < 8:
                pixels[56 + tail] = CAT_MOUSE_TAIL
            return pixels
        if phase < 3.4:
            return cat_pixels("alert", coat, dark, CAT_EYE_IDLE, drop=1)     # pounce!
        return cat_pixels("blink", coat, dark, CAT_EYE_IDLE)                 # pleased with itself

    # --- Z view pages ---------------------------------------------------------
    def press(self, direction, now):
        """Z view joystick. DOWN = next page. Cat page: UP pets, LEFT/RIGHT coat. Badges: UP reads them out.
        Speaker: any of UP/LEFT/RIGHT mutes / unmutes. Personality and name: LEFT/RIGHT change, UP reads it."""
        self.poke(now)
        self.ticker = None
        if direction == "down":
            self.page = CAT_PAGES[(CAT_PAGES.index(self.page) + 1) % len(CAT_PAGES)]
            self.page_since = now
            return self.page
        self.page_since = now
        step = 1 if direction == "right" else -1
        if self.page == "cat":
            if direction == "up":
                self.pet(now)
            elif direction in ("left", "right"):
                self.cycle_coat(step)
        elif self.page == "badges":
            if direction == "up":
                text = " ".join("{} {}".format(k.upper(), self.stats[k]) for k in CAT_BADGE_ORDER)
                self.ticker = (text, CAT_STAR, now)
        elif self.page == "sound":
            self.toggle_mute()
        elif self.page == "personality":
            if direction in ("left", "right"):
                self.cycle_personality(step)
            self.ticker = (self.personality.upper(), self.traits()["color"], now)
        elif self.page == "name":
            if direction in ("left", "right"):
                self.cycle_name(step)
            self.ticker = (self.name, CAT_COATS[self.coat_index][1], now)
        return self.page

    def view_frame(self, now):
        if self.page != "cat" and now - self.page_since > CAT_PAGE_TIMEOUT:
            self.page, self.ticker = "cat", None
        if self.ticker is not None:
            text, color, started = self.ticker
            pixels, done = cat_ticker_frame(text, color, int((now - started) * CAT_TICKER_SPEED))
            if not done:
                return pixels
            self.ticker = None
        if self.page == "badges":
            return self._badges_frame()
        if self.page == "sound":
            return self._sound_frame()
        if self.page == "personality":
            pixels = [black] * 64
            color = self.traits()["color"]
            cat_draw_glyph(pixels, self.personality[0].upper(), 2, 1, color)
            for i, key in enumerate(CAT_PERSONALITY_ORDER):
                pixels[56 + 1 + 2 * i] = color if key == self.personality else (30, 30, 30)
            return pixels
        if self.page == "name":
            coat = CAT_COATS[self.coat_index][1]
            pixels = [black] * 64
            cat_draw_glyph(pixels, self.name[0], 2, 1, coat)
            pixels[1], pixels[6] = coat, coat         # two little ears
            return pixels
        return self.frame(now)

    def _badges_frame(self):
        """Three rows of badges: floors (blue), sites (green), notes (purple). Gold = earned tier."""
        pixels = [black] * 64
        for i, key in enumerate(CAT_BADGE_ORDER):
            top = i * 3
            icon = CAT_BADGES[key][1]
            for dy in (0, 1):
                y = top + dy
                if y > 7:
                    continue
                pixels[y * 8] = pixels[y * 8 + 1] = icon
                for tier in range(4):
                    pixels[y * 8 + 3 + tier] = CAT_STAR if tier < self.badges[key] else (30, 30, 30)
        return pixels

    def _sound_frame(self):
        pixels = [black] * 64
        for y, row in enumerate(CAT_SPEAKER):
            for x, bit in enumerate(row):
                if bit == "#":
                    pixels[y * 8 + x] = white
        for y, x in (CAT_MUTE_X if self.muted else CAT_WAVES):
            pixels[y * 8 + x] = red if self.muted else green
        return pixels


cat = None                        # CatCompanion, created at startup
_cat_env = {}
_cat_env_at = -1e9
_cat_light_ok = None              # None = not tried yet, False = no light sensor (Sense HAT v1)
_cat_last_sound = -1e9
_cat_purr_running = False
_cat_purr_stop = threading.Event()


def cat_alert_now(now):
    """True while anything that owns the screen as an alarm or alert is on."""
    return bool(top_safety_alert() is not None
                or (checkin is not None and checkin.headsup_active(now))
                or (tripwire is not None and tripwire.alarm_active)
                or alerting_module_port() is not None)


def cat_quiet_now(now):
    """The cat stays silent and still while any alarm, alert, heads-up or SOS is on."""
    return bool(cat_alert_now(now) or sos_active)


def cat_gas_ratio():
    """Gas/air module ratio once the heater has warmed up and has a baseline, else None.
    With two gas/air boards plugged in, the higher ratio counts."""
    ratios = []
    for port in module_ports():
        snap = port.snapshot()
        if snap["module"] in MQ_MODULES and not snap["warming"] and snap["value"] is not None:
            ratios.append(snap["value"])
    return max(ratios) if ratios else None


def cat_light_level():
    """Sense HAT v2 light sensor ("clear" channel, 0-255), or None on a v1 board."""
    global _cat_light_ok
    if _cat_light_ok is False:
        return None
    try:
        sensor = sense.colour
        if _cat_light_ok is None:
            sensor.gain = 16
            sensor.integration_cycles = 64
            _cat_light_ok = True
        return float(sensor.clear)
    except Exception:
        _cat_light_ok = False
        return None


def cat_note_count():
    count = len(voice.notes) if voice is not None else 0
    try:
        count += sum(1 for name in os.listdir(KEYBOARD_TEXT_DIR)
                     if name.startswith("typed_") and name.endswith(".txt"))
    except OSError:
        pass
    return count


def cat_environment(now):
    """What the cat knows about the site. Sensors every CAT_SENSE_SECONDS, the check-in every pass."""
    global _cat_env, _cat_env_at
    if now - _cat_env_at >= CAT_SENSE_SECONDS:
        _cat_env_at = now
        env = {}
        try:
            env["temp_c"] = get_calibrated_temp()
        except Exception:
            pass
        try:
            pressure = sense.get_pressure()
            if pressure > 0:
                env["alt_m"] = 44330.0 * (1.0 - (pressure / 1013.25) ** 0.1903)
        except Exception:
            pass
        level = cat_light_level()
        torch = bool(torch_overlay or (in_sensor_view and menu_items[current_index][0] == "L"))
        env["dark"] = torch or (level is not None and level < CAT_DARK_LEVEL)
        env["notes"] = cat_note_count()
        _cat_env = env
    else:
        _cat_env = {k: v for k, v in _cat_env.items() if k == "dark"}   # don't recount floors or notes
    env = dict(_cat_env)
    if checkin is not None and checkin.state == CheckInTimer.RUNNING:
        env["mission"] = (checkin.remaining(now), checkin.total)
    else:
        env["mission"] = None
    return env


def update_cat(now=None):
    """Once per loop pass. Never raises: a cat problem must never stop the safety code."""
    if cat is None:
        return
    now = time.time() if now is None else now
    try:
        cat.update(now, last_accel, cat_alert_now(now), cat_gas_ratio(), cat_environment(now))
        for request in cat.take_requests():
            if request[0] == "sound":
                cat_play_sound(request[1], now)
            elif request[0] == "purr":
                cat_purr_haptic(now)
    except Exception as exc:
        log_error("cat: {}".format(exc))


def cat_notify(now=None):
    if cat is not None:
        cat.notify(time.time() if now is None else now)


def draw_cat():
    """Z view: the pixel cat and its info pages."""
    sense.low_light = True
    if cat is None:
        sense.clear()
        return
    sense.set_pixels(cat.view_frame(time.time()))


def cat_view_press(direction, now=None):
    """Z view: DOWN = next page (cat, badges, speaker, personality, name). Cat page: UP pets, LEFT/RIGHT
    change its coat (saved). Any press wakes it."""
    if cat is None:
        return
    now = time.time() if now is None else now
    was_muted = cat.muted
    cat.press(direction, now)
    if cat.muted and not was_muted and audio_out is not None and audio_out.playing("cat"):
        audio_out.stop()
    for request in cat.take_requests():
        if request[0] == "sound":
            cat_play_sound(request[1], now, force=True)
        elif request[0] == "purr":
            cat_purr_haptic(now)


# --- cat sounds: made once as small WAV files, played through the same DAC as the alarm beeps -------
# AudioOut plays one sound at a time and an alarm beep stops whatever is playing, so a meow can never
# hold up or cover an alarm. The cat also only starts a sound when nothing else is playing.
def _cat_sound_samples(kind, rate=16000):
    amp = 32767 * max(0.0, min(1.0, CAT_SOUND_VOLUME))
    rng = random.Random(7)
    out = array.array("h")

    def voice_part(seconds, f_start, f_peak, f_end, wobble=0.0, wobble_hz=0.0, gain=1.0):
        n = int(seconds * rate)
        phase = 0.0
        for i in range(n):
            x = i / float(n)
            f = (f_start + (f_peak - f_start) * (x / 0.4)) if x < 0.4 else (f_peak + (f_end - f_peak) * ((x - 0.4) / 0.6))
            phase += 2 * math.pi * f / rate
            env = min(1.0, i / (0.03 * rate)) * min(1.0, (n - i) / (0.08 * rate))
            if wobble:
                env *= 1.0 - wobble * (0.5 + 0.5 * math.sin(2 * math.pi * wobble_hz * i / rate))
            s = math.sin(phase) + 0.45 * math.sin(2 * phase) + 0.2 * math.sin(3 * phase)
            out.append(int(amp * gain * env * s / 1.65))

    def noise(seconds, gain=1.0, smooth=0.0, pulse_hz=0.0):
        n = int(seconds * rate)
        level = 0.0
        for i in range(n):
            level = smooth * level + (1.0 - smooth) * rng.uniform(-1.0, 1.0)
            env = min(1.0, i / (0.01 * rate)) * min(1.0, (n - i) / (0.05 * rate))
            if pulse_hz:
                env *= max(0.0, math.sin(math.pi * ((i * pulse_hz / rate) % 1.0))) ** 2
            out.append(int(amp * gain * env * max(-1.0, min(1.0, level * (3.0 if smooth else 1.0)))))

    if kind == "meow":
        voice_part(0.55, 520, 880, 480)
    elif kind == "mrrp":
        voice_part(0.28, 480, 700, 640, wobble=0.7, wobble_hz=28)
    elif kind == "chirp":
        voice_part(0.12, 700, 1300, 1300)
        out.extend([0] * int(0.06 * rate))
        voice_part(0.14, 800, 1500, 1400)
    elif kind == "purr":
        for breath in range(2):                     # in, out
            noise(0.6, gain=0.9 if breath == 0 else 0.7, smooth=0.92, pulse_hz=26)
            out.extend([0] * int(0.08 * rate))
    elif kind == "sneeze":
        voice_part(0.22, 380, 520, 560, gain=0.6)
        out.extend([0] * int(0.05 * rate))
        noise(0.18, gain=0.8)
    return out


def cat_sound_file(kind):
    path = os.path.join(VOICE_DIR, ".cat_{}.wav".format(kind))
    if not os.path.exists(path):
        os.makedirs(VOICE_DIR, exist_ok=True)
        write_wav(path, 16000, _cat_sound_samples(kind))
    return path


def cat_play_sound(kind, now=None, force=False):
    """Play a cat sound if it is allowed right now. force skips the gap (a press in the Z view)."""
    global _cat_last_sound
    now = time.time() if now is None else now
    if not (CAT_SOUNDS and cat is not None and not cat.muted):
        return False
    if audio_out is None or not audio_out.available or audio_out.playing():
        return False                                # an alarm beep or a voice note is playing
    if voice is not None and voice.busy():
        return False
    if cat_quiet_now(now):
        return False
    if not force and kind != "purr" and now - _cat_last_sound < CAT_SOUND_GAP_SECONDS:
        return False
    try:
        path = cat_sound_file(kind)
    except Exception as exc:
        log_error("cat sound: {}".format(exc))
        return False
    _cat_last_sound = now
    return audio_out.play_file(path, kind="cat")


def cat_purr_yield():
    """Called by alert_pattern when the motor is busy: stop a purr so the alarm buzz gets the motor."""
    if _cat_purr_running:
        _cat_purr_stop.set()
        return True
    return False


def cat_purr_haptic(now=None):
    """Soft purr on the vibration motor (never the buzzer) = all OK. Never over an alarm."""
    global _cat_purr_running
    now = time.time() if now is None else now
    device = haptic_output
    if not CAT_PURR_HAPTIC or device is None or cat_quiet_now(now):
        return False
    if not alert_lock.acquire(False):
        return False                                # an alarm pattern is using the motor
    _cat_purr_stop.clear()
    _cat_purr_running = True

    def runner():
        global _cat_purr_running
        try:
            for on_s, off_s in CAT_PURR_PATTERN:
                if _cat_purr_stop.is_set():
                    break
                device.on()
                time.sleep(on_s)
                device.off()
                if _cat_purr_stop.wait(off_s):
                    break
        finally:
            try:
                device.off()
            finally:
                _cat_purr_running = False
                alert_lock.release()

    threading.Thread(target=runner, daemon=True).start()
    return True


def cat_cli(argv):
    """--cat-name NAME / --cat-personality lazy|curious|brave: save it for the cat, then exit."""
    c = CatCompanion()
    if argv[1] == "--cat-name":
        name = c.set_name(" ".join(argv[2:])) if len(argv) > 2 else None
        print("cat name: {}".format(name) if name else "usage: --cat-name NAME (letters, digits, spaces)")
        return 0 if name else 2
    if len(argv) < 3 or argv[2].lower() not in CAT_PERSONALITIES:
        print("usage: --cat-personality " + "|".join(CAT_PERSONALITY_ORDER))
        return 2
    c.personality = argv[2].lower()
    c._save()
    print("cat personality: {}".format(c.personality))
    return 0


# =============================================================================
# MOULD WARNING, AUTO-ROTATE, WRIST GESTURES (logic in urbex_env_motion.py, next to this file)
# Missing file = these features are off and everything else runs as before.
# =============================================================================
try:
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import urbex_env_motion as envmotion
except Exception as _exc:
    envmotion = None
    log_error("urbex_env_motion.py not loaded: {}".format(_exc))
extras = None                     # envmotion.Extras, created at startup


def update_extras(now=None):
    if extras is not None:
        extras.update(now)            # catches its own errors


def remap_stick(events):
    """Joystick directions follow the auto-rotated picture."""
    return extras.remap(events) if extras is not None else events


# =============================================================================
# SECOND SCREEN: 16x2 I2C character LCD (logic in urbex_lcd.py, next to this file)
# Menu names, readings in words, status icons and alarm text. No GPIO pins: it sits on the I2C bus.
# Missing file or no LCD = the program runs exactly as before.
# =============================================================================
try:
    import urbex_lcd
except Exception as _exc:
    urbex_lcd = None
    log_error("urbex_lcd.py not loaded: {}".format(_exc))
second_screen = None              # urbex_lcd.SecondScreen, created at startup


def update_second_screen(now=None):
    if second_screen is not None:
        second_screen.update(now)     # catches its own errors; the LCD is written from its own thread


BOOT_FRAMES = [                   # (sprite or None for dark, seconds, brightness)
    (None, 0.15, 1.0),
    ("blink", 0.12, 0.3), ("blink", 0.12, 0.6), ("blink", 0.30, 1.0),
    ("open", 0.50, 1.0),
    ("ear_left", 0.15, 1.0), ("open", 0.12, 1.0), ("ear_right", 0.15, 1.0), ("open", 0.30, 1.0),
    ("blink", 0.12, 1.0), ("open", 0.25, 1.0), ("blink", 0.12, 1.0), ("open", 0.50, 1.0),
]


def boot_animation_allowed(now=None):
    """Skip the logo if a saved check-in deadline is already due or inside its heads-up window,
    so a reboot mid-trip goes straight to the countdown."""
    if not (CAT_ENABLED and BOOT_ANIMATION):
        return False
    now = time.time() if now is None else now
    deadline = _load_json(CHECKIN_FILE).get("deadline")
    if isinstance(deadline, (int, float)) and deadline - now <= max(60, CHECKIN_HEADSUP_MINUTES * 60):
        return False
    return True


def play_boot_animation():
    """Cat logo at start-up: fades in with eyes shut, opens them, twitches each ear, blinks twice.
    About 3 s. Presses made meanwhile are thrown away. Never raises."""
    if not boot_animation_allowed():
        return False
    try:
        coat_index = 0
        try:
            coat_index = int(_load_json(CAT_FILE).get("coat", 0)) % len(CAT_COATS)
        except (TypeError, ValueError):
            pass
        _, coat, dark = CAT_COATS[coat_index]
        speed = max(0.1, BOOT_ANIMATION_SPEED)
        sense.low_light = True
        for sprite, seconds, scale in BOOT_FRAMES:
            if sprite is None:
                sense.clear()
            else:
                sense.set_pixels(cat_pixels(sprite, coat, dark, CAT_EYE_IDLE, scale=scale))
            time.sleep(seconds / speed)
        sense.clear()
        sense.stick.get_events()      # a press during the logo doesn't count as a menu press
        return True
    except Exception as exc:
        log_error("boot animation: {}".format(exc))
        try:
            sense.clear()
        except Exception:
            pass
        return False


# --- Navigation (menu B): trail back out, silent compass, node finder. Logic lives in urbex_nav.py ---
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import urbex_nav
STATE_BEACON = urbex_nav.STATE_BEACON
nav = urbex_nav.Navigator(os.path.join(DATA_DIR, "nav.json"), log=log_error)


def update_nav():
    try:
        nav.update(time.time(), step_count, last_accel, get_tilt_compensated_heading)
    except Exception as exc:          # navigation must never hold up the safety code
        log_error("nav: {}".format(exc))


def draw_nav():
    now = time.time()
    banner = nav.banner_letter(now)
    if banner is not None:
        sense.show_letter(banner[0], text_colour=banner[1], back_colour=black)
        return
    try:
        heading = get_tilt_compensated_heading()
    except Exception:
        heading = None
    sense.set_pixels(nav.frame(now, heading))


# --- SITE JOURNAL + SITE REPORT (menu letter "J"): logic lives in site_journal.py next to this file.
# Pick a site at trip start; everything written while the trip runs is filed under it by time, and
# ending the trip writes an offline HTML report to ~/urbex_data/reports/. Missing file = no J view.
SITE_JOURNAL_ENABLED = True
try:
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import site_journal
except Exception as _exc:
    site_journal = None
    log_error("site journal unavailable: {}".format(_exc))
journal = None                    # site_journal.SiteJournal, created at startup
journal_view = None


def init_site_journal():
    global journal, journal_view
    if not SITE_JOURNAL_ENABLED or site_journal is None:
        return False
    journal = site_journal.SiteJournal(DATA_DIR)
    job = site_journal.ReportJob(DATA_DIR, journal, PROGRAM_VERSION, on_error=log_error)
    journal_view = site_journal.JournalView(journal, sense, job, DATA_DIR)
    return True


def draw_journal():
    if journal_view is None:
        sense.show_letter("J", text_colour=red, back_colour=black)   # red J = site_journal.py missing
        return
    journal_view.draw(time.time())


def journal_view_press(direction):
    if journal_view is not None:
        journal_view.press(direction, time.time())


menu_items = [
    ("K", white, draw_time_tools),
    ("T", red, draw_temp),
    ("H", green, draw_humidity),
    ("E", yellow, draw_elevation),
    ("L", cyan, draw_flashlight),
    ("Q", orange, draw_color_test),
    ("C", magenta, draw_compass),
    ("V", cyan, draw_camera),
    ("W", blue, draw_pedometer),
    ("D", cyan, draw_digital_level),
    ("P", green, draw_waypoint),
    ("X", yellow, draw_breadcrumb),
    ("B", deep_sky_blue, draw_nav),
    ("M", magenta, draw_safety_marker),
    ("J", sky_blue, draw_journal),
    ("R", red, draw_tripwire),
    ("S", coral, draw_module),
    ("2", coral, draw_module2),       # module port 2 (dropped below when MODULE_PORT2_ENABLED is False)
    ("Y", orchid, draw_keyboard),
    ("N", gold, draw_voice),
    ("Z", pink, draw_cat),
    ("A", red, draw_safety_alert),
    ("I", lime, draw_checkin),
    ("F", orange, draw_mandown),
    ("G", yellow, draw_game_screen),
]
if not MODULE_PORT_ENABLED:          # interchangeable modules removed for now: no S or 2 view
    menu_items = [item for item in menu_items if item[0] not in ("S", "2")]
elif not MODULE_PORT2_ENABLED:
    menu_items = [item for item in menu_items if item[0] != "2"]

GAME_MENU_ITEMS = [
    ("S", green, "Snake"),
    ("M", yellow, "Marble Maze"),
    ("C", cyan, "Chess"),
    ("P", white, "Pong"),
    ("T", magenta, "Tetris"),
    ("O", orange, "Breakout"),
    ("N", red, "Minesweeper"),
    ("X", cyan, "Tic-Tac-Toe"),
    ("I", blue, "Simon Says"),
    ("F", yellow, "Flappy Bird"),
    ("2", green, "2048"),
    ("B", red, "Back"),
]

current_index = 0
in_sensor_view = True
middle_press_time = None


def update_menu_letter():
    sense.low_light = True
    if in_time_menu:
        char, color, _ = TIME_TOOL_ITEMS[time_tool_index]
    elif in_games_menu:
        char, color, _ = GAME_MENU_ITEMS[game_menu_index]
    else:
        char, color, _ = menu_items[current_index]
    sense.show_letter(char, text_colour=color, back_colour=black)


_instance_lock = None


def claim_single_instance():
    """Only one copy may drive the Sense HAT. With auto boot on, a copy started by hand
    would fight the one already running, so it says how to stop that one and quits."""
    global _instance_lock
    import fcntl
    os.makedirs(DATA_DIR, exist_ok=True)
    _instance_lock = open(os.path.join(DATA_DIR, ".running.lock"), "w")
    try:
        fcntl.flock(_instance_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("The wrist computer is already running (probably started at power on).")
        print("Stop it first with:  sudo systemctl stop urbex-wrist")
        return False
    return True


def module_id_tool(argv):
    """--write-id <name> / --read-id [--port 2]: program or check an adapter's ID EEPROM, then exit.
    --port picks which port the adapter is plugged into (default 1)."""
    argv = list(argv)
    number = 1
    if "--port" in argv:
        at = argv.index("--port")
        try:
            number = int(argv[at + 1])
        except (IndexError, ValueError):
            number = 0
        del argv[at:at + 2]
        if number not in (1, 2):
            print("--port takes 1 or 2")
            return 2
    eeprom = module_port_eeprom(number)
    if argv[1] == "--read-id":
        name = eeprom.read_name()
        print("no EEPROM at 0x{:02X}".format(eeprom.address) if name is None
              else "blank or unreadable" if name == "" else name)
        return 0
    if len(argv) < 3 or argv[2] not in MODULE_TYPES:
        print("usage: --write-id <name>, where name is one of: " + ", ".join(MODULE_TYPES))
        return 2
    if eeprom.read_name() is None:
        print("no EEPROM answered at 0x{:02X}: check the adapter is plugged in (and its A0 goes to port pin 4)".format(eeprom.address))
        return 1
    eeprom.write_name(argv[2])
    ok = eeprom.read_name() == argv[2]
    print("wrote {}: {}".format(argv[2], "verified" if ok else "VERIFY FAILED (is WP tied to GND?)"))
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] in ("--write-id", "--read-id"):
        if not MODULE_PORT_ENABLED:
            print("sensor modules are switched off (MODULE_PORT_ENABLED = False)")
            sys.exit(2)
        sense.clear()
        sys.exit(module_id_tool(sys.argv))
    if len(sys.argv) > 1 and sys.argv[1] in ("--cat-name", "--cat-personality"):
        sys.exit(cat_cli(sys.argv))
    if len(sys.argv) > 1 and sys.argv[1] == "--report":    # site reports, e.g. on the Pi's desktop
        if site_journal is None:
            print("site_journal.py is missing: copy it next to this program")
            sys.exit(1)
        sys.exit(site_journal.main(sys.argv[2:], DATA_DIR, PROGRAM_VERSION))
    print("Urbex Wrist Computer {} starting...".format(PROGRAM_VERSION))
    if not claim_single_instance():
        sys.exit(3)
    init_logger()
    init_alert_outputs()
    load_mag_calibration()
    play_boot_animation()             # v10.6 cat logo (skipped if a check-in is due)
    for _ in range(3):  # Give the elevation log a baseline from the first second
        _p = sense.get_pressure()
        if _p > 0:
            baseline_pressure = _p
            break
        time.sleep(0.1)
    tripwire = TripwireLink()
    if not tripwire.start():
        log_error("tripwire radio unavailable: {}".format(tripwire.error))
    if MODULE_PORT_ENABLED:           # off for now: module_port and module_port2 stay None
        module_port = ModulePort()
        if not module_port.start():
            log_error("module port unavailable: {}".format(module_port.error))
    if MODULE_PORT_ENABLED and MODULE_PORT2_ENABLED:
        module_port2 = ModulePort(2)
        if not module_port2.start():
            log_error("module port 2 unavailable: {}".format(module_port2.error))
    module_started_at = time.time()  # hot-swap view switching starts MODULE_SWAP_GRACE_SECONDS from here
    checkin = CheckInTimer()
    mandown = ManDownMonitor()
    audio_out = AudioOut()
    voice = VoiceNotes(tripwire)
    if not voice.start():
        log_error("voice notes: {}".format(voice.error))
    if MANDOWN_START_ARMED or (MANDOWN_ARM_WITH_CHECKIN and checkin.state == CheckInTimer.RUNNING):
        mandown.arm(time.time())
    if CAT_ENABLED:
        cat = CatCompanion()
    if envmotion is not None:
        extras = envmotion.Extras(globals())
    init_site_journal()
    if urbex_lcd is not None:
        second_screen = urbex_lcd.SecondScreen(globals())
    overlay_prev = False
    # Auto boot (urbex-wrist.service): "systemctl stop" and a normal Pi shutdown send SIGTERM.
    # Treat it like Ctrl+C so the same clean exit runs (keyboard text saved, camera, radio and LCD closed).
    import signal

    def _stop_on_sigterm(signum, frame):
        signal.signal(signal.SIGTERM, signal.SIG_DFL)    # a second SIGTERM ends it at once
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _stop_on_sigterm)

    try:
        while True:
            try:
                update_wrist_motion()
                update_breadcrumb_log()
                update_safety()
                process_safety_events()
                process_tripwire_events()
                process_module_events()
                voice.update(time.time())
                update_cat()                    # v10.6: after the safety updates, so it sees this pass's alerts
                update_nav()                    # after the safety updates; errors are logged, never raised
                update_extras()                 # mould / auto-rotate / gestures: after the safety updates too

                for event in remap_stick(sense.stick.get_events()):
                    last_interaction_time = time.time()

                    # v10.4: a man-down or check-in alert takes the first press (any direction):
                    # it checks you in, cancels the pre-alarm or silences the alarm, and does nothing else.
                    if top_safety_alert() is not None:
                        if event.action == ACTION_PRESSED:
                            safety_press(time.time())
                        if event.direction == "middle" and event.action == ACTION_RELEASED:
                            middle_press_time = None
                        continue
                    if event.action == ACTION_PRESSED:
                        mandown.note_activity(time.time())     # a press = you're awake

                    # An active tripwire alarm: the first joystick press silences it
                    # and is consumed so it cannot trigger anything else.
                    if tripwire.alarm_active:
                        if event.action == ACTION_PRESSED:
                            tripwire.acknowledge()
                        if event.direction == "middle" and event.action == ACTION_RELEASED:
                            middle_press_time = None  # never let a swallowed release arm the 3 s shutdown
                        continue

                    # A sensor-module alert: the first press silences it (same rule as the tripwire).
                    if alerting_module_port() is not None:
                        if event.action == ACTION_PRESSED:
                            for port in module_ports():
                                port.acknowledge()
                        if event.direction == "middle" and event.action == ACTION_RELEASED:
                            middle_press_time = None
                        continue

                    if screen_asleep:
                        if event.action == ACTION_PRESSED:
                            screen_asleep = False
                            if not in_sensor_view:
                                update_menu_letter()
                        continue

                    # v10.5 voice notes: hold UP in the N view to record, let go to save.
                    if (in_sensor_view and active_game is None and menu_items[current_index][0] == "N"
                            and event.direction == "up" and event.action in (ACTION_PRESSED, ACTION_RELEASED)):
                        voice_view_up(event.action == ACTION_PRESSED)
                        continue

                    if event.direction == "middle":
                        if event.action == ACTION_PRESSED:
                            middle_press_time = time.time()
                        elif event.action == ACTION_RELEASED and middle_press_time is not None:
                            hold_duration = time.time() - middle_press_time
                            middle_press_time = None
                            if hold_duration < 2.5:
                                if in_sensor_view and menu_items[current_index][0] == "Y" and active_game is None:
                                    keyboard_press(hold_duration)
                                elif in_sensor_view and active_game in GAME_CENTRE_HANDLERS:
                                    GAME_CENTRE_HANDLERS[active_game](hold_duration)
                                elif in_sensor_view:
                                    if menu_items[current_index][0] == "V":
                                        shutdown_camera()
                                    if active_game is not None:
                                        active_game = None
                                    in_sensor_view = False
                                elif in_time_menu:
                                    if TIME_TOOL_ITEMS[time_tool_index][0] == "B":
                                        in_time_menu = False
                                    else:
                                        in_sensor_view = True
                                elif in_games_menu:
                                    selected_game = GAME_MENU_ITEMS[game_menu_index][0]
                                    if selected_game == "B":
                                        in_games_menu = False
                                    else:
                                        active_game = GAME_BY_LETTER[selected_game]
                                        GAME_STARTERS[active_game]()
                                        in_sensor_view = True
                                elif menu_items[current_index][0] == "K":
                                    in_time_menu = True
                                    time_tool_index = 0
                                elif menu_items[current_index][0] == "G":
                                    in_games_menu = True
                                    game_menu_index = 0
                                else:
                                    in_sensor_view = True

                                if in_sensor_view:
                                    if menu_items[current_index][0] == "E":
                                        baseline_pressure = None
                                    sense.low_light = True
                                else:
                                    update_menu_letter()
                            elif (2.5 <= hold_duration < 3.0 and in_sensor_view
                                  and (active_game in GAME_CENTRE_HANDLERS
                                       or (menu_items[current_index][0] == "Y" and active_game is None))):
                                if menu_items[current_index][0] == "Y" and keyboard_save():
                                    sense.set_pixels([green] * 64)      # saved: brief green flash
                                    time.sleep(0.3)
                                active_game = None
                                in_sensor_view = False
                                update_menu_letter()

                    elif event.action == ACTION_PRESSED:
                        active_mode = menu_items[current_index][0]

                        if in_sensor_view and active_mode == "K":
                            if time_tool_index == 1:  # Stopwatch
                                if event.direction == "up":
                                    if sw_running:
                                        sw_accumulated += time.time() - sw_start_time
                                        sw_running = False
                                    else:
                                        sw_start_time = time.time()
                                        sw_running = True
                                elif event.direction == "down":
                                    sw_running = False
                                    sw_accumulated = 0.0

                            elif time_tool_index == 2:  # Countdown timer
                                if event.direction == "up":
                                    if timer_running:
                                        timer_remaining_seconds = int(math.ceil(get_timer_remaining()))
                                        timer_running = False
                                    elif timer_remaining_seconds > 0:
                                        timer_start_time = time.time()
                                        timer_running = True
                                        timer_finished = False
                                elif event.direction == "down":
                                    timer_running = False
                                    timer_remaining_seconds = timer_preset_seconds
                                    timer_finished = False
                                elif event.direction == "right" and not timer_running:
                                    timer_preset_seconds = min(99 * 60, timer_preset_seconds + 60)
                                    timer_remaining_seconds = timer_preset_seconds
                                    timer_finished = False
                                elif event.direction == "left" and not timer_running:
                                    timer_preset_seconds = max(60, timer_preset_seconds - 60)
                                    timer_remaining_seconds = timer_preset_seconds
                                    timer_finished = False

                            elif time_tool_index == 3:  # Interval timer
                                if event.direction == "up":
                                    if interval_running:
                                        interval_remaining_seconds = int(math.ceil(get_interval_remaining()))
                                        interval_running = False
                                    else:
                                        interval_start_time = time.time()
                                        interval_running = True
                                elif event.direction == "down":
                                    interval_running = False
                                    interval_phase = "WORK"
                                    interval_remaining_seconds = interval_work_minutes * 60
                                elif event.direction == "right" and not interval_running:
                                    interval_work_minutes = min(99, interval_work_minutes + 1)
                                    if interval_phase == "WORK":
                                        interval_remaining_seconds = interval_work_minutes * 60
                                elif event.direction == "left" and not interval_running:
                                    interval_work_minutes = max(1, interval_work_minutes - 1)
                                    if interval_phase == "WORK":
                                        interval_remaining_seconds = interval_work_minutes * 60

                        elif in_sensor_view and active_mode == "G" and active_game == "snake":
                            if snake_game_over:
                                if event.direction == "up":
                                    start_snake()
                            else:
                                requested = {
                                    "up": (0, -1), "down": (0, 1),
                                    "left": (-1, 0), "right": (1, 0),
                                }.get(event.direction)
                                if requested and requested != (-snake_direction[0], -snake_direction[1]):
                                    snake_next_direction = requested

                        elif in_sensor_view and active_mode == "G" and active_game == "marble":
                            if marble_won and event.direction == "up":
                                if marble_level + 1 < MARBLE_LEVEL_COUNT:
                                    start_marble_maze(marble_level + 1)
                                else:
                                    start_marble_maze(0)

                        elif in_sensor_view and active_mode == "G" and active_game == "chess":
                            if not chess_over:
                                dxdy = {"up": (0,-1), "down": (0,1), "left": (-1,0), "right": (1,0)}.get(event.direction)
                                if dxdy:
                                    chess_cursor[0] = max(0, min(7, chess_cursor[0] + dxdy[0]))
                                    chess_cursor[1] = max(0, min(7, chess_cursor[1] + dxdy[1]))

                        elif (in_sensor_view and active_mode == "G"
                              and active_game in GAME_PRESS_HANDLERS):
                            GAME_PRESS_HANDLERS[active_game](event.direction)

                        elif in_sensor_view and active_mode == "V":
                            if event.direction == "up":
                                capture_camera_photo()
                            elif event.direction == "right":
                                toggle_camera_video()
                            elif event.direction == "down" and camera_recording:
                                stop_camera_recording()

                        elif in_sensor_view and active_mode == "L":
                            if event.direction in ("up", "right"):
                                flashlight_index = (flashlight_index + 1) % len(flashlight_modes)
                            elif event.direction in ("down", "left"):
                                flashlight_index = (flashlight_index - 1) % len(flashlight_modes)

                        elif in_sensor_view and active_mode == "Q":
                            steps_view = COLOR_TEST_MODES[color_test_mode_index] == "steps"
                            if event.direction == "right":
                                color_test_mode_index = (color_test_mode_index + 1) % len(COLOR_TEST_MODES)
                                color_test_sweep_start = time.time()
                            elif steps_view:
                                if event.direction == "up":
                                    color_test_speed_index = min(color_test_speed_index + 1,
                                                                 len(COLOR_TEST_STEP_SPEEDS) - 1)
                                elif event.direction == "down":
                                    color_test_speed_index = max(color_test_speed_index - 1, 0)
                                color_test_sweep_start = time.time()      # up/down/left restart the pass
                            elif event.direction == "up":
                                color_test_hue_index = (color_test_hue_index + 1) % len(COLOR_TEST_HUES)
                                color_test_sweep_start = time.time()
                            elif event.direction == "down":
                                color_test_hue_index = (color_test_hue_index - 1) % len(COLOR_TEST_HUES)
                                color_test_sweep_start = time.time()
                            elif event.direction == "left":
                                # Scroll the current colour's name once (blocks briefly), then carry on
                                sense.show_message(COLOR_TEST_HUES[color_test_hue_index][0],
                                                   scroll_speed=0.04, text_colour=white, back_colour=black)
                                sense.stick.get_events()      # discard presses made while scrolling
                                color_test_sweep_start = time.time()

                        elif in_sensor_view and active_mode == "W" and event.direction == "down":
                            step_count = 0

                        elif in_sensor_view and active_mode == "P":
                            if event.direction == "up":
                                waypoint_heading = get_tilt_compensated_heading()
                            elif event.direction == "down":
                                waypoint_heading = None

                        elif in_sensor_view and active_mode == "X":
                            if event.direction == "up":
                                breadcrumb_recording = not breadcrumb_recording
                                last_breadcrumb_time = 0.0
                            elif event.direction == "down":
                                breadcrumb_recording = False

                        elif in_sensor_view and active_mode == "M":
                            if event.direction == "up":
                                write_exploration_marker("POINT_OF_INTEREST")
                            elif event.direction == "right":
                                write_exploration_marker("CAUTION")
                            elif event.direction == "left":
                                write_exploration_marker("DISCOVERY")
                            elif event.direction == "down":
                                write_exploration_marker("GENERAL_NOTE")

                        elif in_sensor_view and active_mode == "R":
                            # Tripwire remote: UP arm, DOWN disarm, LEFT silence alarm, RIGHT identify
                            if event.direction == "up":
                                tripwire.arm()
                            elif event.direction == "down":
                                tripwire.disarm()
                            elif event.direction == "left":
                                tripwire.acknowledge()
                            elif event.direction == "right":
                                tripwire.identify()

                        elif in_sensor_view and active_mode == "S":
                            module_view_press(event.direction)

                        elif in_sensor_view and active_mode == "2":
                            module_view_press(event.direction, module_port2)

                        elif in_sensor_view and active_mode == "I":
                            checkin_view_press(event.direction)

                        elif in_sensor_view and active_mode == "F":
                            mandown_view_press(event.direction)

                        elif in_sensor_view and active_mode == "Y":
                            keyboard_move(event.direction)

                        elif in_sensor_view and active_mode == "N":
                            voice_view_press(event.direction)

                        elif in_sensor_view and active_mode == "Z":
                            cat_view_press(event.direction)

                        elif in_sensor_view and active_mode == "B":
                            nav.press(event.direction)


                        elif in_sensor_view and active_mode == "J":
                            journal_view_press(event.direction)

                        elif in_sensor_view and active_mode == "C" and event.direction == "up":
                            calibrate_magnetometer()

                        elif not in_sensor_view:
                            if in_time_menu:
                                if event.direction in ("right", "down"):
                                    time_tool_index = (time_tool_index + 1) % len(TIME_TOOL_ITEMS)
                                    update_menu_letter()
                                elif event.direction in ("left", "up"):
                                    time_tool_index = (time_tool_index - 1) % len(TIME_TOOL_ITEMS)
                                    update_menu_letter()
                            elif in_games_menu:
                                if event.direction in ("right", "down"):
                                    game_menu_index = (game_menu_index + 1) % len(GAME_MENU_ITEMS)
                                    update_menu_letter()
                                elif event.direction in ("left", "up"):
                                    game_menu_index = (game_menu_index - 1) % len(GAME_MENU_ITEMS)
                                    update_menu_letter()
                            else:
                                if event.direction in ("right", "down"):
                                    current_index = (current_index + 1) % len(menu_items)
                                    update_menu_letter()
                                elif event.direction in ("left", "up"):
                                    current_index = (current_index - 1) % len(menu_items)
                                    update_menu_letter()

                if middle_press_time is not None and (time.time() - middle_press_time) >= 3.0:
                    safe_shutdown()
                    break

                # Overlays (alarm > SOS > torch) take over the screen in any menu.
                overlay_now = bool(tripwire.alarm_active or alerting_module_port() is not None
                                   or safety_overlay_active(time.time())
                                   or sos_active or torch_overlay)
                is_flashlight = ((in_sensor_view and menu_items[current_index][0] in ("L", "Q")) or overlay_now
                                 or voice.busy()    # v10.5: stay awake while a note records or saves
                                 or (CAT_VIEW_KEEPS_SCREEN_ON and in_sensor_view and active_game is None
                                     and menu_items[current_index][0] == "Z")    # v10.6: the cat view stays lit
                                 or (in_sensor_view and active_game is None
                                     and menu_items[current_index][0] == "B" and nav.keeps_screen_on()))
                if (not is_flashlight and not screen_asleep
                        and (time.time() - last_interaction_time) > AUTO_SLEEP_SECONDS):
                    screen_asleep = True
                    sense.clear()

                if overlay_now:
                    draw_overlay()
                else:
                    if overlay_prev:
                        sense.low_light = True
                        if not in_sensor_view:
                            update_menu_letter()
                    if in_sensor_view and not screen_asleep:
                        if active_game is not None:
                            draw_game_screen()
                        else:
                            menu_items[current_index][2]()
                overlay_prev = overlay_now

                update_second_screen()          # v10.6 LCD: after the screen is drawn, so it sees this pass's view
                log_sensor_data()
                time.sleep(0.05)

            except Exception as exc:  # keep the wrist computer alive on I2C/SPI glitches
                log_error("main loop: {}".format(exc))
                time.sleep(0.25)
    except KeyboardInterrupt:
        shutdown_camera()
        keyboard_save()
        keyboard_close()
        if voice is not None:
            voice.stop()
        if audio_out is not None:
            audio_out.stop()
        tripwire.stop()
        for port in module_ports():
            port.stop()
        if second_screen is not None:
            second_screen.stop()
        sense.clear()

