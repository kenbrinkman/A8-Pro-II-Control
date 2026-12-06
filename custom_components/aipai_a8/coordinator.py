"""Polling coordinator + the in-memory light model.

The fixture does not report its live output (`read=config` returns the *stored*
levels). So this coordinator owns the model of what the light is doing:

  effective[ch] = setpoint[ch] * master_pct / 100   (0 when the master is off)

Channel entities edit `setpoint`, the master entity edits `master_pct` /
`master_on`, and both call `push_*` to send the effective values to the light.
Entities restore their last state on HA restart and write it back in here.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    A8Client,
    A8Config,
    A8ConnectionError,
    A8Error,
    blob_from_config,
    channel_names,
    schedule_rows,
    level_mismatch,
    tz_string,
)
from .const import (
    CHANNEL_KEYS,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MISMATCH_TOLERANCE_PCT,
    VERIFY_RETRY_DELAY,
)

_LOGGER = logging.getLogger(__name__)

A8ConfigEntry = ConfigEntry["A8Coordinator"]


class A8Coordinator(DataUpdateCoordinator[A8Config]):
    """Polls read=config and holds the channel model."""

    config_entry: A8ConfigEntry

    # The curve and spectrum ratios of the last schedule this coordinator wrote,
    # held in memory only: None until the first set_schedule after a restart.
    last_written: dict[str, list[int]] | None = None
    last_ratios: dict[str, int] | None = None
    # Context of a set-point edit made through one entity (the number), handed
    # to the channel's other entity (the light) so both state changes carry the
    # user who made it. Without this the light's update is context-less and an
    # automation watching it cannot tell a hand edit from a restored state.
    _edit_context: dict[str, Any] | None = None

    def __init__(
        self,
        hass: HomeAssistant,
        entry: A8ConfigEntry,
        client: A8Client,
        initial: A8Config,
        serial: str,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {client.host}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.client = client
        self.serial = serial
        self.channels = initial.channels
        self.model = initial.model
        self.keys: tuple[str, ...] = CHANNEL_KEYS[: self.channels]
        self.names: tuple[str, ...] = channel_names(initial.model, self.channels)

        # Model of the light's live output. Seeded from the stored config so a
        # fresh install starts in agreement with the fixture.
        self.setpoint: dict[str, int] = {
            k: initial.levels_pct[i] for i, k in enumerate(self.keys)
        }
        self.last_nonzero: dict[str, int] = {
            k: (v if v > 0 else 50) for k, v in self.setpoint.items()
        }
        self.master_pct: int = 100
        self.master_on: bool = True
        self.data = initial
        self._offline = False

    # ---- model -----------------------------------------------------------

    def effective_pct(self, key: str) -> int:
        if not self.master_on:
            return 0
        return int(round(self.setpoint[key] * self.master_pct / 100))

    def believed_levels(self) -> dict[str, int]:
        """What HA thinks the LEDs are doing, per channel."""
        return {k: self.effective_pct(k) for k in self.keys}

    def stored_levels(self) -> dict[str, int] | None:
        """What the fixture will re-apply from flash, per channel."""
        if self.data is None:
            return None
        return {
            k: self.data.levels_pct[i]
            for i, k in enumerate(self.keys)
            if i < len(self.data.levels_pct)
        }

    def level_mismatch(self) -> dict[str, tuple[int, int]] | None:
        """Channels where the stored config disagrees with HA's belief.

        Only meaningful in manual mode. There, the stored levels are what the
        firmware re-applies on its own timer (and after a reboot), while HA's
        master and channel sliders write live values that flash never sees. When
        the two disagree, the fixture is going to walk away from what the
        dashboard shows -- silently, because the lights are `assumed_state` and
        nothing reads back the live output. Returns {channel: (believed, stored)}
        for the channels that differ, {} when they agree, and None when there is
        nothing to compare (no poll yet, or the fixture is running its own
        schedule and HA's live model does not apply).
        """
        stored = self.stored_levels()
        if stored is None or self.data is None or self.data.mode == 1:
            return None
        return level_mismatch(self.believed_levels(), stored, MISMATCH_TOLERANCE_PCT)

    def stored_schedule(self) -> dict[str, list[int]] | None:
        """The 24-point curve the fixture holds in flash, per channel."""
        if self.data is None:
            return None
        rows = schedule_rows(self.data)
        if rows is None:
            return None
        return {k: rows[i] for i, k in enumerate(self.keys) if i < len(rows)}

    def curve_mismatch(self) -> dict[str, tuple[list[int], list[int]]] | None:
        """Channels whose stored curve is not the one this coordinator last wrote.

        {channel: (written, stored)} for the rows that differ, {} when the
        fixture holds exactly what was written, None when there is nothing to
        compare: the fixture is in manual mode, nothing has been written since
        Home Assistant started, or the stored curve could not be read.
        """
        if self.data is None or self.data.mode != 1 or self.last_written is None:
            return None
        stored = self.stored_schedule()
        if stored is None:
            return None
        return {
            k: (self.last_written[k], stored[k])
            for k in self.keys
            if k in self.last_written and k in stored and self.last_written[k] != stored[k]
        }

    def spectrum_pending(self) -> dict[str, tuple[int, int]] | None:
        """Channel set points that differ from the ratios of the last curve written.

        In schedule mode a set-point edit changes Home Assistant's model and
        sends nothing; the fixture keeps the curve it has until the next
        set_schedule. {channel: (set point, ratio written)} for those, {} when
        they agree, None in manual mode or before the first write.
        """
        if self.data is None or self.data.mode != 1 or self.last_ratios is None:
            return None
        return {
            k: (self.setpoint[k], self.last_ratios[k])
            for k in self.keys
            if k in self.last_ratios and self.setpoint[k] != self.last_ratios[k]
        }

    def take_edit_context(self, key: str) -> Any | None:
        """Hand over (once) the context of the latest edit to this channel."""
        if not self._edit_context:
            return None
        return self._edit_context.pop(key, None)

    # ---- writes ----------------------------------------------------------

    def _live_sets_reach_the_led(self) -> bool:
        """False while the fixture is running its own stored curve.

        In schedule mode the firmware re-applies the stored curve on its own
        timer, so a live `?w=` set is inert -- at best it flickers the output
        until the next re-apply. Sending them anyway costs eight HTTP requests
        per fixture for no effect, and a burst of those across three fixtures is
        the documented way to reboot one. So keep the model in sync and skip the
        wire. Same reasoning the reconnect re-send already uses.
        """
        return self.data is None or self.data.mode != 1

    async def push_channel(self, key: str) -> None:
        """Send one channel's effective level."""
        if not self._live_sets_reach_the_led():
            _LOGGER.debug("%s: schedule mode, not sending live %s", self.client.host, key)
            self.async_update_listeners()
            return
        try:
            await self.client.set_channel_pct(key, self.effective_pct(key))
        except A8Error as err:
            raise UpdateFailed(f"set {key} failed: {err}") from err
        self.async_update_listeners()

    async def push_all(self) -> None:
        """Send every channel's effective level (master changes, sync)."""
        if not self._live_sets_reach_the_led():
            _LOGGER.debug("%s: schedule mode, not sending live levels", self.client.host)
            self.async_update_listeners()
            return
        try:
            await self.client.set_channels_pct(
                {k: self.effective_pct(k) for k in self.keys}
            )
        except A8Error as err:
            raise UpdateFailed(f"set all failed: {err}") from err
        self.async_update_listeners()

    async def set_channel(self, key: str, pct: int, context: Any | None = None) -> None:
        pct = max(0, min(100, int(pct)))
        if context is not None:
            if self._edit_context is None:
                self._edit_context = {}
            self._edit_context[key] = context
        self.setpoint[key] = pct
        if pct > 0:
            self.last_nonzero[key] = pct
        await self.push_channel(key)

    async def channel_on(self, key: str) -> None:
        await self.set_channel(key, self.last_nonzero[key])

    async def channel_off(self, key: str) -> None:
        await self.set_channel(key, 0)

    async def set_master(self, pct: int | None = None, on: bool | None = None) -> None:
        if pct is not None:
            self.master_pct = max(0, min(100, int(pct)))
        if on is not None:
            self.master_on = on
        await self.push_all()

    # ---- persistence (save= — flash writes, use sparingly) ----------------

    def _local_tz(self) -> str:
        offset = dt_util.now().utcoffset()
        return tz_string(offset.total_seconds() if offset else 0)

    def _not_this_fixture(self, cfg: A8Config) -> str | None:
        """Why a parsed reply cannot be this fixture's config, or None if it can."""
        if cfg.channels != self.channels:
            return f"{cfg.channels} channels, expected {self.channels}"
        if cfg.serial and self.serial and cfg.serial != self.serial:
            return f"serial {cfg.serial}, expected {self.serial}"
        return None

    async def _save(self, **overrides) -> None:
        """Rebuild the stored config from a fresh read=config, apply overrides, save.

        Reading first preserves what we don't manage (fan thresholds, timers).
        The fixture applies its timezone to the clock only when the clock is
        (re)sent, so the clock is always re-sent after a save.

        If that read fails the save falls back to the last good poll rather than
        giving up: the only fields it supplies are ones this integration does not
        change (fan thresholds, timers, and the untouched half of levels vs
        schedule), and they are at most one poll interval stale. Losing a whole
        photoperiod write because one read stalled is the worse trade -- it is
        what left the tank dark on 04 Sep 2026.
        """
        try:
            cfg = await self.client.get_config()
        except A8Error as err:
            if self.data is None:
                raise UpdateFailed(
                    f"{self.client.host}: read before save failed and no cached config: {err}"
                ) from err
            _LOGGER.warning(
                "%s: read before save failed (%s); saving from the last poll instead",
                self.client.host,
                err,
            )
            cfg = self.data
        else:
            # The poll refuses a reply that is not this fixture's (wrong serial)
            # or not its shape (a reply one field short parses as a 6-channel
            # light). This read feeds a flash write, so hold it to the same bar
            # and fall back to the last good poll the same way.
            problem = self._not_this_fixture(cfg)
            if problem and self.data is not None:
                _LOGGER.warning(
                    "%s: read before save was not usable (%s); saving from the last poll instead",
                    self.client.host,
                    problem,
                )
                cfg = self.data
            elif problem:
                raise UpdateFailed(
                    f"{self.client.host}: read before save was not usable and no cached config: {problem}"
                )
        overrides.setdefault("timezone", self._local_tz())
        blob = blob_from_config(cfg, **overrides)
        try:
            await self.client.save_config(blob)
        except A8Error as err:
            raise UpdateFailed(f"{self.client.host}: save failed: {err}") from err
        try:
            await self.client.set_clock(int(time.time()))
        except A8Error as err:
            raise UpdateFailed(
                f"{self.client.host}: config saved, but setting the clock failed: {err}"
            ) from err
        await self._verify_save(overrides)
        _LOGGER.info(
            "%s: saved mode=%s tz=%s", self.client.host, overrides.get("mode", cfg.mode), overrides["timezone"]
        )
        await self.async_request_refresh()

    async def _verify_save(self, overrides: dict[str, Any]) -> None:
        """Read the configuration back and check the fixture holds what was sent.

        The firmware answers `true` to a save; that says the request was
        accepted, not what is in flash. A read that fails or is not usable
        leaves the save unverified (logged, not raised): the write itself was
        acknowledged, and raising would make every caller write flash again
        over a stalled read. A read that succeeds and differs is a failure.
        """
        problems: list[str] = []
        # Two looks, a moment apart: a read that lands while the firmware is
        # still committing must not be reported as a save that did not hold.
        for attempt in (1, 2):
            if attempt == 2:
                await asyncio.sleep(VERIFY_RETRY_DELAY)
            try:
                after = await self.client.get_config()
            except A8Error as err:
                _LOGGER.warning("%s: save not verified, read-back failed: %s", self.client.host, err)
                return
            if self._not_this_fixture(after):
                _LOGGER.warning("%s: save not verified, read-back was not usable", self.client.host)
                return
            problems = []
            if "mode" in overrides and after.mode != overrides["mode"]:
                problems.append(f"mode {after.mode}, sent {overrides['mode']}")
            if "schedule" in overrides and schedule_rows(after) != [
                [max(0, min(100, int(p))) for p in row] for row in overrides["schedule"]
            ]:
                problems.append("stored curve differs from the one sent")
            if "levels_pct" in overrides and list(after.levels_pct) != [
                max(0, min(100, int(v))) for v in overrides["levels_pct"]
            ]:
                problems.append(f"stored levels {after.levels_pct}, sent {overrides['levels_pct']}")
            if not problems:
                return
        raise UpdateFailed(
            f"{self.client.host}: save was acknowledged but not held: " + "; ".join(problems)
        )

    async def save_schedule(
        self, points: dict[str, list[int]], ratios: dict[str, float] | None = None
    ) -> None:
        """Store a 24-point curve per channel and put the fixture in schedule mode.

        The fixture then runs the photoperiod itself (survives reboots, no
        polling needed). Channels not in `points` get a flat zero row.
        """
        rows = [list(points.get(k, [0] * 24)) for k in self.keys]
        # Recorded before the write: if the save then fails or is not held, the
        # curve-mismatch sensor reports the fixture against what was intended.
        self.last_written = {k: rows[i] for i, k in enumerate(self.keys)}
        self.last_ratios = (
            None if ratios is None else {k: int(round(float(ratios.get(k, 0)))) for k in self.keys}
        )
        await self._save(mode=1, schedule=rows)

    async def save_manual(self, levels: dict[str, int] | None = None) -> None:
        """Put the fixture in manual mode with these stored levels.

        `levels` omitted = HA's current effective levels (what the LEDs are
        doing now). All zeros = parked dark; the fixture stays dark through
        reboots and its own re-apply cycle.
        """
        if levels is None:
            levels = {k: self.effective_pct(k) for k in self.keys}
        lv = [int(levels.get(k, 0)) for k in self.keys]
        await self._save(mode=0, levels_pct=lv)

    async def sync_clock(self) -> None:
        await self.client.set_clock(int(time.time()))
        await self.async_request_refresh()

    # ---- polling ---------------------------------------------------------

    async def _async_update_data(self) -> A8Config:
        try:
            cfg = await self.client.get_config()
        except A8ConnectionError as err:
            self._offline = True
            raise UpdateFailed(f"{self.client.host} unreachable: {err}") from err
        except A8Error as err:
            # The firmware occasionally answers "A+" instead of a config string.
            # The light is clearly alive, so keep the last good data.
            _LOGGER.debug("%s: transient non-config reply (%s), keeping last data", self.client.host, err)
            return self.data

        # A reply that parses but carries the wrong serial is a misaligned or
        # half-written answer, not this fixture. Keep the last good data.
        problem = self._not_this_fixture(cfg)
        if problem:
            _LOGGER.debug(
                "%s: config reply has %s; keeping last data", self.client.host, problem
            )
            return self.data

        # A dropped temperature reading (see _plausible_temp) should not blank
        # the sensor or land in history as a spike -- hold the previous value.
        if cfg.temperature is None and self.data is not None and self.data.temperature is not None:
            cfg = replace(cfg, temperature=self.data.temperature)

        if self._offline:
            # The fixture was unreachable and is back: it has almost certainly
            # rebooted, and a rebooted A8 comes up at its *stored* levels
            # (factory: everything 50 %, switch on). Re-assert what HA believes —
            # unless it is running its own stored schedule, which is exactly
            # what we want after a reboot.
            self._offline = False
            if cfg.mode == 1:
                return cfg
            _LOGGER.info("%s back online; re-sending channel levels", self.client.host)
            try:
                await self.client.set_channels_pct(
                    {k: self.effective_pct(k) for k in self.keys}
                )
            except A8Error as err:
                _LOGGER.warning("%s: re-send after reconnect failed: %s", self.client.host, err)
        return cfg
