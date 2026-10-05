# A8 Pro II — Control Protocol Reference

*Reverse-engineered from AIPAI Android app v3.1.82.*

> **Redacted public copy.** This document is generated from a private master by redaction only,
> with `tools/redact.py` — fixture serials, LAN addresses, host names and Home Assistant device IDs
> are removed, as are three subsections of §13 that are pure repo housekeeping and private links
> (§13.6, §13.8, §13.9). The vendor's hardcoded broker credentials and the app's RC4 bundle key are
> also withheld: both are global to the product rather than secrets of this install, and both are
> recoverable from the APK with `tools/apicloud_decrypt.py` by the method in §0. **Nothing about the
> protocol itself has been removed.** Placeholders read `<like-this>`.

**Status (5 Sep 2026): Route A confirmed on hardware; three fixtures running under a custom
Home Assistant integration, `aipai_a8` v0.2.3.** The test fixtures (A8 Pro II, firmware model
`A8PRO6`) answer on port 80 in station mode. Installed via HACS, one device per fixture.
Public repo: https://github.com/kenbrinkman/A8-Pro-II-Control

### Document map

| Sections | What they are |
|---|---|
| §0–§8 | The protocol itself. Stable; changes only if firmware does. |
| §9–§12 | Build log, 3 Sep. Historic snapshots — each says what supersedes it. |
| §13 | The write path (4 Sep, late). Integration v0.2.3 + the dashboard save button. |
| §14 | Master vs Peak vs Schedule (4 Sep, **earlier** — §13 is its sequel). Out of chronological order so §13's published numbering stays put. |
| ~~§15~~ | Retired 5 Sep 2026. Current state, open items and standing rules moved to a private status document that is rewritten rather than appended. Nothing is renumbered; §15 is simply not reused. |
| §17 | Preset apply latency (6 Sep). Placed **before** §16 so the revision history stays the trailing appendix — a reorder, not a renumber. |
| §18 | The 30-second stall (12 Sep). Firewalled fixtures blocked ~15 s in every 30 on cloud timeouts; fixed with local NTP/MQTT sinks. Also before §16. |
| §19 | Live audit of Home Assistant against these docs (5 Oct). Integration v0.3.0/v0.3.1, the moonlight tail, and every documented HA detail that had moved. Also before §16. |

---

<!-- SECTION-INDEX -->
## Section index

> 🔑 **Do not read this file whole.** Find the section here, then read only its
> line range. Numbers drift — confirm with `grep -n "^### 13.3" <file>`.

- **§0 Executive summary** — L118
- **§1 Channel model** — L140
  - §1.1 Scaling — L165
- **§2 Command grammar** — L177
  - §2.1 Live channel set — L181
  - §2.2 Other commands found in the app — L191
- **§3 `read=config` response format** — L211
- **§4 `save=` blob format** — L241
- **§5 Three routes to Home Assistant** — L265
  - §5.1 Route A — local HTTP (no cloud at all) ★ chosen — L270
  - §5.2 Route B — DNS redirect to local Mosquitto ★★ fallback if A ever closes — L284
  - §5.3 Route C — vendor cloud broker ✓ works, but cloud-dependent — L303
  - §5.4 Topic reference — L318
- **§6 Hardware test plan — protocol discovery** — L330
  - §6.1 Does the local HTTP server still exist? — do this first — L335
  - §6.2 Port sweep — L353
  - §6.3 Where does the light actually connect? — L362
  - §6.4 Serial numbers — L375
- **§7 Security findings — worth acting on regardless** — L382
- **§8 Artefacts** — L410
- **§9 Hardware confirmation (3 Sep 2026)** — L431
- **§10 Home Assistant — the first install (3 Sep 2026)** — L460
  - §10.1 Reef Command → Lighting tab (`/reef-command/lighting`) — L490
  - §10.2 Automation `automation.reef_lights_photoperiod` (v0.1.x form — superseded) — L499
  - §10.3 Script `script.reef_spectrum_apply` (fields preset, w b r g b2 p uv wm) — L505
- **§11 `save=` verified; the light runs its own photoperiod (3 Sep 2026, late)** — L521
  - §11.1 Integration v0.2.1 — L535
  - §11.2 Home Assistant objects introduced here — L551
- **§12 Spectrum presets — Custom button, highlight, and one HA lesson** — L573
  - §12.1 Objects — L575
  - §12.2 Lesson: HA context does not distinguish a script's writes from a user's — L593
  - §12.3 Hardware: the burst reboot reproduced — L603
  - §12.4 The preset set (supersedes the ratio lists in §10) — L610
  - §12.5 Editable Default, and the native-types gotcha — L632
  - §12.6 Two dashboard caveats that will look like bugs — L654
- **§13 The write path — how a healthy fixture stayed dark (4 Sep 2026, late)** — L674
  - §13.1 What happened — L680
  - §13.2 Two causes, both in the write path — L695
  - §13.3 Integration v0.2.3 — L713
  - §13.4 What this does *not* fix — L747
  - §13.5 Dashboard and wording — L763
  - §13.7 The dashboard now saves, and says whether it worked — L775
- **§14 Master vs Peak vs Schedule: how they actually interact (4 Sep 2026, earlier)** — L829
  - §14.1 The three findings — L836
  - §14.2 The three controls, precisely — L852
  - §14.3 The master decays — evidence, 4 Sep 2026 — L870
  - §14.4 The schedule toggle is asymmetric — L891
  - §14.5 What is wrong, ranked — L924
  - §14.6 Tests to run on hardware (in order) — L934
  - §14.7 Proposed fixes (decide after tests A and C) — L964
  - §14.8 Standing facts — L988
- **§17 Preset apply latency in manual mode (6 Sep 2026)** — L1003
  - §17.1 The symptom — L1017
  - §17.2 Where the requests go — L1026
  - §17.3 The pacing is protection, not overhead — L1057
  - §17.4 ⚠ Correction to §14.6 test C — `set_manual` is not a drop-in — L1074
  - §17.5 The proposed change, and what it would cost — L1109
  - §17.6 ⚠ The regression the proposal does not address — L1158
  - §17.7 What shipped on the AquaPi side, so it is not duplicated — L1173
  - §17.8 What is still unmeasured — L1188
  - §17.9 Release mechanics — L1201
- **§18 The 30-second stall — why the fixtures went deaf after they were firewalled (12 Sep 2026)** — L1213
  - §18.1 The symptom, measured — L1224
  - §18.2 The cause, captured on the firewall — L1242
  - §18.3 The fix, in the order it was applied, with the probe after each step — L1263
  - §18.4 What the wire gave up on the way — L1290
  - §18.5 What was ruled out, so it is not re-chased — L1307
  - §18.6 Regression checklist — L1328
- **§19 Home Assistant against the docs — live audit (5 Oct 2026)** — L1344
  - §19.1 The integration: v0.3.0 running, v0.2.3 released, v0.3.1 written — L1354
  - §19.2 The moonlight tail — live, and documented only in its own automation descriptions — L1381
  - §19.3 Other differences, docs → live — L1404
  - §19.4 What this audit did not cover — L1424
- **§16 Revision history — superseded claims** — L1433

<!-- /SECTION-INDEX -->

---

## 0. Executive summary

| Question | Answer |
|---|---|
| Is there a local (no-cloud) control path? | **Yes — confirmed.** An HTTP server on the light, port 80, alive in station mode on 2024 firmware. The app only *uses* it for ≤2023 firmware and in "direct link" AP mode, but it is always there. |
| Cloud transport | MQTT over **plain WebSocket**, `ws://mqtt.doseen.com:8083/mqtt` — **no TLS** |
| Cloud auth | A hardcoded global username/password pair, identical for every user of the app — values withheld here, see §7 |
| Per-device auth | **None.** Addressing is by serial number alone |
| Command grammar | Identical over both transports — a `key=value` query string |
| Channels | 8 on A8-PRO (`w b r g b2 p uv wm`). Live set 0–1023; config/schedule values 0–100 % |
| Per-channel HA control feasible? | **Done** — `custom_components/aipai_a8`, one device per fixture (§10) |
| What actually persists? | **Only `save=`.** Live `?w=`/`?b2=` sets are a preview the firmware discards at its next re-apply (§11, §14) |

The app is an APICloud/uzmap hybrid — all logic is HTML/JS, RC4-encrypted inside the APK with a key
statically recoverable from `lib/*/libsec.so` (the key for a given build is not reproduced here).
Method: `newdive/uzmap-resource-extractor`; a dependency-free reimplementation lives in `A8-Pro-II-Control/tools/apicloud_decrypt.py`.

**Vendor:** 济南海内无双科技有限公司 (Jinan Hainei Wushuang Technology Co., Ltd), Jinan, China.
App published as "darden inc."; backend `doseen.com` → `47.104.138.139` (Alibaba Cloud, Hangzhou).

---

## 1. Channel model

```js
roadName = ["w", "b", "r", "g", "b2", "p", "uv", "wm"]
```

| Idx | Key | Colour | A8-PRO / A8-SE (8-ch) |
|---|---|---|---|
| 0 | `w`  | White | ✓ |
| 1 | `b`  | Blue | ✓ |
| 2 | `r`  | Red | ✓ |
| 3 | `g`  | Green | ✓ |
| 4 | `b2` | Deep Blue | ✓ |
| 5 | `p`  | Purple | ✓ |
| 6 | `uv` | UV | ✓ |
| 7 | `wm` | Warm White | ✓ |

Channel count comes from the model string (`GetRoadsFromType`): 8 for
`A8-S5 A8-SE5 A8-SE8 A8-PRO5 A8-X5 A8-S6 A8-SE6 A8-PRO6 A8-X6 A8-HP6 A8-SEB A8-PROB A8-SE9 A8-PRO9 A8-SEB9 A8-PROB9`,
otherwise 6. The `B`-suffixed models (`A8-SEB`, `A8-PROB`, `A8-PROB9`) relabel the channels as
Blue1 / Blue2 / Warm / Olive / Blue3 / Purple / UV / White — same wire order, different LED binning.

> ⚠️ Confirm which `device.type` string your fixtures report before assuming a channel map. It
> decides both the channel count and the labelling.

### 1.1 Scaling

```js
postVal = Math.round(1023 * percent / 100)
```

**Two scales.** The live single-channel command is 10-bit, 0–1023 (`b2=1023` = full; hardware-verified:
`b2=100` is visibly ~10 %). Everything else — levels and schedule rows in `read=config`, the `save=`
blob, and the multi-channel `preview=` command — is **0–100 %**.

---

## 2. Command grammar

One parser in firmware, two transports. The payload is always a query string.

### 2.1 Live channel set

```
w=512        # white to 50 %
b2=1023      # deep blue to 100 %
uv=0         # UV off
```

⚠ Live sets are **not durable** — see §11 and §14.2. They are a preview until a `save=` follows.

### 2.2 Other commands found in the app

| Command | Effect |
|---|---|
| `sta=getip` | Identity: `<ip>,<serial>,<flag>` — the app's own liveness check, works without an account |
| `preview=<hour>&w=<pct>&b=<pct>…` | Drive all channels at once, values 0–100 (untested on hardware — see §14.6 test B) |
| `sta=aplist` / `sta=apconnect&ssid=&pwd=` | Wi-Fi provisioning, served at `192.168.4.1` in AP mode |
| `read=config` | Dump full configuration (see §3) |
| `save=<blob>` | Write full configuration (see §4) |
| `reset=1` | Factory reset |
| `clock=<str>` | Set device clock |
| `version=<file>` | Trigger OTA firmware update |
| `node=restart` | Reboot the device |
| `mculed=on` / `mculed=off` | Status LED on the fixture |
| `turnoffset=0` / `turnoffset=1` | Fade behaviour toggle |

