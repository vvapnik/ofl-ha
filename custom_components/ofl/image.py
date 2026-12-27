"""The last picture of a Plant (open-farm-link/docs/23-camera.md).

An image entity, not a camera: a dashboard re-fetches a camera every few
seconds while it is open, and every picture wakes the sensor, warms it and
occupies the device's only connection. This one changes every few minutes
(option ``photo_minutes``) while the Plant's light is on, when someone presses
"Take photo", and once at startup so that it isn't empty.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .api import OflError
from .const import CONF_PHOTO_MINUTES, DEFAULT_PHOTO_MINUTES
from .coordinator import OflConfigEntry, OflCoordinator
from .entity import OflEntity, track_entities
from .framing import DEFAULT_FRAMING, FRAMINGS, crop

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: OflConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    def build(c: OflCoordinator):
        return {
            pid: (lambda p=pid: PhotoImage(hass, c, p)) for pid in c.data.plants if c.has_camera(pid)
        }

    track_entities(entry, async_add_entities, build)


class PhotoImage(OflEntity, ImageEntity):
    _attr_content_type = "image/jpeg"
    _attr_translation_key = "photo"

    def __init__(self, hass: HomeAssistant, coordinator: OflCoordinator, plant_id: str) -> None:
        OflEntity.__init__(self, coordinator, plant_id, "image", "photo")
        ImageEntity.__init__(self, hass)
        self._taking = False
        self._update_timestamp()

    @property
    def _framing(self) -> str:
        return self.coordinator.framings.get(self.scope, DEFAULT_FRAMING)

    def _update_timestamp(self) -> None:
        # A frontend only loads the image again when this changes, so each
        # framing of the same photo gets a time of its own, microseconds apart.
        photo = self.coordinator.photos.get(self.scope)
        offset = timedelta(microseconds=list(FRAMINGS).index(self._framing))
        self._attr_image_last_updated = photo.taken + offset if photo else None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_timestamp()
        super()._handle_coordinator_update()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.scope not in self.coordinator.photos:
            # In the background: a picture takes seconds, setup must not wait.
            self.coordinator.config_entry.async_create_background_task(self.hass, self._take(), "ofl first photo")
        minutes = self.coordinator.config_entry.options.get(CONF_PHOTO_MINUTES, DEFAULT_PHOTO_MINUTES)
        if minutes:
            self.async_on_remove(
                async_track_time_interval(
                    self.hass, self._scheduled_photo, timedelta(minutes=minutes), cancel_on_shutdown=True
                )
            )

    async def _scheduled_photo(self, _now: datetime) -> None:
        # The last picture by light stays until morning instead of a black one.
        if not self.available or not self.coordinator.camera_ready(self.scope):
            return
        if not self.coordinator.light_is_off(self.scope):
            await self._take()

    async def _take(self) -> None:
        if self._taking:  # a slow transfer may outlast the interval
            return
        self._taking = True
        try:
            await self.coordinator.async_take_photo(self.scope)
        except OflError as err:
            _LOGGER.warning("No picture of %s: %s", self.scope, err)
        finally:
            self._taking = False

    async def async_image(self) -> bytes | None:
        photo = self.coordinator.photos.get(self.scope)
        return await self.hass.async_add_executor_job(crop, photo.jpeg, self._framing) if photo else None
