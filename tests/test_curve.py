"""Curve maths, the save blob, the stored-curve readback and the post-save verify."""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
import asyncio, sys, types
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "stubs")); sys.path.insert(0, str(HERE.parent))
import fake_aiohttp
from custom_components.aipai_a8 import api, const
import custom_components.aipai_a8 as pkg
import custom_components.aipai_a8.coordinator as comod
from custom_components.aipai_a8.coordinator import A8Coordinator
from homeassistant.helpers.update_coordinator import UpdateFailed

fails = passes = 0
def check(l, c):
    global fails, passes
    if c: passes += 1; print(f"  ok   {l}")
    else: fails += 1; print(f"  FAIL {l}")

comod.VERIFY_RETRY_DELAY = 0.01
api.RETRY_BACKOFF = 0.01

def config(mode=1, rows=None, levels=None, serial="1234567"):
    rows = rows or [[0] * 24] * 8
    levels = levels or [0] * 8
    return "|".join(["on", str(mode), "65", "50", "75"] + [str(v) for v in levels]
                    + [",".join(str(p) for p in r) for r in rows]
                    + ["28.5", "18,44", "0", "0", serial, "0", "-5", "A8PRO6"])

# ---- photoperiod_points -------------------------------------------------
m = api.photoperiod_points(11 * 60, 15 * 60, 20 * 60, 23 * 60, 30)
check("dark before sunrise and at the sunrise mark", m[10] == 0 and m[11] == 0)
check("linear ramp up on the hour marks", m[12:15] == [7.5, 15.0, 22.5])
check("peak held from full day to sunset", m[15:21] == [30.0] * 6)
check("linear ramp down", [round(v, 6) for v in m[21:24]] == [20.0, 10.0, 0.0])
check("dark through the night", m[0:11] == [0.0] * 11)

m = api.photoperiod_points(21 * 60, 22 * 60, 60, 120, 2)   # crosses midnight
check("a curve across midnight holds its peak", m[22] == 2 and m[23] == 2 and m[0] == 2 and m[1] == 2)
check("a curve across midnight ends dark", m[2] == 0 and m[21] == 0 and m[12] == 0)

for bad in [(600, 540, 1200, 1380), (600, 600, 1200, 1380), (600, 900, 840, 1380)]:
    try:
        api.photoperiod_points(*bad, 50); check(f"out-of-order times {bad} are refused", False)
    except ValueError:
        check(f"out-of-order times {bad} are refused", True)

check("a flat curve needs sunrise off the hour grid",
      api.photoperiod_points(750, 751, 749, 749, 40) == [40.0] * 24)

# ---- scale_points -------------------------------------------------------
check("ratio scales and rounds to integers", api.scale_points([0, 7.5, 15, 30], 55) == [0, 4, 8, 16])
check("a small peak with a small ratio stores zero", api.scale_points([1.0], 40) == [0])
check("points are capped at 100", api.scale_points([100.0], 150) == [100])

# ---- blob round trip ----------------------------------------------------
rows = [api.scale_points(api.photoperiod_points(660, 900, 1200, 1380, 30), r)
        for r in (55, 90, 15, 30, 85, 60, 50, 25)]
cfg = api.parse_config(config(rows=rows))
check("schedule_rows reads back what the fixture stores", api.schedule_rows(cfg) == rows)
blob = api.blob_from_config(cfg, timezone="-5")
check("a rebuilt blob carries mode, fans and timezone", blob.startswith("onx1x65x50x75x") and blob.endswith("x0x0x-5"))
check("a rebuilt blob carries every curve row", blob.count("y") == 8 * 23)
bad = api.parse_config(config().replace(",".join(["0"] * 24), "0,0,0", 1))
check("a short row makes the curve unreadable, not zero", api.schedule_rows(bad) is None)

# ---- coordinator: verify, mismatch, pending ------------------------------
def make(outcomes, mode=1, rows=None):
    s = fake_aiohttp.ClientSession(outcomes)
    co = A8Coordinator.__new__(A8Coordinator)
    co.client = api.A8Client("192.168.1.71", s); co.serial = "1234567"; co.channels = 8
    co.model = "A8PRO6"; co.keys = const.CHANNEL_KEYS[:8]
    co.setpoint = dict(zip(co.keys, (55, 90, 15, 30, 85, 60, 50, 25)))
    co.last_nonzero = dict(co.setpoint)
    co.master_pct = 100; co.master_on = False
    co.data = api.parse_config(config(mode=mode, rows=rows))
    co.async_request_refresh = lambda: asyncio.sleep(0)
    co.async_update_listeners = lambda: None
    return co, s

