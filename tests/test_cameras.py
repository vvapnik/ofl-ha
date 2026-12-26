"""A camera with an address of its own, next to a Head Device (docs/23 §23.2)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from ipaddress import ip_address

from aiohttp import web
import pytest

from homeassistant.config_entries import SOURCE_ZEROCONF
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from custom_components.ofl.cameras import cameras
from custom_components.ofl.const import DOMAIN
from custom_components.ofl.diagnostics import async_get_config_entry_diagnostics

from .test_bench import GARDEN_ID, PLANT, FakeFirmware, _add_via_zeroconf, _free_port, _jpeg


@dataclass
class FakeCamera:
    """Light Module PRO on a rack: /camera works, /garden does not."""

    number: int  # also the colour of its pictures
    port: int = 0
    plant_id: str | None = None
    snapshots: int = 0

    @property
    def camera_id(self) -> str:
        return f"garden-cam{self.number}"

    def app(self) -> web.Application:
        async def describe(_r: web.Request) -> web.Response:
            return web.json_response({"status": "ok", "plant_id": self.plant_id, "width": 1600, "height": 1200})

        async def snapshot(_r: web.Request) -> web.Response:
            self.snapshots += 1
            return web.Response(body=_jpeg(self.number), content_type="image/jpeg")

        app = web.Application()
        app.router.add_get("/camera", describe)
        app.router.add_get("/camera/snapshot", snapshot)
        return app


type Serve = Callable[[FakeFirmware | FakeCamera], Awaitable[None]]


@pytest.fixture
async def serve(socket_enabled) -> AsyncIterator[Serve]:
    runners: list[web.AppRunner] = []

    async def start(device: FakeFirmware | FakeCamera) -> None:
        device.port = _free_port()
        runner = web.AppRunner(device.app())
        await runner.setup()
        runners.append(runner)
        await web.TCPSite(runner, "127.0.0.1", device.port).start()

    yield start
    for runner in runners:
        await runner.cleanup()


async def _announce(hass: HomeAssistant, camera: FakeCamera, **txt: str) -> None:
    if camera.plant_id:
        txt["plant_id"] = camera.plant_id
    info = ZeroconfServiceInfo(
        ip_address=ip_address("127.0.0.1"),
        ip_addresses=[ip_address("127.0.0.1")],
        hostname=f"ofl-camera-{camera.number}.local.",
        name=f"ofl-camera-{camera.number}._ofl-camera._tcp.local.",
        port=camera.port,
        type="_ofl-camera._tcp.local.",
        properties={"garden_id": camera.camera_id, **txt},
    )
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=info)
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "camera_noted"
    await hass.async_block_till_done(wait_background_tasks=True)


def _eid(hass: HomeAssistant, platform: str, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{GARDEN_ID}_{PLANT}_{key}")


async def _photo(hass: HomeAssistant) -> bytes | None:
    return await hass.data["image"].get_entity(_eid(hass, "image", "image_photo")).async_image()


@pytest.mark.parametrize("camera_first", [True, False])
@pytest.mark.parametrize("plant_id", [None, PLANT])
async def test_single_camera(hass: HomeAssistant, serve: Serve, camera_first: bool, plant_id: str | None) -> None:
    """Found in either order, whether or not the Head Device has told it its Plant."""
    rack, camera = FakeFirmware(camera_module=1), FakeCamera(1, plant_id=plant_id)
    await serve(rack)
    await serve(camera)
    if camera_first:
        await _announce(hass, camera)
    entry = await _add_via_zeroconf(hass, rack)
    if not camera_first:
        assert _eid(hass, "image", "image_photo") is None
        await _announce(hass, camera)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert await _photo(hass) == _jpeg(1)
    assert _eid(hass, "select", "select_camera_framing")
    assert _eid(hass, "select", "select_camera") is None  # nothing to choose
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1

    # Polling never touches the camera; the button does.
    await entry.runtime_data.async_refresh()
    assert camera.snapshots == 1
    button = _eid(hass, "button", "button_take_photo")
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert camera.snapshots == 2

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["linked_cameras"] == {PLANT: camera.camera_id}

    # The Head Device reports that the camera is gone: no picture, but the last one stays.
    rack.camera_module = 0
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(button).state == "unavailable"
    assert await _photo(hass) == _jpeg(1)

    # Back under another address.
    rack.camera_module = 1
    await serve(camera)
    await _announce(hass, camera)
    await entry.runtime_data.async_refresh()
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert cameras(hass).known[camera.camera_id].client.port == camera.port


async def test_not_this_plants_camera(hass: HomeAssistant, serve: Serve) -> None:
    rack, camera, locked = FakeFirmware(camera_module=1), FakeCamera(1, plant_id="plant-other"), FakeCamera(2)
    for device in (rack, camera, locked):
        await serve(device)
    await _add_via_zeroconf(hass, rack)
    await _announce(hass, camera)
    await _announce(hass, locked, pair="button")  # needs pairing: not supported
    assert _eid(hass, "image", "image_photo") is None
    assert camera.snapshots == locked.snapshots == 0


async def test_rack_without_camera_module(hass: HomeAssistant, serve: Serve) -> None:
    """A stray camera is not given to a Plant that has no camera."""
    rack, camera = FakeFirmware(), FakeCamera(1)
    await serve(rack)
    await serve(camera)
    await _add_via_zeroconf(hass, rack)
    await _announce(hass, camera)
    assert _eid(hass, "image", "image_photo") is None


async def test_moved_to_another_plant(hass: HomeAssistant, serve: Serve) -> None:
    """mDNS may lag: the camera's own answer wins over the link."""
    rack, camera = FakeFirmware(camera_module=1), FakeCamera(1)
    await serve(rack)
    await serve(camera)
    await _add_via_zeroconf(hass, rack)
    await _announce(hass, camera)
    camera.plant_id = "plant-other"
    button = _eid(hass, "button", "button_take_photo")
    with pytest.raises(HomeAssistantError, match="plant-other"):
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert camera.snapshots == 1
    await _announce(hass, camera)
    assert hass.states.get(button).state == "unavailable"


