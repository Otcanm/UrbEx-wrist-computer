# Site journal and site reports (menu letter J)

Add-on for v10.6. The logic is in `site_journal.py`, which must sit in the same folder as
`urbex_wrist_computer_v10_6.py`. If it is missing, the program still runs and the J view shows a red J.

## On the wrist

Open **J** (it sits right after M in the menu).

**No trip running**: the screen shows the first letter of a site, in that site's own colour.

| Joystick | Does |
|---|---|
| LEFT / RIGHT | Browse sites: most recently visited first, then the names in `sites.txt`, then **+** (new site) |
| DOWN | Scroll the full site name |
| UP | Start the trip at this site. On **+**, spell a new name first |

**Spelling a new name**: one letter at a time.

| Joystick | Does |
|---|---|
| UP / DOWN | Turn the letter wheel (A–Z, 0–9, space shown as _, -, green tick) |
| RIGHT | Take the letter. On the green tick: done, the name scrolls once and the trip starts |
| LEFT | Rub out the last letter. On an empty name: back to browsing |

Tip: UP from A goes straight to the tick.

**Trip running**: the screen counts what has been filed under the site.

| Row | Shows |
|---|---|
| 0 | The site's colour. Blinks red while waiting for the second LEFT; pulses yellow while a report is written |
| 1–2 | Markers (one magenta pixel each) |
| 3–4 | Photos and videos (cyan) |
| 5 | Voice notes (gold) |
| 6 | Typed notes (white) |
| 7 | Time on site, one green pixel per 30 minutes; the newest one blinks |

| Joystick | Does |
|---|---|
| RIGHT | Write the report for the trip so far |
| DOWN | Scroll the site name |
| LEFT, then LEFT again within 3 s | End the trip and write its report (green border = written, red = failed, see errors.log) |

Alarms still come first: a tripwire, module, check-in or man-down alert takes the whole screen and the
first press, exactly as before, also in the J view.

## What gets filed under the site

Everything with a time stamp between the trip's start and end: markers, breadcrumbs, voice notes,
typed notes (Y view), photos and videos, sensor readings (`wrist_log.csv`), module readings and alerts,
tripwire events, check-in / man-down events and alert reports. Nothing else in the program changed how it
writes its files, so older data can be filed too: start a trip by hand in `trips.json` and export it.

A trip survives a reboot. Starting a new trip ends the running one. Alert reports (`alert_*.txt`) now
include a `Site:` line while a trip runs.

Files, all under `~/urbex_data/journal/`:

- `trips.json`: every trip (site, start, end)
- `sites.txt`: site names, one per line (`#` starts a comment). Add names here on the Pi's desktop so you
  can pick them on the wrist instead of spelling them
- `journal.csv`: trip start / end log

## Site reports

One folder per trip: `~/urbex_data/reports/<date>_<time>_<site>/index.html`, plus
`~/urbex_data/reports/index.html` listing every trip grouped by site.

Each report has the site name, date, duration and totals; a trail map; a numbered timeline (the numbers
match the map) with photos, playable voice notes and typed notes inline; a photo gallery; and graphs of
temperature, humidity, relative elevation, air pressure, steps and every module that logged readings,
with your markers as thin lines.

The page is fully offline (no internet, no scripts). Photos and voice notes are hard-linked into the
report's `media/` folder, so they take no extra space on the SD card and the folder can be copied to a
USB stick as it is.

**The map is dead reckoning** from the step count and the compass heading of every breadcrumb, marker and
event, so it drifts. Record breadcrumbs (X view) while you walk for a better trail. When breadcrumb
navigation (menu B) has written `nav_trail.csv` (`X_m` / `Y_m` per breadcrumb) during the trip, the map
uses that trail instead, and its events (`nav_events.csv`) appear in the timeline.

### Looking at reports on a monitor

Plug the Pi into a monitor and open `~/urbex_data/reports/index.html` in the desktop browser, or run:

```
python3 urbex_wrist_computer_v10_6.py --report --open        # newest trip, opened in the browser
python3 urbex_wrist_computer_v10_6.py --report list          # every trip with its id
python3 urbex_wrist_computer_v10_6.py --report all           # rewrite every report
python3 urbex_wrist_computer_v10_6.py --report 20261211_214000 --open
```

`--report` runs without starting the wrist program, so it is safe while the wrist service is running.

## Settings (top of the J section in the main program)

- `SITE_JOURNAL_ENABLED = True`: set False to hide the journal (the J view then shows a red J)

In `site_journal.py`: `STEP_LENGTH_M` (0.75, same as the main program), `END_CONFIRM_SECONDS` (3),
`SITE_NAME_MAX` (24 letters spelled on the wrist).

## Tests

```
python3 tests/test_journal.py urbex_wrist_computer_v10_6.py    # trips, filing, trail, report, J view, CLI
python3 tests/smoke_journal.py urbex_wrist_computer_v10_6.py   # main loop, about 20 s
```
