"""Open Farm Link — Home Assistant as an OFL Control Panel.

One config entry per Head Device (= one Garden, open-farm-link/docs/12-garden.md
§12.2). Talks the local HTTPS binding directly; see api.py for the transport
rules and coordinator.py for polling.
"""

from __future__ import annotations

import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.typing import ConfigType

from . import websocket
from .api import OflClient, OflError
from .const import (
    CARD_FILENAME,
    CONF_CLIENT_ID,
    CONF_FINGERPRINT,
    CONF_INSECURE,
    CONF_TOKEN,
    DOMAIN,
    FRONTEND_URL_BASE,
)
from .coordinator import OflConfigEntry, OflCoordinator
from .entity import garden_device_info

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.IMAGE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the Lovelace card from the integration itself and load it on every dashboard."""
    websocket.async_register(hass)
    _register_services(hass)
    # Both are always loaded in a real install (default_config); a bare
    # test harness has neither the frontend nor its extra-module registry.
    if hass.http is not None and "frontend" in hass.config.components:
        frontend_dir = Path(__file__).parent / "frontend"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(FRONTEND_URL_BASE, str(frontend_dir), cache_headers=False)]
        )
        add_extra_js_url(hass, f"{FRONTEND_URL_BASE}/{CARD_FILENAME}")
    return True


SERVICE_SET_MOISTURE_CALIBRATION = "set_moisture_calibration"


def _register_services(hass: HomeAssistant) -> None:
    """Batch calibration: pots of one batch share sensor PCBA and wall, so one
    dry/wet pair measured on a reference pot goes to every pot at once."""

    async def set_moisture_calibration(call: ServiceCall) -> None:
        dry, wet = call.data["dry_raw"], call.data["wet_raw"]
        if dry == wet:
            raise HomeAssistantError("dry_raw and wet_raw must differ")
        updated = 0
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            coordinator: OflCoordinator = entry.runtime_data
            for pid, plant in coordinator.data.plants.items():
                if plant.moisture_cal is None:
                    continue
                try:
                    await coordinator.async_set_moisture_points(pid, dry=dry, wet=wet)
                except OflError as err:
                    raise HomeAssistantError(f"{entry.title} / {plant.name}: {err}") from err
                updated += 1
        if updated == 0:
            raise HomeAssistantError("No pot with a raw moisture sensor found")

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_MOISTURE_CALIBRATION,
        set_moisture_calibration,
        schema=vol.Schema(
            {
                vol.Required("dry_raw"): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
                vol.Required("wet_raw"): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
            }
        ),
    )


def _client_for(entry: OflConfigEntry) -> OflClient:
    d = entry.data
    return OflClient(
        d[CONF_HOST],
        d[CONF_PORT],
        fingerprint=d.get(CONF_FINGERPRINT),
        token=d.get(CONF_TOKEN),
        username=d.get(CONF_USERNAME),
        password=d.get(CONF_PASSWORD),
        insecure=d.get(CONF_INSECURE, False),
    )


async def async_setup_entry(hass: HomeAssistant, entry: OflConfigEntry) -> bool:
    client = _client_for(entry)
    coordinator = OflCoordinator(hass, entry, client)
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await client.close()
        raise
    entry.runtime_data = coordinator
    # The Garden device first, so Plant devices can be linked to it (entity.py).
    coordinator.garden_device_id = (
        dr.async_get(hass)
        .async_get_or_create(
            config_entry_id=entry.entry_id, **garden_device_info(entry.unique_id or "", coordinator.data.garden)
        )
        .id
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_options))
    return True


async def _async_reload_on_options(hass: HomeAssistant, entry: OflConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: OflConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        entry.runtime_data.async_cancel_rule_refresh()
        await entry.runtime_data.client.close()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: OflConfigEntry) -> None:
    """Free our credential slot on the device (§22.6) — best effort, the device may be gone."""
    client_id = entry.data.get(CONF_CLIENT_ID)
    if not client_id:
        return
    client = _client_for(entry)
    try:
        await client.delete_client(client_id)
        _LOGGER.info("Revoked Home Assistant's credential %s on %s", client_id, entry.title)
    except OflError as err:
        _LOGGER.warning("Could not revoke credential %s on %s: %s", client_id, entry.title, err)
    finally:
        await client.close()


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: OflConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow removing a Plant device only once the Plant is gone from the Garden.

    Plants come and go with hardware (docs/16-rest-api.md §16.1); the API can't delete one.
    """
    data = entry.runtime_data.data
    for domain, identifier in device.identifiers:
        if domain != DOMAIN:
            continue
        _, _, plant_id = identifier.partition(":plant:")
        if plant_id and plant_id not in data.plants:
            return True
    return False
