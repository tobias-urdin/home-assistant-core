"""Test the System Nexa 2 binary sensor platform."""

from unittest.mock import MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from sn2 import BatteryData, BatteryUpdate, ConnectionStatus, StateChange
from syrupy.assertion import SnapshotAssertion

from homeassistant.const import (
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    Platform,
)
from homeassistant.core import HomeAssistant
import homeassistant.helpers.entity_registry as er

from . import find_update_callback

ENTITY_ID = "binary_sensor.water_leak_sensor"


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
@pytest.mark.usefixtures("mock_system_nexa_2_device")
async def test_binary_sensor_entities(
    hass: HomeAssistant,
    snapshot: SnapshotAssertion,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test the binary sensor entities."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "homeassistant.components.systemnexa2.PLATFORMS",
        [Platform.BINARY_SENSOR],
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        await snapshot_platform(
            hass, entity_registry, snapshot, mock_config_entry.entry_id
        )


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
async def test_water_leak_state_changes(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
) -> None:
    """Test that the moisture sensor follows the device state."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    # Initial state from the device is -1 (dry)
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == STATE_OFF

    update_callback = find_update_callback(mock_system_nexa_2_device)

    await update_callback(StateChange(state=1.0))
    await hass.async_block_till_done()
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == STATE_ON

    await update_callback(StateChange(state=0.0))
    await hass.async_block_till_done()
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == STATE_OFF

    await update_callback(ConnectionStatus(connected=False))
    await hass.async_block_till_done()
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == STATE_UNAVAILABLE


def _battery(power_source: int) -> BatteryUpdate:
    """Return a battery update with the given power source."""
    return BatteryUpdate(
        BatteryData(
            battery_level=96.8,
            voltage=2.98,
            power_source=power_source,
            battery_level_raw=100,
            battery_installed=1,
        )
    )


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
async def test_external_power(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
) -> None:
    """Test that the external power sensor follows the power source."""
    entity_id = "binary_sensor.water_leak_sensor_external_power"
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    # No battery data received yet
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN

    update_callback = find_update_callback(mock_system_nexa_2_device)

    await update_callback(_battery(power_source=2))
    await hass.async_block_till_done()
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_ON

    await update_callback(_battery(power_source=1))
    await hass.async_block_till_done()
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_OFF


@pytest.mark.usefixtures("mock_system_nexa_2_device")
async def test_no_binary_sensor_for_plug(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test that no binary sensor is created for devices that are not sensors."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.async_entity_ids(Platform.BINARY_SENSOR) == []
