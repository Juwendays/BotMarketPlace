"""Scraper factory."""
from typing import Optional

from scrapers.base import ProductData, Scraper
from scrapers.shopee import ShopeeScraper
from scrapers.tokopedia import TokopediaScraper
from utils.url_parser import detect_platform


def get_scraper(url: str) -> Optional[Scraper]:
    platform = detect_platform(url)
    if platform == "tokopedia":
        return TokopediaScraper()
    if platform == "shopee":
        return ShopeeScraper()
    return None


__all__ = ["ProductData", "Scraper", "get_scraper"]
