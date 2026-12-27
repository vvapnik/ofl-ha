"""Vitals (open-farm-link/docs/04-vitals.md) as sensors, plus the device clock source."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, LIGHT_LUX, UnitOfLength, UnitOfMass, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import OflConfigEntry, OflCoordinator, raw_unit
from .entity import GARDEN, SYSTEM, OflEntity, scopes, track_entities

# Capability Catalog sensor keys (docs/20-capability-catalog.md §20.1).
VITAL_DEVICE_CLASS: dict[str, SensorDeviceClass] = {
    "moisture": SensorDeviceClass.MOISTURE,
    "temp": SensorDeviceClass.TEMPERATURE,
    "humidity": SensorDeviceClass.HUMIDITY,
    "light": SensorDeviceClass.ILLUMINANCE,
    "weight": SensorDeviceClass.WEIGHT,
    "distance": SensorDeviceClass.DISTANCE,
}

# OFL carries the unit explicitly per entry (§4.2); map the catalog's names to HA's.
UNIT_MAP: dict[str, str] = {
    "percent": PERCENTAGE,
    "celsius": UnitOfTemperature.CELSIUS,
    "lux": LIGHT_LUX,
    "gram": UnitOfMass.GRAMS,
    "millimeter": UnitOfLength.MILLIMETERS,
}


async def async_setup_entry(
    hass: HomeAssistant, entry: OflConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    def build(c: OflCoordinator):
        factories = {"time_source": lambda: TimeSourceSensor(c)}
        for scope, data in scopes(c.data):
            for vtype in data.vitals:
                factories[f"{scope}/{vtype}"] = lambda s=scope, t=vtype: VitalSensor(c, s, t)
        for pid, plant in c.data.plants.items():
            if plant.watering is not None:
                for key in WATERING_TIMES:
                    factories[f"{pid}/{key}"] = lambda p=pid, k=key: WateringTimeSensor(c, p, k)
            if plant.moisture_cal is not None:
                factories[f"{pid}/moisture_raw"] = lambda p=pid: MoistureRawSensor(c, p)
        if c.data.level_cal is not None:
            factories[f"{SYSTEM}/level_raw"] = lambda: LevelRawSensor(c)
        return factories

    track_entities(entry, async_add_entities, build)


class VitalSensor(OflEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: OflCoordinator, scope: str, vital_type: str) -> None:
        super().__init__(coordinator, scope, "vital", vital_type)
        self._attr_translation_key = vital_type if vital_type in VITAL_DEVICE_CLASS or vital_type == "water_level" else "vital"
        self._attr_translation_placeholders = {"type": vital_type}
        declared = (self.scope_data.vitals.get(vital_type) or {}).get("unit") if self.scope_data else None
        unit, _ = raw_unit(self.scope_data, vital_type, declared) if self.scope_data else (declared, None)
        # A raw reading (uncalibrated device) is a bare count, not the
        # catalog's physical quantity — no device class that implies a unit.
        self._attr_device_class = VITAL_DEVICE_CLASS.get(vital_type) if unit == declared else None
        self._attr_native_unit_of_measurement = UNIT_MAP.get(unit, unit)
        if unit == "percent":
            # Shown as whole percent; the state keeps the measured value.
            self._attr_suggested_display_precision = 0

    @property
    def available(self) -> bool:
        return super().available and self.key in self.scope_data.vitals

    @property
    def native_value(self) -> float | None:
        entry = self.scope_data.vitals.get(self.key) if self.scope_data else None
        return entry["value"] if entry else None


class TimeSourceSensor(OflEntity, SensorEntity):
    """docs/16-rest-api.md §16.6 — ``none`` means time-window Scenarios can't evaluate."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["ntp", "manual", "none"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "time_source"

    def __init__(self, coordinator: OflCoordinator) -> None:
        super().__init__(coordinator, GARDEN, "diag", "time_source")

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.time.get("source")


WATERING_TIMES = ("last_watered_at", "next_check_at")


class WateringTimeSensor(OflEntity, SensorEntity):
    """When the Plant last got water, and when the Head Device next checks if it needs some."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: OflCoordinator, plant_id: str, key: str) -> None:
        super().__init__(coordinator, plant_id, "watering", key)
        self._attr_translation_key = key
        self._shown: datetime | None = None

    @property
    def available(self) -> bool:
        return super().available and self.plant.watering is not None

    @property
    def native_value(self) -> datetime | None:
        text = (self.plant.watering or {}).get(self.key) if self.plant else None
        value = dt_util.parse_datetime(text) if text else None
        # The device counts down to the check in whole seconds, so the same
        # moment comes out a second earlier or later on each poll.
        if value and self._shown and abs(value - self._shown) <= timedelta(seconds=3):
            return self._shown
        self._shown = value
        return value


class MoistureRawSensor(OflEntity, SensorEntity):
    """The pot's raw moisture reading — what the calibrate buttons capture."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "moisture_raw"

    def __init__(self, coordinator: OflCoordinator, plant_id: str) -> None:
        super().__init__(coordinator, plant_id, "diag", "moisture_raw")

    @property
    def available(self) -> bool:
        return super().available and self.plant.moisture_cal is not None

    @property
    def native_value(self) -> int | None:
        cal = self.plant.moisture_cal if self.plant else None
        return cal.raw if cal else None



class LevelRawSensor(OflEntity, SensorEntity):
    """The tank level sensor's raw reading — what the tank calibrate buttons capture."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "level_raw"

    def __init__(self, coordinator: OflCoordinator) -> None:
        super().__init__(coordinator, SYSTEM, "diag", "level_raw")

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.level_cal is not None

    @property
    def native_value(self) -> int | None:
        cal = self.coordinator.data.level_cal
        return cal.raw if cal else None
