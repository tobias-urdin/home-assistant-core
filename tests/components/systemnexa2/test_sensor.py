"""Test the System Nexa 2 sensor platform."""

from unittest.mock import MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from sn2 import BatteryData, BatteryUpdate
from syrupy.assertion import SnapshotAssertion

from homeassistant.const import STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
import homeassistant.helpers.entity_registry as er

from . import find_update_callback


@pytest.mark.usefixtures("mock_system_nexa_2_device")
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_sensor_entities(
    hass: HomeAssistant,
    snapshot: SnapshotAssertion,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test the sensor entities."""
    mock_config_entry.add_to_hass(hass)

    # Only load the sensor platform for snapshot testing
    with patch(
        "homeassistant.components.systemnexa2.PLATFORMS",
        [Platform.SENSOR],
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await snapshot_platform(
            hass, entity_registry, snapshot, mock_config_entry.entry_id
        )


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_battery_sensor_entities(
    hass: HomeAssistant,
    snapshot: SnapshotAssertion,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
) -> None:
    """Test the battery sensors of a water leak sensor."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "homeassistant.components.systemnexa2.PLATFORMS",
        [Platform.SENSOR],
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        # Battery data is pushed by the device after the connection is set up
        assert (state := hass.states.get("sensor.water_leak_sensor_battery"))
        assert state.state == STATE_UNKNOWN

        update_callback = find_update_callback(mock_system_nexa_2_device)
        await update_callback(
            BatteryUpdate(
                BatteryData(
                    battery_level=96.7999725341797,
                    voltage=2.9839999675750732,
                    power_source=2,
                    battery_level_raw=100,
                    battery_installed=1,
                )
            )
        )
        await hass.async_block_till_done()

        await snapshot_platform(
            hass, entity_registry, snapshot, mock_config_entry.entry_id
        )
