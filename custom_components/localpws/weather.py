"""Combine station observations with a selected Home Assistant forecast."""
from asyncio import Lock
from datetime import timedelta
from time import monotonic

from homeassistant.components.weather import Forecast, WeatherEntity, WeatherEntityFeature
from homeassistant.const import UnitOfLength, UnitOfPressure, UnitOfSpeed, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.unit_conversion import DistanceConverter, TemperatureConverter

from . import CONF_FORECAST_SOURCE, LocalPWSCoordinator, LocalPWSEntry
from .api import DOMAIN, STATION_ID

FORECAST_INTERVAL = timedelta(minutes=30)
CONDITIONS = frozenset({
    "clear-night", "cloudy", "exceptional", "fog", "hail", "lightning", "lightning-rainy",
    "partlycloudy", "pouring", "rainy", "snowy", "snowy-rainy", "sunny", "windy", "windy-variant",
})


async def async_setup_entry(
    hass: HomeAssistant, entry: LocalPWSEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([LocalPWSWeather(entry)])


class LocalPWSWeather(CoordinatorEntity[LocalPWSCoordinator], WeatherEntity):
    """Weather for the physical station with a nearby daily forecast."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_native_precipitation_unit = UnitOfLength.MILLIMETERS

    def __init__(self, entry: LocalPWSEntry) -> None:
        super().__init__(entry.runtime_data)
        self._attr_unique_id = f"{entry.entry_id}_weather"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="LocalPWS", manufacturer=STATION_ID,
        )
        self._forecast_source = entry.options.get(CONF_FORECAST_SOURCE)
        self._attr_supported_features = (
            WeatherEntityFeature.FORECAST_DAILY if self._forecast_source else WeatherEntityFeature(0)
        )
        self._forecast_lock = Lock()
        self._forecast: list[Forecast] | None = None
        self._forecast_until = 0.0

    def _number(self, key: str) -> float | None:
        value = self.coordinator.data.get(key)
        return value if type(value) in (int, float) else None

    @property
    def native_temperature(self) -> float | None:
        return self._number("tempc")

    @property
    def humidity(self) -> float | None:
        return self._number("humidity")

    @property
    def native_pressure(self) -> float | None:
        return self._number("baromrelhpa")

    @property
    def native_dew_point(self) -> float | None:
        return self._number("dewptc")

    @property
    def native_apparent_temperature(self) -> float | None:
        return self._number("feelslikec")

    @property
    def native_wind_speed(self) -> float | None:
        return self._number("windspeedkmh")

    @property
    def native_wind_gust_speed(self) -> float | None:
        return self._number("windgustkmh")

    @property
    def wind_bearing(self) -> float | None:
        return self._number("winddir")

    @property
    def condition(self) -> str | None:
        source = self.hass.states.get(self._forecast_source) if self._forecast_source else None
        return source.state if source and source.state in CONDITIONS else None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if not self._forecast_source:
            return
        self.async_on_remove(
            async_track_state_change_event(self.hass, self._forecast_source, self._source_changed)
        )
        self.async_on_remove(
            async_track_time_interval(self.hass, self._notify_forecast, FORECAST_INTERVAL)
        )

    @callback
    def _source_changed(self, event) -> None:
        self.async_write_ha_state()

    async def _notify_forecast(self, now) -> None:
        self._forecast_until = 0
        await self.async_update_listeners(["daily"])

    async def async_forecast_daily(self) -> list[Forecast] | None:
        if not self._forecast_source:
            return None
        async with self._forecast_lock:
            if monotonic() < self._forecast_until:
                return self._forecast
            source = self.hass.states.get(self._forecast_source)
            self._forecast = None
            self._forecast_until = monotonic() + 60
            if source is None or source.state in {"unknown", "unavailable"}:
                return None
            try:
                response = await self.hass.services.async_call(
                    "weather", "get_forecasts",
                    {"entity_id": self._forecast_source, "type": "daily"},
                    blocking=True, return_response=True,
                )
            except HomeAssistantError:
                return None
            days = (response or {}).get(self._forecast_source, {}).get("forecast") or []
            self._forecast = [
                self._forecast_day(day, source.attributes)
                for day in days if isinstance(day, dict) and isinstance(day.get("datetime"), str)
            ] or None
            if self._forecast is not None:
                self._forecast_until = monotonic() + FORECAST_INTERVAL.total_seconds()
            return self._forecast

    @staticmethod
    def _forecast_day(day, units) -> Forecast:
        result = Forecast(datetime=day["datetime"])
        if day.get("condition") in CONDITIONS:
            result["condition"] = day["condition"]
        temperature_unit = units.get("temperature_unit")
        for field in ("temperature", "templow"):
            if temperature_unit is not None and type(day.get(field)) in (int, float):
                result[f"native_{field}"] = TemperatureConverter.convert(
                    day[field], temperature_unit, UnitOfTemperature.CELSIUS
                )
        precipitation_unit = units.get("precipitation_unit")
        if precipitation_unit is not None and type(day.get("precipitation")) in (int, float):
            result["native_precipitation"] = DistanceConverter.convert(
                day["precipitation"], precipitation_unit, UnitOfLength.MILLIMETERS
            )
        if type(day.get("precipitation_probability")) is int:
            result["precipitation_probability"] = day["precipitation_probability"]
        return result