The integration never sends `reset=`, `version=` or `node=restart`.

---

## 3. `read=config` response format

A single `|`-delimited string:

| Field | Meaning |
|---|---|
| `[0]` | Device switch — `on` / `off` |
| `[1]` | Mode (`0` = manual/professional, `1` = auto/schedule) |
| `[2]` | `TempOn` — fan-on temperature (app writes 35) |
| `[3]` | `TempOff` — fan-off temperature (app writes 30) |
| `[4]` | `TempOut` — thermal cutoff (app writes 80; **firmware hard limit 84 °C**) |
| `[5 .. 5+n-1]` | **Stored** level per channel, 0–100 % (NOT live output — a live `?b2=1023` does not change it) |
| `[5+n .. 5+2n-1]` | 24 comma-separated points per channel (0–100) — the daily schedule curve |
| `[17+d]` | Heatsink temperature, °C |
| `[18+d]` | Device clock `"H,M"` |
| `[19+d]` `[20+d]` | Timer on / off hour (0 = unset) |
| `[21+d]` | Serial number |
| `[22+d]` | Intensity-knob flag |
| `[23+d]` | Timezone, UTC offset (factory **+8**) |
| `[24+d]` | Model string, e.g. `A8PRO6` |

`n` = channel count, `d = 2·(n−6)`. 8-channel reply = 29 fields, 6-channel = 25.
**Discriminator: more than 28 fields ⇒ 8 channels, otherwise 6.** A reply of just `A+` means "device
alive, no config" — the firmware also answers `A+` to every accepted live-set command.

Each schedule row is 24 values — one per hour — which the app interpolates into the curve it draws.
This is the whole photoperiod, readable and writable.

---

## 4. `save=` blob format

Built by `DevicesSave()` in `public.js`. Fields joined with `x`; commas inside schedule rows are
replaced with `y` to keep it URL-safe:

```
on x <mode> x 35 x 30 x 80 x <roadVal ×n> x <roadData ×n> x <openValue> x <closeValue> x <timeZone>
```

- `roadVal` — n stored levels in **percent 0–100** (verified on hardware 3 Sep 2026; the app copies them straight from `read=config[5..]`), each `x`-terminated
- `roadData` — n schedule rows of 24 values, commas → `y`, each `x`-terminated
- All commas in the final string become `y`
- Hardware-verified 3 Sep 2026: reply `true`; fan 65/50/75 can be passed through unchanged; mode 1 + tz `-4` works; the new timezone applies on the next `clock=`, so always send `clock=` after a save

> ⚠️ The app **always writes `on`** for field 0, never the real switch state — a deliberate
> workaround noted in its own source ("手动定时关闭时保存到设备无反应"). Preserve that behaviour;
> writing `off` here appears not to work.

> ⚠️ A 6-channel blob sent to 8-channel firmware is padded with `0x0x` after the 6 values and two
> rows of 24 zeros after the 6 schedule rows. Get the channel count right or the fixture
> misinterprets every field after the padding point.

---

## 5. Three routes to Home Assistant

Listed best-first. **Route A won** (§9); B and C are kept for the record and for anyone whose
firmware has closed port 80.

### 5.1 Route A — local HTTP (no cloud at all) ★ chosen

```
GET http://<light-ip>/?w=512
GET http://<light-ip>/?read=config
```

The app still computes `serverUrl = "http://" + device.ip + "/"` unconditionally, and only *chooses*
MQTT when `device.ver.substr(0,4) > 2023`. The HTTP server is still present in current firmware —
the app simply stopped calling it.

Fully local, no cloud, no vendor account, no broker. Matches the build's "no proprietary apps or
cloud" rule outright.

### 5.2 Route B — DNS redirect to local Mosquitto ★★ fallback if A ever closes

The lights connect *out* to `mqtt.doseen.com`, so a broker already running on the LAN can stand in
for it.

1. Point `mqtt.doseen.com` at the local broker via a local DNS override (Pi-hole / AdGuard /
   router-level rewrite / dnsmasq).
2. Accept the app's hardcoded credentials on the local broker.
3. Subscribe `light/+/dev`, publish to `light/<SN>/mob`.
4. Firewall the lights from the internet entirely.

The lights end up talking to a broker inside the house, believing it is the vendor's. Fully local,
no vendor cloud, and it keeps the schedule/OTA machinery intact.

> Unknown: the device-side port. The app uses WebSocket 8083; the firmware almost certainly uses
> plain MQTT **1883** or TLS **8883**. A pcap of a booting light settles it (§6.3). If the firmware
> pins a certificate this route fails — but given the app uses unencrypted `ws://`, certificate
> pinning is unlikely.

### 5.3 Route C — vendor cloud broker ✓ works, but cloud-dependent

Connect HA's MQTT client to `ws://mqtt.doseen.com:8083/mqtt` with the app's hardcoded credentials, publish
to `light/<SN>/mob`:

```json
{"type": "w512", "msg": "w=512"}
```

`type` is the msg with the `=` stripped (`order.replace("=","")`) — odd, but that is what the
firmware expects. Subscribe `light/<SN>/dev` for replies.

Depends on a Chinese cloud service and violates the project's no-cloud rule. Useful only to *prove
the command grammar* without hardware access.

### 5.4 Topic reference

| Topic | Direction |
|---|---|
| `light/<SN>/mob` | app → device (commands) |
| `light/<SN>/dev` | device → app (replies, `{type, msg}`) |
| `dev/<SN>` | newer generic device topic |
| `mob/<clientId>` | newer generic app-reply topic |
| `wave/<SN>/…`, `water/<SN>/…` | other product lines, same scheme |

---

## 6. Hardware test plan — protocol discovery

*Historic: all four steps are done. For the tests that are still open — the ones about firmware
**behaviour** rather than protocol — see §14.6.*

### 6.1 Does the local HTTP server still exist? — do this first

With the lights online, from any machine on the LAN:

```bash
curl -s -m 5 "http://<light-ip>/?read=config"
```

- **Pipe-delimited string back** → Route A is live. Stop here; this is the whole answer.
- **Connection refused / timeout** → try a port sweep before concluding (§6.2).

Then a harmless live-control test:

```bash
curl -s "http://<light-ip>/?b2=1023"   # deep blue to full
curl -s "http://<light-ip>/?b2=0"      # and back off
```

### 6.2 Port sweep

```bash
nmap -Pn -p- --open <light-ip>
nmap -Pn -sU -p 1900,5353,6666,8080,8888 <light-ip>
```

Also worth capturing: MAC OUI (identifies the WiFi module vendor) and any mDNS/SSDP advertisement.

### 6.3 Where does the light actually connect?

Mirror the lights' traffic, or watch at the router, and capture a boot:

```bash
tcpdump -n -i <iface> host <light-ip> and not port 22
```

Looking for: the DNS query for `mqtt.doseen.com`, and the destination port that follows
(1883 plain / 8883 TLS / 8083 WS). That single fact decides whether Route B is a one-evening job.
**Moot as long as Route A holds, and moot in practice since 4 Sep — the fixtures are firewalled off
the internet (§7).**

### 6.4 Serial numbers

Needed for routes B and C. Visible in the AIPAI app's device list, and usually on the fixture label.
Light 3 = `<serial>`.

---

## 7. Security findings — worth acting on regardless

These are properties of the product, not of this build, but they bear on how the lights should be
treated on the network.

1. **Global hardcoded broker credentials.** A single username/password pair is compiled into every
   copy of the app. There is no per-user or per-device secret.
2. **No transport encryption.** `ws://` on port 8083. Commands and configuration cross the internet
   in clear text.
3. **No device-level authorisation.** Anyone who knows a serial number can publish to
   `light/<SN>/mob` and control that fixture — including its schedule and OTA update command.
   Serial numbers appear to be sequential.
4. **Remote OTA is exposed on the same unauthenticated channel** (`version=<file>`).
5. **The app ships raw SQL to the vendor backend.**
   `ahome.doseen.com/api.ashx?action=data_read&sql=<raw SQL>` — the query is composed client-side
   and sent as a parameter. Recovered 3 Sep during the source review; **not previously carried into
   this section**, restored from `archive/REVIEW-2026-09-03.md` on 5 Sep.
6. **`index.html` embeds an EMQX management-API key** (HTTP Basic) that can list broker clients —
   a second global credential beyond the pair in item 1. Deliberately omitted
   from the public repo along with the broker credentials. Same provenance as item 5.

**Recommendation — ✅ done 4 Sep 2026.** The three fixtures are firewalled off the internet
(pf block, alias `A8_Lights`; the already-established MQTT sessions had to be killed with
`pfctl -k` before the block took effect). Route A needs no outbound access at all. Given item 4,
this was worth doing independently of the HA integration.

---

## 8. Artefacts

| File | What it is |
|---|---|
| `reference/3.1.82.apk` | AIPAI Android app, the analysis subject |
| `A8-Pro-II-Control/tools/apicloud_decrypt.py` | Dependency-free APICloud/uzmap RC4 decryptor |
| `reference/widget/` | 138 decrypted app files — the readable source |
| `reference/widget/script/public.js` | `SetDevOrder`, `DevicesSave`, MQTT connect — the core |
| `reference/widget/ctrl-light.html` | Light UI: `deviceSyns` config parser, `mqttOrder`, channel map |
| `tools/a8_probe.py` | LAN probe — `sta=getip` + `read=config`, decodes all fields, `--set` / `--raw` / `--save-*` / `--dry-run`; refuses OTA/reset |
| `custom_components/aipai_a8/` | HA integration (§10, §11, §13.3) |
| `tests/run.py` | 39 assertions, no pytest, no network, no HA (§13.3) |
| `homeassistant/a8_lights.yaml` | YAML-package alternative (fallback, **not** installed — §10) |
| `homeassistant/reef_lights_2026-09-04.yaml` | The HA-side blocks from §13.5 |

Key source lines: `public.js:130` (broker + credentials), `public.js:442` (`SetDevOrder`, transport
switch), `public.js:538` (`DevicesSave`), `ctrl-light.html:410` (`serverUrl`), `:429` (`roadName`),
`:1391` (0–1023 scaling), `:1424` (`deviceSyns`).

---

## 9. Hardware confirmation (3 Sep 2026)

*Historic snapshot. Superseded in part by §11, §13 and a private status document.*

One fixture factory-reset, joined to the 2.4 GHz LAN, probed with `tools/a8_probe.py`:

```
LOCAL HTTP API IS ALIVE  →  http://<light-ip>:80/
sta=getip: ip=<light-ip> serial=<serial> flag=false
model=A8PRO6  serial=<serial>  channels=8  switch=on  mode=0 (manual)
temp=43.19°C  clock=7,14  timer on/off=0/0  tz=UTC8  fan on/off/cutoff=65/50/75
```

| Finding | Detail |
|---|---|
| Port 80 alive in station mode | On 2024 firmware. Route A is the answer; B and C are moot. |
| Live set scale | `b2=1023` bright, `b2=100` ≈ 10 %, `b2=512` half. 0–1023 as documented. |
| Reply to a set | `A+` — acknowledgement. |
| Read-back | `read=config` shows **stored** levels (50 after `b2=1023`). HA must own live state. |
| Factory defaults | tz UTC+8 (schedule would run on Beijing time), fan 65/50/75 (app overwrites with 35/30/80 on save), manual mode, all channels 50 %. |
| Heatsink temp | 43 → 50 °C over ~2 h at ≥50 %, no water under it. Fan on at 65. |
| Persistence | Live sets *appear* to hold, and a reboot restores stored levels. Light 3 rebooted at 21:13 on 3 Sep right after two presets fired 48 commands in 3 s → came on by itself at night. ⚠ **The "live sets hold" half of this was wrong** — see §11 and §14.2: the firmware re-applies its stored config on a timer, so they decay even without a reboot. |
| Lights 1 & 2 | Added later, by IP. |

