"""Cameras with an address of their own (open-farm-link/docs/23-camera.md §23.2).

On a rack the light module with the camera is only one module of the Head
Device's bus, so pictures come from the camera itself. Home Assistant's own
zeroconf discovery finds it and the config flow notes it here; nothing is
added to the user's devices.

Which Plant it watches, in this order:

1. the ``plant_id`` it advertises, which the Head Device wrote to it;
2. the camera the user chose for the Plant (select.py), while it has none;
3. the only camera without a ``plant_id``, if exactly one Plant with a camera
   module is still without a picture.

The link is worked out anew every time, never stored: a second camera, another
rack or a ``plant_id`` that turns up later must be able to undo rule 3.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.util.hass_dict import HassKey

from .api import OflClient
from .const import DEFAULT_INSECURE_PORT, DOMAIN

if TYPE_CHECKING:
    from .coordinator import OflCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass
class Camera:
    camera_id: str  # TXT garden_id: the camera device's own identity
    client: OflClient  # shared by all Plants: the device takes one connection (§16.3)
    plant_id: str | None


@dataclass
class Cameras:
    known: dict[str, Camera] = field(default_factory=dict)
    chosen: dict[str, str] = field(default_factory=dict)  # plant_id → camera_id, kept by select.py

    @property
    def unassigned(self) -> list[Camera]:
        return [c for c in self.known.values() if not c.plant_id]


_KEY: HassKey[Cameras] = HassKey(f"{DOMAIN}_cameras")


@callback
def cameras(hass: HomeAssistant) -> Cameras:
    return hass.data.setdefault(_KEY, Cameras())


@callback
def note(hass: HomeAssistant, info: ZeroconfServiceInfo) -> None:
    """Remember a discovered camera, or follow it to a new address or Plant."""
    camera_id = info.properties.get("garden_id")
    if not camera_id:
        return
    if info.properties.get("pair"):
        # Needs a pairing of its own (docs/23 §23.4). No such camera exists yet.
        _LOGGER.warning("Camera %s requires pairing, which is not supported yet", camera_id)
        return
    known = cameras(hass).known
    port = info.port or DEFAULT_INSECURE_PORT
    old = known.get(camera_id)
    same_address = old is not None and (old.client.host, old.client.port) == (info.host, port)
    client = old.client if same_address else OflClient(info.host, port, insecure=True)
    known[camera_id] = Camera(camera_id, client, info.properties.get("plant_id") or None)
    update_listeners(hass)


@callback
def update_listeners(hass: HomeAssistant) -> None:
    """A link may change for any Garden's Plants, not only the one just touched."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        entry.runtime_data.async_update_listeners()


@callback
def needs_choice(coordinator: OflCoordinator, plant_id: str) -> bool:
    """Several cameras could be this Plant's, and none of them says so."""
    plant = coordinator.data.plants.get(plant_id)
    store = cameras(coordinator.hass)
    return (
        _is_waiting(plant_id, plant, store)
        and bool(store.unassigned)
        and (plant_id in store.chosen or _only_candidate(coordinator, plant_id, store) is None)
    )


@callback
def camera_of(coordinator: OflCoordinator, plant_id: str) -> Camera | None:
    """The separate camera that watches this Plant, if it is known."""
    store = cameras(coordinator.hass)
    for camera in store.known.values():
        if camera.plant_id == plant_id:
            return camera
    if not _is_waiting(plant_id, coordinator.data.plants.get(plant_id), store):
        return None
    if plant_id in store.chosen:
        # Not found (yet), e.g. right after a restart: don't guess another one.
        chosen = store.known.get(store.chosen[plant_id])
        return chosen if chosen is not None and not chosen.plant_id else None
    return _only_candidate(coordinator, plant_id, store)


def _is_waiting(plant_id: str, plant: Any, store: Cameras) -> bool:
    """Has a camera module, but no device has said that it is this Plant's camera."""
    return (
        plant is not None
        and plant.camera is None
        and plant.camera_module is not None
        and all(c.plant_id != plant_id for c in store.known.values())
    )


def _only_candidate(coordinator: OflCoordinator, plant_id: str, store: Cameras) -> Camera | None:
    taken = {camera_id for pid, camera_id in store.chosen.items() if pid != plant_id}
    free = [c for c in store.unassigned if c.camera_id not in taken]
    if len(free) != 1:
        return None
    coordinators = {
        coordinator,
        *(e.runtime_data for e in coordinator.hass.config_entries.async_loaded_entries(DOMAIN)),
    }
    for other in coordinators:
        for pid, plant in other.data.plants.items():
            if (other, pid) == (coordinator, plant_id) or pid in store.chosen:
                continue
            if _is_waiting(pid, plant, store):
                return None
    return free[0]
