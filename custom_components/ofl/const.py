"""Constants for the Open Farm Link integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "ofl"

CONF_FINGERPRINT: Final = "fingerprint"  # "sha256//<base64 SPKI hash>", docs/22-security.md §22.2
CONF_GARDEN_ID: Final = "garden_id"
CONF_CLIENT_ID: Final = "client_id"
CONF_TOKEN: Final = "token"
CONF_AUTH_METHOD: Final = "auth_method"  # "token" | "password"
CONF_WATER_SECONDS: Final = "water_seconds"
CONF_SYNC_TIME: Final = "sync_time"
CONF_PHOTO_MINUTES: Final = "photo_minutes"  # 0: only on request
# Bench mode: plain HTTP, no pinning, no credentials — for Head Device
# firmware that predates docs/22-security.md (no TXT ``pair=``). Never the
# default; the user confirms it explicitly in the config flow.
CONF_INSECURE: Final = "insecure"

DEFAULT_PORT: Final = 443  # docs/16-rest-api.md §16.1
DEFAULT_INSECURE_PORT: Final = 80
DEFAULT_SCAN_INTERVAL: Final = timedelta(minutes=2)
DEFAULT_WATER_SECONDS: Final = 5
DEFAULT_SYNC_TIME: Final = True
DEFAULT_PHOTO_MINUTES: Final = 5
# A rule change makes the Head Device act within a second or two; by then the
# new state is worth reading.
RULE_EFFECT_DELAY: Final = 3

# Name this integration's own credential carries on the Head Device
# (visible in GET /garden/clients, §22.6).
CLIENT_NAME: Final = "Home Assistant"

ZEROCONF_TYPE: Final = "_ofl._tcp.local."
CAMERA_ZEROCONF_TYPE: Final = "_ofl-camera._tcp.local."  # docs/23-camera.md §23.2

# What a Plant must have for an automation to work: all of these Capability
# Catalog keys, as the generic Scenarios require them (docs/11 §11.2). The Grow Profile always carries every `*_enabled`
# flag (docs/08 §8.3), whether or not the hardware can do it. The catalog has
# no climate actuator yet, so that one (empty) is never offered.
AUTOMATION_NEEDS: Final[dict[str, frozenset[str]]] = {
    "watering_enabled": frozenset({"valve", "moisture"}),
    "lighting_enabled": frozenset({"dimmer"}),
    "climate_enabled": frozenset(),
}

# Capability Catalog (open-farm-link/docs/20-capability-catalog.md §20.2):
# actuators whose unit is "binary" become switches; the rest become numbers.
BINARY_ACTUATOR_UNIT: Final = "binary"

FRONTEND_URL_BASE: Final = "/ofl_static"
CARD_FILENAME: Final = "ofl-garden-card.js"
