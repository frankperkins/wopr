from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class WeatherResult:
    """Structured weather data returned to the LLM (spec section 6)."""

    location: str
    temperature_c: Optional[float]
    conditions: Optional[str]
    wind_kmh: Optional[float]
    humidity: Optional[float]
    rain_probability: Optional[float]
    provider: str
    raw: dict

    def to_dict(self) -> dict:
        return {
            "location": self.location,
            "temperature": self.temperature_c,
            "conditions": self.conditions,
            "wind_kmh": self.wind_kmh,
            "humidity": self.humidity,
            "rain_probability": self.rain_probability,
            "provider": self.provider,
        }


class WeatherProviderError(Exception):
    """Raised when a provider fails to return usable data."""


class WeatherProvider(ABC):
    """
    Common interface all weather provider adapters must implement, so that
    swapping providers (spec section 5: "Changing providers should require
    minimal code changes") only means writing a new adapter + registering it
    in adapter_factory.py.
    """

    name: str = "base"

    @abstractmethod
    async def get_forecast(
        self, location: str, date: Optional[str] = None, forecast_type: str = "daily"
    ) -> WeatherResult:
        """Fetch weather data for a location. `date` is ISO 8601 or None for now."""
        raise NotImplementedError
