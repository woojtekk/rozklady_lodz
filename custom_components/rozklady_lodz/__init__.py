from __future__ import annotations
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType
from .const import (
    DOMAIN, HUB_KEY, PLATFORMS, CONF_STOP_NUMBER, CONF_SCAN_INTERVAL, CONF_ONLY_TRAMS,
    DEFAULT_SCAN_INTERVAL, DEFAULT_ONLY_TRAMS,
)
from .coordinator import RozkladyCoordinator
from .hub import RozkladyHub

async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    return True

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})
    hub: RozkladyHub = hass.data.setdefault(HUB_KEY, RozkladyHub())
    stop_number = int(entry.data[CONF_STOP_NUMBER])
    scan = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    only_trams = entry.options.get(CONF_ONLY_TRAMS, DEFAULT_ONLY_TRAMS)
    coordinator = RozkladyCoordinator(hass, hub, stop_number, scan, only_trams)
    await coordinator.async_config_entry_first_refresh()
    hass.data[DOMAIN][entry.entry_id] = coordinator
    hub.coordinators[entry.entry_id] = coordinator
    if hub.global_owner is None:
        # The first stop that loads provides the entities shared by all stops.
        hub.global_owner = entry.entry_id
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hub: RozkladyHub = hass.data[HUB_KEY]
        hub.coordinators.pop(entry.entry_id, None)
        if hub.global_owner == entry.entry_id:
            # The shared entities went away with this entry. Reload another
            # stop so that it takes them over.
            hub.global_owner = None
            if hub.coordinators and not hass.is_stopping:
                hass.config_entries.async_schedule_reload(next(iter(hub.coordinators)))
    return unload_ok
