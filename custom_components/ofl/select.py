"""Camera framing: which pot the camera looks at (framing.py)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import ExtraStoredData, RestoredExtraData, RestoreEntity

from .coordinator import OflConfigEntry, OflCoordinator
from .entity import OflEntity, track_entities
from .framing import DEFAULT_FRAMING, FRAMINGS


async def async_setup_entry(
    hass: HomeAssistant, entry: OflConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    def build(c: OflCoordinator):
        return {
            pid: (lambda p=pid: CameraFramingSelect(c, p)) for pid, plant in c.data.plants.items() if plant.camera is not None
        }

    track_entities(entry, async_add_entities, build)


class CameraFramingSelect(OflEntity, SelectEntity, RestoreEntity):
    """Kept in Home Assistant: the device always sends the whole frame."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "camera_framing"
    _attr_options = list(FRAMINGS)

    def __init__(self, coordinator: OflCoordinator, plant_id: str) -> None:
        super().__init__(coordinator, plant_id, "select", "camera_framing")

    @property
    def current_option(self) -> str:
        return self.coordinator.framings.get(self.scope, DEFAULT_FRAMING)

    # Not the state itself: that is "unavailable" if HA stops while the device is offline.
    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        return RestoredExtraData({"framing": self.current_option})

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        stored: dict[str, Any] = data.as_dict() if (data := await self.async_get_last_extra_data()) else {}
        if stored.get("framing") in FRAMINGS:
            self._apply(stored["framing"])

    async def async_select_option(self, option: str) -> None:
        self._apply(option)

    def _apply(self, option: str) -> None:
        self.coordinator.framings[self.scope] = option
        self.coordinator.async_update_listeners()
