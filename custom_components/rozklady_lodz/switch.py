from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import HUB_KEY
from .hub import RozkladyHub


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub: RozkladyHub = hass.data[HUB_KEY]
    if hub.global_owner == entry.entry_id:
        async_add_entities([AutoRefreshSwitch(hub)])


class AutoRefreshSwitch(SwitchEntity, RestoreEntity):
    """Turns scheduled fetching of departures on and off for all stops.

    While it is off the server is not asked at all; the sensors count down
    from the last fetched data and the refresh buttons still fetch once.
    The setting survives a restart.
    """

    _attr_has_entity_name = True
    _attr_name = "Automatyczne odświeżanie"
    _attr_icon = "mdi:autorenew"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_unique_id = "rozklady_lodz_global_auto_refresh"

    def __init__(self, hub: RozkladyHub) -> None:
        self._hub = hub

    @property
    def device_info(self) -> DeviceInfo:
        return self._hub.device_info

    @property
    def is_on(self) -> bool:
        return self._hub.auto_refresh

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state == STATE_OFF:
            await self._hub.async_set_auto_refresh(False)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._hub.async_set_auto_refresh(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._hub.async_set_auto_refresh(False)
        self.async_write_ha_state()
