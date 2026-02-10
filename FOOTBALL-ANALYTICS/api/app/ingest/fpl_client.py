import httpx
from typing import Any
from api.app.core.settings import settings
from api.app.core.logging import logger


class FPLClient:
    """Client for fetching data from the FPL public API."""

    def __init__(self):
        self.base_url = settings.FPL_BASE_URL
        self.timeout = httpx.Timeout(30.0, connect=10.0)

    async def _get(self, path: str) -> Any:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            logger.info(f"FPL API request: {url}")
            response = await client.get(url, headers={
                "User-Agent": "FPL-Analytics/1.0"
            })
            response.raise_for_status()
            return response.json()

    async def get_bootstrap(self) -> dict:
        """Get bootstrap-static data (players, teams, events, settings)."""
        return await self._get("/bootstrap-static/")

    async def get_fixtures(self) -> list:
        """Get all fixtures for the season."""
        return await self._get("/fixtures/")

    async def get_player_detail(self, player_id: int) -> dict:
        """Get detailed data for a specific player (history + fixtures)."""
        return await self._get(f"/element-summary/{player_id}/")

    async def get_gameweek_live(self, gw: int) -> dict:
        """Get live data for a specific gameweek."""
        return await self._get(f"/event/{gw}/live/")
