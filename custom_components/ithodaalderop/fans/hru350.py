"""Fan class for HRU ECO 350."""

import json

from homeassistant.components import mqtt
from homeassistant.components.fan import FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from ..const import (
    _LOGGER,
    DOMAIN,
    HRU_ECO_350_ACTUAL_MODE,
    MQTT_DEFAULT_QOS_PUBLISH,
    MQTT_DEFAULT_QOS_SUBSCRIBE,
    TIMER_DURATION_DEFAULT,
    TIMER_DURATION_KEY,
)
from ..definitions.base_definitions import IthoFanEntityDescription
from ..utils import get_mqtt_command_topic, get_mqtt_state_topic
from .base_fans import IthoBaseFan

PRESET_MODES = {
    "Low": "low",
    "Medium": "medium",
    "High": "high",
    "Auto": "auto",
    "Auto (night)": "autonight",
    "Timer 10": "timer1",
    "Timer 20": "timer2",
    "Timer 30": "timer3",
    "Timer": "timer",
}


def get_hru350_fan(config_entry: ConfigEntry):
    """Create fan for HRU 350 Eco."""
    description = IthoFanEntityDescription(
        key="fan",
        supported_features=(
            FanEntityFeature.PRESET_MODE
            | FanEntityFeature.TURN_ON
            | FanEntityFeature.TURN_OFF
        ),
        preset_modes=list(PRESET_MODES.keys()),
        command_topic=get_mqtt_command_topic(config_entry.data),
        command_key="vremotecmd",
        state_topic=get_mqtt_state_topic(config_entry.data),
    )
    return [IthoFanHRU350(description, config_entry)]


class IthoFanHRU350(IthoBaseFan):
    """Representation of an MQTT-controlled fan."""

    async def async_added_to_hass(self) -> None:
        """Subscribe to MQTT events."""
        self.async_on_remove(
            await mqtt.async_subscribe(
                self.hass,
                self.entity_description.state_topic,
                self._message_received,
                MQTT_DEFAULT_QOS_SUBSCRIBE,
            )
        )

    @callback
    def _message_received(self, msg):
        """Handle preset mode update via MQTT."""
        data = json.loads(msg.payload)
        actual_mode = int(data.get("Actual Mode", -1))

        mode = HRU_ECO_350_ACTUAL_MODE.get(actual_mode)
        # The unit reports "Autonight", the preset is called "Auto (night)"
        self._attr_preset_mode = "Auto (night)" if mode == "Autonight" else mode
        self.async_write_ha_state()

    async def async_set_preset_mode(self, preset_mode):
        """Set the fan preset mode."""
        if preset_mode in PRESET_MODES:
            self._attr_preset_mode = preset_mode
            self.async_write_ha_state()

            preset_command = PRESET_MODES[preset_mode]
            command = {self.entity_description.command_key: preset_command}
            if preset_command == "timer":  # firmware 3.4 needs a duration
                command["duration"] = self._timer_duration()
            payload = json.dumps(command)
            await mqtt.async_publish(
                self.hass,
                self.entity_description.command_topic,
                payload,
                MQTT_DEFAULT_QOS_PUBLISH,
            )
        else:
            _LOGGER.warning(f"Invalid preset mode: {preset_mode}")

    def _timer_duration(self) -> int:
        """Minutes set in the Timer duration entity of this device."""
        # Same prefix as this fan's unique id, see number.py
        unique_id = self.unique_id.removesuffix(self.entity_description.key)
        try:
            entity_id = er.async_get(self.hass).async_get_entity_id(
                "number", DOMAIN, unique_id + TIMER_DURATION_KEY
            )
            return int(float(self.hass.states.get(entity_id).state))
        except (AttributeError, ValueError):  # no entity or no number yet
            return TIMER_DURATION_DEFAULT

    async def async_turn_on(self, *args, **kwargs):
        """Turn on the fan."""
        await self.async_set_preset_mode("High")

    async def async_turn_off(self, **kwargs):
        """Turn off the fan."""
        await self.async_set_preset_mode("Auto")

    @property
    def is_on(self):
        """Return true unless the unit runs on its own (Auto), as after turn off."""
        if self._attr_preset_mode is None:
            return None
        return self._attr_preset_mode not in ("Auto", "Auto (night)")
