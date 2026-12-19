"""Constants for the systemnexa2 integration."""

from typing import Final

from homeassistant.const import Platform

DOMAIN = "systemnexa2"
MANUFACTURER = "NEXA"

# Name of the WLS-01 siren setting in python-sn2
SIREN_SETTING: Final = "Siren"
PLATFORMS: Final = [
    Platform.BINARY_SENSOR,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.SWITCH,
]
