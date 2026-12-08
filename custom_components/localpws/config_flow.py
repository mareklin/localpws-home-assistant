"""Configure LocalPWS over HTTPS in the Home Assistant UI."""
import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import DOMAIN, KEY_FORMAT, InvalidAuth, InvalidResponse, get_observations, parse_origin

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
USER_SCHEMA = vol.Schema({vol.Required(CONF_URL): str, vol.Required(CONF_API_KEY): PASSWORD})
KEY_SCHEMA = vol.Schema({vol.Required(CONF_API_KEY): PASSWORD})


class LocalPWSFlow(ConfigFlow, domain=DOMAIN):
    """Set up and reauthenticate a LocalPWS station."""

    VERSION = 1

    async def _check(self, url: str, api_key: str) -> tuple[str | None, str | None]:
        try:
            origin = parse_origin(url)
        except (TypeError, ValueError):
            return "invalid_url", None
        if not KEY_FORMAT.fullmatch(api_key):
            return "invalid_auth", None
        try:
            await get_observations(async_get_clientsession(self.hass), origin, api_key)
        except InvalidAuth:
            return "invalid_auth", None
        except (TimeoutError, aiohttp.ClientError, InvalidResponse):
            return "cannot_connect", None
        return None, str(origin)

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            key = user_input[CONF_API_KEY].strip()
            error, origin = await self._check(user_input[CONF_URL], key)
            if error is None:
                await self.async_set_unique_id(origin)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"LocalPWS ({parse_origin(origin).host})",
                    data={CONF_URL: origin, CONF_API_KEY: key},
                )
            errors["base"] = error
        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            key = user_input[CONF_API_KEY].strip()
            error, _ = await self._check(entry.data[CONF_URL], key)
            if error is None:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_API_KEY: key})
            errors["base"] = error
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=KEY_SCHEMA, errors=errors
        )