async def test_choice_between_cameras(hass: HomeAssistant, serve: Serve) -> None:
    rack, one, two = FakeFirmware(camera_module=1), FakeCamera(1), FakeCamera(2)
    for device in (rack, one, two):
        await serve(device)
    await _announce(hass, one)
    await _announce(hass, two)
    entry = await _add_via_zeroconf(hass, rack)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _eid(hass, "image", "image_photo") is None  # no guessing
    select = _eid(hass, "select", "select_camera")
    assert hass.states.get(select).state == "unknown"
    assert hass.states.get(select).attributes["options"] == [one.camera_id, two.camera_id]

    async def choose(camera: FakeCamera) -> None:
        await hass.services.async_call(
            "select", "select_option", {"entity_id": select, "option": camera.camera_id}, blocking=True
        )
        await hass.async_block_till_done(wait_background_tasks=True)

    await choose(two)
    assert await _photo(hass) == _jpeg(2)
    await choose(one)
    assert await _photo(hass) == _jpeg(1)

    # Survives a restart: nothing in memory, cameras discovered again.
    assert await hass.config_entries.async_unload(entry.entry_id)
    cameras(hass).known.clear()
    cameras(hass).chosen.clear()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _announce(hass, two)
    await _announce(hass, one)
    assert hass.states.get(select).state == one.camera_id
    assert await _photo(hass) == _jpeg(1)

    # Once the Head Device names the Plant, that decides.
    two.plant_id = PLANT
    await _announce(hass, two)
    assert hass.states.get(select).state == "unavailable"
    button = _eid(hass, "button", "button_take_photo")
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert await _photo(hass) == _jpeg(2)
