"""Bench mode: firmware without docs/22 security (open-farm-link-esp32 as of 2026-11).

The fake device below answers the way that firmware does (captured from the
real rig on 2026-11-10): plain HTTP, no auth, no TXT ``pair=``, ``garden_id``
from the MAC, 404 on Preferences / Grow Profile / Hardware Calibration,
raw endpoint values under the catalog unit, and an Actuators PUT that
answers with only ``{capability, value}``.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import timedelta
from io import BytesIO
from ipaddress import ip_address
import socket

from aiohttp import web
from PIL import Image
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from homeassistant.config_entries import SOURCE_USER, SOURCE_ZEROCONF, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.util import dt as dt_util

from custom_components.ofl.const import CONF_GARDEN_ID, CONF_INSECURE, CONF_PHOTO_MINUTES, DOMAIN

GARDEN_ID = "garden-f07bb0f7a608"
PLANT = "plant-9dd48a0f"


def _jpeg(number: int) -> bytes:
    out = BytesIO()
    Image.new("RGB", (1600, 1200), (number * 40, 90, 60)).save(out, "JPEG")
    return out.getvalue()


@dataclass
class FakeFirmware:
    port: int = 0
    valve: int = 0
    dimmer: int = 25
    moisture: int = 8981
    tank: bool = False  # serve a System tank module with a raw level sensor + Settings
    lighting: bool = True  # lighting_enabled; the rule here is "always dark"
    light_only: bool = False  # Light Module PRO: a dimmer and a Grow Profile, no pot
    camera: bool = False  # the device is also the Plant's camera (docs/23)
    camera_module: int | None = None  # the light on the bus has a camera of its own; 1: reachable
    snapshots: int = 0
    watering: dict | None = None  # GET .../watering; None: firmware without it
    level_raw: int = 7486
    level_settings: dict = field(default_factory=lambda: {"level_empty_raw": 9000, "level_full_raw": 6000})
    requests: list[tuple[str, str, str | None]] = field(default_factory=list)  # method, path, Authorization

    def count(self, path: str) -> int:
        return sum(1 for _, p, _ in self.requests if p == path)

    def app(self) -> web.Application:
        @web.middleware
        async def log(request: web.Request, handler):
            self.requests.append((request.method, request.path, request.headers.get("Authorization")))
            return await handler(request)

        app = web.Application(middlewares=[log])
        ok = web.json_response

        def get(path: str, respond) -> None:
            async def handler(request: web.Request) -> web.Response:
                return respond(request)

            app.router.add_get(path, handler)

        async def not_found(_request: web.Request) -> web.Response:
            return web.json_response({"error": "not_found"}, status=404)

        get(
            "/garden",
            lambda _r: ok(
                {
                    "garden_id": GARDEN_ID,
                    "name": "Real Reack",
                    "description": "Real test rig",
                    "protocol_version": "0.1",
                    "type": "ogr",
                    "status": "ok",
                    "plant_ids": [PLANT],
                }
            ),
        )
        get("/garden/time", lambda _r: ok({"time": "2026-11-10T09:46:45Z", "source": "ntp"}))
        get(
            "/garden/plants", lambda _r: ok([{"plant_id": PLANT, "name": PLANT, "description": "", "status": "ok"}])
        )
        get("/garden/system/vitals", lambda _r: ok({"vitals": []}))
        get("/garden/system/actuators", lambda _r: ok({"actuators": []}))
        if self.tank:
            get(
                "/garden/system/modules",
                lambda _r: ok(
                    {
                        "modules": [
                            {
                                "id": "0x0B",
                                "class": "water_supply",
                                "is_anchor": False,
                                "blueprint_id": "0x00000000",
                                "endpoints": [
                                    {"index": 0, "type": "water_level", "mode": "read", "format": "raw16",
                                     "value": self.level_raw},
                                ],
                            }
                        ]
                    }
                ),
            )
            get(
                "/garden/system/settings",
                lambda _r: ok({"settings": [{"module_id": "0x0B", "settings": self.level_settings}]}),
            )
            get(f"/garden/plants/{PLANT}/settings", lambda _r: ok({"settings": []}))

            async def put_tank_settings(request: web.Request) -> web.Response:
                self.level_settings = (await request.json())["settings"]
                return ok({"module_id": "0x0B", "settings": self.level_settings})

            app.router.add_put("/garden/system/settings/0x0B", put_tank_settings)
        else:
            get("/garden/system/modules", lambda _r: ok({"modules": []}))
        get(
            f"/garden/plants/{PLANT}/vitals",
            lambda _r: ok(
                {"vitals": [] if self.light_only else [{"type": "moisture", "value": self.moisture, "unit": "percent"}]}
            ),
        )
        get(
            f"/garden/plants/{PLANT}/actuators",
            lambda _r: ok(
                {
                    "actuators": [
                        {"capability": "valve", "value": self.valve, "unit": "binary"},
                        {"capability": "dimmer", "value": self.dimmer, "unit": "lux"},
                    ][1 if self.light_only else 0 :]
                }
            ),
        )
        get(
            f"/garden/plants/{PLANT}/modules",
            lambda _r: ok(
                {
                    "modules": [
                        {
                            "id": "0x09",
                            "class": "plant_container",
                            "is_anchor": True,
                            "blueprint_id": "0x00000000",
                            "endpoints": [
                                {"index": 0, "type": "moisture", "mode": "read", "format": "raw16", "value": self.moisture},
                                {"index": 1, "type": "valve", "mode": "rw", "format": "binary", "value": self.valve},
                            ],
                        },
                        {
                            "id": "0x0A",
                            "class": "light",
                            "is_anchor": False,
                            "blueprint_id": "0x00000000",
                            "endpoints": [
                                {"index": 0, "type": "dimmer", "mode": "rw", "format": "percent", "value": self.dimmer}
                            ]
                            + (
                                []
                                if self.camera_module is None
                                else [{"index": 1, "type": "camera", "mode": "read", "format": "binary", "value": self.camera_module}]
                            ),
                        },
                    ]
                }
            ),
        )

        get(
            f"/garden/plants/{PLANT}/watering",
            lambda _r: ok(self.watering) if self.watering else web.json_response({"error": "not_found"}, status=404),
        )

        async def put_actuator(request: web.Request) -> web.Response:
            cap = request.match_info["cap"]
            value = int((await request.json())["value"])
            if cap not in ("valve", "dimmer"):
                return web.json_response({"error": "not_found"}, status=404)
            setattr(self, cap, value)
            return ok({"capability": cap, "value": value})

        app.router.add_put(f"/garden/plants/{PLANT}/actuators/{{cap}}", put_actuator)
        if self.light_only:

            def profile() -> dict:
                flags = {"watering_enabled": True, "lighting_enabled": self.lighting, "climate_enabled": True}
                return {"species": "", **flags, "targets": {}, "required_capabilities": []}

            async def put_profile(request: web.Request) -> web.Response:
                self.lighting = (await request.json())["lighting_enabled"]
                if self.lighting:
                    self.dimmer = 0  # the device checks a changed rule at once
                return ok(profile())

            get(f"/garden/plants/{PLANT}/grow-profile", lambda _r: ok(profile()))
            app.router.add_put(f"/garden/plants/{PLANT}/grow-profile", put_profile)
        if self.camera:
            get("/camera", lambda _r: ok({"status": "ok", "plant_id": PLANT, "width": 1600, "height": 1200}))

            def snapshot(_r: web.Request) -> web.Response:
                self.snapshots += 1
                if self.snapshots == 3:
                    return web.json_response({"error": "camera_unavailable"}, status=503)
                return web.Response(body=_jpeg(self.snapshots), content_type="image/jpeg")

            get("/camera/snapshot", snapshot)
        app.router.add_route("*", "/{tail:.*}", not_found)
        return app


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
async def fake_firmware(socket_enabled) -> AsyncIterator[FakeFirmware]:
    device = FakeFirmware(port=_free_port())
    runner = web.AppRunner(device.app())
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", device.port)
    await site.start()
    yield device
    await runner.cleanup()


@pytest.fixture
async def fake_camera_firmware(socket_enabled) -> AsyncIterator[FakeFirmware]:
    device = FakeFirmware(port=_free_port(), camera=True, light_only=True)
    runner = web.AppRunner(device.app())
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", device.port)
    await site.start()
    yield device
    await runner.cleanup()


@pytest.fixture
async def fake_tank_firmware(socket_enabled) -> AsyncIterator[FakeFirmware]:
    device = FakeFirmware(port=_free_port(), tank=True)
    runner = web.AppRunner(device.app())
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", device.port)
    await site.start()
    yield device
    await runner.cleanup()


def _zeroconf(port: int) -> ZeroconfServiceInfo:
    return ZeroconfServiceInfo(
        ip_address=ip_address("127.0.0.1"),
        ip_addresses=[ip_address("127.0.0.1")],
        hostname="ofl-peer1.local.",
        name="ofl-peer1._ofl._tcp.local.",
        port=port,
        type="_ofl._tcp.local.",
        properties={"garden_id": GARDEN_ID},  # no pair= — firmware without security
    )


async def _add_via_zeroconf(hass: HomeAssistant, device: FakeFirmware):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf(device.port)
    )
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "insecure_confirm", result
    assert result["description_placeholders"]["name"] == "Real Reack"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result["result"]


async def test_zeroconf_bench_mode_entities_and_writes(hass: HomeAssistant, fake_firmware: FakeFirmware) -> None:
    entry = await _add_via_zeroconf(hass, fake_firmware)
    assert entry.state is ConfigEntryState.LOADED
    assert entry.unique_id == GARDEN_ID
    assert entry.title == "Real Reack"
    assert entry.data[CONF_INSECURE] is True and entry.data[CONF_GARDEN_ID] == GARDEN_ID
    # Nothing secret is ever sent to an unauthenticated device.
    assert all(auth is None for _, _, auth in fake_firmware.requests)

    reg = er.async_get(hass)

    def eid(platform: str, unique_id: str) -> str | None:
        return reg.async_get_entity_id(platform, DOMAIN, f"{GARDEN_ID}_{unique_id}")

    # Raw16 moisture: a bare count, not "8981 %".
    moisture = hass.states.get(eid("sensor", f"{PLANT}_vital_moisture"))
    assert moisture.state == "8981"
    assert "unit_of_measurement" not in moisture.attributes
    assert "device_class" not in moisture.attributes

    # Dimmer: the module's raw format is percent, so that is the unit and the max.
    dimmer = eid("number", f"{PLANT}_actuator_dimmer")
    assert hass.states.get(dimmer).attributes["max"] == 100
    assert hass.states.get(dimmer).attributes["unit_of_measurement"] == "%"
    await hass.services.async_call("number", "set_value", {"entity_id": dimmer, "value": 60}, blocking=True)
    assert fake_firmware.dimmer == 60

    valve = eid("switch", f"{PLANT}_actuator_valve")
    await hass.services.async_call("switch", "turn_on", {"entity_id": valve}, blocking=True)
    assert fake_firmware.valve == 1 and hass.states.get(valve).state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": valve}, blocking=True)
    assert fake_firmware.valve == 0
    # The device's terse PUT answer (no unit) must not turn the valve into a number too.
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert eid("number", f"{PLANT}_actuator_valve") is None

    # No Preferences on the device → no vacation / quiet-hours entities.
    assert eid("switch", "garden_pref_vacation_mode") is None
    assert eid("time", "garden_pref_quiet_hours_from") is None

    # Missing optional endpoints are asked once, not on every poll.
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert fake_firmware.count("/garden/preferences") == 1
    assert fake_firmware.count(f"/garden/plants/{PLANT}/grow-profile") == 1
    # Calibration is a device feature: one 404 (System comes first) settles it for every scope.
    calibration = [p for _, p, _ in fake_firmware.requests if p.endswith("/hardware-calibration")]
    assert calibration == ["/garden/system/hardware-calibration"]

    # Water now works the same way (valve open, then closed by HA).
    button = eid("button", f"{PLANT}_button_water_now")
    assert button is not None and hass.states.get(button) is not None

    # Plant device hangs off the Garden device (set via the registry, not DeviceInfo.via_device).
    devices = dr.async_get(hass)
    garden_dev = devices.async_get_device(identifiers={(DOMAIN, GARDEN_ID)})
    plant_dev = devices.async_get_device(identifiers={(DOMAIN, f"{GARDEN_ID}:plant:{PLANT}")})
    assert garden_dev and plant_dev and plant_dev.via_device_id == garden_dev.id

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()


async def test_manual_bench_mode(hass: HomeAssistant, fake_firmware: FakeFirmware) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_firmware.port, CONF_INSECURE: True}
    )
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "insecure_confirm", result
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    # Re-announced over mDNS later → same Garden, no second entry.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf(fake_firmware.port)
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_manual_bench_mode_unreachable(hass: HomeAssistant, socket_enabled) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: _free_port(), CONF_INSECURE: True}
    )
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    assert result["errors"] == {"base": "cannot_connect"}


async def test_tank_level_calibration(hass: HomeAssistant, fake_tank_firmware: FakeFirmware) -> None:
    entry = await _add_via_zeroconf(hass, fake_tank_firmware)
    reg = er.async_get(hass)

    def eid(platform: str, unique_id: str) -> str | None:
        return reg.async_get_entity_id(platform, DOMAIN, f"{GARDEN_ID}_{unique_id}")

    raw = eid("sensor", "system_diag_level_raw")
    empty_btn = eid("button", "system_button_calibrate_level_empty")
    full_num = eid("number", "system_number_level_full_raw")
    assert raw and empty_btn and full_num, [e.entity_id for e in reg.entities.values()]
    assert hass.states.get(raw).state == "7486"
    assert hass.states.get(full_num).state == "6000.0"

    # "Tank empty" stores the current raw reading as the empty point, keeping the other one.
    fake_tank_firmware.level_raw = 8800
    await hass.services.async_call("button", "press", {"entity_id": empty_btn}, blocking=True)
    assert fake_tank_firmware.level_settings == {"level_empty_raw": 8800, "level_full_raw": 6000}

    # Manual edit of a point.
    await hass.services.async_call("number", "set_value", {"entity_id": full_num, "value": 5900}, blocking=True)
    assert fake_tank_firmware.level_settings == {"level_empty_raw": 8800, "level_full_raw": 5900}

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()


async def test_camera_photo(hass: HomeAssistant, fake_camera_firmware: FakeFirmware) -> None:
    entry = await _add_via_zeroconf(hass, fake_camera_firmware)
    await hass.async_block_till_done(wait_background_tasks=True)
    reg = er.async_get(hass)
    image = reg.async_get_entity_id("image", DOMAIN, f"{GARDEN_ID}_{PLANT}_image_photo")
    button = reg.async_get_entity_id("button", DOMAIN, f"{GARDEN_ID}_{PLANT}_button_take_photo")
    assert image and button

    first = hass.states.get(image).state
    assert first not in ("unknown", "unavailable")
    assert await hass.data["image"].get_entity(image).async_image() == _jpeg(1)

    # Polling takes no pictures; the button does.
    await entry.runtime_data.async_refresh()
    assert fake_camera_firmware.snapshots == 1
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert hass.states.get(image).state != first
    assert await hass.data["image"].get_entity(image).async_image() == _jpeg(2)

    # A failed picture is reported and keeps the previous one.
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert await hass.data["image"].get_entity(image).async_image() == _jpeg(2)


async def test_no_camera_no_photo_entities(hass: HomeAssistant, fake_firmware: FakeFirmware) -> None:
    await _add_via_zeroconf(hass, fake_firmware)
    ids = [e.unique_id for e in er.async_get(hass).entities.values()]
    assert not [i for i in ids if i.endswith(("_image_photo", "_take_photo"))]


async def test_camera_framing(hass: HomeAssistant, fake_camera_firmware: FakeFirmware) -> None:
    entry = await _add_via_zeroconf(hass, fake_camera_firmware)
    await hass.async_block_till_done(wait_background_tasks=True)
    reg = er.async_get(hass)
    image = reg.async_get_entity_id("image", DOMAIN, f"{GARDEN_ID}_{PLANT}_image_photo")
    select = reg.async_get_entity_id("select", DOMAIN, f"{GARDEN_ID}_{PLANT}_select_camera_framing")

    async def size() -> tuple[int, int]:
        jpeg = await hass.data["image"].get_entity(image).async_image()
        return Image.open(BytesIO(jpeg)).size

    assert hass.states.get(select).state == "pro"
    assert await size() == (1600, 1200)
    before = hass.states.get(image).state

    # Applies to the photo already taken, and makes the frontend load it again.
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "standard"}, blocking=True)
    assert await size() == (1120, 840)
    assert hass.states.get(image).state != before
    assert fake_camera_firmware.snapshots == 1

    # Survives a reload.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(select).state == "standard"
    assert await size() == (1120, 840)


async def test_only_what_the_hardware_can_do(hass: HomeAssistant, fake_camera_firmware: FakeFirmware) -> None:
    """A lone light offers automatic light, and nothing about water or climate."""
    entry = await _add_via_zeroconf(hass, fake_camera_firmware)
    reg = er.async_get(hass)

    def keys(kind: str) -> set[str]:
        prefix = f"{GARDEN_ID}_{PLANT}_{kind}_"
        return {e.unique_id.removeprefix(prefix) for e in reg.entities.values() if e.unique_id.startswith(prefix)}

    assert keys("grow_flag") == {"lighting_enabled"}
    assert {k for k in keys("number") if k.startswith("target_")} == {"target_light_lux", "target_light_hours_per_day"}

    # Left over from an earlier version of the integration: removed, not shown as unavailable.
    reg.async_get_or_create("switch", DOMAIN, f"{GARDEN_ID}_{PLANT}_grow_flag_watering_enabled", config_entry=entry)
    reg.async_get_or_create("number", DOMAIN, f"{GARDEN_ID}_{PLANT}_number_target_moisture_min", config_entry=entry)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert keys("grow_flag") == {"lighting_enabled"}
    assert {k for k in keys("number") if k.startswith("target_")} == {"target_light_lux", "target_light_hours_per_day"}


async def _pass(hass: HomeAssistant, **delta: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(**delta))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_photo_every_five_minutes_while_the_light_is_on(
    hass: HomeAssistant, fake_camera_firmware: FakeFirmware
) -> None:
    device = fake_camera_firmware
    entry = await _add_via_zeroconf(hass, device)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert device.snapshots == 1

    await _pass(hass, minutes=4)
    assert device.snapshots == 1
    await _pass(hass, minutes=5, seconds=1)
    assert device.snapshots == 2
    photo = entry.runtime_data.photos[PLANT]

    # In the dark the last good picture stays.
    device.dimmer = 0
    await entry.runtime_data.async_refresh()
    await _pass(hass, minutes=11)
    assert device.snapshots == 2 and entry.runtime_data.photos[PLANT] is photo

    # A failed one (the fake's third) is not the end of it.
    device.dimmer = 25
    await entry.runtime_data.async_refresh()
    await _pass(hass, minutes=17)
    assert device.snapshots == 3 and entry.runtime_data.photos[PLANT] is photo
    await _pass(hass, minutes=23)
    assert device.snapshots == 4 and entry.runtime_data.photos[PLANT] is not photo


async def test_scheduled_photos_can_be_switched_off(hass: HomeAssistant, fake_camera_firmware: FakeFirmware) -> None:
    entry = await _add_via_zeroconf(hass, fake_camera_firmware)
    await hass.async_block_till_done(wait_background_tasks=True)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["data_schema"]({})[CONF_PHOTO_MINUTES] == 5
    await hass.config_entries.options.async_configure(flow["flow_id"], {CONF_PHOTO_MINUTES: 0})
    await hass.async_block_till_done(wait_background_tasks=True)
    before = fake_camera_firmware.snapshots  # a reload takes its first picture again
    await _pass(hass, minutes=30)
    assert fake_camera_firmware.snapshots == before


async def test_effect_of_a_changed_rule_shows_soon(hass: HomeAssistant, fake_camera_firmware: FakeFirmware) -> None:
    device = fake_camera_firmware
    await _add_via_zeroconf(hass, device)
    reg = er.async_get(hass)
    flag = reg.async_get_entity_id("switch", DOMAIN, f"{GARDEN_ID}_{PLANT}_grow_flag_lighting_enabled")
    dimmer = reg.async_get_entity_id("number", DOMAIN, f"{GARDEN_ID}_{PLANT}_actuator_dimmer")
    await hass.services.async_call("switch", "turn_off", {"entity_id": flag}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": flag}, blocking=True)
    assert device.dimmer == 0 and hass.states.get(dimmer).state == "25.0"
    await _pass(hass, seconds=4)  # long before the regular poll
    assert hass.states.get(dimmer).state == "0.0"


async def test_refresh_when_someone_looks(hass: HomeAssistant, fake_firmware: FakeFirmware, hass_ws_client) -> None:
    await _add_via_zeroconf(hass, fake_firmware)
    ws = await hass_ws_client(hass)
    before = fake_firmware.count("/garden")
    fake_firmware.moisture = 7000
    for _ in range(5):  # several browsers at once
        await ws.send_json_auto_id({"type": "ofl/refresh"})
        assert (await ws.receive_json())["success"]
    await hass.async_block_till_done(wait_background_tasks=True)
    assert fake_firmware.count("/garden") == before + 1
    moisture = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{GARDEN_ID}_{PLANT}_vital_moisture")
    assert hass.states.get(moisture).state == "7000"


async def test_quiet_when_nobody_looks(hass: HomeAssistant, fake_firmware: FakeFirmware) -> None:
    await _add_via_zeroconf(hass, fake_firmware)
    before = fake_firmware.count("/garden")
    await _pass(hass, seconds=110)
    assert fake_firmware.count("/garden") == before
    await _pass(hass, seconds=125)
    assert fake_firmware.count("/garden") == before + 1


async def test_watering_times(hass: HomeAssistant, fake_firmware: FakeFirmware) -> None:
    fake_firmware.watering = {"last_watered_at": None, "next_check_at": "2026-12-27T12:05:00Z"}
    entry = await _add_via_zeroconf(hass, fake_firmware)
    reg = er.async_get(hass)

    def state(key: str) -> str:
        return hass.states.get(reg.async_get_entity_id("sensor", DOMAIN, f"{GARDEN_ID}_{PLANT}_watering_{key}")).state

    assert state("last_watered_at") == "unknown"
    assert state("next_check_at") == "2026-12-27T12:05:00+00:00"

    # A second of jitter is the same moment, a new check is not.
    fake_firmware.watering = {"last_watered_at": "2026-12-27T12:00:02Z", "next_check_at": "2026-12-27T12:05:01Z"}
    await entry.runtime_data.async_refresh()
    assert state("last_watered_at") == "2026-12-27T12:00:02+00:00"
    assert state("next_check_at") == "2026-12-27T12:05:00+00:00"
    fake_firmware.watering = {"last_watered_at": "2026-12-27T12:00:02Z", "next_check_at": None}
    await entry.runtime_data.async_refresh()
    assert state("next_check_at") == "unknown"


async def test_no_watering_times_from_older_firmware(hass: HomeAssistant, fake_firmware: FakeFirmware) -> None:
    await _add_via_zeroconf(hass, fake_firmware)
    assert not [e for e in er.async_get(hass).entities.values() if "_watering_" in e.unique_id]
