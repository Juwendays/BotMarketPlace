"""Decide whether to alert and dispatch the Telegram message."""
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application

from db import repo
from utils.logger import log


def _should_alert(product, current_price: float) -> Optional[str]:
    """Return reason string if alert should fire, else None."""
    if product.target_price is not None and current_price <= product.target_price:
        return "target"

    ref = repo.reference_price(product.id)
    if ref and product.drop_percent:
        threshold = ref * (1 - product.drop_percent / 100.0)
        if current_price <= threshold:
            return "drop"

    lowest = repo.lowest_in_window(product.id, days=30)
    if lowest is not None and current_price < lowest:
        return "lowest"
    return None


def _format_message(product, current_price: float, reason: str) -> str:
    ref = repo.reference_price(product.id) or product.initial_price or current_price
    pct = ((ref - current_price) / ref * 100) if ref else 0

    reason_line = {
        "target": f"🎯 Target tercapai (≤ Rp {product.target_price:,.0f})",
        "drop": f"📉 Turun {pct:.1f}% dari Rp {ref:,.0f}",
        "lowest": "📊 Terendah 30 hari!",
    }.get(reason, "")

    platform_label = "🛒 Tokopedia" if product.platform == "tokopedia" else "🛍️ Shopee"

    return (
        f"🔥 *HARGA TURUN!*\n\n"
        f"*{product.name}*\n"
        f"{platform_label}\n\n"
        f"💰 *Rp {current_price:,.0f}*\n"
        f"{reason_line}\n"
    )


def _keyboard(product) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 Buka Produk", url=product.url)],
        [InlineKeyboardButton("⏹ Stop Tracking", callback_data=f"stop:{product.id}")],
    ])


async def check_and_alert(app: Application, product, current_price: float) -> None:
    reason = _should_alert(product, current_price)
    if not reason:
        return

    cooldown = repo.recent_alert(product.id)
    if cooldown and cooldown.price <= current_price * 1.02:
        log.info(f"[alerter] cooldown active for product {product.id}, skipping")
        return

    text = _format_message(product, current_price, reason)
    kb = _keyboard(product)

    try:
        if product.image_url:
            await app.bot.send_photo(
                chat_id=product.user_id,
                photo=product.image_url,
                caption=text,
                parse_mode="Markdown",
                reply_markup=kb,
            )
        else:
            await app.bot.send_message(
                chat_id=product.user_id,
                text=text,
                parse_mode="Markdown",
                reply_markup=kb,
            )
        repo.record_alert(product.id, current_price)
        log.info(f"[alerter] sent {reason} alert: product={product.id} price={current_price}")
    except Exception as e:
        log.error(f"[alerter] failed to send for product {product.id}: {e}")
