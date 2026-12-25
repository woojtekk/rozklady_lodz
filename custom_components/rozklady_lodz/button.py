from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_STOP_NUMBER, DOMAIN, HUB_KEY
from .coordinator import RozkladyCoordinator
from .hub import RozkladyHub


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: RozkladyCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[ButtonEntity] = [RefreshButton(coordinator, entry)]
    hub: RozkladyHub = hass.data[HUB_KEY]
    if hub.global_owner == entry.entry_id:
        entities.append(RefreshAllButton(hub))
    async_add_entities(entities)


class RefreshAllButton(ButtonEntity):
    """Fetches departures for all configured stops now."""

    _attr_has_entity_name = True
    _attr_name = "Odśwież wszystkie"
    _attr_icon = "mdi:refresh"
    _attr_unique_id = "rozklady_lodz_global_refresh"

    def __init__(self, hub: RozkladyHub) -> None:
        self._hub = hub

    @property
    def device_info(self) -> DeviceInfo:
        return self._hub.device_info

    async def async_press(self) -> None:
        await self._hub.async_refresh_all()


class RefreshButton(ButtonEntity):
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator: RozkladyCoordinator, entry: ConfigEntry) -> None:
        self._coordinator = coordinator
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_refresh"
        self._attr_name = "Odśwież"

    @property
    def device_info(self) -> DeviceInfo:
        stop = self._entry.data.get(CONF_STOP_NUMBER)
        return DeviceInfo(
            identifiers={(DOMAIN, f"stop_{stop}")},
            name=f"Rozklady Lodz ({stop})",
            manufacturer="rozklady.lodz.pl",
            model="Realtime departures",
        )

    async def async_press(self) -> None:
        await self._coordinator.async_manual_refresh()
