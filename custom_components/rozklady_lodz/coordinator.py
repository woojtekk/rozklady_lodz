from __future__ import annotations
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .const import API_URL, DEFAULT_SCAN_INTERVAL
from .api import RozkladyAPI
from .hub import RozkladyHub

_LOGGER = logging.getLogger(__name__)


class RozkladyCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(
        self,
        hass: HomeAssistant,
        hub: RozkladyHub,
        stop_number: int,
        scan_interval: int,
        only_trams: bool,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="rozklady_lodz",
            update_interval=timedelta(seconds=scan_interval or DEFAULT_SCAN_INTERVAL),
        )
        self._stop = stop_number
        self._only_trams = only_trams
        self._api = RozkladyAPI(async_get_clientsession(hass), API_URL)
        self._last_success_data: dict[str, Any] | None = None
        self._last_success_utc: datetime | None = None
        self.refreshing: bool = False
        self._failing: bool = False
        self._hub = hub
        self._force_fetch: bool = False

    @property
    def auto_refresh(self) -> bool:
        """Whether scheduled updates fetch from the server (set for all stops).

        While it is off the update timer keeps running, but scheduled updates
        skip the network request and only let the sensors count down from the
        last fetched data.
        """
        return self._hub.auto_refresh

    @property
    def last_success_utc(self) -> datetime | None:
        return self._last_success_utc

    async def async_manual_refresh(self) -> None:
        """Refresh on user request and show it in the status sensor.

        Scheduled polls do not set the "refreshing" flag: doing so made the
        status sensor change state twice per poll and flooded the recorder.
        """
        self.refreshing = True
        self._force_fetch = True
        self.async_update_listeners()
        try:
            await self.async_refresh()
        finally:
            self.refreshing = False
            self._force_fetch = False
            self.async_update_listeners()

    async def _async_update_data(self) -> dict[str, Any]:
        # The "refreshing" flag (set only by a manual refresh) is cleared before
        # returning, so the listener update that the base class sends right
        # after this method already carries the final status.
        force = self._force_fetch
        self._force_fetch = False
        try:
            if self.auto_refresh or force or self.data is None:
                return await self._fetch()
            # Paused: keep the data as it is, without asking the server.
            return self.data
        finally:
            self.refreshing = False

    async def _fetch(self) -> dict[str, Any]:
        try:
            xml = await self._api.fetch_xml(self._stop)
            data = self._api.parse(xml, only_trams=self._only_trams)
            data["stale"] = False
            self._last_success_data = data
            self._last_success_utc = datetime.now(timezone.utc)
            if self._failing:
                self._failing = False
                _LOGGER.info("Stop %s: fetching departures works again", self._stop)
            return data
        except Exception as err:
            if not self._failing:
                # Logged once per outage, not on every poll.
                self._failing = True
                _LOGGER.warning(
                    "Stop %s: fetching departures failed, %s: %r",
                    self._stop,
                    "showing the last known data"
                    if self._last_success_data is not None
                    else "no earlier data to show",
                    err,
                )
            if self._last_success_data is not None:
                cached = dict(self._last_success_data)
                cached["stale"] = True
                if self._last_success_utc is not None:
                    age = datetime.now(timezone.utc) - self._last_success_utc
                    cached["stale_age_s"] = int(age.total_seconds())
                return cached
            raise UpdateFailed(f"Update failed: {err}") from err
