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

# =============================================================================
# HARDWARE / TUNING CONFIGURATION  (BCM GPIO numbers; None disables a feature)
# Treat GPIO 2/3 (I2C) and 23/24 as used by the Sense HAT; SPI0 is used by the radio.
# =============================================================================
TOUCH_PIN = 17          # TTP223B I/O pin. VCC -> 3V3, GND -> GND.
HAPTIC_PIN = None       # Optional vibration motor, through a transistor/MOSFET + flyback diode
BUZZER_PIN = None       # Optional active buzzer, through a transistor
RADIO_ENABLED = True
RADIO_CE_PIN = 25       # nRF24L01 CE. CSN is SPI0 CE0 (GPIO8); SCK 11, MOSI 10, MISO 9
RADIO_CSN = 0           # 0 = /dev/spidev0.0
RADIO_CHANNEL = 108     # 2.508 GHz, above most Wi-Fi channels. Must match the ESP32 node.
RADIO_ADDRESS = b"URBX1"
TRIPWIRE_NETWORK_KEY = 0x5A       # Mixed into the packet CRC. NOT encryption.
TRIPWIRE_LINK_TIMEOUT = 15.0      # Seconds of silence before LINK_LOST
TRIPWIRE_LOW_BATT_MV = 3500       # Node battery warning level (single LiPo cell)
TEMP_CAL_FACTOR = 1.9             # CPU-heat correction. Astro Pi's usual value is 5.466; tune against a reference.
MAG_DECLINATION_DEG = 0.0         # Add your local magnetic declination (east positive)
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
    global step_count, last_step_time, screen_asleep, last_interaction_time, last_az_value

    accel = sense.get_accelerometer_raw()
    ax, ay, az = accel["x"], accel["y"], accel["z"]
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


def render_bcd_time(hours, minutes, seconds, h_col, m_col, s_col, status_color):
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
    global marker_count
    marker_file = os.path.join(DATA_DIR, "markers.csv")
    new_file = not os.path.exists(marker_file)
    heading = round(get_tilt_compensated_heading(), 1)
    with open(marker_file, "a", newline="") as file:
        writer = csv.writer(file)
        if new_file:
            writer.writerow(["Timestamp", "Marker", "Steps", "Heading_deg"])
        writer.writerow([datetime.datetime.now().isoformat(timespec="seconds"),
                         label, step_count, heading])
    marker_count += 1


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


def draw_game_screen():
    if active_game == "snake":
        update_snake()
        draw_snake()
    elif active_game == "marble":
        update_marble_maze()
        draw_marble_maze()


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


def init_alert_outputs():
    for pin in (HAPTIC_PIN, BUZZER_PIN):
        if pin is None:
            continue
        try:
            from gpiozero import OutputDevice
            alert_outputs.append(OutputDevice(pin))
        except Exception as exc:
            log_error("alert output GPIO{} failed: {}".format(pin, exc))


def alert_pattern(pattern):
    """pattern = ((on_seconds, off_seconds), ...). Ignored if one is already playing."""
    if not alert_outputs or not alert_lock.acquire(False):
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


# =============================================================================
# TTP223B CAPACITIVE TOUCH PAD - wrist quick-action button
#   tap      = drop a TOUCH_MARKER          double tap = torch on/off
#   triple   = SOS strobe on/off            hold 1.2 s = arm/disarm tripwire
#   any gesture silences an active alarm; a touch while the screen sleeps only wakes it.
# Leave the module's solder jumpers open (momentary, active-HIGH output).
# Don't touch the pad while powering up: it self-calibrates for about half a second.
# =============================================================================
TOUCH_TAP_MAX_SECONDS = 0.45
TOUCH_MULTI_TAP_WINDOW = 0.40
TOUCH_HOLD_SECONDS = 1.2
touch_events = queue.Queue()
touch_button = None
touch_press_started = None
touch_tap_times = []
touch_swallow = False
torch_overlay = False
sos_active = False
sos_last_state = None
last_alarm_haptic = 0.0


def init_touch():
    global touch_button
    if TOUCH_PIN is None:
        return
    try:
        from gpiozero import Button
        touch_button = Button(TOUCH_PIN, pull_up=False, bounce_time=0.03)
        touch_button.when_pressed = lambda: touch_events.put(("down", time.time()))
        touch_button.when_released = lambda: touch_events.put(("up", time.time()))
    except Exception as exc:
        touch_button = None
        log_error("touch pad GPIO{} failed: {}".format(TOUCH_PIN, exc))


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


def handle_touch_gesture(gesture):
    global torch_overlay, sos_active, last_interaction_time
    last_interaction_time = time.time()
    if tripwire is not None and tripwire.alarm_active:
        tripwire.acknowledge()
        return
    if sos_active:
        sos_active = False
        return
    if gesture == "tap":
        write_exploration_marker("TOUCH_MARKER")
        alert_pattern(((0.08, 0.0),))
        flash_confirm(magenta)
    elif gesture == "double":
        torch_overlay = not torch_overlay
    elif gesture == "triple":
        sos_active = True
        write_exploration_marker("SOS_STARTED")
    elif gesture == "hold":
        if tripwire is not None and tripwire.radio is not None:
            action = tripwire.toggle_arm()
            alert_pattern(((0.25, 0.0),))
            flash_confirm(green if action == "ARM" else yellow)


