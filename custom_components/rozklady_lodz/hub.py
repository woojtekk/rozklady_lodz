from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import RozkladyCoordinator


class RozkladyHub:
    """State and actions shared by all configured stops.

    Every stop is its own config entry with its own coordinator. The hub holds
    what applies to all of them at once: the automatic refresh on/off setting
    and the "refresh everything now" action.
    """

    def __init__(self) -> None:
        self.auto_refresh: bool = True
        self.coordinators: dict[str, RozkladyCoordinator] = {}
        # Config entry that currently provides the entities of the shared
        # "Rozklady Lodz" device (they have to belong to some entry).
        self.global_owner: str | None = None

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, "global")},
            name="Rozklady Lodz",
            manufacturer="rozklady.lodz.pl",
            model="Wszystkie przystanki",
        )

    async def async_refresh_all(self) -> None:
        """Fetch every stop now, whether automatic refreshing is on or off."""
        await asyncio.gather(
            *(c.async_manual_refresh() for c in list(self.coordinators.values()))
        )

    async def async_set_auto_refresh(self, enabled: bool) -> None:
        """Turn scheduled fetching on or off; turning it on fetches at once."""
        if enabled == self.auto_refresh:
            return
        self.auto_refresh = enabled
        coordinators = list(self.coordinators.values())
        if enabled:
            await asyncio.gather(*(c.async_refresh() for c in coordinators))
        else:
            for coordinator in coordinators:
                coordinator.async_update_listeners()
