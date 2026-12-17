"""Number component for Itho add-on."""

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .const import (
    CONF_ADDON_TYPE,
    CONF_NONCVE_MODEL,
    TIMER_DURATION_DEFAULT,
    TIMER_DURATION_KEY,
    TIMER_DURATION_MAX,
    TIMER_DURATION_MIN,
)
from .utils import get_device_info, get_entity_prefix


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Itho add-on number entities."""
    if (
        config_entry.data[CONF_ADDON_TYPE] == "noncve"
        and config_entry.data.get(CONF_NONCVE_MODEL) == "hru_eco_350"
    ):
        async_add_entities([IthoTimerDurationNumber(config_entry)])


class IthoTimerDurationNumber(RestoreNumber):
    """Duration in minutes used by the Timer preset of the fan.

    Add-on firmware 3.4 and newer accept a timer with a free duration
    (1 to 255 minutes) and refuse the command "timer" without one.
    """

    _attr_has_entity_name = True
    _attr_translation_key = TIMER_DURATION_KEY
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:timer-cog-outline"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = TIMER_DURATION_MIN
    _attr_native_max_value = TIMER_DURATION_MAX
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize the number."""
        self._attr_device_info = get_device_info(config_entry.data)
        self._attr_unique_id = (
            f"{get_entity_prefix(config_entry.data)}_{TIMER_DURATION_KEY}".lower()
        )
        self.entity_id = f"number.{slugify(self._attr_unique_id)}"
        self._attr_native_value = TIMER_DURATION_DEFAULT

    async def async_added_to_hass(self) -> None:
        """Restore the last value."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self._attr_native_value = last.native_value

    async def async_set_native_value(self, value: float) -> None:
        """Set the duration."""
        self._attr_native_value = value
        self.async_write_ha_state()
