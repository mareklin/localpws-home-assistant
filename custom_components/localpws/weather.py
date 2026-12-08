"""Combine station observations with the forecast delivered by LocalPWS."""
from datetime import datetime
from math import isfinite

from homeassistant.components.weather import Forecast, WeatherEntity, WeatherEntityFeature
from homeassistant.const import UnitOfLength, UnitOfPressure, UnitOfSpeed, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import LocalPWSCoordinator, LocalPWSEntry
from .api import DOMAIN, STATION_ID, STATION_NAME

CONDITIONS = frozenset({
    "clear-night", "cloudy", "exceptional", "fog", "hail", "lightning", "lightning-rainy",
    "partlycloudy", "pouring", "rainy", "snowy", "snowy-rainy", "sunny", "windy", "windy-variant",
})


async def async_setup_entry(
    hass: HomeAssistant, entry: LocalPWSEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([LocalPWSWeather(entry)])


class LocalPWSWeather(CoordinatorEntity[LocalPWSCoordinator], WeatherEntity):
    """Observations and the common forecast for the station's location."""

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
            identifiers={(DOMAIN, entry.entry_id)}, name=STATION_NAME, manufacturer=STATION_ID,
        )
        self._last_forecast = self.coordinator.forecast
        self._daily = self._daily_forecast()

    @property
    def supported_features(self) -> WeatherEntityFeature:
        return WeatherEntityFeature.FORECAST_DAILY if self._daily else WeatherEntityFeature(0)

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
        condition = (self.coordinator.forecast or {}).get("condition")
        return condition if isinstance(condition, str) and condition in CONDITIONS else None

    @property
    def attribution(self) -> str | None:
        return "Predpoveď: Open-Meteo (open-meteo.com), CC BY 4.0" if self.coordinator.forecast else None

    @callback
    def _handle_coordinator_update(self) -> None:
        forecast = self.coordinator.forecast
        if forecast != self._last_forecast:
            self._last_forecast = forecast
            self._daily = self._daily_forecast()
            self.hass.async_create_task(self.async_update_listeners(["daily"]))
        super()._handle_coordinator_update()

    async def async_forecast_daily(self) -> list[Forecast] | None:
        return self._daily

    def _daily_forecast(self) -> list[Forecast] | None:
        days = (self.coordinator.forecast or {}).get("daily")
        if not isinstance(days, list):
            return None
        result = []
        for day in days[:5]:
            if row := self._forecast_day(day):
                result.append(row)
        return result or None

    @staticmethod
    def _forecast_day(day) -> Forecast | None:
        if not isinstance(day, dict) or not isinstance(day.get("datetime"), str):
            return None
        try:
            if datetime.fromisoformat(day["datetime"]).tzinfo is None:
                return None
        except ValueError:
            return None
        result = Forecast(datetime=day["datetime"])
        if isinstance(day.get("condition"), str) and day["condition"] in CONDITIONS:
            result["condition"] = day["condition"]
        for field in ("native_temperature", "native_templow", "native_precipitation"):
            value = day.get(field)
            if type(value) in (int, float) and abs(value) <= 10**6 and isfinite(value):
                result[field] = value
        chance = day.get("precipitation_probability")
        if type(chance) is int and 0 <= chance <= 100:
            result["precipitation_probability"] = chance
        return result