Two other LAN hosts answer on port 80 with non-config pages (<light-ip>, .197) — the probe only
counts a `|`-delimited reply.

---

## 10. Home Assistant — the first install (3 Sep 2026)

*Historic snapshot of v0.1.x. Superseded by §11 (v0.2.1), §13.3 (v0.2.3) and a private status document.*

**`custom_components/aipai_a8/`** (in the repo, HACS custom repository). Installed on HA 2026.9.0
(on the LAN), added by IP, first try. One device per fixture.

| Entity | Notes |
|---|---|
| `light.*_master` | Whole-fixture on/off + proportional dimmer. `effective = setpoint × master %`; sends one `?ch=` per channel. |
| `light.*_white … _warm_white` | 8 channel dimmers. Assumed state, restore on restart, seeded from stored config on first add (50 % each). |
| `sensor.*_temperature` | From `read=config` every 60 s; displays °F because HA is imperial (121.9 °F = 49.9 °C). |
| `sensor.*_mode` | `manual` / `schedule`. |
| `sensor.*_device_clock`, `_device_timezone`, fan thresholds | Diagnostic. |
| `button.*_push_levels_to_light` | Resend every channel — after a power loss. Inert in schedule mode since v0.2.3 (§13.3). |
| `button.*_sync_clock` | `clock=<epoch>`. |

Design notes: `api.py` has no HA imports (unit-tested against the real 29-field reply); coordinator
tolerates a transient `A+` to a poll by keeping last data instead of going unavailable; never sends
`reset=`, `version=`, `node=restart`.

The earlier YAML package (`homeassistant/a8_lights.yaml`, `rest_command` + template lights) also works
and is kept in the repo as a fallback; it was removed from `/config/packages/` once the integration
went in, so two controllers do not fight over one light. Lesson from that install: the legacy
`light: - platform: template` form was removed in current HA — template lights must live under
`template:`.

All three fixtures added: Light 1 = <light-ip>, Light 2 = <light-ip>, Light 3 = <light-ip>
(entity prefix `<area>_a8_pro_light_N_`).

### 10.1 Reef Command → Lighting tab (`/reef-command/lighting`)

| Section | Contents |
|---|---|
| Day Cycle | `input_boolean.reef_lights_schedule`, `input_number.reef_lights_peak_intensity`, `input_datetime.reef_lights_{sunrise,full_day,sunset,night}`, template sensors `reef_lights_{phase,next_change,day_length,full_intensity_hours}`, 24 h intensity graph |
| Spectrum Presets | Tiles → `script.reef_spectrum_apply` with channel ratios; `input_select.reef_spectrum_preset` records the active one |
| Light 1 / 2 / 3 | Master + 8 colour-matched inline sliders + Push button; temp/mode badges. Compact rows for portrait iPad |
| Spectrum — 24 h | Three history-graphs (one per light) of `sensor.reef_light_N_<channel>` template helpers (effective %) |

### 10.2 Automation `automation.reef_lights_photoperiod` (v0.1.x form — superseded)

Every 5 min + on any Day Cycle helper change, if schedule on: master target = linear ramp
sunrise→full (0→peak), flat peak full→sunset, linear sunset→night (peak→0), off outside. Drives the
three masters only; channel ratios are the spectrum.

### 10.3 Script `script.reef_spectrum_apply` (fields preset, w b r g b2 p uv wm)

Sets channel set points on all three lights. **Original preset list, superseded by §12:**
AB+ 24/100/24/24/100/100/100/24 · PHX14 24/100/30/18/100/100/100/24 · LPS 15/100/25/20/100/100/100/15 ·
Color 55/100/40/23/100/100/100/55 · Full Spectrum all 100 · Moonlight 0/10/0/0/30/10/0/0.

Gotcha: the HA dashboard editor saves its whole stale copy on exit — close the editor before agent
writes, or they get reverted.

> The "Next:" list that stood here (verify persistence across a day; Custom detection; finer ramp)
> is resolved — persistence turned out to be the §11/§14 re-apply finding, Custom detection shipped
> in §12, and the ramp question died with the 5-minute polling. Live open items are in
> a private status document only.

---

## 11. `save=` verified; the light runs its own photoperiod (3 Sep 2026, late)

*Supersedes the v0.1.x parts of §9–§10. Integration state here is v0.2.1; see §13.3 for v0.2.3.*

Blob format exactly as §4. Reply `true`. Fan thresholds pass through unchanged. Mode 1 with tz `-4`
works, and **the timezone only takes effect on the next `clock=`**, so the integration always sends
`clock=<epoch>` immediately after a save. A light parked in mode 0 with all channels 0 stayed dark for
more than 10 minutes with no HA nagging — the crutch is gone.

The finding that forced this: **live sets are temporary.** The firmware re-applies its stored config
every few minutes, so anything sent with `?w=`/`?b2=` is a preview. Only `save=` persists. The
one-minute "hold levels" automation that papered over this has been deleted. The consequences for the
master slider are worked out in §14.

### 11.1 Integration v0.2.1

- `api.py`: `build_save_blob`, `blob_from_config`, `photoperiod_points`, `scale_points`, `tz_string`,
  `A8Client.save_config`.
- `coordinator.py`: `save_schedule`, `save_manual`, `sync_clock`; the reconnect re-send is skipped when
  the light is in schedule mode (it is already doing the right thing).
