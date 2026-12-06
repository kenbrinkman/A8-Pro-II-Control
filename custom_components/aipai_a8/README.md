# AIPAI A8 Reef Light — Home Assistant integration

**Status: installed and working on Home Assistant 2026.9 with an A8 Pro II (`A8PRO6`).** Other
models share the vendor app and are expected to work but are unverified: before installing, open
`http://<light-ip>/?read=config` in a browser — a long `|`-separated line means the light speaks
this protocol.

Local control of AIPAI / A+ Intelligent Control **A8** reef lights (A8 Pro II, A8 SE, A8 S, A8 X, A8 HP
and the A7 series) over their built-in HTTP server. No cloud, no vendor account, no YAML.

One **device** per fixture, added in the UI by IP address:

| Entity | What it does |
|---|---|
| `light.<name>_master` | Whole-fixture on/off and a proportional dimmer — scales every channel, like the app's intensity slider |
| `light.<name>_white` … `_warm_white` | One dimmer per LED channel (8 on A8 Pro/SE, 6 on older models; B models get Blue 1/2/3 etc.) |
| `number.<name>_master_level` | The master intensity as a plain 0–100 % number (`mode: box`: a text field with a spinner, not a slider — for touch panels). 0 = master off; the same set point as `light.<name>_master` |
| `number.<name>_white_level` … `_warm_white_level` | One 0–100 % number per LED channel, the same set point as the channel light. Edit either; both move, and schedule mode suppresses the live send for both |
| `sensor.<name>_temperature` | Heatsink temperature, polled every 60 s |
| `sensor.<name>_mode` | `manual` / `schedule` — which one the fixture is running (see services below) |
| `sensor.<name>_device_clock`, `_device_timezone` | Diagnostic — the fixture's own clock (factory timezone is UTC+8) |
| `sensor.<name>_fan_on` / `_fan_off` / `_thermal_cutoff` | Diagnostic, disabled by default — the fixture's stored fan configuration, not measurements. The same three values ride on `sensor.<name>_temperature` as the attributes `fan_on` / `fan_off` / `thermal_cutoff`, so an alert can judge the reading without enabling them |
| `button.<name>_push_levels_to_light` | Resend every channel's level — use after the fixture lost power |
| `button.<name>_sync_clock` | Set the fixture clock from HA |

Serial number and model appear on the device card. Factory reset, firmware update and reboot are
deliberately **not** exposed; they can brick a fixture.

### Fan thresholds and the temperature sensor

`sensor.<name>_temperature` carries the fixture's own fan configuration as attributes:

| Attribute | Typical | Meaning |
|---|---|---|
| `fan_on` | 65 °C | heatsink temperature at which the fixture starts its fan |
| `fan_off` | 50 °C | hysteresis — the fan stops again below this |
| `thermal_cutoff` | 75 °C | the fixture throttles to protect itself (firmware hard limit is 84 °C) |
| `threshold_unit` | `°C` / `°F` | the unit the three above are published in |

They are published in **this sensor's display unit**, not always Celsius, so they compare
directly against the state — on an imperial Home Assistant all four read °F. The fixture
stores them in Celsius; `save=` passes whatever the fixture already has through unchanged
(the vendor app, by contrast, overwrites them with 35/30/80 on every save).

These are configuration, not measurements: they do not move on their own, which is why the
three matching sensors stay disabled by default. Use them to give the heatsink reading a
scale — a fixture sitting at or above `fan_on` means a failed fan, blocked airflow, or a bad
mounting spot.


## Install

**HACS (recommended)** — HACS → ⋮ → *Custom repositories* → add
`https://github.com/kenbrinkman/A8-Pro-II-Control`, type *Integration* → *Download* → restart HA.

**Manual** — copy `custom_components/aipai_a8/` into your `/config/custom_components/` and restart.

Then **Settings → Devices & services → Add integration → "AIPAI A8 Reef Light"**, enter the light's IP.
Give the light a DHCP reservation in your router first so the IP doesn't change.