def process_touch():
    """Turn raw touch edges into gestures. Call once per main-loop pass."""
    global touch_press_started, touch_swallow, last_interaction_time
    now = time.time()
    while True:
        try:
            kind, stamp = touch_events.get_nowait()
        except queue.Empty:
            break
        if kind == "down":
            if screen_asleep:
                wake_screen()
                touch_swallow = True        # this touch only wakes the screen
                touch_press_started = None
            else:
                last_interaction_time = now
                touch_press_started = stamp
        elif kind == "up":
            if touch_swallow:
                touch_swallow = False
                touch_press_started = None
            elif touch_press_started is not None:
                if stamp - touch_press_started < TOUCH_TAP_MAX_SECONDS:
                    touch_tap_times.append(stamp)
                touch_press_started = None
    if touch_press_started is not None and now - touch_press_started >= TOUCH_HOLD_SECONDS:
        touch_press_started = None          # consume so it fires once
        touch_tap_times.clear()
        handle_touch_gesture("hold")
        return
    if (touch_tap_times and touch_press_started is None
            and now - touch_tap_times[-1] > TOUCH_MULTI_TAP_WINDOW):
        count = len(touch_tap_times)
        touch_tap_times.clear()
        handle_touch_gesture({1: "tap", 2: "double"}.get(count, "triple"))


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
# TRIPWIRE LINK - ESP32 laser node  <->  nRF24L01  <->  this Pi
# The Pi stays in listening mode. Commands ride back to the node inside the ACK
# payload of its next packet, so the Pi never has to leave receive mode.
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


class TripwireLink:
    ALARM_PRIORITY = {"LINK_LOST": 1, "ALIGN_FAULT": 2, "AUX": 3, "TRIP": 4}

    def __init__(self):
        self.radio = None
        self.error = None
        self.running = False
        self.thread = None
        self.lock = threading.RLock()
        self.node_id = None
        self.state = None
        self.last_rx = 0.0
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

    # ---- lifecycle -------------------------------------------------------
    def start(self):
        if not RADIO_ENABLED:
            self.error = "radio disabled in config"
            return False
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

    def _handle_packet(self, pkt):
        now = time.time()
        with self.lock:
            previous = self.state
            self.node_id = pkt["node"]
            self.state = pkt["state"]
            self.batt_mv, self.beam, self.aux = pkt["batt_mv"], pkt["beam"], pkt["aux"]
            self.last_rx = now
            self.packets += 1
            if self.link_lost:
                self.link_lost = False
                self.events.put(("LINK_RESTORED", now, pkt))
                if self.alarm_kind == "LINK_LOST":
                    self.alarm_active = False
                    self.alarm_kind = None
            # A command is finished once the node reports the state we asked for.
            if ((self.pending_cmd == CMD_ARM and self.state in (STATE_ARMING, STATE_ARMED))
                    or (self.pending_cmd == CMD_DISARM and self.state == STATE_DISARMED)
                    or (self.pending_cmd == CMD_ACK and self.state != STATE_TRIPPED)):
                self.pending_cmd = CMD_NOP
            if self.state != STATE_TRIPPED:
                self.trip_latched = False
            if self.state != STATE_FAULT:
                self.fault_latched = False
            # Latches make sure one trip raises one alarm, even if packets repeat.
            if (pkt["type"] == EVT_TRIP or self.state == STATE_TRIPPED) and not self.trip_latched:
                self.trip_latched = True
                self._raise("TRIP", pkt)
            elif (pkt["type"] == EVT_ALIGN_FAULT or self.state == STATE_FAULT) and not self.fault_latched:
                self.fault_latched = True
                self._raise("ALIGN_FAULT", pkt)
            if pkt["type"] == EVT_AUX_ALERT:
                self._raise("AUX", pkt)
            elif pkt["type"] == EVT_RFID_DENIED:
                self.events.put(("RFID_DENIED", now, pkt))
            if (previous is not None and previous != self.state
                    and self.state in (STATE_ARMED, STATE_DISARMED)):
                self.events.put((STATE_NAMES[self.state], now, pkt))
            low = 0 < self.batt_mv < TRIPWIRE_LOW_BATT_MV
            if low and not self.low_batt:
                self.events.put(("LOW_BATT", now, pkt))
            self.low_batt = low

    def _check_link(self):
        with self.lock:
            if self.last_rx == 0.0 or self.link_lost:
                return
            if time.time() - self.last_rx > TRIPWIRE_LINK_TIMEOUT:
                self.link_lost = True
                if self.state == STATE_DISARMED:
                    self.events.put(("LINK_LOST", time.time(), None))
                else:
                    self._raise("LINK_LOST", None)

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
            armed_like = self.state in (STATE_ARMED, STATE_ARMING, STATE_TRIPPED)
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
                "age": (time.time() - self.last_rx) if self.last_rx else None,
                "pending": self.pending_cmd != CMD_NOP, "error": self.error,
                "link_lost": self.link_lost, "low_batt": self.low_batt,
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
        elif kind in ("RFID_DENIED", "LOW_BATT"):
            alert_pattern(((0.15, 0.1), (0.15, 0.0)))
    if tripwire.alarm_active and now - last_alarm_haptic > 3.0:
        last_alarm_haptic = now
        if tripwire.alarm_kind == "TRIP":
            alert_pattern(((0.4, 0.15), (0.4, 0.15), (0.4, 0.0)))
        else:
            alert_pattern(((0.15, 0.1), (0.15, 0.0)))


