"""Inline-button callback handlers."""
from telegram import Update
from telegram.ext import ContextTypes

from core import scheduler as sched
from db import repo


async def stop_tracking(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data or ""
    if not data.startswith("stop:"):
        return
    try:
        pid = int(data.split(":", 1)[1])
    except ValueError:
        return

    product = repo.get_product(pid)
    if not product or product.user_id != query.from_user.id:
        await query.edit_message_caption(caption="❌ Tidak diizinkan.")
        return

    repo.set_product_active(pid, False)
    sched.unschedule_product(pid)
    await query.edit_message_caption(caption=f"⏹ Tracking dihentikan untuk produk {pid}.")