**If the IP does change:** add the light again at its new address. The integration recognises the
serial and updates the existing entry — nothing is duplicated and no entity is renamed. If the old
address has been handed to a *different* A8, the entry refuses to load and says so, rather than
driving the wrong light (v0.3.1).

**Firewalling the lights:** they work with internet access left alone. If you block them, do it by
answering their NTP and MQTT requests locally rather than dropping them, or each fixture goes deaf
to local commands for about 15 s of every 30 s — see *Security findings* in the
[repository README](../../README.md).

## How it behaves

- **Assumed state.** The fixture cannot report its live output — `read=config` returns the *stored*
  levels, not what the LEDs are doing. Home Assistant is therefore the source of truth: the UI shows
  separate on/off buttons, levels are remembered across restarts, and on a fresh add the channels are
  seeded from the fixture's stored config so they start out matching. Don't also drive the light from
  the AIPAI app; HA won't see those changes.
- **Master × channel.** Each channel has a set point (0–100 %). What the light receives is
  `set point × master %`. Master off sends 0 to every channel; master on restores them. Changing a
  channel sends one HTTP call; changing the master sends one per channel (all hardware-verified
  commands, no `preview=`).
- **Reboots.** A fixture that loses power or crashes boots to its *stored* config — factory: switch on,
  every channel 50 % — i.e. it lights itself up. The integration detects the light coming back from
  unavailable and immediately re-sends HA's levels (v0.1.1). **Push levels to light** does the same by hand.
- **Don't flood it.** A burst of back-to-back commands has been seen to reboot a fixture. The client
  paces consecutive channel writes (150 ms); keep that in mind if you script direct HTTP calls.
- **Live sets are temporary.** Anything sent with the sliders is a preview: every few minutes (and
  after any reboot) the firmware re-applies its *stored* config. What persists is what `save=` wrote.
  The two services below are the only things that write it (one flash write per call — don't call
  them every minute).

- **Bad replies are dropped, not shown.** The firmware occasionally answers with a truncated config
  string or a zeroed temperature field. A reply with fewer than 25 fields is rejected outright (parsing
  it would shift every later field), a heatsink reading outside 1–120 °C is discarded and the previous
  value held, and a reply carrying a different serial is ignored. In every case the last good data
  stands until the next poll (v0.2.1). The read that precedes a save is checked the same way, and
  a save falls back to the last good poll rather than writing a bad reply back to flash (v0.3.1).

- **Saves are read back.** After `save=` the integration reads the configuration again and compares
  mode, curve and stored levels with what it sent; a difference (checked twice, two seconds apart)
  fails the service call and names the fixture. A read-back that stalls leaves the save unverified
  and logs a warning rather than failing. In schedule mode three diagnostics follow from the same
  readback: **Stored curve peak** (the 24 stored points per channel as the `points` attribute),
  **Stored curve differs** (the fixture's curve is not the one last written; unknown until the first
  `set_schedule` after a restart, the last write is held in memory) and **Spectrum not in curve**
  (set points edited since the last write: they reach the light with the next `set_schedule`) (v0.4.0).

## Services

- **`aipai_a8.set_schedule`** — `sunrise`, `full_day`, `sunset`, `night`, `peak`, optional
  `ratios` (per-channel % of the master curve; default = HA's current channel set points). Computes
  24 hourly points per channel, stores them with the fixture in **schedule** mode, sets its timezone to
  HA's current UTC offset and syncs its clock. The light then runs the day cycle on its own: no
  polling, survives reboots. Call it again whenever a time, peak or spectrum changes — and after a
  DST change (an automation on `homeassistant.start` + a daily check is enough). Firmware
  interpolates between hour points, so 11:45 becomes a ramp anchored on the 11:00 and 12:00 points.
- **`aipai_a8.set_manual`** — stores fixed levels in **manual** mode. `off: true` parks the light dark
  (stays dark through reboots); `levels` sets explicit values; omitting both stores what HA is
  currently sending. Use this when the tank is not running.

While in schedule mode the sliders still work as short-lived overrides (a few minutes, until the
firmware's next re-apply).

## Protocol

Documented in the [repository README](../../README.md). The client (`api.py`) has no Home Assistant
dependencies and doubles as a reference implementation.
