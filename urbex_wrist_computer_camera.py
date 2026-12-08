from sense_hat import SenseHat, ACTION_PRESSED, ACTION_RELEASED
import csv
import datetime
import math
import os
import subprocess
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

# --- Wrist, Clock & Stopwatch State ---
baseline_pressure = None
step_count = 0
last_step_time = 0.0
last_interaction_time = time.time()
screen_asleep = False
AUTO_SLEEP_SECONDS = 30

# Nested time-tools submenu: clock, stopwatch, timer, or back
in_time_menu = False
time_tool_index = 0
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
CAMERA_PHOTO_DIR = os.path.expanduser("~/urbex_photos")
CAMERA_VIDEO_DIR = os.path.expanduser("~/urbex_videos")
camera = None
camera_error = None
camera_last_preview = 0.0
camera_recording = False
camera_video_path = None
camera_encoder = None
camera_output = None
CAMERA_PREVIEW_FPS = 4.0

flashlight_modes = [
    ("Red Night-Vision", red),
    ("Low Red Stealth", (60, 0, 0)),
    ("Full White", white),
]
flashlight_index = 0

LOG_FILE = os.path.expanduser("~/urbex_wrist_log.csv")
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
        return raw_temp - ((cpu_temp - raw_temp) / 1.9)
    except (OSError, ValueError):
        return raw_temp


def get_stopwatch_elapsed():
    if sw_running:
        return sw_accumulated + (time.time() - sw_start_time)
    return sw_accumulated


def update_wrist_motion():
    global step_count, last_step_time, screen_asleep, last_interaction_time

    accel = sense.get_accelerometer_raw()
    ax, ay, az = accel["x"], accel["y"], accel["z"]
    magnitude = math.sqrt(ax**2 + ay**2 + az**2)
    now = time.time()

    if magnitude > 1.35 and (now - last_step_time) > 0.35:
        step_count += 1
        last_step_time = now

    if screen_asleep and az > 0.80 and abs(ax) < 0.45 and abs(ay) < 0.45:
        screen_asleep = False
        last_interaction_time = now
        if not in_sensor_view:
            update_menu_letter()


def get_tilt_compensated_heading():
    accel = sense.get_accelerometer_raw()
    mag = sense.get_compass_raw()

    ax, ay, az = accel["x"], accel["y"], accel["z"]
    mx, my, mz = mag["x"], mag["y"], mag["z"]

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
    return (heading + 360 + DISPLAY_ROTATION) % 360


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
    marker_file = os.path.expanduser("~/urbex_markers.csv")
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
    breadcrumb_file = os.path.expanduser("~/urbex_breadcrumbs.csv")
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
    ("C", magenta, draw_compass),
    ("V", cyan, draw_camera),
    ("W", blue, draw_pedometer),
    ("D", cyan, draw_digital_level),
    ("P", green, draw_waypoint),
    ("X", yellow, draw_breadcrumb),
    ("M", magenta, draw_safety_marker),
    ("A", red, draw_safety_alert),
]

current_index = 0
in_sensor_view = True
middle_press_time = None


def update_menu_letter():
    sense.low_light = True
    if in_time_menu:
        char, color, _ = TIME_TOOL_ITEMS[time_tool_index]
    else:
        char, color, _ = menu_items[current_index]
    sense.show_letter(char, text_colour=color, back_colour=black)


init_logger()

try:
    while True:
        update_wrist_motion()
        update_breadcrumb_log()

        for event in sense.stick.get_events():
            last_interaction_time = time.time()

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
                            in_sensor_view = False
                        elif in_time_menu:
                            if TIME_TOOL_ITEMS[time_tool_index][0] == "B":
                                in_time_menu = False
                            else:
                                in_sensor_view = True
                        elif menu_items[current_index][0] == "K":
                            in_time_menu = True
                            time_tool_index = 0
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

                elif not in_sensor_view:
                    if in_time_menu:
                        if event.direction in ("right", "down"):
                            time_tool_index = (time_tool_index + 1) % len(TIME_TOOL_ITEMS)
                            update_menu_letter()
                        elif event.direction in ("left", "up"):
                            time_tool_index = (time_tool_index - 1) % len(TIME_TOOL_ITEMS)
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

        is_flashlight = in_sensor_view and menu_items[current_index][0] == "L"
        if (not is_flashlight and not screen_asleep
                and (time.time() - last_interaction_time) > AUTO_SLEEP_SECONDS):
            screen_asleep = True
            sense.clear()

        if in_sensor_view and not screen_asleep:
            menu_items[current_index][2]()

        log_sensor_data()
        time.sleep(0.05)

except KeyboardInterrupt:
    shutdown_camera()
    sense.clear()