points = dict(zip(const.CHANNEL_KEYS, rows))
ratios = dict(zip(const.CHANNEL_KEYS, (55, 90, 15, 30, 85, 60, 50, 25)))

async def main():
    # read, save, clock, verify read that matches
    co, s = make([config(), "true", "A+", config(rows=rows)])
    await co.save_schedule(points, ratios)
    check("a held save raises nothing", True)
    check("the save is read back once", sum("read=config" in u for u, _ in s.calls) == 2)
    co.data = api.parse_config(config(rows=rows))
    check("stored curve equals the written one", co.curve_mismatch() == {})
    check("set points equal the ratios written", co.spectrum_pending() == {})

    # the fixture acknowledges but still holds the old curve, twice
    co, s = make([config(), "true", "A+", config(), config()])
    try:
        await co.save_schedule(points, ratios); check("a save that did not hold raises", False)
    except UpdateFailed as e:
        check("a save that did not hold raises", "not held" in str(e))
    check("the mismatch is reported against the intended curve", "b" in (co.curve_mismatch() or {}))

    # first read-back is early, second shows the curve
    co, s = make([config(), "true", "A+", config(), config(rows=rows)])
    await co.save_schedule(points, ratios)
    check("a late commit passes on the second look", True)

    # the read-back stalls: unverified, not a failure
    co, s = make([config(), "true", "A+", asyncio.TimeoutError(), asyncio.TimeoutError()])
    await co.save_schedule(points, ratios)
    check("a stalled read-back does not fail the save", True)

    # the fixture comes back in manual mode
    co, s = make([config(), "true", "A+", config(mode=0, rows=rows), config(mode=0, rows=rows)])
    try:
        await co.save_schedule(points, ratios); check("a wrong mode after the save raises", False)
    except UpdateFailed as e:
        check("a wrong mode after the save raises", "mode 0" in str(e))

    # manual save verifies the stored levels
    co, s = make([config(mode=0), "true", "A+", config(mode=0, levels=[5] * 8), config(mode=0, levels=[5] * 8)], mode=0)
    try:
        await co.save_manual({k: 0 for k in co.keys}); check("stored levels that differ raise", False)
    except UpdateFailed as e:
        check("stored levels that differ raise", "stored levels" in str(e))

    # nothing written yet / manual mode: not applicable
    co, _ = make([], rows=rows)
    check("no write since start reports unknown", co.curve_mismatch() is None and co.spectrum_pending() is None)
    co.last_written = points; co.last_ratios = ratios
    co.data = api.parse_config(config(mode=0, rows=rows))
    check("manual mode reports not-applicable", co.curve_mismatch() is None and co.spectrum_pending() is None)

    # a set-point edit in schedule mode is pending until the next write
    co, s = make([], rows=rows)
    co.last_written = points; co.last_ratios = dict(ratios)
    await co.set_channel("w", 40, context="ctx-user")
    check("a schedule-mode edit sends nothing", len(s.calls) == 0)
    check("the edit is flagged as not in the curve", co.spectrum_pending() == {"w": (40, 55)})
    check("the edit's context is handed over once", co.take_edit_context("w") == "ctx-user" and co.take_edit_context("w") is None)
    check("other channels carry no context", co.take_edit_context("b") is None)

    # ---- device -> config entry lookup ---------------------------------
    class New:  config_entry_id = "abc"
    class NewNone: config_entry_id = None
    class Old:  config_entries = {"x"}
    check("config_entry_id is used when present", pkg._entry_ids(New()) == ["abc"])
    check("a device without an entry yields none", pkg._entry_ids(NewNone()) == [])
    check("older cores fall back to config_entries", pkg._entry_ids(Old()) == ["x"])

asyncio.run(main())
print(f"\n{passes} passed, {fails} failed")
sys.exit(1 if fails else 0)
