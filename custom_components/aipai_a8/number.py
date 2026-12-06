"""Number entities: the channel and master levels as plain percentages.

The light entities are the same setpoints, but a light's more-info dialog is a
brightness slider, which is hard to land on a touch panel. A number with
mode=box shows the value in a text field with a spinner instead: type a
percentage and commit it once. Both views edit the coordinator's one model and
push through the same `set_channel` / `set_master`, so they never disagree and
the schedule-mode suppression applies to both.
"""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import A8ConfigEntry, A8Coordinator
from .entity import A8Entity


async def async_setup_entry(
    hass: HomeAssistant, entry: A8ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    entities: list[NumberEntity] = [A8MasterLevel(coordinator)]
    entities += [
        A8ChannelLevel(coordinator, key, name)
        for key, name in zip(coordinator.keys, coordinator.names, strict=True)
    ]
    async_add_entities(entities)


class _A8LevelBase(A8Entity, NumberEntity):
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_icon = "mdi:brightness-percent"


class A8ChannelLevel(_A8LevelBase):
    """One LED channel's set point, 0-100 %. The light entity of the same channel is the other view of it."""

    def __init__(self, coordinator: A8Coordinator, key: str, name: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = f"{name} level"
        self._attr_unique_id = f"{coordinator.serial}_{key}_level"

    @property
    def native_value(self) -> float:
        return float(self.coordinator.setpoint[self._key])

    async def async_set_native_value(self, value: float) -> None:
        # The channel's light entity is the same set point; pass this call's
        # context along so its state change carries the same user.
        await self.coordinator.set_channel(self._key, int(round(value)), context=self._context)


class A8MasterLevel(_A8LevelBase):
    """Whole-fixture intensity, 0-100 %. 0 is the master switched off; the stored intensity is kept for the next on."""

    _attr_translation_key = "master_level"

    def __init__(self, coordinator: A8Coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.serial}_master_level"

    @property
    def native_value(self) -> float:
        co = self.coordinator
        return float(co.master_pct) if co.master_on else 0.0

    async def async_set_native_value(self, value: float) -> None:
        pct = int(round(value))
        if pct <= 0:
            await self.coordinator.set_master(on=False)
        else:
            await self.coordinator.set_master(pct=pct, on=True)