def draw_alarm_overlay(now):
    sense.low_light = False
    color = ALARM_COLORS.get(tripwire.alarm_kind, red)
    rate = 8 if tripwire.alarm_kind == "TRIP" else 3
    sense.set_pixels([color if int(now * rate) % 2 == 0 else black] * 64)


def draw_overlay():
    """Full-screen overlays that beat every menu: alarm > SOS > torch."""
    global sos_last_state
    now = time.time()
    if tripwire is not None and tripwire.alarm_active:
        draw_alarm_overlay(now)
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
    if tripwire.radio is None:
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
        for row in range(2, 6):
            for col in range(2, 6):
                pixels[row * 8 + col] = color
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


def draw_safety_marker():
    # Exploration marker mode: green when ready; press UP to record a marker.
    pixels = [black] * 64
    for row in range(2, 6):
        for col in range(2, 6):
            if row in (2, 5) or col in (2, 5):
                pixels[row * 8 + col] = magenta
    sense.set_pixels(pixels)


def safe_shutdown():
    shutdown_camera()
    if tripwire is not None:
        tripwire.stop()
    sense.low_light = True
    for step in range(8, 0, -1):
        pixels = [red if i < (step * 8) else black for i in range(64)]
        sense.set_pixels(pixels)
        time.sleep(0.25)
    sense.clear()
    subprocess.run(["sudo", "shutdown", "-h", "now"], check=False)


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
    ("M", magenta, draw_safety_marker),
    ("R", red, draw_tripwire),
    ("A", red, draw_safety_alert),
    ("G", yellow, draw_game_screen),
]

GAME_MENU_ITEMS = [
    ("S", green, "Snake"),
    ("M", yellow, "Marble Maze"),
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


if __name__ == "__main__":
    init_logger()
    init_alert_outputs()
    init_touch()
    load_mag_calibration()
    for _ in range(3):  # Give the elevation log a baseline from the first second
        _p = sense.get_pressure()
        if _p > 0:
            baseline_pressure = _p
            break
        time.sleep(0.1)
    tripwire = TripwireLink()
    if not tripwire.start():
        log_error("tripwire radio unavailable: {}".format(tripwire.error))
    overlay_prev = False

    try:
        while True:
            try:
                update_wrist_motion()
                update_breadcrumb_log()
                process_touch()
                process_tripwire_events()

                for event in sense.stick.get_events():
                    last_interaction_time = time.time()

                    # An active tripwire alarm: the first joystick press silences it
                    # and is consumed so it cannot trigger anything else.
                    if tripwire.alarm_active:
                        if event.action == ACTION_PRESSED:
                            tripwire.acknowledge()
                        if event.direction == "middle" and event.action == ACTION_RELEASED:
                            middle_press_time = None  # never let a swallowed release arm the 3 s shutdown
                        continue

                    if screen_asleep:
                        if event.action == ACTION_PRESSED:
                            screen_asleep = False
                            if not in_sensor_view:
                                update_menu_letter()
                        continue

                    if event.direction == "middle":
                        if event.action == ACTION_PRESSED:
                            middle_press_time = time.time()
                        elif event.action == ACTION_RELEASED and middle_press_time is not None:
                            hold_duration = time.time() - middle_press_time
                            middle_press_time = None
                            if hold_duration < 2.5:
                                if in_sensor_view:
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
                                        active_game = "snake" if selected_game == "S" else "marble"
                                        if active_game == "snake":
                                            start_snake()
                                        else:
                                            start_marble_maze()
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
                overlay_now = bool(tripwire.alarm_active or sos_active or torch_overlay)
                is_flashlight = (in_sensor_view and menu_items[current_index][0] in ("L", "Q")) or overlay_now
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

                log_sensor_data()
                time.sleep(0.05)

            except Exception as exc:  # keep the wrist computer alive on I2C/SPI glitches
                log_error("main loop: {}".format(exc))
                time.sleep(0.25)
    except KeyboardInterrupt:
        shutdown_camera()
        tripwire.stop()
        sense.clear()

