"""URL classification + ID extraction for Tokopedia / Shopee."""
import re
from typing import Optional, Tuple

TOKOPEDIA_HOSTS = ("tokopedia.com", "www.tokopedia.com")
SHOPEE_HOSTS = ("shopee.co.id", "www.shopee.co.id", "shopee.com")


def detect_platform(url: str) -> Optional[str]:
    u = url.lower()
    if any(h in u for h in TOKOPEDIA_HOSTS):
        return "tokopedia"
    if any(h in u for h in SHOPEE_HOSTS):
        return "shopee"
    return None


def parse_tokopedia(url: str) -> Optional[Tuple[str, str]]:
    """Return (shop_domain, product_key) from Tokopedia URL."""
    m = re.search(r"tokopedia\.com/([^/?#]+)/([^/?#]+)", url)
    if not m:
        return None
    return m.group(1), m.group(2)


def parse_shopee(url: str) -> Optional[Tuple[int, int]]:
    """Return (shop_id, item_id) from Shopee URL.

    Supports:
      shopee.co.id/product/{shop_id}/{item_id}
      shopee.co.id/{name}-i.{shop_id}.{item_id}
    """
    m = re.search(r"shopee\.[a-z.]+/product/(\d+)/(\d+)", url)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"-i\.(\d+)\.(\d+)", url)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None
