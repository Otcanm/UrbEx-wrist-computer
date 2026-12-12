# Navigation view (menu letter `B`): the way back out, silent compass, node finder

Added on top of v10.6. The logic is in `urbex_nav.py`, which must sit **next to** `urbex_wrist_computer_v10_6.py`
(copy both files). The main program only adds the menu letter, the joystick hook, one update call per loop pass
and two lines in the gateway reader.

**Not tested on hardware.** Tested with the fakes in `tests/` only (`test_nav.py`, `smoke_nav.py`).

## Pages

LEFT / RIGHT switch page; the page letter shows for a moment. MIDDLE leaves the view as everywhere else.

| Page | What you see | UP | DOWN |
|---|---|---|---|
| **T** Trail | Not recording: two dim yellow footprints. Recording: a **cyan arrow straight back to the start**, a dim purple centre, and a bottom-row bar (one pixel per 10 m). Leading out: a **green arrow to the previous breadcrumb**, yellow centre. Back at the start: a blinking green ring. A blinking red centre = no heading yet (hold the wrist flat for a second) | Not recording: **start a trail here** (do it at the entrance). Recording: **lead me out**. Leading out: back to recording | **Twice within 2 s: clear the trail** |
| **C** Silent compass | Only the **edge** glows, dimly, toward the target. Red = north, cyan = trail start, green = exit beacon. Target not known yet: a dim north glow and the target colour blinking in the centre. The screen stays on (dim) on this page | Next target: north, start, exit | |
| **F** Finder | **Left column = signal strength** of the selected node (blue = weak/far, red = strong/close). Top-right pixel: red = warmer than 8 s ago, blue = colder. Top pixel next to it green = this is the exit beacon. Blinking magenta bottom-left = node not heard for 10 s. Grey column = the gateway sends no signal strength (flash gateway v11.3). After a turn scan: an **arrow toward the node** (green for the exit beacon), or a yellow X if the scan found no clear direction | Next node (its number shows) | **Turn scan** (DOWN again cancels) |

### Trail: how it works and how far to trust it

Dead reckoning: every step the pedometer counts moves you 0.75 m (`NAV_STEP_METERS`) along the compass heading,
and a breadcrumb is dropped every 3 m. The heading is only read while **the screen faces up** (wrist level, as
when you look at a watch); steps taken with the arm hanging use the last level heading. So:

- **Glance at the wrist after every turn**, and walk with it level for a couple of steps if you can.
- Calibrate the compass first (`C` view, UP), away from steel.
- Expect drift: a few metres every 50 m on a good day, much more near steel beams, pipes and rebar. The arrow gets you
  back to the right corridor; use your own eyes for the last part. "Lead me out" retraces the crumbs in order and skips
  ahead if you are already near an earlier one (a shortcut, or a loop in the route).
- The trail is saved every 30 s and on every change (`~/urbex_data/nav.json`), so a restart keeps it.
- Every breadcrumb is also logged to `~/urbex_data/nav_trail.csv` (Timestamp, Heading_deg, Cumulative_Steps, X_m, Y_m: metres east and north of the start).
- The old `X` breadcrumb logger (`breadcrumbs.csv`) is unchanged and separate.

### Finder and exit beacon

Needs the **v11.3 gateway** (it adds a `Q<rssi>` line after each node packet; see `/v11.3/` in the project files).
Any tripwire node can be found, but nodes 1 and 2 send only every 2 s; the beacon sends twice a second.

**Exit beacon:** flash a spare ESP32 with the v11.3 node sketch, `NODE_ID 3` and `BEACON_ONLY 1`, add its MAC to the
gateway's `NODE_MACS`, and leave it at the entrance. It never arms, never trips and never raises LINK LOST: the wrist
keeps it out of the tripwire logic. The finder starts on it automatically, and the compass's green "exit" target uses it.
`NAV_EXIT_NODE_ID` in `urbex_nav.py` picks a different node if you like.

**Hot and cold** works everywhere. **Direction** comes from a **turn scan** (DOWN on the F page): hold the wrist out in
front of you, level, and turn slowly once around on the spot in about 15 s. Your body blocks the signal behind you, so
the strongest heading points roughly toward the node. Inside buildings, signal bounces off walls; treat the arrow as a
hint, scan again after walking a bit (a scan is used for 3 minutes or 15 m), and trust the hot/cold bar more as you get
close. The exit target falls back to the trail start (dead reckoning) when there is no recent scan of the beacon.

## Settings (top of `urbex_nav.py`)

`NAV_STEP_METERS`, `NAV_CRUMB_SPACING_M`, `NAV_ARRIVE_M`, `NAV_LEVEL_Z`, `NAV_GLOW_LEVEL` (compass brightness),
`NAV_RSSI_FAR` / `NAV_RSSI_NEAR` (the bar's range in dBm), `NAV_SCAN_SECONDS`, `NAV_EXIT_NODE_ID`,
`NAV_VIEW_KEEPS_SCREEN_ON`.

## Safety

Safety alerts (man-down, check-in), tripwire alarms and module alerts still own the screen and the first press: the
main loop handles them before the navigation view ever sees a press, and draws its overlays instead of this view.
A navigation error is logged to `errors.log` and never stops the safety code. **Do not rely on this to get out**:
dead reckoning drifts and radio bounces. Know your way in, and tell someone where you are.

## Tests

    python3 tests/test_nav.py urbex_wrist_computer_v10_6.py    # 91 checks, simulated time
    python3 tests/smoke_nav.py urbex_wrist_computer_v10_6.py   # about 20 s of the real main loop
