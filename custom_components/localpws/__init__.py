"""LocalPWS config entry and shared polling coordinator."""
from datetime import timedelta
import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import DOMAIN, InvalidAuth, InvalidResponse, get_observations, parse_origin

_LOGGER = logging.getLogger(__name__)
OBSERVATIONS = dict[str, int | float | str]
PLATFORMS = [Platform.SENSOR, Platform.WEATHER]


class LocalPWSCoordinator(DataUpdateCoordinator[OBSERVATIONS]):
    """Fetch one observation per interval for all entities."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(seconds=30),
        )
        self.origin = parse_origin(entry.data[CONF_URL])
        self.api_key = entry.data[CONF_API_KEY]
        self.forecast = None

    async def _async_update_data(self) -> OBSERVATIONS:
        try:
            observations, self.forecast = await get_observations(
                async_get_clientsession(self.hass), self.origin, self.api_key
            )
            return observations
        except InvalidAuth as error:
            raise ConfigEntryAuthFailed("LocalPWS API key rejected") from error
        except (aiohttp.ClientError, TimeoutError, InvalidResponse) as error:
            raise UpdateFailed("LocalPWS observation is unavailable") from error


type LocalPWSEntry = ConfigEntry[LocalPWSCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: LocalPWSEntry) -> bool:
    coordinator = LocalPWSCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LocalPWSEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
