"""Tokopedia scraper — HTML parse + Playwright fallback.

Tokopedia ships product data via __NEXT_DATA__ / inline JSON. Schema can
change without notice; if scraping breaks, inspect the page source and
update the regexes here.
"""
import json
import re
from typing import Optional

from bs4 import BeautifulSoup

from scrapers.base import ProductData, Scraper
from utils.logger import log


class TokopediaScraper(Scraper):
    platform = "tokopedia"

    async def _fetch_http(self, url: str) -> Optional[ProductData]:
        async with self._client() as client:
            r = await client.get(url)
            if r.status_code != 200:
                log.warning(f"[tokopedia] status={r.status_code} url={url}")
                return None
            return self._parse_html(r.text, url)

    def _parse_html(self, html: str, url: str) -> Optional[ProductData]:
        soup = BeautifulSoup(html, "html.parser")

        for tag in soup.find_all("script", {"type": "application/ld+json"}):
            try:
                data = json.loads(tag.string or "{}")
                if isinstance(data, dict) and data.get("@type") == "Product":
                    name = data.get("name") or ""
                    offers = data.get("offers") or {}
                    price_raw = offers.get("price") if isinstance(offers, dict) else None
                    if price_raw is None and isinstance(offers, list) and offers:
                        price_raw = offers[0].get("price")
                    image = data.get("image")
                    if isinstance(image, list):
                        image = image[0] if image else None
                    if name and price_raw is not None:
                        return ProductData(
                            name=name,
                            price=float(price_raw),
                            image_url=image,
                            platform=self.platform,
                            url=url,
                        )
            except (json.JSONDecodeError, TypeError, ValueError):
                continue

        next_data = soup.find("script", {"id": "__NEXT_DATA__"})
        if next_data and next_data.string:
            m = re.search(r'"price"\s*:\s*"?(\d+)"?', next_data.string)
            name_m = re.search(r'"productName"\s*:\s*"([^"]+)"', next_data.string)
            img_m = re.search(r'"imageUrl"\s*:\s*"([^"]+)"', next_data.string)
            if m and name_m:
                return ProductData(
                    name=name_m.group(1),
                    price=float(m.group(1)),
                    image_url=img_m.group(1) if img_m else None,
                    platform=self.platform,
                    url=url,
                )

        log.warning(f"[tokopedia] could not parse product data from {url}")
        return None

    async def _fetch_browser(self, url: str) -> Optional[ProductData]:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            ctx = await browser.new_context(locale="id-ID")
            page = await ctx.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(2000)
                html = await page.content()
                return self._parse_html(html, url)
            finally:
                await browser.close()
