"""Price-history chart generation with matplotlib."""
import os
from typing import Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

import config
from db.repo import get_price_history, get_product
from utils.logger import log


def generate_chart(product_id: int, days: int = 30) -> Optional[str]:
    product = get_product(product_id)
    history = get_price_history(product_id, days)
    if not product or not history:
        log.warning(f"[chart] no data for product {product_id}")
        return None

    os.makedirs(config.CHART_DIR, exist_ok=True)
    path = os.path.join(config.CHART_DIR, f"product_{product_id}.png")

    times = [h.scraped_at for h in history]
    prices = [h.price for h in history]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(times, prices, marker="o", markersize=3, linewidth=1.5, color="#0d7df2")
    ax.fill_between(times, prices, alpha=0.15, color="#0d7df2")

    if product.target_price:
        ax.axhline(product.target_price, linestyle="--", color="green", label=f"Target: Rp {product.target_price:,.0f}")
        ax.legend()

    ax.set_title((product.name or "Product")[:60], fontsize=12)
    ax.set_ylabel("Harga (IDR)")
    ax.set_xlabel("Tanggal")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"Rp {x/1000:,.0f}K"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.grid(True, alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return path
