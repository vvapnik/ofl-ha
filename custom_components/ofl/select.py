"""Camera settings: its framing (framing.py) and, if nothing else tells, which camera it is (cameras.py)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import ExtraStoredData, RestoredExtraData, RestoreEntity

from .api import OflError
from .cameras import camera_of, cameras, needs_choice, update_listeners
from .const import DOMAIN
from .coordinator import OflConfigEntry, OflCoordinator
from .entity import OflEntity, track_entities, unique_id_for
from .framing import DEFAULT_FRAMING, FRAMINGS


async def async_setup_entry(
    hass: HomeAssistant, entry: OflConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    # A choice made before a restart: its entity has to come back to restore it,
    # even while only one camera has been discovered yet.
    registry = er.async_get(hass)
    known_choices = {
        pid
        for pid in entry.runtime_data.data.plants
        if registry.async_get_entity_id("select", DOMAIN, unique_id_for(entry.unique_id or "", pid, "select", "camera"))
    }

    def build(c: OflCoordinator):
        factories = {}
        for pid in c.data.plants:
            if c.has_camera(pid):
                factories[pid] = lambda p=pid: CameraFramingSelect(c, p)
            if needs_choice(c, pid) or pid in known_choices:
                factories[f"{pid}/camera"] = lambda p=pid: CameraSelect(c, p)
        return factories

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


class CameraSelect(OflEntity, SelectEntity, RestoreEntity):
    """Which of several cameras watches this Plant, while no camera says so itself."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "camera"

    def __init__(self, coordinator: OflCoordinator, plant_id: str) -> None:
        super().__init__(coordinator, plant_id, "select", "camera")

    @property
    def available(self) -> bool:
        return super().available and needs_choice(self.coordinator, self.scope)

    @property
    def options(self) -> list[str]:
        return sorted(c.camera_id for c in cameras(self.hass).unassigned)

    @property
    def current_option(self) -> str | None:
        camera = camera_of(self.coordinator, self.scope)
        return camera.camera_id if camera and not camera.plant_id else None

    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        return RestoredExtraData({"camera": cameras(self.hass).chosen.get(self.scope)})

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        stored: dict[str, Any] = data.as_dict() if (data := await self.async_get_last_extra_data()) else {}
        if stored.get("camera") and self.scope not in cameras(self.hass).chosen:
            self._apply(stored["camera"])

    async def async_select_option(self, option: str) -> None:
        if option == self.current_option:
            return self._apply(option)
        shown = self.coordinator.photos.pop(self.scope, None)
        self._apply(option)  # the first choice adds the Photo entity, which takes its own first picture
        if shown is not None:
            try:
                await self.coordinator.async_take_photo(self.scope)
            except OflError as err:
                raise HomeAssistantError(f"The camera did not deliver a picture: {err}") from err

    def _apply(self, option: str) -> None:
        cameras(self.hass).chosen[self.scope] = option
        update_listeners(self.hass)
