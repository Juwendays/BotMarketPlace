"""Scraper interface + shared httpx/Playwright helpers."""
import asyncio
import random
from dataclasses import dataclass
from typing import Optional

import httpx

import config
from utils.logger import log


@dataclass
class ProductData:
    name: str
    price: float
    image_url: Optional[str]
    platform: str
    url: str


class Scraper:
    platform: str = "base"

    async def fetch(self, url: str) -> Optional[ProductData]:
        for attempt in range(1, config.SCRAPE_RETRY_COUNT + 1):
            try:
                data = await self._fetch_http(url)
                if data:
                    return data
            except Exception as e:
                log.warning(f"[{self.platform}] HTTP attempt {attempt} failed: {e}")
            await asyncio.sleep(random.uniform(config.SCRAPE_DELAY_MIN_SEC, config.SCRAPE_DELAY_MAX_SEC))

        if config.USE_PLAYWRIGHT_FALLBACK:
            log.info(f"[{self.platform}] Falling back to Playwright for {url}")
            try:
                return await self._fetch_browser(url)
            except Exception as e:
                log.error(f"[{self.platform}] Playwright fallback failed: {e}")
        return None

    async def _fetch_http(self, url: str) -> Optional[ProductData]:
        raise NotImplementedError

    async def _fetch_browser(self, url: str) -> Optional[ProductData]:
        raise NotImplementedError

    @staticmethod
    def _client() -> httpx.AsyncClient:
        headers = {
            "User-Agent": random.choice(config.USER_AGENTS),
            "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
            "Accept": "application/json, text/html;q=0.9, */*;q=0.5",
        }
        proxy = config.HTTP_PROXY
        return httpx.AsyncClient(
            headers=headers,
            timeout=config.SCRAPE_TIMEOUT_SEC,
            follow_redirects=True,
            proxy=proxy,
        )
