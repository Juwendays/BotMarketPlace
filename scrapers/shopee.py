"""Shopee scraper — uses the public item API + Playwright fallback.

Endpoint: /api/v4/item/get?shopid={shop}&itemid={item}
Price field is in 100000-multiplied integer (e.g. 12000000000 = Rp 120.000).
"""
from typing import Optional

from scrapers.base import ProductData, Scraper
from utils.logger import log
from utils.url_parser import parse_shopee


class ShopeeScraper(Scraper):
    platform = "shopee"
    api_base = "https://shopee.co.id/api/v4/item/get"
    image_base = "https://cf.shopee.co.id/file/"

    async def _fetch_http(self, url: str) -> Optional[ProductData]:
        parsed = parse_shopee(url)
        if not parsed:
            log.warning(f"[shopee] unparseable url: {url}")
            return None
        shop_id, item_id = parsed

        async with self._client() as client:
            r = await client.get(
                self.api_base,
                params={"shopid": shop_id, "itemid": item_id},
                headers={
                    "Referer": url,
                    "x-api-source": "pc",
                    "x-shopee-language": "id",
                },
            )
            if r.status_code != 200:
                log.warning(f"[shopee] status={r.status_code}")
                return None
            payload = r.json()

        item = payload.get("data") if isinstance(payload, dict) else None
        if not item:
            log.warning(f"[shopee] no data in response")
            return None

        name = item.get("name") or ""
        price_raw = item.get("price")
        if price_raw is None:
            return None
        price = float(price_raw) / 100000.0

        image_hash = item.get("image") or (item.get("images") or [None])[0]
        image_url = f"{self.image_base}{image_hash}" if image_hash else None

        return ProductData(
            name=name,
            price=price,
            image_url=image_url,
            platform=self.platform,
            url=url,
        )

    async def _fetch_browser(self, url: str) -> Optional[ProductData]:
        from playwright.async_api import async_playwright

        parsed = parse_shopee(url)
        if not parsed:
            return None
        shop_id, item_id = parsed
        api_url = f"{self.api_base}?shopid={shop_id}&itemid={item_id}"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            ctx = await browser.new_context(locale="id-ID")
            page = await ctx.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(2000)
                resp = await page.request.get(api_url)
                if resp.status != 200:
                    return None
                payload = await resp.json()
                item = payload.get("data") if isinstance(payload, dict) else None
                if not item:
                    return None
                price = float(item.get("price", 0)) / 100000.0
                image_hash = item.get("image") or (item.get("images") or [None])[0]
                return ProductData(
                    name=item.get("name") or "",
                    price=price,
                    image_url=f"{self.image_base}{image_hash}" if image_hash else None,
                    platform=self.platform,
                    url=url,
                )
            finally:
                await browser.close()
