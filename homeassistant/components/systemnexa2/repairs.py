"""Repairs for the System Nexa 2 integration."""

from typing import Any

from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import SIREN_SETTING
from .coordinator import SystemNexa2ConfigEntry


class SirenSilencedRepairFlow(RepairsFlow):
    """Handle the repair flow that turns the siren of a water leak sensor on."""

    def __init__(self, entry_id: str) -> None:
        """Initialize the repair flow."""
        self._entry_id = entry_id

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Handle the initial step of the repair flow."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Confirm and turn the siren back on."""
        entry: SystemNexa2ConfigEntry | None = self.hass.config_entries.async_get_entry(
            self._entry_id
        )
        if (
            entry is None
            or entry.state is not ConfigEntryState.LOADED
            or (siren := entry.runtime_data.data.on_off_settings.get(SIREN_SETTING))
            is None
        ):
            return self.async_abort(reason="not_loaded")

        coordinator = entry.runtime_data
        if user_input is not None:
            try:
                await coordinator.async_setting_enable(siren)
            except HomeAssistantError:
                return self.async_abort(reason="cannot_connect")
            return self.async_create_entry(data={})

        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": coordinator.data.info_data.name},
        )


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None
) -> RepairsFlow:
    """Create the repair flow for a silenced siren."""
    if not data or "entry_id" not in data:
        raise ValueError("Missing data for repair flow")
    return SirenSilencedRepairFlow(data["entry_id"])
