from __future__ import annotations

from typing import Optional
from urllib.parse import quote

import httpx

from app.config import Settings
from app.weather_providers.base import WeatherProvider, WeatherResult, WeatherProviderError


class XWeatherProvider(WeatherProvider):
    """
    Adapter for xweather (data.api.xweather.com, formerly AerisWeather).

    Auth: xweather uses a client_id / client_secret pair passed as query
    params (`client_id`, `client_secret`) rather than a single bearer token.
    Both values are read from Settings (which itself reads them from the
    environment / .env — see app/config.py) and are never hardcoded or
    logged.

    NOTE: xweather has more than one relevant endpoint family (`/forecasts`,
    `/conditions`, `/observations`). This adapter uses `/forecasts/{location}`
    for the default daily forecast case. If your account/plan uses different
    endpoint paths, adjust `_build_url` only — the rest of the app is
    unaffected because everything downstream talks to `WeatherResult`.
    """

    name = "xweather"

    def __init__(self, settings: Settings, client: Optional[httpx.AsyncClient] = None):
        if not settings.weather_credentials_configured():
            raise WeatherProviderError(
                "xweather credentials are not configured. Set XWEATHER_CLIENT_ID and "
                "XWEATHER_CLIENT_SECRET in your .env file."
            )
        self._settings = settings
        self._client = client or httpx.AsyncClient(timeout=10.0)

    def _build_url(self, location: str, forecast_type: str) -> str:
        endpoint = "forecasts" if forecast_type != "conditions" else "conditions"
        base = self._settings.xweather_base_url.rstrip("/")
        # xweather expects the location segment percent-encoded, e.g.
        # "Barcelona, ES" -> "Barcelona%2C%20ES". `safe=""` ensures commas
        # and spaces are both encoded rather than left as literals.
        encoded_location = quote(location, safe="")
        return f"{base}/{endpoint}/{encoded_location}"

    async def get_forecast(
        self, location: str, date: Optional[str] = None, forecast_type: str = "daily"
    ) -> WeatherResult:
        url = self._build_url(location, forecast_type)
        params = {
            "client_id": self._settings.xweather_client_id,
            "client_secret": self._settings.xweather_client_secret,
            "format": "json",
        }
        if forecast_type == "daily":
            params["filter"] = "day"
            params["limit"] = "1"

        try:
            response = await self._client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPError as exc:
            raise WeatherProviderError(f"xweather request failed: {exc}") from exc

        if not payload.get("success", False):
            error = payload.get("error", {}).get("description", "unknown error")
            raise WeatherProviderError(f"xweather API error: {error}")

        try:
            periods = payload["response"][0]["periods"]
            period = periods[0]
        except (KeyError, IndexError, TypeError) as exc:
            raise WeatherProviderError("xweather response missing expected fields") from exc

        return WeatherResult(
            location=location,
            temperature_c=period.get("avgTempC") or period.get("tempC"),
            conditions=period.get("weather"),
            wind_kmh=period.get("windSpeedKPH"),
            humidity=period.get("avgHumidity") or period.get("humidity"),
            rain_probability=period.get("pop"),
            provider=self.name,
            raw=payload,
        )

    async def aclose(self) -> None:
        await self._client.aclose()