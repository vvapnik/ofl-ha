"""Diagnostics — never leak the credential or let a dump pair someone else."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import HomeAssistant

from .cameras import camera_of, cameras
from .const import CONF_TOKEN
from .coordinator import OflConfigEntry

TO_REDACT = {CONF_TOKEN, CONF_PASSWORD}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: OflConfigEntry) -> dict[str, Any]:
    data = entry.runtime_data.data
    linked = {pid: camera_of(entry.runtime_data, pid) for pid in data.plants}
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "garden": data.garden,
        "preferences": data.preferences,
        "time": data.time,
        "system": asdict(data.system),
        "cameras": {
            c.camera_id: {"address": c.client.base_url, "plant_id": c.plant_id} for c in cameras(hass).known.values()
        },
        "linked_cameras": {pid: c.camera_id for pid, c in linked.items() if c},
        "plants": {pid: asdict(p) for pid, p in data.plants.items()},
    }
