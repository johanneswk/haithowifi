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
)
from .utils import get_device_info, get_entity_prefix


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the timer duration of the HRU ECO 350."""
    data = config_entry.data
    if (
        data[CONF_ADDON_TYPE] == "noncve"
        and data.get(CONF_NONCVE_MODEL) == "hru_eco_350"
    ):
        async_add_entities([IthoTimerDuration(config_entry)])


class IthoTimerDuration(RestoreNumber):
    """Minutes of the fan's Timer preset (add-on firmware 3.4 and newer)."""

    _attr_has_entity_name = True
    _attr_translation_key = TIMER_DURATION_KEY
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:timer-cog-outline"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 1
    _attr_native_max_value = 255
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_native_value = TIMER_DURATION_DEFAULT

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize the number."""
        prefix = get_entity_prefix(config_entry.data)
        self._attr_device_info = get_device_info(config_entry.data)
        self._attr_unique_id = f"{prefix}_{TIMER_DURATION_KEY}".lower()
        self.entity_id = f"number.{slugify(self._attr_unique_id)}"

    async def async_added_to_hass(self) -> None:
        """Restore the last value."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self._attr_native_value = last.native_value

    async def async_set_native_value(self, value: float) -> None:
        """Set the minutes."""
        self._attr_native_value = value
        self.async_write_ha_state()
