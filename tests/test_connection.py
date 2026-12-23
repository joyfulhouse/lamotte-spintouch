"""Tests for the SpinTouch connection lifecycle."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.exc import BleakError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.spintouch import async_setup_entry
from custom_components.spintouch.const import DOMAIN
from custom_components.spintouch.coordinator import (
    TIMER_DISCONNECT,
    TIMER_RECONNECT,
    TIMER_VISIBILITY_CHECK,
    SpinTouchCoordinator,
)

from .conftest import SAMPLE_BLE_DATA, get_config_entry_data

if TYPE_CHECKING:
    from collections.abc import Generator

    from homeassistant.core import HomeAssistant

ADDRESS = "BB:BD:05:0B:2D:1F"
COORDINATOR = "custom_components.spintouch.coordinator"


def make_client() -> MagicMock:
    """Create a connected BLE client whose disconnect() closes the link."""
    client = MagicMock(is_connected=True)

    async def _disconnect() -> None:
        client.is_connected = False

    client.disconnect = AsyncMock(side_effect=_disconnect)
    client.start_notify = AsyncMock()
    client.read_gatt_char = AsyncMock(return_value=SAMPLE_BLE_DATA)
    client.write_gatt_char = AsyncMock()
    return client


@pytest.fixture
def establish() -> Generator[AsyncMock]:
    """Patch the BLE connection helper; the device is visible."""
    with (
        patch(f"{COORDINATOR}.establish_connection", new=AsyncMock()) as mock_establish,
        patch(f"{COORDINATOR}.bluetooth"),
    ):
        mock_establish.return_value = make_client()
        yield mock_establish


@pytest.fixture
def coordinator(hass: HomeAssistant) -> Generator[SpinTouchCoordinator]:
    """Create a coordinator and leave no timers behind."""
    instance = SpinTouchCoordinator(hass, ADDRESS)
    yield instance
    instance._timers.cancel_all()


@pytest.mark.parametrize("error", [BleakError("no"), TimeoutError()])
async def test_failed_subscription_releases_link(
    coordinator: SpinTouchCoordinator, establish: AsyncMock, error: Exception
) -> None:
    """A link without notifications is dropped so the next attempt starts over."""
    broken = make_client()
    broken.start_notify.side_effect = error
    working = make_client()
    establish.side_effect = [broken, working]

    assert not await coordinator.async_connect()
    broken.disconnect.assert_awaited_once()

    assert await coordinator.async_connect()
    working.start_notify.assert_awaited_once()


async def test_failed_force_reconnect_keeps_checking(
    coordinator: SpinTouchCoordinator, establish: AsyncMock
) -> None:
    """A failed reconnect starts the visibility checks; success ends them."""
    establish.side_effect = BleakError("out of range")
    await coordinator.async_force_reconnect()
    assert coordinator._timers.is_active(TIMER_VISIBILITY_CHECK)

    establish.side_effect = None
    await coordinator.async_force_reconnect()
    assert coordinator.data.connected
    assert not coordinator._timers.is_active(TIMER_VISIBILITY_CHECK)


async def test_failed_reconnect_after_phone_window_keeps_checking(
    hass: HomeAssistant, coordinator: SpinTouchCoordinator, establish: AsyncMock
) -> None:
    """The reconnect after the phone app window retries when it fails."""
    establish.side_effect = BleakError("out of range")
    with patch(f"{COORDINATOR}.RECONNECT_DELAY", 0):
        coordinator._schedule_reconnect()
        while coordinator._timers.is_active(TIMER_RECONNECT):
            await hass.async_block_till_done()
        await hass.async_block_till_done()
    assert coordinator._timers.is_active(TIMER_VISIBILITY_CHECK)


async def test_read_timeout_is_handled(
    coordinator: SpinTouchCoordinator, establish: AsyncMock
) -> None:
    """A timeout while reading does not escape the read task."""
    establish.return_value.read_gatt_char.side_effect = TimeoutError
    await coordinator.async_connect()
    await coordinator._async_read_data()
    assert coordinator.data.values == {}


async def test_reading_schedules_disconnect(
    coordinator: SpinTouchCoordinator, establish: AsyncMock
) -> None:
    """A new reading is acknowledged and starts the disconnect timer."""
    await coordinator.async_connect()
    await coordinator._async_read_data()
    establish.return_value.write_gatt_char.assert_awaited_once()
    assert coordinator.data.values["free_chlorine"] == 2.5
    assert coordinator._timers.is_active(TIMER_DISCONNECT)


async def test_unload_releases_device(hass: HomeAssistant, establish: AsyncMock) -> None:
    """Unloading disconnects, stops all timers and refuses later connections."""
    entry = MockConfigEntry(domain=DOMAIN, data=get_config_entry_data())
    with (
        patch("custom_components.spintouch.bluetooth"),
        patch.object(hass.config_entries, "async_forward_entry_setups"),
    ):
        assert await async_setup_entry(hass, entry)
    coordinator = entry.runtime_data
    coordinator._schedule_reconnect()

    await entry._async_process_on_unload(hass)

    establish.return_value.disconnect.assert_awaited_once()
    assert not coordinator._timers.is_active(TIMER_RECONNECT)
    coordinator._schedule_reconnect()
    assert not coordinator._timers.is_active(TIMER_RECONNECT)
    assert not await coordinator.async_connect()
    establish.assert_awaited_once()


async def test_unload_while_connecting_releases_device(
    coordinator: SpinTouchCoordinator, establish: AsyncMock
) -> None:
    """A connection that completes after unload is dropped again."""
    client = make_client()

    async def _connect_during_unload(*_args: object, **_kwargs: object) -> MagicMock:
        await coordinator.async_shutdown()
        return client

    establish.side_effect = _connect_during_unload
    assert not await coordinator.async_connect()
    client.disconnect.assert_awaited_once()
    assert not coordinator.data.connected
