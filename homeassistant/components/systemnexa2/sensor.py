"""Sensor platform for SystemNexa2 integration."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from sn2 import DeviceType

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfElectricPotential,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SystemNexa2ConfigEntry, SystemNexa2DataUpdateCoordinator
from .entity import SystemNexa2Entity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SystemNexa2SensorEntityDescription(SensorEntityDescription):
    """Describes SystemNexa2 sensor entity."""

    value_fn: Callable[[SystemNexa2DataUpdateCoordinator], str | int | float | None]
    exists_fn: Callable[[SystemNexa2DataUpdateCoordinator], bool] = lambda coordinator: (
        True
    )


def _is_water_leak_sensor(coordinator: SystemNexa2DataUpdateCoordinator) -> bool:
    """Return true if the device is a water leak sensor."""
    return coordinator.data.info_data.device_type is DeviceType.WATER_LEAK_SENSOR


SENSOR_DESCRIPTIONS: tuple[SystemNexa2SensorEntityDescription, ...] = (
    SystemNexa2SensorEntityDescription(
        key="wifi_dbm",
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda coordinator: coordinator.data.info_data.wifi_dbm,
        exists_fn=lambda coordinator: coordinator.data.info_data.wifi_dbm is not None,
        entity_registry_enabled_default=False,
    ),
    # Battery data is pushed over the websocket after setup, so these sensors
    # are created based on the device type instead of the current value.
    SystemNexa2SensorEntityDescription(
        key="battery",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=0,
        value_fn=lambda coordinator: (
            coordinator.data.battery.battery_level
            if coordinator.data.battery is not None
            else None
        ),
        exists_fn=_is_water_leak_sensor,
    ),
    SystemNexa2SensorEntityDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value_fn=lambda coordinator: (
            coordinator.data.battery.voltage
            if coordinator.data.battery is not None
            else None
        ),
        exists_fn=_is_water_leak_sensor,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SystemNexa2ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors based on a config entry."""
    coordinator = entry.runtime_data

    async_add_entities(
        SystemNexa2Sensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
        if description.exists_fn(coordinator)
    )


class SystemNexa2Sensor(SystemNexa2Entity, SensorEntity):
    """Representation of a SystemNexa2 sensor."""

    entity_description: SystemNexa2SensorEntityDescription

    def __init__(
        self,
        coordinator: SystemNexa2DataUpdateCoordinator,
        entity_description: SystemNexa2SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(
            coordinator=coordinator,
            key=entity_description.key,
        )
        self.entity_description = entity_description

    @property
    @override
    def native_value(self) -> str | int | float | None:
        """Return the state of the sensor."""
        return self.entity_description.value_fn(self.coordinator)
