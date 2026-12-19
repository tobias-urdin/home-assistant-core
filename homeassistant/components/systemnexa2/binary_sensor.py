"""Binary sensor platform for SystemNexa2 integration."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from sn2 import DeviceType

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SystemNexa2ConfigEntry, SystemNexa2DataUpdateCoordinator
from .entity import SystemNexa2Entity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SystemNexa2BinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes SystemNexa2 binary sensor entity."""

    is_on_fn: Callable[[SystemNexa2DataUpdateCoordinator], bool | None]
    device_types: frozenset[DeviceType]


def _water_detected(coordinator: SystemNexa2DataUpdateCoordinator) -> bool:
    """Return true if the water leak sensor reports water.

    The WLS-01 reports 1 when water is detected and 0 when dry. Before the
    first reading after boot it reports -1, which is treated as dry.
    """
    state = coordinator.data.state
    return state is not None and state > 0


BINARY_SENSOR_DESCRIPTIONS: tuple[SystemNexa2BinarySensorEntityDescription, ...] = (
    SystemNexa2BinarySensorEntityDescription(
        key="water_leak",
        device_class=BinarySensorDeviceClass.MOISTURE,
        name=None,
        is_on_fn=_water_detected,
        device_types=frozenset({DeviceType.WATER_LEAK_SENSOR}),
    ),
    # The WLS-01 stops responding locally about a minute after switching to
    # battery, so this mainly signals that leaks will no longer reach HA.
    SystemNexa2BinarySensorEntityDescription(
        key="external_power",
        translation_key="external_power",
        device_class=BinarySensorDeviceClass.POWER,
        is_on_fn=lambda coordinator: (
            coordinator.data.battery.external_power
            if coordinator.data.battery is not None
            else None
        ),
        device_types=frozenset({DeviceType.WATER_LEAK_SENSOR}),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SystemNexa2ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors based on a config entry."""
    coordinator = entry.runtime_data
    device_type = coordinator.data.info_data.device_type

    async_add_entities(
        SystemNexa2BinarySensor(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
        if device_type in description.device_types
    )


class SystemNexa2BinarySensor(SystemNexa2Entity, BinarySensorEntity):
    """Representation of a SystemNexa2 binary sensor."""

    entity_description: SystemNexa2BinarySensorEntityDescription

    def __init__(
        self,
        coordinator: SystemNexa2DataUpdateCoordinator,
        entity_description: SystemNexa2BinarySensorEntityDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator=coordinator, key=entity_description.key)
        self.entity_description = entity_description

    @property
    @override
    def is_on(self) -> bool | None:
        """Return the state of the binary sensor."""
        return self.entity_description.is_on_fn(self.coordinator)
