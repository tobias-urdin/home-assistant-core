"""Test the System Nexa 2 repairs."""

from typing import Any
from unittest.mock import MagicMock

import aiohttp
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.repairs import (
    process_repair_fix_flow,
    start_repair_fix_flow,
)
from pytest_homeassistant.typing import ClientSessionGenerator
from sn2 import SettingsUpdate

from homeassistant.components.systemnexa2.const import DOMAIN
from homeassistant.components.systemnexa2.coordinator import get_siren_issue_id
from homeassistant.components.systemnexa2.repairs import async_create_fix_flow
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

from . import find_update_callback


def _siren(device_info: dict[str, Any]) -> MagicMock:
    """Return the mocked siren setting."""
    return next(s for s in device_info["settings"] if s.name == "Siren")


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the repairs component and the config entry."""
    assert await async_setup_component(hass, "repairs", {})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
async def test_siren_silenced_issue_fixed(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
    device_info: dict[str, Any],
) -> None:
    """Test a silenced siren creates an issue that turns the siren back on."""
    siren = _siren(device_info)
    siren.is_enabled.return_value = False
    await _setup(hass, mock_config_entry)

    issue_id = get_siren_issue_id(mock_config_entry.entry_id)
    issue = issue_registry.async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.is_fixable
    assert issue.config_entry_id == mock_config_entry.entry_id

    client = await hass_client()
    result = await start_repair_fix_flow(client, DOMAIN, issue_id)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {"name": "Water Leak Sensor"}

    result = await process_repair_fix_flow(client, result["flow_id"])
    assert result["type"] == FlowResultType.CREATE_ENTRY
    siren.enable.assert_awaited_once_with(mock_system_nexa_2_device.return_value)
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
async def test_siren_issue_follows_settings(
    hass: HomeAssistant,
    issue_registry: ir.IssueRegistry,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
    device_info: dict[str, Any],
) -> None:
    """Test the issue is created and removed when the siren setting changes."""
    await _setup(hass, mock_config_entry)
    issue_id = get_siren_issue_id(mock_config_entry.entry_id)
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None

    siren = _siren(device_info)
    update_callback = find_update_callback(mock_system_nexa_2_device)

    # Siren silenced from e.g. the Nexa app
    siren.is_enabled.return_value = False
    await update_callback(SettingsUpdate(settings=device_info["settings"]))
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None

    siren.is_enabled.return_value = True
    await update_callback(SettingsUpdate(settings=device_info["settings"]))
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None

    # Removing the config entry removes a linked issue
    siren.is_enabled.return_value = False
    await update_callback(SettingsUpdate(settings=device_info["settings"]))
    await hass.async_block_till_done()
    await hass.config_entries.async_remove(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.usefixtures("mock_system_nexa_2_device")
async def test_no_siren_issue_for_plug(
    hass: HomeAssistant,
    issue_registry: ir.IssueRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test that devices that are not water leak sensors never get the issue."""
    await _setup(hass, mock_config_entry)
    assert not issue_registry.issues


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
async def test_fix_flow_cannot_connect(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
    device_info: dict[str, Any],
) -> None:
    """Test the fix flow aborts when the device cannot be reached."""
    siren = _siren(device_info)
    siren.is_enabled.return_value = False
    siren.enable.side_effect = aiohttp.ClientError
    await _setup(hass, mock_config_entry)
    issue_id = get_siren_issue_id(mock_config_entry.entry_id)

    client = await hass_client()
    result = await start_repair_fix_flow(client, DOMAIN, issue_id)
    result = await process_repair_fix_flow(client, result["flow_id"])
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None


@pytest.mark.parametrize("water_leak_sensor", [True], indirect=True)
async def test_fix_flow_not_loaded(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_config_entry: MockConfigEntry,
    mock_system_nexa_2_device: MagicMock,
    device_info: dict[str, Any],
) -> None:
    """Test the fix flow aborts when the config entry is not loaded."""
    _siren(device_info).is_enabled.return_value = False
    await _setup(hass, mock_config_entry)
    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_client()
    result = await start_repair_fix_flow(
        client, DOMAIN, get_siren_issue_id(mock_config_entry.entry_id)
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "not_loaded"


async def test_fix_flow_missing_data(hass: HomeAssistant) -> None:
    """Test creating a fix flow without data raises."""
    with pytest.raises(ValueError, match="Missing data"):
        await async_create_fix_flow(hass, "siren_silenced_abc", None)