- Services: `aipai_a8.set_schedule` (device_id, sunrise/full_day/sunset/night, peak, optional ratios —
  default = HA's channel set points) and `aipai_a8.set_manual` (device_id, levels | off: true).
- `tools/a8_probe.py`: `--save-level CH=PCT`, `--save-mode`, `--save-tz`, `--save-schedule CH=24pts`,
  `--dry-run`; asks before writing.
- **v0.2.1 (reply sanity checks).** Two lights each answered one poll with the temperature field
  zeroed, seconds apart, and it landed in HA history as a 32 °F spike. The client now rejects a config
  string with fewer than 25 fields (parsing a truncated reply shifts every field after the schedule
  block), discards a heatsink reading outside 1–120 °C and holds the previous one, and ignores a reply
  whose serial does not match the fixture. Last good data stands until the next poll.

### 11.2 Home Assistant objects introduced here

- Day cycle helpers: schedule toggle, peak intensity, sunrise / full day / sunset / night.
- `script.reef_lights_save_schedule` — calls `set_schedule` on all three devices from those helpers.
- `automation.reef_lights_photoperiod` — no more 5-minute polling; re-saves on schedule→on, on any
  helper change, on HA start, and daily at 03:30 (DST).
- `automation.reef_lights_schedule_off` — masters off + `set_manual off`.
- `automation.reef_spectrum_detect_custom` — sets `input_select.reef_spectrum_preset` to Custom when a
  channel set point is changed by hand. (The context test described here was wrong; see §12.)
- Lighting tab: the Day Cycle graph is an apexcharts card rendering the **saved curve** — a smooth
  "Planned (HA)" area plus the 24 hourly points the firmware actually stores, which shows how much the
  hourly quantisation rounds off an 11:45 sunrise. The old history graph of HA's master intensity was
  meaningless in schedule mode, since HA never sees the light's own ramp.

**Device IDs** (needed for the `aipai_a8.*` services): Light 1 `<device-id>`,
Light 2 `<device-id>`, Light 3 `<device-id>`.

> The helper values and "physical state" recorded here (peak 70, spectrum AB+) are a 3 Sep snapshot
> and no longer hold. Current values are not reproduced in this public copy.

---

## 12. Spectrum presets — Custom button, highlight, and one HA lesson

### 12.1 Objects

| Object | Role |
|---|---|
| `input_select.reef_spectrum_preset` | The active preset name — **4 options: Default, 100% White, Moonlight, Custom** |
| `input_text.reef_spectrum_default` | The Default ratios, editable at runtime |
| `input_text.reef_spectrum_custom` | Last hand-tuned spectrum, 8 comma-separated percentages |
| `input_boolean.reef_spectrum_applying` | On while a preset script writes set points; suppresses the detector |
| `script.reef_spectrum_apply` | Writes the 8 ratios to all three lights, records the preset, re-saves the schedule if it is on. `continue_on_error` on the light calls so one unreachable fixture does not abort the other two |
| `script.reef_spectrum_apply_default` / `_save_default` | Apply the Default helper / write Light 1's current set points into it |
| `script.reef_spectrum_recall_custom` | Re-applies the stored custom string; notifies if none saved |
| `automation.reef_spectrum_detect_custom` | Hand edit → snapshot that light's 8 set points + flag Custom |
| `automation.reef_spectrum_clear_stuck_applying_flag` | Clears the guard flag if it sticks on for 5 min |

Lighting tab: preset tiles on the section's 36-column grid, each with a card-mod style that draws a
border and tint on the tile matching the active preset. Inactive tiles are left completely alone — a
dimmed/greyed treatment was tried on 3 Sep and rejected for draining the colour out of the row.

### 12.2 Lesson: HA context does not distinguish a script's writes from a user's

A script invoked by a user service call runs **in that user's context** and passes the same
`{id, user_id, parent_id}` into every service call it makes. So
`trigger.to_state.context.parent_id is none` is true for both a hand slider move and a preset script's
writes — it cannot be used to tell them apart. `parent_id` is only set for automation/trigger-spawned
contexts. The working pattern is an explicit guard boolean held on for the duration of the writing
script, checked by the detector both at trigger time and again after its debounce delay, plus a
watchdog automation so a crashed writer cannot leave the guard stuck on.

### 12.3 Hardware: the burst reboot reproduced

Light 3 dropped out again during this session after several `reef_spectrum_apply` runs in quick
succession (each 24 paced writes across three fixtures), and returned about two minutes later dark
and correct from its stored manual/all-zero config. The 150 ms intra-run pacing does not protect
against stacked runs — **leave a minute or two between full preset applies.**

### 12.4 The preset set (supersedes the ratio lists in §10)

Four presets, one row: **Default** · **100% White** (all 100, the former Full Spectrum) ·
**Moonlight** `0,10,0,0,30,10,0,0` · **Custom** (recalled from `input_text.reef_spectrum_custom`).
AB+, PHX14, LPS and Color were removed from both the tiles and the `input_select` options.

⚠ **Default's ratios live in a helper, not in this document.** Verified live 5 Sep 2026,
`input_text.reef_spectrum_default` = `35,100,10,20,100,100,90,15`, and Light 1's white set point
reads 35 to match. **`script.reef_spectrum_apply_default` still carries `25,100,10,20,100,100,90,15`
as its hardcoded fallback** — a stale literal that only shows up if the helper is ever emptied.
Worth correcting in code; tracked privately.

Adding a preset is three edits: the name into `input_select.reef_spectrum_preset`'s options, a tile
whose `tap_action` calls `script.reef_spectrum_apply` with the eight ratios in `data`, and a copy of
the card-mod highlight style with that name substituted.

⚠ **A preset tap is not free** — it is eight HTTP requests per fixture, sixteen if the preset also
moves the master. Costed in §17.2.

Dashboard tab order changed on 3 Sep: the Lighting view is `views[3]`. Locate cards by search rather
than by a remembered index.

### 12.5 Editable Default, and the native-types gotcha

Default's ratios moved out of the dashboard tile into `input_text.reef_spectrum_default`, so they can
be re-saved at runtime: `script.reef_spectrum_apply_default` reads the helper, and
`script.reef_spectrum_save_default` writes Light 1's current set points into it. The Default tile taps
to apply and **holds** to save, behind a confirmation dialog. Same shape as Custom — a preset is a
helper plus two scripts plus a tile.

**HA gotcha worth remembering:** a `variables:` block renders templates to *native Python types*, so a
template producing `"35,100,10,..."` comes back as a tuple and `.split(',')` raises
`'TupleWrapper' object has no attribute 'split'` — inside an `if` condition that failure is silent and
the else branch runs. Service-call `data:` fields keep the string. Keep such a value as a list in
variables and `| join(',')` only where it is consumed.

The four Day Cycle time tiles also highlight the active phase from `sensor.reef_lights_phase`
(states: `Sunrise` / `Day` / `Sunset` / `Night` — the "Full day" tile matches `Day`).

The Default slot is two tiles in one grid position, switched by HA's native per-card `visibility`
conditions: "Default" when the preset is anything but Custom, "Hold to save as Default" when it is
Custom. Same tap/hold actions on both. `visibility` is core HA and works on any card in a sections
view — the cheap way to make a card state-dependent without a templating custom card.

### 12.6 Two dashboard caveats that will look like bugs

**Card-mod needs a refresh after a config write.** Card-mod attaches its styles when a card is built,
so pushing a new dashboard config into an already-open tab can leave the preset/phase borders (and the
centred chart title) missing. The styles are intact in storage; Cmd/Ctrl+Shift+R restores them. The
tell is that *all* card-mod styling is absent at once. This is accepted, not outstanding: the
alternative (native visibility pairs that grey out inactive tiles) was built and reverted because it
drained the colour out of the row.

**ApexCharts measures its container once.** With `grid_options: {rows: auto}` the grid cell has no
definite size at render time and Firefox resolves that differently from WebKit, so the chart can latch
onto ~40 % width and never re-measure. Fixed `rows: 4` plus `width: "100%"`,
`redrawOnParentResize` and `redrawOnWindowResize` in `apex_config.chart` settles it.

Also: apexcharts-card has no top-level `title:` key (that errors as extraneous). The card heading is
`header.title`, centred with card-mod on `#header` / `#header__title`; ApexCharts' own
`title: {text, align}` lives under `apex_config` and draws inside the plot area instead.

---

## 13. The write path — how a healthy fixture stayed dark (4 Sep 2026, late)

Raised as "the lights are still a little weird", investigated from live HA state and the automation
traces. It is a *fourth* failure mode, independent of the three in §14.1, and it is the one that was
actually biting.

### 13.1 What happened

| Time | Event |
|---|---|
| 13:01 | `automation.reef_lights_schedule_off` ran → all three fixtures manual, saved 0 %, masters off |
| 14:12 | Masters turned on 100 % in HA (a live set — never reached flash) |
| 18:39:38 | `input_boolean.reef_lights_schedule` → **on** |
| 18:39:41 | `automation.reef_lights_photoperiod` fired, waited 3 s, called `script.reef_lights_save_schedule` |
| 18:39:47 | Script **errored**: `<light-ip>: read before save failed: http://<light-ip>/?read=config:` |
| 18:44 | All three fixtures still `manual`, stored 0 %; heatsinks 80–81 °F. Tank dark. Dashboard: schedule on, phase `Day`, peak 25 %, masters on 100 % |

A retry at 18:48 failed the same way — but on `<light-ip>`, having got past `<light-ip>`. Light 1 came up in
schedule mode; lights 2 and 3 did not. Calling `aipai_a8.set_schedule` once per device, spaced,
wrote all three.

### 13.2 Two causes, both in the write path

**A stalled request is fatal.** `A8Client._get` had a 5 s timeout and no retry. `read=config` and
`save=` carry the whole configuration and the firmware's single-threaded HTTP server is visibly
slower over them than over a live set, so under any concurrent load — a poll landing on one fixture
while another is being written — the read times out. The give-away in the log is a message ending in
a bare colon: `asyncio.TimeoutError` stringifies to `""`. Same class of bug as the NaN masking in
an earlier NaN-masking bug in this build and the zeroed-temperature spike in v0.2.1 — the failure was real,
the report was useless.

**One fixture's failure cancelled the others.** `set_schedule` and `set_manual` take a device list,
and `_svc_*` looped and raised on the first error. Everything after the failing fixture was silently
skipped. `script.reef_spectrum_apply` had already learned this lesson and carries
`continue_on_error`; the schedule path had not.

The two compound: a one-in-ten stall on any one of three fixtures becomes a coin flip on the whole
photoperiod write, and the only visible symptom is a dark tank with a dashboard insisting otherwise.

### 13.3 Integration v0.2.3

- **Retry.** `_get` retries a connection failure once (`RETRY_ATTEMPTS = 2`, `RETRY_BACKOFF = 0.8 s`),
  inside the per-host lock so a poll cannot slip between the attempts. Every command in this protocol
  is idempotent by content — the same channel value, the same `save=` blob, the same clock — so a
  repeat is safe; a retried `save=` that had actually landed costs one extra flash write, not a wrong
  configuration.
- **`CONFIG_TIMEOUT = 12 s`** for `read=config` and `save=`; short commands keep the 5 s budget.
- **Error messages that say something.** Timeouts read `timed out after 12s`; exception classes that
  stringify to `""` (`ServerDisconnectedError` among them) are named.
- **Per-fixture isolation.** `_apply_each` runs the action against every fixture, collects failures
  and raises one error at the end naming the hosts that failed and the tally. `DEVICE_SPACING = 1.0 s`
  between fixtures — three back-to-back configuration writes over one 2.4 GHz radio is the pattern
  behind both the timeouts and the burst reboot. ⚠ **This covers the service path only** — the
  channel-entity path a preset uses does not go through `_apply_each` (§17.3).
- **A failed pre-save read no longer aborts the save.** `_save` falls back to the last good poll. The
  only fields it supplies are ones the integration does not change (fan thresholds, timers, and
  whichever of levels/schedule is not being written), at most one poll interval stale. It still
  refuses if there is no cached config at all.
- **Live sets are suppressed in schedule mode.** The firmware ignores them while running its stored
  curve, so `push_channel` / `push_all` update the model and send nothing — 24 pointless requests
  removed from every master move and from `reef_lights_schedule_off`. `button.*_push_levels_to_light`
  now says so instead of looking like it worked.
- **`binary_sensor.*_stored_config_differs`** (diagnostic, device class `problem`) — §14.7 option 2.
  On when the fixture's stored levels disagree with HA's believed effective levels by more than 2
  points, in manual mode. Attributes carry `mode`, `believed_pct`, `stored_pct`, `differing_channels`,
  `worst_gap_pct`. It reads `unknown` in schedule mode, where HA's live model does not apply.
  **It will come on the moment a master moves in manual mode — that is the finding, not a false
  positive.** A live set never reaches flash, so the fixture will revert at its next re-apply.
- **`tests/`** — 39 assertions, no pytest, no network, no Home Assistant. `tests/stubs/` holds just
  enough of `homeassistant` and `voluptuous` to import the modules; `fake_aiohttp.py` replays scripted
  outcomes so the stalled read and the empty-message disconnect reproduce deterministically. Run with
  `python3 tests/run.py`.

### 13.4 What this does *not* fix

§14.7 option 1 — making a manual master persist by routing it through `save=` — is still open, and is
still the user-visible bug. Deliberately deferred: it would put a debounced flash write on top of a
write path that was, until v0.2.3, losing whole requests. Fix the transport, watch the new mismatch
sensor for a day, then decide. §14.6 test C (does `set_manual` with levels survive the re-apply timer
and a reboot?) is what gates it.

⚠ **Amended 6 Sep 2026.** Test C no longer gates option 1 in the sense meant here: the HA-model half
was answered from source and the answer is that `set_manual` is *not* a drop-in (§17.4). What gates
option 1 now is the mode-branching question in §17.6.

Also unchanged: the re-apply interval is still unmeasured (§14.6 test A), and `preview=` is still
untested (§14.6 test B) — it would make a master change one request instead of eight, which matters
more now that the burst pattern has been implicated twice.

### 13.5 Dashboard and wording

`homeassistant/reef_lights_2026-09-04.yaml` carries the HA-side blocks: `continue_on_error` on the
photoperiod's save, masters set to peak on schedule→on (free in v0.2.3, since it sends nothing on the
wire — do **not** backport it, it would have been 24 inert writes), native `visibility:` so the peak
slider shows only in schedule mode and the masters only in manual, and a mismatch card that appears
only when something is wrong.

And retire "freeze": `input_boolean.reef_lights_schedule` off is **manual, saved dark**.
`automation.reef_lights_schedule_off` has parked the fixtures dark since it was written; the
"freeze" language predates it.

### 13.7 The dashboard now saves, and says whether it worked

The gap v0.2.3 left behind: nothing on the dashboard could make a manual look permanent, and a
hand-moved colour slider in schedule mode never triggered a re-save. Both needed a service call from
Developer Tools, which is how a step gets skipped.

**`script.reef_lights_save_to_lights`** — one button, mode-aware, self-verifying.

- Schedule **on** → `script.reef_lights_save_schedule` (rewrites curve + current spectrum)
- Schedule **off** → `aipai_a8.set_manual` on all three, no levels (stores what HA is showing)
- Then `delay: 12 s` and a native state condition against the roll-up sensor below, so a save that
  reached only some of the three is reported rather than assumed. The failure notification names the
  fixtures still in the wrong state. **This is the check that would have caught §13.1 in one press.**
- Both service calls carry `continue_on_error: true` so the verification branch always runs.

⚠ The "no levels" call above saves `effective_pct` — set point × master, not the set points. See
§17.4; it is why this button does what it does.

Two roll-up helpers, both created through the config flow (not YAML), so they stay UI-editable:

| Entity | Type | Reads |
|---|---|---|
| `binary_sensor.reef_lights_unsaved` | group of the three `*_stored_config_differs`, any-on | `OK` / `Problem` (device class `problem`) |
| `binary_sensor.reef_lights_curve_loaded` | template, all three `*_mode` sensors equal `schedule` | `Running` / `Not running` (device class `running`) |

Both needed an explicit `device_class` set through the entity registry — a bare binary sensor renders
`On`/`Off`, which reads as nonsense on a status tile.

⚠ `reef_lights_unsaved` is `unknown` in schedule mode, because the per-fixture mismatch sensor
returns None there. That is why the dashboard pairs it with `curve_loaded` by mode rather than
showing one status everywhere.

#### Lighting tab, Spectrum Presets section (`views[3].sections[1]`)

Final shape after a compaction pass — **one heading, one row of tiles**:

- Heading `Spectrum Presets`, badges: active preset, plus a mode-switched status badge
  (`unsaved` when schedule off, `curve_loaded` when on)
- Five tiles filling the 36-column grid: four presets at `columns: 7` + the Save tile at `columns: 8`
- The Save tile is a `visibility` pair on `input_boolean.reef_lights_schedule` — *Save curve to
  lights* / *Save levels to lights* — with a per-mode confirmation dialog, and a card-mod amber
  border while a save is outstanding

The first version used a `Save to the Lights` subtitle heading and two 18-column status tiles on
their own row. That was three rows for what one row now carries: **the status belongs on the heading
as a badge, not as a tile.** Worth remembering for the next section that wants a state readout.

