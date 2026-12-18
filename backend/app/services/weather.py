from datetime import datetime, timezone
from typing import List, Optional
import httpx
from app.config import get_settings

settings = get_settings()


WEATHER_SUGGESTIONS = {
    "heavy rain": "Due to rain outside, all Guests are requested to move to the indoor wedding hall.",
    "rain": "Light rain is expected nearby. Guests are advised to proceed to the covered indoor hall.",
    "thunderstorm": "Due to thunderstorm conditions, please remain inside the main wedding hall until further notice.",
    "high temperature": "Please use the designated indoor air-conditioned seating area and stay hydrated.",
    "heatwave": "Outdoor temperatures are very high. Please remain indoors and visit the refreshment counters.",
    "strong wind": "Due to strong winds, please avoid the outdoor lawn area and use the main hall.",
    "cold weather": "Guests are advised to remain in the designated indoor area where heating is available.",
    "clear": "Weather conditions are pleasant and clear. Outdoor photography and lawn seating are open.",
}


def generate_weather_suggestions(condition: str, temp_c: Optional[float] = None, wind_kph: Optional[float] = None) -> List[str]:
    cond_lower = (condition or "").strip().lower()
    suggestions: List[str] = []
    for key, text in WEATHER_SUGGESTIONS.items():
        if key in cond_lower:
            suggestions.append(text)
    if temp_c is not None and temp_c >= 36 and not any("indoor air-conditioned" in s for s in suggestions):
        suggestions.append("Due to high temperature, please use the designated indoor seating area and stay hydrated.")
    if temp_c is not None and temp_c <= 14 and not any("heating" in s for s in suggestions):
        suggestions.append("Temperatures are cool outdoors. Guests are advised to remain in the indoor hall.")
    if wind_kph is not None and wind_kph >= 35 and not any("strong winds" in s for s in suggestions):
        suggestions.append("Strong winds detected. Please avoid the affected outdoor area.")
    if not suggestions:
        suggestions.append(
            f"Weather update ({condition}): Please follow organizer instructions and stay comfortable inside the venue."
        )
    return suggestions


class WeatherService:
    """Weather adapter supporting OpenWeatherMap API when configured and manual entry for local demos."""

    @property
    def is_live_configured(self) -> bool:
        return settings.weather_api_configured

    async def fetch_live_weather(self, city_query: str) -> Optional[dict]:
        if not self.is_live_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    settings.weather_api_base_url,
                    params={"q": city_query, "appid": settings.weather_api_key, "units": "metric"},
                )
                resp.raise_for_status()
                data = resp.json()
                condition = data["weather"][0]["description"].title() if data.get("weather") else "Unknown"
                temp_c = float(data["main"]["temp"]) if data.get("main") else None
                humidity = int(data["main"]["humidity"]) if data.get("main") else None
                wind_ms = float(data["wind"]["speed"]) if data.get("wind") else 0.0
                return {
                    "condition": condition,
                    "temp_c": round(temp_c, 1) if temp_c is not None else None,
                    "humidity": humidity,
                    "wind_kph": round(wind_ms * 3.6, 1),
                    "source": "LIVE_API",
                    "updated_at": datetime.now(timezone.utc),
                    "notes": f"Live reading for {city_query}",
                }
        except Exception:
            return None


weather_service = WeatherService()
