"""Fan base class."""

from homeassistant.components.fan import FanEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.util import slugify

from ..const import DOMAIN, MANUFACTURER
from ..definitions.base_definitions import IthoFanEntityDescription
from ..utils import get_device_model, get_device_name, get_entity_prefix


class IthoBaseFan(FanEntity):
    """Base class sharing foundation for fan entities."""

    _attr_has_entity_name = True
    entity_description: IthoFanEntityDescription

    def __init__(
        self,
        description: IthoFanEntityDescription,
        config_entry: ConfigEntry,
    ) -> None:
        """Initialize the fan."""
        self.entity_description = description
        self.entity_description.translation_key = self.entity_description.key

        self._attr_supported_features = self.entity_description.supported_features
        self._attr_preset_modes = self.entity_description.preset_modes
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, get_entity_prefix(config_entry.data))},
            manufacturer=MANUFACTURER,
            model=get_device_model(config_entry.data),
            name=get_device_name(config_entry.data),
        )

        self._attr_unique_id = (
            f"{get_entity_prefix(config_entry.data)}_{description.key}".lower()
        )
        self.entity_id = f"fan.{slugify(self._attr_unique_id)}"

    async def async_start_timer(self, minutes: int) -> None:
        """Start a timer with a free duration; only some fans support it."""
        raise ServiceValidationError(
            f"{self.entity_id} does not support a timer with a free duration"
        )
