"""Exercise the production HTTP client without importing Home Assistant."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import aiohttp
from yarl import URL

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "localpws_api_under_test", ROOT / "custom_components/localpws/api.py"
)
api = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api)
ORIGIN = URL("https://weather.example.com:45705")
TEST_KEY = "a" * 64  # Synthetic test value, never a station credential.


class Response:
    def __init__(self, body, status=200):
        self.status = status
        self.body = body
        self.content = self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def iter_chunked(self, size):
        for offset in range(0, len(self.body), size):
            yield self.body[offset:offset + size]


class Session:
    def __init__(self, body, status=200):
        self.response = Response(body, status)
        self.calls = []

    def get(self, endpoint, **kwargs):
        self.calls.append((endpoint, kwargs))
        return self.response


def payload(observations=None, **extra):
    return json.dumps({
        "station_id": "FOSHKplugin",
        "observations": observations if observations is not None else {"tempc": 4.2},
        **extra,
    }).encode()


class OriginTests(unittest.TestCase):
    def test_https_origin_is_normalized(self):
        self.assertEqual(api.parse_origin(" https://weather.example.com:45705/ "), ORIGIN)

    def test_invalid_origins_are_rejected(self):
        for value in (
            "http://weather.example.com", "https://weather.example.com/api/v1/current",
            "https://weather.example.com?key=value", "https://weather.example.com#data",
            "https://user:password@weather.example.com", "https://weather.example.com:0",
            "https://weather.example.com:65536", "weather.example.com", "https://",
        ):
            with self.subTest(value=value), self.assertRaises((ValueError, TypeError)):
                api.parse_origin(value)

    def test_key_format(self):
        self.assertIsNotNone(api.KEY_FORMAT.fullmatch(TEST_KEY))
        for key in ("a" * 63, "a" * 65, "A" * 64, "g" * 64, ""):
            with self.subTest(length=len(key)):
                self.assertIsNone(api.KEY_FORMAT.fullmatch(key))


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_request_path_header_and_redirect_policy(self):
        session = Session(payload())
        observations, forecast = await api.get_observations(session, ORIGIN, TEST_KEY)
        self.assertEqual(observations, {"tempc": 4.2})
        self.assertIsNone(forecast)
        self.assertEqual(session.calls, [(
            ORIGIN / "api/v1/current",
            {"headers": {"X-API-Key": TEST_KEY}, "allow_redirects": False},
        )])

    async def test_auth_failures(self):
        for status in (401, 403):
            with self.subTest(status=status), self.assertRaises(api.InvalidAuth):
                await api.get_observations(Session(b"", status), ORIGIN, TEST_KEY)

    async def test_http_errors_and_redirects(self):
        for status in (204, 301, 302, 307, 400, 404, 429, 500, 503):
            with self.subTest(status=status), self.assertRaises(api.InvalidResponse):
                await api.get_observations(Session(b"", status), ORIGIN, TEST_KEY)

    async def test_invalid_json_and_envelopes(self):
        for body in (
            b"not JSON", b"[]", b"null", b"{}",
            b'{"station_id":"other","observations":{"tempc":1}}',
            b'{"station_id":"FOSHKplugin","observations":[]}',
            b'{"station_id":"FOSHKplugin","observations":{}}',
        ):
            with self.subTest(body=body), self.assertRaises(api.InvalidResponse):
                await api.get_observations(Session(body), ORIGIN, TEST_KEY)

    async def test_filters_invalid_values_and_keeps_valid_boundaries(self):
        valid = {"tempc": 4.2, "dateutc": "2027-01-01T12:00:00Z",
                 "upper": 10**12, "lower": -(10**12), "text": "x" * 128}
        fields = {**valid, "null": None, "bool": True, "list": [], "object": {},
                  "empty": "", "long": "x" * 129, "large": 10**12 + 1,
                  "nan": float("nan"), "infinite": float("inf")}
        observed, _ = await api.get_observations(Session(payload(fields)), ORIGIN, TEST_KEY)
        self.assertEqual(observed, valid)

    async def test_optional_forecast(self):
        for forecast in (None, [], "invalid", {"daily": []}):
            with self.subTest(forecast=forecast):
                _, result = await api.get_observations(
                    Session(payload(forecast=forecast)), ORIGIN, TEST_KEY
                )
                self.assertEqual(result, forecast if isinstance(forecast, dict) else None)

    async def test_body_limit_across_chunks(self):
        with self.assertRaises(api.InvalidResponse):
            await api.get_observations(Session(b" " * (api.MAX_BODY + 1)), ORIGIN, TEST_KEY)
        body = payload()
        exact = body + b" " * (api.MAX_BODY - len(body))
        observed, _ = await api.get_observations(Session(exact), ORIGIN, TEST_KEY)
        self.assertEqual(observed, {"tempc": 4.2})

    async def test_network_failure_is_propagated(self):
        for error in (aiohttp.ClientConnectionError(), TimeoutError()):
            with self.subTest(error=type(error).__name__):
                with patch.object(Session, "get", side_effect=error):
                    with self.assertRaises(type(error)):
                        await api.get_observations(Session(b""), ORIGIN, TEST_KEY)

    async def test_later_success_after_transient_failure(self):
        session = Session(b"", 503)
        with self.assertRaises(api.InvalidResponse):
            await api.get_observations(session, ORIGIN, TEST_KEY)
        session.response = Response(payload())
        observed, _ = await api.get_observations(session, ORIGIN, TEST_KEY)
        self.assertEqual(observed["tempc"], 4.2)

    async def test_garden_field_disappears_and_returns(self):
        for fields in (
            {"tempc": 4.2, "garden_temp_2m": 3.9, "garden_temp_5cm": 2.7},
            {"tempc": 4.3, "garden_temp_2m": 4.0},
            {"tempc": 4.4, "garden_temp_2m": 4.1, "garden_temp_5cm": 2.8},
        ):
            observed, _ = await api.get_observations(Session(payload(fields)), ORIGIN, TEST_KEY)
            self.assertEqual(observed, fields)


class MetadataTests(unittest.TestCase):
    def test_json_and_english_translation(self):
        directory = ROOT / "custom_components/localpws"
        for path in [*directory.rglob("*.json"), ROOT / "hacs.json"]:
            with self.subTest(path=path.name):
                json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(
            json.loads((directory / "strings.json").read_text(encoding="utf-8")),
            json.loads((directory / "translations/en.json").read_text(encoding="utf-8")),
        )


if __name__ == "__main__":
    unittest.main()
