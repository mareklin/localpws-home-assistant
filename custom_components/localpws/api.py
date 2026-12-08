"""Client for the authenticated LocalPWS observation endpoint."""
import asyncio
import json
import math
import re
from typing import Any

import aiohttp
from yarl import URL

DOMAIN = "localpws"
CURRENT_PATH = "api/v1/current"
STATION_ID = "FOSHKplugin"
STATION_NAME = "Veľké Bierovce"
MAX_BODY = 128 * 1024
KEY_FORMAT = re.compile(r"[0-9a-f]{64}")


class InvalidAuth(Exception):
    """The gateway rejected the client's key."""


class InvalidResponse(Exception):
    """The server returned a response outside the LocalPWS API contract."""


def parse_origin(value: str) -> URL:
    url = URL(value.strip())
    if (
        url.scheme != "https"
        or not url.host
        or url.raw_user is not None
        or url.raw_password is not None
        or url.path != "/"
        or url.query_string
        or url.fragment
    ):
        raise ValueError("Expected an HTTPS origin")
    # Accessing port also validates it on yarl versions that parse it lazily.
    if url.port is None or not 1 <= url.port <= 65535:
        raise ValueError("Invalid port")
    return url.origin()


async def get_observations(
    session: aiohttp.ClientSession, origin: URL, api_key: str
) -> tuple[dict[str, int | float | str], dict[str, Any] | None]:
    endpoint = origin / CURRENT_PATH
    async with asyncio.timeout(10):
        async with session.get(
            endpoint, headers={"X-API-Key": api_key}, allow_redirects=False
        ) as response:
            if response.status in (401, 403):
                raise InvalidAuth
            if response.status != 200:
                raise InvalidResponse(f"HTTP {response.status}")
            chunks = bytearray()
            async for chunk in response.content.iter_chunked(8192):
                chunks.extend(chunk)
                if len(chunks) > MAX_BODY:
                    raise InvalidResponse("Oversized observation response")
    try:
        data = json.loads(chunks)
    except (ValueError, RecursionError) as error:
        raise InvalidResponse("Invalid JSON") from error
    if not isinstance(data, dict) or data.get("station_id") != STATION_ID:
        raise InvalidResponse("Unknown station")
    fields = data.get("observations")
    if not isinstance(fields, dict) or not fields:
        raise InvalidResponse("Missing observations")
    observations = {
        key: value
        for key, value in fields.items()
        if (type(value) is int and abs(value) <= 10**12)
        or (type(value) is float and math.isfinite(value) and abs(value) <= 10**12)
        or (isinstance(value, str) and 0 < len(value) <= 128)
    }
    forecast = data.get("forecast")
    return observations, forecast if isinstance(forecast, dict) else None
