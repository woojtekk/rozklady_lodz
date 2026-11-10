from __future__ import annotations

from typing import Any
from datetime import datetime, timezone

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity


from .const import (
    CONF_LINES,
    CONF_NAME,
    CONF_STOP_NUMBER,
    DEFAULT_NAME,
    DOMAIN,
)
from .coordinator import RozkladyCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: RozkladyCoordinator = hass.data[DOMAIN][entry.entry_id]
    lines_config = entry.options.get(CONF_LINES, entry.data[CONF_LINES])
    lines = [line.strip().upper() for line in str(lines_config).split(",") if line.strip()]
    name_prefix = entry.data.get(CONF_NAME) or DEFAULT_NAME

    entities: list[SensorEntity] = [
        DepartureSensor(coordinator, entry, line, name_prefix) for line in lines
    ]
    entities.append(LastUpdateSensor(coordinator, entry, name_prefix))
    entities.append(StatusSensor(coordinator, entry, name_prefix))
    async_add_entities(entities)


class DepartureSensor(CoordinatorEntity[RozkladyCoordinator], SensorEntity):
    _attr_icon = "mdi:tram"
    _attr_native_unit_of_measurement = "min"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: RozkladyCoordinator, entry: ConfigEntry, line: str, name_prefix: str
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._line = line
        self._attr_unique_id = f"{entry.entry_id}_line_{line}"
        self._attr_name = f"{name_prefix} {line}"

    @property
    def device_info(self) -> DeviceInfo:
        stop = self._entry.data.get(CONF_STOP_NUMBER)
        return DeviceInfo(
            identifiers={(DOMAIN, f"stop_{stop}")},
            name=f"Rozklady Lodz ({stop})",
            manufacturer="rozklady.lodz.pl",
            model="Realtime departures",
        )

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data or {}
        is_stale = bool(data.get("stale"))
        elapsed_minutes = 0
        if is_stale and self.coordinator.last_success_utc is not None:
            elapsed_s = (datetime.now(timezone.utc) - self.coordinator.last_success_utc).total_seconds()
            elapsed_minutes = int(elapsed_s // 60)
        departures = (data.get("departures") or {}).get(self._line)
        if not departures:
            return None
        for item in departures["items"]:
            minutes = item.get("minutes")
            if minutes is None:
                continue
            remaining = int(minutes) - elapsed_minutes
            if remaining < 0:
                # Already departed (stale data) — look at the next one.
                continue
            return remaining
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        is_stale = bool(data.get("stale"))
        elapsed_minutes = 0
        if is_stale and self.coordinator.last_success_utc is not None:
            elapsed_s = (datetime.now(timezone.utc) - self.coordinator.last_success_utc).total_seconds()
            elapsed_minutes = int(elapsed_s // 60)
        departures = (data.get("departures") or {}).get(self._line) or {}

        items = departures.get("items") or []
        minutes_list: list[int] = []
        for item in items:
            minutes = item.get("minutes")
            if minutes is None:
                continue
            remaining = int(minutes) - elapsed_minutes
            if remaining < 0:
                continue
            minutes_list.append(max(0, remaining))
        pretty_list = [item["pretty"] for item in items]

        return {
            "stop_name": data.get("stop_name"),
            "direction": departures.get("dir"),
            "minutes_list": minutes_list,
            "pretty_list": pretty_list,
            "line": self._line,
            "stale": is_stale,
            "stale_age_s": data.get("stale_age_s"),
        }


class LastUpdateSensor(CoordinatorEntity[RozkladyCoordinator], SensorEntity):
    """Time of the last successful fetch.

    Exposed as a timestamp (the frontend renders it as "x seconds ago"), so the
    state only changes when new data arrives instead of every second.
    """

    _attr_icon = "mdi:clock-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(
        self, coordinator: RozkladyCoordinator, entry: ConfigEntry, name_prefix: str
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        # unique_id kept from the previous "age in seconds" version so the
        # entity_id used in dashboards does not change.
        self._attr_unique_id = f"{entry.entry_id}_last_update_age"
        self._attr_name = f"{name_prefix} ostatnia aktualizacja"

    @property
    def device_info(self) -> DeviceInfo:
        stop = self._entry.data.get(CONF_STOP_NUMBER)
        return DeviceInfo(
            identifiers={(DOMAIN, f"stop_{stop}")},
            name=f"Rozklady Lodz ({stop})",
            manufacturer="rozklady.lodz.pl",
            model="Realtime departures",
        )

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.last_success_utc


STATUS_REFRESHING = "w trakcie odświeżania"
STATUS_CURRENT = "aktualny"
STATUS_STALE = "przedawniony"


class StatusSensor(CoordinatorEntity[RozkladyCoordinator], SensorEntity):
    _attr_icon = "mdi:database-sync-outline"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATUS_REFRESHING, STATUS_CURRENT, STATUS_STALE]

    def __init__(
        self, coordinator: RozkladyCoordinator, entry: ConfigEntry, name_prefix: str
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_status"
        self._attr_name = f"{name_prefix} status"

    @property
    def device_info(self) -> DeviceInfo:
        stop = self._entry.data.get(CONF_STOP_NUMBER)
        return DeviceInfo(
            identifiers={(DOMAIN, f"stop_{stop}")},
            name=f"Rozklady Lodz ({stop})",
            manufacturer="rozklady.lodz.pl",
            model="Realtime departures",
        )

    @property
    def native_value(self) -> str:
        if self.coordinator.refreshing:
            return STATUS_REFRESHING
        if (self.coordinator.data or {}).get("stale"):
            return STATUS_STALE
        return STATUS_CURRENT
