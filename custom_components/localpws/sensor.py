"""Automatically create one entity per supported observation field."""
from datetime import UTC, date, datetime
from math import isfinite
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import LocalPWSCoordinator, LocalPWSEntry
from .api import DOMAIN, STATION_ID, STATION_NAME

# A null unit marks text or categorical observations. An empty unit marks a number
# with no physical unit.
FIELDS = (
    ("baromrelhpa", "Relative pressure", "hPa", SensorDeviceClass.ATMOSPHERIC_PRESSURE),
    ("baromabshpa", "Absolute pressure", "hPa", SensorDeviceClass.ATMOSPHERIC_PRESSURE),
    ("tempc", "Outdoor temperature", "°C", SensorDeviceClass.TEMPERATURE),
    ("garden_temp_2m", "Outdoor temperature 2m", "°C", SensorDeviceClass.TEMPERATURE),
    ("garden_temp_5cm", "Outdoor temperature 5cm", "°C", SensorDeviceClass.TEMPERATURE),
    ("humidity", "Outdoor humidity", "%", SensorDeviceClass.HUMIDITY),
    ("winddir", "Wind direction", "°", None),
    ("winddir_cardinal", "Wind Direction - Cardinal", None, None),
    ("windspeedkmh", "Wind speed", "km/h", SensorDeviceClass.WIND_SPEED),
    ("windgustkmh", "Wind gust", "km/h", SensorDeviceClass.WIND_SPEED),
    ("maxdailygust", "Daily maximum wind gust", "km/h", SensorDeviceClass.WIND_SPEED),
    ("rainratemm", "Rain rate", "mm/h", SensorDeviceClass.PRECIPITATION_INTENSITY),
    ("eventrainmm", "Event rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("hourlyrainmm", "Hourly rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("dailyrainmm", "Daily rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("weeklyrainmm", "Weekly rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("monthlyrainmm", "Monthly rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("yearlyrainmm", "Yearly rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("totalrainmm", "Total rain", "mm", SensorDeviceClass.PRECIPITATION),
    ("solarradiation", "Solar irradiance", "W/m²", SensorDeviceClass.IRRADIANCE),
    ("uv", "UV index", "", None),
    ("vpd", "Vapor pressure deficit", "kPa", None),
    ("dewptc", "Dew point", "°C", SensorDeviceClass.TEMPERATURE),
    ("windchillc", "Wind chill", "°C", SensorDeviceClass.TEMPERATURE),
    ("feelslikec", "Feels like", "°C", SensorDeviceClass.TEMPERATURE),
    ("heatindexc", "Heat index", "°C", SensorDeviceClass.TEMPERATURE),
    ("windspdkmh_avg10m", "10-minute average wind speed", "km/h", SensorDeviceClass.WIND_SPEED),
    ("winddir_avg10m", "10-minute average wind direction", "°", None),
    ("windgustkmh_max10m", "10-minute maximum wind gust", "km/h", SensorDeviceClass.WIND_SPEED),
    ("brightness", "Illuminance", "lx", SensorDeviceClass.ILLUMINANCE),
    ("sunhours", "Sunshine duration", "h", SensorDeviceClass.DURATION),
    ("pchange1", "One-hour pressure change", "hPa", None),
    ("pchange3", "Three-hour pressure change", "hPa", None),
    ("wnowlvl", "Current weather code", None, None),
    ("wproglvl", "Forecast weather code", None, None),
    ("ptrend1", "One-hour pressure trend", None, None),
    ("ptrend3", "Three-hour pressure trend", None, None),
    ("wnowtxt", "Current weather", None, None),
    ("wprogtxt", "Weather forecast", None, None),
    ("dateutc", "Observation time", None, SensorDeviceClass.TIMESTAMP),
    ("model", "Station model", None, None),
)
COMPASS_POINTS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")
STATION_TIMEZONE = ZoneInfo("Europe/Bratislava")
STATION_ELEVATION = 201
STATION_SENSORS = (
    SensorEntityDescription(
        key="elevation", name="Elevation", device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS, icon="mdi:elevation-rise",
    ),
    SensorEntityDescription(
        key="forecast_precipitation_today", name="Forecast precipitation today",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
    ),
)

DESCRIPTIONS = {
    key: SensorEntityDescription(
        key=key, name=name, native_unit_of_measurement=unit or None,
        device_class=device_class,
        state_class=SensorStateClass.MEASUREMENT if unit is not None else None,
    )
    for key, name, unit, device_class in FIELDS
}


def forecast_precipitation_today(forecast: dict | None, today: date) -> float | None:
    """Return this station's calendar-day precipitation estimate, in mm."""
    days = (forecast or {}).get("daily")
    if not isinstance(days, list):
        return None
    for day in days[:5]:
        if not isinstance(day, dict) or not isinstance(day.get("datetime"), str):
            continue
        try:
            time = datetime.fromisoformat(day["datetime"])
        except ValueError:
            continue
        if time.tzinfo is None or time.astimezone(STATION_TIMEZONE).date() != today:
            continue
        value = day.get("native_precipitation")
        if type(value) in (int, float) and 0 <= value <= 10**6:
            return value
    return None


async def async_setup_entry(
    hass: HomeAssistant, entry: LocalPWSEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    added = set()
    async_add_entities([
        LocalPWSSensor(coordinator, entry.entry_id, description)
        for description in STATION_SENSORS
    ])

    def add_new_sensors() -> None:
        new_fields = (coordinator.data.keys() & DESCRIPTIONS.keys()) - added
        if "winddir" in coordinator.data and "winddir_cardinal" not in added:
            new_fields.add("winddir_cardinal")
        if new_fields:
            async_add_entities([
                LocalPWSSensor(coordinator, entry.entry_id, DESCRIPTIONS[key])
                for key in sorted(new_fields)
            ])
            added.update(new_fields)

    add_new_sensors()
    entry.async_on_unload(coordinator.async_add_listener(add_new_sensors))


class LocalPWSSensor(CoordinatorEntity[LocalPWSCoordinator], SensorEntity):
    """Expose an observation from the LocalPWS station."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: LocalPWSCoordinator, entry_id: str,
        description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        if description.key == "winddir_cardinal":
            self._attr_icon = "mdi:weather-windy"
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)}, name=STATION_NAME,
            manufacturer=STATION_ID,
        )

    @property
    def available(self) -> bool:
        key = self.entity_description.key
        if key in {"garden_temp_2m", "garden_temp_5cm"} and key not in self.coordinator.data:
            return False
        return super().available

    @property
    def native_value(self) -> int | float | str | datetime | None:
        """Return the last observation value."""
        if self.entity_description.key == "elevation":
            return STATION_ELEVATION
        if self.entity_description.key == "forecast_precipitation_today":
            return forecast_precipitation_today(
                self.coordinator.forecast, datetime.now(STATION_TIMEZONE).date()
            )
        if self.entity_description.key == "winddir_cardinal":
            direction = self.coordinator.data.get("winddir")
            if not isinstance(direction, (int, float)) or not isfinite(direction) or not 0 <= direction <= 360:
                return None
            return COMPASS_POINTS[int((direction + 11.25) // 22.5) % 16]
        value = self.coordinator.data.get(self.entity_description.key)
        if self.entity_description.key != "dateutc":
            return value
        if not isinstance(value, str):
            return None
        try:
            timestamp = datetime.fromisoformat(value)
        except ValueError:
            return None
        # FOSHK dateutc values without an explicit offset are already in UTC.
        if timestamp.tzinfo is None:
            return timestamp.replace(tzinfo=UTC)
        return timestamp.astimezone(UTC)