Edits were made with `ha_config_set_dashboard(python_transform=...)` addressing
`config['views'][3]['sections'][1]`, which is additive and surgical — no full-config replacement, and
the dashboard editor was closed throughout (§12's stale-copy gotcha).

⚠ The config hash moved between two of those writes without anyone editing on purpose — same
unidentified writer noted against the repo. Always re-fetch the hash immediately before a transform.

## 14. Master vs Peak vs Schedule: how they actually interact (4 Sep 2026, earlier)

*Written from live HA state and the integration/automation configs, after "we need to check Master
switch behavior — not what I expected". This section is the finding; §13 is the sequel that fixed the
transport underneath it. Numbered §14 rather than §13 so the already-published §13 numbering does not
move.*

### 14.1 The three findings

**1. HA's master slider is a belief, not a readback, and in manual mode the fixture silently walks
away from it within about 5–10 minutes.** Turn a master on, the light comes on, then goes dark by
itself while HA still reads 100 %. That is the firmware re-applying its **stored** config — and the
stored config was 0 %, because the last `set_manual off` saved it dark.

**2. Peak intensity and the master never both apply.** Peak governs schedule mode only; the master
governs manual mode only. Nothing on the dashboard said so — fixed in §13.5 with native `visibility:`.

**3. The schedule toggle is asymmetric.** Off → masters off *and* fixture saved dark. On → the curve
is written, but the masters are left wherever they were. So off→on left HA showing masters off while
the tank was lit — fixed in §13.5 by setting the masters to peak on schedule→on.

§13 is a **fourth**, independent failure mode: the write itself could be lost.

### 14.2 The three controls, precisely

| Control | Entity | What it governs | When it does nothing |
|---|---|---|---|
| **Master** | `light.<area>_a8_pro_light_{1,2,3}_master` | Live multiplier — `effective = setpoint × master %`, written as per-channel 0–1023 **live** sets. `assumed_state: true`, attributes `master_pct`, `channels` | In schedule mode (firmware runs its stored curve and ignores live sets). In manual mode it **decays** — see §14.3 |
| **Peak intensity** | `input_number.reef_lights_peak_intensity` | The ceiling of the 24-point curve that `aipai_a8.set_schedule` writes into the fixture | Whenever `input_boolean.reef_lights_schedule` is off. **No effect at all** in manual mode |
| **Schedule** | `input_boolean.reef_lights_schedule` | On → `automation.reef_lights_photoperiod` waits 3 s, runs `script.reef_lights_save_schedule` → `set_schedule` → fixture mode 1, runs the curve itself. Off → `automation.reef_lights_schedule_off` | — |

Supporting mechanics already established on hardware:

- **Two scales.** Live single-channel set is `0–1023`; everything *stored* (levels, the 24 hourly
  points, the `save=` blob) is `0–100 %`. (§1)
- 🔑 **Only `save=` persists.** `?w=` and friends are a preview. The firmware re-applies its stored
  config on its own timer — observed twice on 09/03, lights set to 0 came back on by themselves
  after ~5–10 min with no reboot.
- **`read=config` returns stored levels, not live output.** After `b2=1023` it still read 50.
- A reboot also restores stored levels.

### 14.3 The master decays — evidence, 4 Sep 2026

| Time | Observation |
|---|---|
| 13:00 / 13:01 | `script.reef_lights_save_schedule` then `automation.reef_lights_schedule_off` both ran → fixtures left **manual, saved at 0 %**, masters off. Heatsinks ~79 °F (room temp) |
| 14:12 | Masters turned **on, 100 %** (`light.*_master` last_changed 14:12:29). Channel set points hold Default `35,100,10,20,100,100,90,15`; `light…_blue` and `…_deep_blue` report `setpoint_pct: 100`, `effective_pct: 100`, `raw_value: 1023` |
| 17:40 | Dashboard screenshot: heatsinks **86.5 / 86.9 / 86.5 °F** — the fixtures were lit and warming |
| ~18:00 | Heatsinks **82.85 / 83.93 / 83.71 °F** — falling, while HA still reads master on / 100 % and every channel `effective_pct: 100` |

Heatsinks rising ~7 °F after the masters went on and then falling again with no HA-side change is
the fixtures reverting to their stored (dark) config. **HA's state never moved, because the master
light is `assumed_state` and nothing reads the fixture back.**

⚠ This is not the same as "lights are off." It is worse: **HA and the fixture disagree and neither
side reports it.** Same family as the NaN-masking lesson noted above and the
v0.2.1 reply sanity checks — a wrong-but-confident value is more dangerous than a missing one.
`binary_sensor.*_stored_config_differs` (§13.3) is the answer to the reporting half.

**Confidence:** high on the mechanism (it matches the §9 persistence finding, reproduced twice on
09/03, plus the thermal curve here); **not yet reproduced under controlled timing** — §14.6 test A.

### 14.4 The schedule toggle is asymmetric

```
automation.reef_lights_schedule_off   (trigger: schedule -> off)
  1. light.turn_off  on all three masters
  2. aipai_a8.set_manual  device_id: [1,2,3]  off: true     # saves the fixture dark, mode 0

automation.reef_lights_photoperiod    (trigger: schedule -> on, any helper change, HA start, 03:30)
  condition: schedule is on
  1. delay 3 s
  2. script.reef_lights_save_schedule                        # writes curve + mode 1
     # masters were NOT touched  -- fixed in §13.5
```

Consequences:

1. **off → on**: the fixture starts running the curve and lights up; HA's masters were still off from
   the last schedule-off. The dashboard read dark, the tank was lit. Nothing wrong on the light — the
   HA model was just stale. **Fixed in §13.5**: photoperiod now sets the masters to peak on
   schedule→on, which is free because live sets are suppressed in schedule mode.
2. **on → off**: correct and deliberate — parks the fixture dark through reboots with no polling.
3. Moving the master while the schedule is **on** does nothing durable: the fixture is in mode 1 and
   re-applies the curve. The coordinator already skips its reconnect re-send in schedule mode
   (correct); the master slider is simply live in the UI and inert on the hardware. Since v0.2.3 it
   does not even reach the wire.
4. `input_boolean.reef_lights_schedule` off is documented as **freeze, not off** — but
   `reef_lights_schedule_off` does in fact park the lights dark. The "freeze" language predates that
   automation and is retired (§13.5): **schedule off = manual, saved dark**.

⚠ The ordering in `reef_lights_schedule_off` — masters off *then* `set_manual off` — is what keeps
HA's model and the fixture agreeing today. §17.5 notes why that stops being free if `set_manual`
becomes a writer of HA's model.

### 14.5 What is wrong, ranked

1. 🔻 **The master does not persist.** A manual master change is a live set only, so it is undone by
   the firmware's own re-apply timer. **Still open** — this is the user-visible bug. §14.7 option 1.
2. ✅ **Nothing detects HA/fixture disagreement.** Fixed by `binary_sensor.*_stored_config_differs`
   and the two roll-ups (§13.3, §13.7).
3. ✅ **Peak and master indistinguishable on the dashboard.** Fixed by native `visibility:` (§13.5).
4. ✅ **off → on leaves the masters stale.** Fixed (§13.5).
5. ✅ **Docs say "freeze"** where the behaviour is "park dark". Retired (§13.5).

### 14.6 Tests to run on hardware (in order)

**A. Confirm the decay, with timing.** Schedule off, mode manual. Set master 1 → 100 %. Sample every
2 min for 20 min: `read=config[5..12]` (stored levels), the channels' `raw_value`, and the heatsink.
Expect stored levels to stay 0 and the fixture to go dark at the first re-apply. **Record the
re-apply interval** — it is the number that decides the §14.7 design.
⚠ One fixture at a time, and leave a minute or two between full preset applies (burst writes reboot
a fixture — reproduced twice on 09/03, §12).

**B. `preview=` on hardware.** Still untested. `preview=<hour>&w=<0-100>&b=…` sets all channels in
one call instead of eight — directly relevant to the burst-reboot problem, and it would make a
master change one HTTP request. Test on Light 3 first (the one that has already rebooted once).
🔑 **More interesting since §17, not less**: a single-request `push_all` would fix the *live* master
path, which is the half §17.5 does not touch.

**C. Does a save-backed manual write survive the re-apply timer at non-zero levels?**
⚠ **Rewritten 6 Sep 2026 — see §17.4.** The original wording added "if it does, §14.7 option 1 is a
small change", i.e. that `aipai_a8.set_manual` is a drop-in for the preset path. That inference is
wrong: `save_manual` writes the fixture and never moves `setpoint`, `master_pct` or `master_on`, so
it would leave HA's sliders stale and correctly trip `binary_sensor.*_stored_config_differs` on a
fault it created itself.

What remains is the firmware question, and only at **non-zero** levels — §11 and §14.2 already
answer it at 0 % (a fixture parked in mode 0 at all-zero stayed dark past 10 minutes; a reboot
restores stored levels). **This test no longer gates option 1** (§13.4); it confirms option 1's
foundation. What gates option 1 now is §17.6.

**D. off → on with masters off.** Confirm §14.4.1 end to end. *Largely obsolete since §13.5 sets the
masters on schedule→on, but still worth one pass to confirm the display now matches the tank.*

### 14.7 Proposed fixes (decide after tests A and C)

**Option 1 — make manual persist (recommended, still open).** Route master and channel writes through
`save=`/`set_manual` rather than live sets, debounced ~2–3 s so a slider drag is one flash write,
not thirty. Cost: flash writes on manual changes only; manual is an override mode, not the running
state, so volume is low. This makes HA's master mean what the UI implies.
⚠ Reuse the existing `input_boolean.reef_spectrum_applying` guard pattern — **HA context cannot
distinguish a script's writes from a hand edit** (§12), so any new writer of set points needs the
same flag or `automation.reef_spectrum_detect_custom` will fire on it.
🔑 **Scoped down, costed and re-gated in §17.5–§17.6 (6 Sep 2026)**, which also records the flash-write
trade explicitly and two regressions the naive version introduces — a schedule-mode mode-flap, and an
`off:` path that leaves `master_on` set. **Read §17 before implementing this.**

**Option 2 — surface the disagreement. ✅ shipped in v0.2.3** as
`binary_sensor.*_stored_config_differs` plus the two roll-ups (§13.3, §13.7). Keep it even after
option 1 lands: it is the check that proves option 1 kept working.

**Option 3 — dashboard only, no code. ✅ shipped** (§13.5): native `visibility:` on
`input_boolean.reef_lights_schedule` hides the master in schedule mode and peak in manual. Documents
the trap rather than fixing it, which is why option 1 is still open.

**Also ✅ done:** `reef_lights_photoperiod` sets the masters to peak on schedule→on (§13.5), and
"freeze" is corrected to "manual, saved dark" everywhere.

### 14.8 Standing facts

- `effective = setpoint × master %`. **A dark fixture still reads "channels on"** — the eight channel
  entities sit at `on` with a set point while `effective_pct` is 0. Judge dark-or-lit by the master,
  and after the §14.3 finding, by the heatsink trend rather than by HA alone.
- Device IDs for the services: Light 1 `<device-id>` · Light 2
  `<device-id>` · Light 3 `<device-id>`.
- IPs <light-ip> / <light-ip> / <light-ip> — ✅ DHCP reservations made 09/04, and ✅ firewalled off the internet the
  same day (pf block, alias `A8_Lights`; existing MQTT sessions had to be killed with `pfctl -k`).
- Never send `reset=1`, `version=`, `node=restart`.
- ✅ HACS now resolves a Release, not a commit hash — v0.2.2 and v0.2.3 both published (§13.6). A tag
  alone does nothing.

---

## 17. Preset apply latency in manual mode (6 Sep 2026)

*Handed over from the wider build's own record and folded in here **with corrections**. Four of its
claims are
amended below and marked ⚠ corrected; two problems it does not raise are added as §17.6 and the
fourth bullet of §17.5.*

> **Confidence, because it is uneven.**
> - The **symptom** is observed on hardware — Kenny, three fixtures, manual mode, 6 Sep.
> - The **mechanism** is read from `aipai_a8` v0.2.3 source (`manifest.json:14`), cited by
>   `file:line`. **None of the timings were measured**, and the source citations were not
>   re-verified when this was folded in — no folder was connected to that session.
> - The **proposed change** has not been written or run.

### 17.1 The symptom

Tapping a spectrum preset on `/reef-command/lighting` takes seconds and visibly steps through the
three fixtures, "usually doing two passes before the change was completed." Reported 6 Sep, manual
mode, schedule toggle off, three fixtures on one 2.4 GHz radio. Not timed with a stopwatch.

It is not a fault. It is `WRITE_SPACING` doing its job — but roughly half the traffic is avoidable,
and the avoidable half cannot be removed from the Home Assistant side.

### 17.2 Where the requests go

**A channel write is one HTTP request.** `light.turn_on` on a channel entity →
`A8ChannelLight.async_turn_on` (`light.py`) → `coordinator.set_channel()` (`coordinator.py:166`) →
sets `self.setpoint[key]` → `push_channel()` (`:140`) → `client.set_channel_pct()` (`api.py:444`).
`script.reef_spectrum_apply` runs a `repeat.for_each` over the eight channels, sequentially — so a
preset is **eight requests per fixture**, the same 24-writes-across-three-fixtures shape already
recorded in §12.3.

**A master write is eight more, deliberately paced.** `set_master()` (`coordinator.py:179`) →
`push_all()` (`:152`) → `client.set_channels_pct()` (`api.py:447`), which loops every channel with
`await asyncio.sleep(WRITE_SPACING)` between them; `WRITE_SPACING = 0.15` (`const.py:27`).

🔑 **That is the second pass**, and it is inherent to moving the master: `effective = setpoint ×
master_pct` (`coordinator.py:92`), so every channel's wire value changes and all eight must be
re-sent. The AquaPi `100% White` preset gained a master write on 6 Sep, which is what put a second
pass on that particular preset. Presets that leave the master alone pay only the first eight.

| Path, per fixture | Requests | Pacing |
|---|---|---|
| Preset spectrum, manual mode | 8 | none within a fixture; `DEVICE_SPACING` does **not** apply — this is `light.turn_on`, not `_apply_each` |
| …plus a master, manual mode | 8 more | `WRITE_SPACING = 0.15 s` between channels |
| Either, schedule mode | 0 | live sets suppressed (§13.3) |
| Proposed §17.5 path | **3** — `read=config`, `save=`, `clock=` | `DEVICE_SPACING = 1.0 s` between fixtures |

⚠ **Corrected.** The source document costs the proposed path at "two requests per fixture, unpaced."
It is **three**: §11 records that a new timezone only takes effect on the next `clock=`, so the
integration always sends `clock=<epoch>` after a save. And it is **paced** — `_apply_each` holds
`DEVICE_SPACING = 1.0 s` between fixtures (§13.3), so three fixtures have a ~2 s floor regardless of
link speed. Roughly 9 requests against 24 or 48; a large win, not the instant one the table implied.

### 17.3 The pacing is protection, not overhead

`set_channels_pct`'s docstring says it outright: *"a burst of back-to-back requests has been seen to
reboot a fixture (which then comes up at its stored 50 % levels)."* Reproduced twice on 09/03 (§12.3).

⛔ **So "just parallelise the eight writes" is the documented way to break a light.** Any latency fix
must reduce the *number* of requests and never the spacing between them.

⚠ **Open question, raised by this analysis and not answered.** HA core fans a multi-entity service
call out concurrently, and `script.reef_spectrum_apply` targets all three fixtures within each
channel step. If that is what actually happens, a preset tap is eight rounds of *three simultaneous*
requests — precisely the pattern §13.3 names as "behind both the timeouts and the burst reboot", on
the one path (`light.turn_on` → `push_channel`) that `DEVICE_SPACING` does not cover. Kenny's
observation that the fixtures walk one at a time argues against it. **Settle this before designing on
top of it**: it decides whether the preset script is already violating the one-fixture-at-a-time rule
on every tap, which would make it a correctness bug and not a latency one.

### 17.4 ⚠ Correction to §14.6 test C — `set_manual` is not a drop-in

From source (`coordinator.py:240`):

```python
async def save_manual(self, levels: dict[str, int] | None = None) -> None:
    if levels is None:
        levels = {k: self.effective_pct(k) for k in self.keys}
    lv = [int(levels.get(k, 0)) for k in self.keys]
    await self._save(mode=0, levels_pct=lv)
```

`save_manual(levels)` writes the **fixture** and nothing else. It never touches `self.setpoint`
(`:76`), `self.master_pct` (`:82`) or `master_on`, and it does not call `async_update_listeners()`.

Routing the preset path through `aipai_a8.set_manual` as it stands — the obvious one-call fix — would
therefore:

1. move the fixtures correctly and persist them; **but**
2. leave HA's eight channel sliders showing the **old** spectrum; and
3. turn `binary_sensor.*_stored_config_differs` and `binary_sensor.reef_lights_unsaved` **on** — a
   true reading of a real disagreement, with **HA as the wrong side**.

That third point is the sharp one: v0.2.3's option-2 sensors would correctly report a fault the fix
itself created. It would look exactly like the failure mode they were built to catch.

⚠ **Also worth pinning down.** `save_manual()` **with no `levels`** saves `effective_pct` — set point
× master, not the set points. That is what makes `script.reef_lights_save_to_lights` (§13.7) behave
the way it does, and §14 never said so.

⚠ **Corrected scope.** The source document presents this as answering §14.6 test C. It does not —
test C is a firmware question and this is an HA-model one. What it kills is the *inference attached
to* test C ("if it does, option 1 is a small change"). §14.6 C has been rewritten accordingly, and
its firmware half narrowed to the non-zero case.

### 17.5 The proposed change, and what it would cost

§14.7 option 1 **scoped to one service** — not the debounced-slider version, which is a bigger job
and can follow. Roughly ten lines, in `_svc_set_manual` (`__init__.py:149`) and `save_manual`
(`coordinator.py:240`).

**Service surface.** Add an optional `master` alongside `levels` and `off`:

- `levels` — as today, but reinterpreted as **set points**, not stored levels
- `master` — optional; when given, sets `master_pct` and `master_on`
- `off` — unchanged

**Behaviour** when `levels` and/or `master` are supplied:

1. Write `coordinator.setpoint` from `levels`, and `master_pct` / `master_on` from `master`.
   Maintain `last_nonzero` the way `set_channel` (`:166`) does, or channel-on from the UI resumes to
   a stale value.
2. `_save(mode=0, levels_pct=[effective_pct(k) for k in keys])` — one `read=config`, one `save=`,
   one `clock=`.
3. `async_update_listeners()`.

**Result:** the fixture is written **and persisted**, HA's model matches, the sliders are right, and
`*_stored_config_differs` correctly reads clean.

Things that will bite:

- ⚠ **The guard flag.** Any new writer of set points must run inside
  `input_boolean.reef_spectrum_applying` or `automation.reef_spectrum_detect_custom` fires and flips
  the preset to Custom (§12.2). The AquaPi-side script already holds that flag across the whole run,
  so a service-level change is covered — a hand call from Developer Tools is not.
- ⚠ **`levels` changes meaning**, from stored (effective) levels to set points. Identical whenever
  the master is 100, different otherwise. That is a **breaking change to a service published through
  HACS** — either accept it with a version note, or add `setpoints` as a new field and leave `levels`
  alone. The second is uglier and safer.
- ⚠ **`off: true` must keep working unchanged.** It synthesises all-zero levels, is used by
  `automation.reef_lights_schedule_off`, and parks the fixture dark. Do not let a `master` default of
  0 or 100 leak into that path.
- ⚠ **…and `off` then has to clear the master itself.** *Not in the source document.* Once
  `set_manual` owns HA's model, an `off: true` that leaves `master_on` set reintroduces §14.4.1 in
  mirror image — fixture saved dark, HA master reading on. Today the schedule-off automation's
  ordering (masters off, *then* `set_manual off` — §11.2, §14.4) is what keeps the two agreeing; after
  this change `set_manual` must clear the master itself, or two writers disagree about the same state.
- **Flash writes.** A preset tap becomes one flash write per fixture instead of none. Presets are
  tapped a handful of times a day, and the alternative is levels that silently decay at the next
  re-apply, so this is the right trade — but flash endurance is what killed design 2, and §14.7 should
  say so out loud rather than leaving it implied.
- **`_save` reads before it writes** (`coordinator.py:192`), preserving fan thresholds and timers, and
  the clock follows it. Three requests, per §17.2.

### 17.6 ⚠ The regression the proposal does not address

`script.reef_spectrum_apply` "writes the 8 ratios to all three lights, records the preset, **re-saves
the schedule if it is on**" (§12.1). In schedule mode today the ratio writes cost nothing on the wire
(§13.3), and the curve is written separately by `set_schedule` at mode 1.

Route those ratio writes through `set_manual` and every preset tap issues `_save(mode=0, …)` —
dropping the fixture out of schedule mode into manual, then immediately re-saving it to mode 1. Two
flash writes, a visible mode flap, and if the conditional re-save ever fails to fire, the tank
silently leaves its photoperiod. §13.1 is the precedent for a save that did not land being invisible.

🔻 **So the preset path must branch on mode rather than route everything through `set_manual`.** That
is a design question, not a detail, and it is unanswered. **This, not §14.6 test C, is what now gates
§14.7 option 1.**

### 17.7 What shipped on the AquaPi side, so it is not duplicated

The wait is **surfaced, not removed**: an "Applying preset…" spinner card at the top of Spectrum
Presets on `/reef-command/lighting`, with native `visibility:` on
`input_boolean.reef_spectrum_applying` — the guard flag is already held for exactly the duration of
the write, with `automation.reef_spectrum_clear_stuck_applying_flag` as its five-minute backstop
(§12.1).

⚠ The card carries **no `entity:`**, on purpose: a `custom:mushroom-template-card` bound to an entity
toggles it from the icon hit-area regardless of its configured actions, and the entity here would be
the guard flag itself.

That card stays useful after any fix lands — nine requests and a 2 s device-spacing floor is fast,
not instant.

### 17.8 What is still unmeasured

1. **Wall time of a preset apply**, manual mode, three fixtures — today, and after. A stopwatch is
   enough; the claim is 24 or 48 requests against ~9.
2. **Per-request round-trip time to one fixture** over the 2.4 GHz link. This is the constant that
   decides whether the fix is a nice-to-have or a transformation.
3. **The concurrency question in §17.3** — round-by-round or fixture-by-fixture. Cheapest of the
   three to answer and the only one that could turn this into a correctness bug.
4. **§14.6 test A is still open and still the important one.** Unaffected by any of this.
5. **§14.6 test B, `preview=`.** Now *more* interesting: one request for all channels would give
   `push_all` a single-request implementation and fix the master path for **live** sets too — the half
   §17.5 does not touch. Still untested; Light 3 first.

### 17.9 Release mechanics

Anything built from §17.5 is a code change in the **public** repo. HACS reads Releases, not tags: bump
`manifest.json`, push, then cut a GitHub Release; tag **after** the push succeeds (§13.6).

⚠ The source document is a master-side file and is correctly not committed to
`A8-Pro-II-Control/`. **Its content in this section is a different matter** — it will reach the public
copy through `tools/redact.py` like everything else here, so any new identifier introduced above needs
a rule in `redaction-rules.json` or the script will refuse to write.

---

## 18. The 30-second stall — why the fixtures went deaf after they were firewalled (12 Sep 2026)

*Raised as "the lights have been working, but they are extremely slow to respond". Diagnosed from HA
traces, then from shells on the NAS, inside the HA VM, and on the OPNsense firewall (`<firewall-ip>`), all reached through Chrome. Fixed the same afternoon with two NAT rules, a
reflection setting and one broker user. Every number below is measured; the only inference left is
why the firmware blocks, which no longer matters.*

> **Confidence.** Symptom, cause and fix are all on the wire: `curl` timings from the HA VM,
> `tcpdump` on the firewall's LAN interface, and Mosquitto's own log. The 6 Sep analysis in §17 was
> right about the request count and wrong about what it was multiplying — see §16.13.

### 18.1 The symptom, measured

From the HA VM's shell (Terminal & SSH add-on), `?sta=getip` against each fixture every 2 s, all
three in parallel, 25 s cap so stalls resolve instead of timing out, printing anything over 0.3 s:

| Fixture | Stall started | Lasted | Next stall | Lasted |
|---|---|---|---|---|
| `<light-ip>` | 15:15:04 | 12.0 s | 15:15:31 | 15.5 s |
| `<light-ip>` | 15:15:15 | 15.5 s | 15:15:45 | 15.4 s |
| `<light-ip>` | 15:15:17 | 14.5 s | 15:15:46 | 15.5 s |

Between stalls every request answered in 11–140 ms with ~3 ms connects. Period ~27–30 s, ~13–15 s
deaf, phase different per fixture and stable across runs minutes apart: a free-running timer inside
the fixture, not a reaction to our traffic. During a stall TCP still completed the handshake; the
HTTP response simply never came. Each fixture was therefore unreachable about half the time, and
v0.2.3's retry budget for a live set (5 s + 0.8 s + 5 s ≈ 11 s, §13.3) was shorter than the stall —
which is exactly the "one fixture per round double-timed-out" shape in the preset traces (§18.5).

### 18.2 The cause, captured on the firewall

`tcpdump -ni igc1` on OPNsense for 45 s, filtered to what the fixtures *send* other than our HTTP.
Per fixture, every 30 s, in this order, with the HTTP server blocked throughout:

| Step | Destination | What happened under `block return` | Cost |
|---|---|---|---|
| MQTT | `114.55.245.4:1883`, plain MQTT (answers §5.2's open question), client id `A8PRO6-<serial>-DEV`, the app's hardcoded username | 3–4 SYNs on fresh source ports 1–2 s apart, each RST'd | ~6 s |
| HTTP | `47.104.138.139:80` | 1 SYN, RST'd | ~1 s |
| NTP | `203.107.6.88:123` UDP | 3 requests **3.25 s apart**; the ICMP unreachable that `block return` sends is ignored and each waits out its timeout | ~10 s |

≈ 15–16 s, matching the stall to the second (`<light-ip>`'s SYN burst begins at :45.9; its stall was
measured from :46). The firewall's own filter log showed the same three destinations continuously
since 4 Sep. The rule (`block return in log quick on igc1 inet from <A8_Lights> to
! (igc1:network)`, §7) was already reject-not-drop, so RSTs were coming back all along; the TCP
steps cost a paced retry each regardless, and NTP over UDP cost the full timeout. **Two-thirds of the
stall was NTP.**

Why it began 6 Sep: the fixtures were firewalled on 4 Sep (§7). Before that all three steps
succeeded in milliseconds and the loop never blocked long enough to notice.

### 18.3 The fix, in the order it was applied, with the probe after each step

All firewall and broker changes were made by Kenny in the OPNsense GUI and on the NAS. The principle:
**give the firmware what it is asking for, locally, so every step returns in milliseconds.**

| Step | Change | Probe result, worst stall |
|---|---|---|
| 0 | baseline | 12–15.5 s |
| 1 | **Firewall → NAT → Destination NAT**: interface LAN, UDP, source alias `A8_Lights`, destination any port 123, redirect to `<firewall-ip>` port 123 (OPNsense's own `ntpd`, verified listening), *Firewall rule* = **Pass** | **3.7–5.5 s** |
| 2 | Port alias `MQTT_1883`; Destination NAT: LAN, TCP, source `A8_Lights`, destination any port `MQTT_1883`, redirect to `<nas-ip>` port `MQTT_1883` (the NAS's Mosquitto), Pass | **13–14.5 s — worse.** Same-subnet hairpin: the firewall rewrote the SYN and handed it to the NAS, the NAS replied *directly* to the fixture from `<nas-ip>`, the fixture was expecting `114.55.245.4` and discarded it. State table: every flow stuck `SYN_SENT:CLOSED`. Full connect timeout instead of an instant RST. |
| 3 | **Firewall → Settings → Advanced**: *Reflection for destination NAT* **and** *Automatic outbound NAT for Reflection*, both on | 4–5.5 s. Handshake completes, 49-byte CONNECT goes out, 4-byte CONNACK comes back and the broker closes: Mosquitto log `Client A8PRO6-<serial>-DEV disconnected, not authorised.` The firmware still paces its three attempts even when each fails instantly. |
| 4 | On the NAS: `docker exec mosquitto mosquitto_passwd -b /mosquitto/config/passwordfile <user> <password>` (the app's hardcoded pair) then `docker kill -s HUP mosquitto` | Mosquitto: `New client connected from <firewall-ip>:49533 as A8PRO6-<serial>-DEV (p2, c1, k60, u'<user>')` for all three. **90 s, 135 requests, worst 0.38 s.** Kenny: "lightning fast now." |

The NTP sink worked without reflection only because its target is the firewall itself, so the reply
is un-NATed on the way out. Anything on the LAN needs step 3.

Gotchas that cost time in the OPNsense 26.x GUI: port-forwards are called **Destination NAT** (not
"Port Forward", and not Source NAT); the port dropdown only accepts well-known names or aliases,
hence `MQTT_1883`; the form's *Firewall rule* field defaults to **Manual**, which installs the
translation with **no pass rule**, so the redirected packet still hits the block — it must be
**Pass**; and the form resets Source Address, Redirect Target IP and *Firewall rule* between rules,
so every field has to be re-checked on the second one. The OPNsense root shell is csh
(`2>/dev/null` is "Ambiguous output redirect"; wrap in `sh -c`), and `ssh root@<firewall-ip>` lands
in the console menu (8 = shell, 0 = logout). Mosquitto is `cmccambridge/mosquitto-unraid` with
config at `<appdata>/mosquitto/`, `allow_anonymous false`, `password_file`; `mosquitto_passwd`
warns about the file's owner — cosmetic on that image.

### 18.4 What the wire gave up on the way

- **All three serials**, from the MQTT client ids: `<serial>`, `<serial>` (Light 3, §6.4) and
  `<serial>`. Which of the other two is Light 1 vs Light 2 is not yet mapped.
- **Device-side cloud endpoints:** MQTT plain `114.55.245.4:1883`; HTTP `47.104.138.139:80`; NTP
  `203.107.6.88:123`. The `ws://…:8083` transport of §0/§5.3 is the app's, not the firmware's.
- The CONNECT is 49 bytes, keepalive 60, clean session, the credentials of §7
  item 1, confirmed from the device side.
- **Route B (§5.2) now exists as a side effect.** The fixtures sit connected to the NAS's Mosquitto
  and will accept `light/<SN>/mob` per §5.3/§5.4. It was built as a *sink*, not a control path;
  Route A remains the integration's path and B is untested and not needed. The DNS override §5.2
  proposed was never required — the firmware connects by IP, and a Destination NAT rule catches it
  wherever it points.
- ⚠ The app's hardcoded pair is a published credential and now has unrestricted publish on the broker
  the rest of the build uses. An `acl_file` limiting that user to `light/#`, `dev/#` and `mob/#`
  closes it; deferred by choice, tracked in a private status document.

### 18.5 What was ruled out, so it is not re-chased

- **The LAN and the 2.4 GHz link.** 0 % loss and 11–140 ms to all three from the NAS (wired) and from
  inside the HA VM; ping averages of 70–80 ms with ~135 ms peaks are power-save shaped and fine.
- **The HA host.** HA is a KVM guest on the NAS (`<ha-ip>`, virtio-net on `br0`, 4 vCPU, 8 GB)
  with the host 99 % idle; no "blocking call" or "took longer than" warnings in the HA log.
- **Request count (§17.2).** Still true and still worth reducing (§14.6 B), but it multiplied
  exposure to the stall; it was not the stall. `read=config` is 0.4–0.55 s and the fixture's HTTP
  server is single-threaded (a `getip` waits behind it); five or more simultaneous connections push
  the extras into a ~1.2 s SYN retransmit.
- **§17.3's concurrency question is answered** from the traces: `script.reef_spectrum_apply`
  targets all three fixtures in one `light.turn_on` per channel, so a preset is eight rounds of
  three simultaneous requests. It only *looked* like it walked the fixtures one at a time because
  the stalls serialised it.
- What the traces showed before the fix, for the record: preset run `2685026b…` at 00:20 took
  113 s — 45 s queued behind a run tapped 30 s earlier, then clean rounds of 3.3–5.6 s and four
  rounds of 11.4 s where one fixture timed out both attempts; and a master turn-on for Light 3 at
  14:49:44 failed at 14:50:01 on the **first** channel of `push_all`, leaving seven channels unsent
  under an `assumed_state` master reading on. That second one is a latent integration bug (§17.2),
  no longer triggered every 30 s but still there.

### 18.6 Regression checklist

The probe, from the HA add-on shell or the NAS; success is no line over 0.3 s in 60 s:

```
probe(){ for i in $(seq 30); do s=$(date +%T); t=$(curl -s -o /dev/null -m 25 -w '%{time_total}' "http://$1/?sta=getip"); echo "$1 $s $t" | awk '$3>0.3'; sleep 2; done; }
probe <light-ip> & probe <light-ip> & probe <light-ip> & wait
```

If it regresses, check in this order: Mosquitto log for `not authorised` (password file
regenerated?); both Destination NAT rules still enabled; both reflection settings still on; `ntpd`
still listening on `<firewall-ip>:123`. A ~5 s stall means MQTT is failing and NTP is fine; ~15 s
means NTP is failing too; ~14 s with `SYN_SENT:CLOSED` states means reflection is off.

---

## 19. Home Assistant against the docs — live audit (5 Oct 2026)

*A read-only comparison of this reference, a private status document and the repo against the running Home
Assistant, made through the HA MCP tools. Nothing was written to HA or to a fixture. It exists
because three weeks of dashboard and automation work happened outside these documents.*

**Short answer to "did the hardware layer change?"** No. The protocol (§0–§8), the `save=` path
and the three fixtures are as documented. What moved is the Home Assistant layer on top, plus one
integration release.

### 19.1 The integration: v0.3.0 running, v0.2.3 released, v0.3.1 written

- **v0.3.0** (commit `2fc2a1c`, 19 Sep) added a `number` entity for the master and for every channel
  level, `mode: box`. They edit the same coordinator model as the lights (§13.3), so the two views
  cannot disagree and schedule mode suppresses the live send for both.
- ⚠ **It was never tagged or released.** HACS and `update.aipai_a8_reef_light_update` both report
  `v0.2.3` installed and latest, yet 27 number entities exist, so v0.3.0 code is running from a copy
  made outside HACS. **A HACS redownload of v0.2.3 would remove the number platform**, and the
  Lighting view has 81 tiles bound to those entities. Publishing a Release closes this (§13.6: a
  tag alone does nothing).
- The number entities registered as `number.<area>_a8_pro_light_N_…` — the devices had moved
  to area <area> by then. Everything registered earlier keeps `<area>_a8_pro_light_N_`.
  Both prefixes are live; neither is wrong.
- **v0.3.1** (written 5 Oct, not yet deployed) fixes two things found by reading the code and
  reproduced against the test harness:
  1. `_save` trusted its fresh `read=config` where the poll would have rejected it. A full-length
     reply carrying another serial was written back to flash; a reply one field short (25–28 fields
     from an 8-channel fixture) parsed as 6-channel and died on a `ValueError`, skipping the
     cached-config fallback of §13.3. Both now fall back to the last good poll.
  2. Setup never compared the live serial with the entry's `unique_id`, so an address re-issued to a
     different A8 would have been driven under the old light's name. It now refuses to load and
     says why.
- Still open in the integration, by design or by priority: a failed live write leaves the model at
  the value that never arrived (the single-channel form of a private status document's `push_all` item); two
  overlapping `_save` calls on one fixture are an unserialised read-modify-write; services are not
  unregistered on unload.

### 19.2 The moonlight tail — live, and documented only in its own automation descriptions

Three automations and their helpers, dated 20–21 Sep in their own text. **The descriptions on the
automations are the primary record**; this is the summary.

| Object | Role |
|---|---|
| `automation.reef_lights_moonlight_tail` | At `input_datetime.reef_moonlight_start`, snapshots the daytime spectrum, then writes a **second firmware curve** with `set_schedule`: ratios deep blue 60 / purple 40, everything else 0, peak = min(day peak, ceiling) × (0.20 + 0.80 × lunar illumination), floored at 1. Skipped entirely when illumination is under `reef_moonlight_dark_below`. |
| `automation.reef_lights_day_curve_restore` | 03:30: writes the day curve back with **explicit ratios** from the snapshot, touching no light entity. Clears `input_boolean.reef_moonlight_active` only if every fixture took the write; otherwise logs an error and retries at 03:45 and at sunrise. With no tail the night before, it is the plain daily re-save. |
| `automation.reef_lights_moonlight_handover_time` | Parks `reef_moonlight_start` on the brightness crossover: sunset + ramp × (1 − moon peak / day peak). Runs at 20:00, on HA start and on Day Cycle helper changes. Costs no flash write. |
| `input_boolean.reef_moonlight_tail` / `_active` | Feature switch / "a moonlight curve is on the fixtures and the day curve is owed". |
| `input_datetime.reef_moonlight_start` / `_end`, `input_number.reef_moonlight_ceiling` / `_dark_below` / `_ramp` | Window and limits. Live: end 03:00, ceiling 3 %, dark below 3 %, ramp 30 min. |
| `input_text.reef_spectrum_daytime` / `_daytime_label` | The snapshot the restore reads. |
| `sensor.reef_moon_illumination` | Lunar illumination, percent. |

Two facts from those descriptions that belong with §11 and §14: `set_schedule` stores
`round(master_at_hour × ratio / 100)` as an **integer per channel** at 24 hourly points, so at a
peak of 1–3 % most channels round to zero; and the firmware interpolates linearly between hour
marks, which is why the moonlight curve's ramp is placed on the hour grid before the handover.

Cost: on a moonlit night this is **two flash writes per fixture** (handover and restore) on top of
any re-save from HA start or a helper change.

### 19.3 Other differences, docs → live

| Topic | Documented | Live, 5 Oct 2026 |
|---|---|---|
| Mode | Manual, masters ~45–48 % (a private status document, 12 Sep) | All three in schedule mode; schedule toggle on |
| Photoperiod | "13 h vs 11 h, never confirmed" | 11:45 → 15:45 → 20:45 → 00:00, 12.25 h, peak 13 % |
| Presets (§12.1, §12.4) | Default · 100% White · Moonlight · Custom | 14K Daylight · Coral Viewing · 100% White · Moonlight · Custom. "Default" was renamed Coral Viewing; its entity IDs still say `default` |
| `input_text.reef_spectrum_default` | `35,100,10,20,100,100,90,15` | `18,100,8,12,100,100,100,5` |
| Stale fallback in `script.reef_spectrum_apply_default` (§12.4) | `25,100,…`, open | Fixed; the fallback equals the helper |
| Daily 03:30 re-save (§11.2) | In `automation.reef_lights_photoperiod` | Moved to the day-curve restore so the two cannot race |
| Photoperiod automation (§13.5) | `continue_on_error` on the save; masters set to peak on schedule→on | Neither is present: delay, save, log |
| Save button on failure (§13.7) | A notification naming the fixtures | Notifications removed 19 Sep; `script.reef_log` lines instead |
| Activity log | — | `script.reef_log` is called from every lighting script and automation |
| Serial → light (§6.4, §18.4) | L1/L2 unmapped | **L1 = <serial>, L2 = <serial>, L3 = <serial>** (device registry) |
| Dashboard (§13.7) | Lighting `views[3]`, Spectrum Presets `sections[1]` | Both still true; the view now has 12 sections, and sections 2–10 hold nine number tiles each |

One live defect noticed in passing: `script.reef_lights_save_schedule` falls back to `float(70)` for
peak where the newer automations fall back to 13. It bites only if the peak helper is unavailable,
and then it saves the curve at 70 %.

### 19.4 What this audit did not cover

Dashboard card contents beyond locating them; the wider build's own record, which may already hold
the moonlight work; the fixtures themselves (no `read=config` was issued, so the stored curves were
not read back); and the HA log only since that morning's restart — no `aipai_a8` entries in under
an hour, which is weak evidence.

---

## 16. Revision history — superseded claims

*Added 5 Sep 2026 when the doc layer was restructured. Numbered §16 because §15 is retired and never
reused. Corrections go here rather than as inline strikethroughs, so the body above reads as current
state and every read does not cost double. §17 was appended after it on 6 Sep and placed **before**
it in the file so this stays the trailing appendix — a reorder, never a renumber.*

| # | What was believed | What corrected it | When |
|---|---|---|---|
| 16.1 | "Live sets hold; only a reboot restores stored levels" (§9, persistence row) | The firmware re-applies its stored config on its own timer, so live sets decay without a reboot. Only `save=` persists. | §11, §14.2 — 3 Sep 2026 |
| 16.2 | `trigger.to_state.context.parent_id is none` distinguishes a hand edit from a script's write (§11.2, `reef_spectrum_detect_custom`) | A script invoked by a user service call runs in that user's context, so `parent_id` is None for both. The working pattern is an explicit guard boolean plus a watchdog. | §12.2 — 3 Sep 2026 |
| 16.3 | The preset row is AB+ / PHX14 / LPS / Color / Full Spectrum / Moonlight (§10.3) | Reduced to Default · 100% White · Moonlight · Custom. | §12.4 — 3 Sep 2026 |
| 16.4 | `input_boolean.reef_lights_schedule` off means "freeze" | It means **manual, saved dark** — `automation.reef_lights_schedule_off` parks the fixtures. Language retired. | §13.5, §14.4.4 — 4 Sep 2026 |
| 16.5 | The photoperiod write either succeeds or reports an error | A stalled read stringified to `""` and one fixture's failure cancelled the rest, so a partial write looked like a clean run. | §13.1, §13.2 — 4 Sep 2026 |
| 16.6 | Peak intensity and the master both shape the output | Peak governs schedule mode only; the master governs manual mode only. They never both apply. | §14.1 — 4 Sep 2026 |
| 16.7 | A commit-message rule in a project document was enough to keep assistant attribution out | It reached two commits anyway, including the root commit. The rule needs a `commit-msg` hook per clone; hooks do not travel with a clone. | §13.8 — 4 Sep 2026 |
| 16.8 | §15 is the single consolidated "current state and open items" section | Live status inside the permanent record drifts and gets copied. Moved to a private status document, rewritten each session. §15 retired, not renumbered. | 5 Sep 2026 |
| 16.9 | §14.6 test C's inference — that if a save-backed manual write survives, §14.7 option 1 is "a small change", i.e. `aipai_a8.set_manual` is a drop-in for the preset path | `save_manual` writes the fixture only. It never moves `setpoint`, `master_pct` or `master_on` and never calls `async_update_listeners()`, so routing presets through it would leave HA's sliders stale and trip the mismatch sensors on a fault it created itself. Read from source; **not verified on hardware**. | §17.4 — 6 Sep 2026 |
| 16.10 | The device-side MQTT port is unknown — "almost certainly plain 1883 or TLS 8883; a pcap settles it" (§5.2) | Plain **1883**, to `114.55.245.4`, captured on the firewall. Also NTP to `203.107.6.88:123` and HTTP to `47.104.138.139:80`. | §18.2 — 12 Sep 2026 |
| 16.11 | One serial is known, Light 3 = <serial> (§6.4) | All three, from the MQTT client ids: <serial>, <serial>, <serial>. L1/L2 mapping still open. | §18.4 — 12 Sep 2026 |
| 16.12 | Route B is moot while Route A holds and the fixtures are firewalled (§6.3, §14.8) | Route B was built anyway, as a *sink*: the fixtures now sit connected to the local broker, which is what stopped the stall. Still not the control path. The DNS override was never needed — Destination NAT catches the by-IP connect. | §18.3, §18.4 — 12 Sep 2026 |
| 16.13 | Preset slowness "is not a fault. It is `WRITE_SPACING` doing its job" (§17.1); the fixtures are simply slow per request | The fixtures answer in ~15 ms when awake and were **deaf ~15 s in every 30** — a blocking cloud-contact cycle the 4 Sep firewall turned into timeouts. §17's request-count analysis stands as a multiplier of exposure, not as the cause. | §18.1, §18.2 — 12 Sep 2026 |
| 16.14 | The §13.3 retry budget (5 s + 0.8 s + 5 s) covers a stalled fixture | It was shorter than the ~15 s stall, so a double timeout was the common case, not the rare one. Moot after §18.3, but the number is worth knowing if a stall ever returns. | §18.1 — 12 Sep 2026 |
| 16.15 | L1/L2 serial mapping is open (§16.11, §18.4) | L1 = <serial>, L2 = <serial>, L3 = <serial>, from the HA device registry. | §19.3 — 5 Oct 2026 |
| 16.16 | The preset set is Default · 100% White · Moonlight · Custom, and Default is `35,100,10,20,100,100,90,15` (§12.1, §12.4) | Five presets; Default became Coral Viewing at `18,100,8,12,100,100,100,5`, and 14K Daylight was added. The stale fallback literal in `reef_spectrum_apply_default` is fixed. | §19.3 — 5 Oct 2026 |
| 16.17 | `automation.reef_lights_photoperiod` re-saves daily at 03:30, carries `continue_on_error`, and sets the masters to peak on schedule→on (§11.2, §13.5) | The 03:30 re-save moved to `automation.reef_lights_day_curve_restore`; the other two are not in the live automation. | §19.2, §19.3 — 5 Oct 2026 |
| 16.18 | The Save button reports a partial save with a notification naming the fixtures (§13.7) | Notifications were removed 19 Sep; it writes activity-log lines. | §19.3 — 5 Oct 2026 |
| 16.19 | One firmware curve per day: the photoperiod (§11) | Two on a moonlit night — the day curve and a moonlight curve handed over at the dusk crossover and restored at 03:30. | §19.2 — 5 Oct 2026 |
| 16.20 | Every entity carries the prefix `<area>_a8_pro_light_N_` (§10) | The v0.3.0 number entities are `number.<area>_a8_pro_light_N_…`; both prefixes are live. | §19.1 — 5 Oct 2026 |
| 16.21 | The read before a save is safe to trust; a bad one only ever stalls (§13.3) | It could be a foreign or truncated reply, and was written back or crashed the save. v0.3.1 checks it as the poll does. | §19.1 — 5 Oct 2026 |
