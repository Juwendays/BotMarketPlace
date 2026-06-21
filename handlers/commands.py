"""Telegram /command handlers."""
from telegram import Update
from telegram.ext import ContextTypes

import config
from core import scheduler as sched
from core.chart import generate_chart
from db import repo
from scrapers import get_scraper
from utils.logger import log
from utils.url_parser import detect_platform


HELP_TEXT = (
    "🤖 *Price Tracker Bot*\n\n"
    "*/add <url> [target]* — pantau produk\n"
    "*/list* — lihat semua produk\n"
    "*/remove <id>* — hapus dari pantauan\n"
    "*/settarget <id> <harga>* — set target harga\n"
    "*/setdrop <id> <persen>* — set threshold drop %\n"
    "*/setinterval <id> <menit>* — atur interval cek\n"
    "*/chart <id>* — grafik harga 30 hari\n"
    "*/check <id>* — cek harga sekarang\n"
    "*/help* — bantuan ini\n"
)


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    repo.get_or_create_user(user.id, user.username)
    await update.message.reply_text(
        f"Halo {user.first_name}! 👋\n\n" + HELP_TEXT,
        parse_mode="Markdown",
    )


async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode="Markdown")


async def add_product(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.args
    if not args:
        await update.message.reply_text("Format: `/add <url> [target_price]`", parse_mode="Markdown")
        return

    url = args[0]
    target = None
    if len(args) > 1:
        try:
            target = float(args[1].replace(".", "").replace(",", ""))
        except ValueError:
            await update.message.reply_text("Target harus angka. Contoh: `/add <url> 12000000`", parse_mode="Markdown")
            return

    platform = detect_platform(url)
    if not platform:
        await update.message.reply_text("URL tidak dikenali. Hanya Tokopedia & Shopee yang didukung.")
        return

    user = update.effective_user
    repo.get_or_create_user(user.id, user.username)

    if repo.count_user_products(user.id) >= config.MAX_PRODUCTS_PER_USER:
        await update.message.reply_text(f"Maksimal {config.MAX_PRODUCTS_PER_USER} produk per user.")
        return

    msg = await update.message.reply_text("⏳ Sedang scrape produk...")

    scraper = get_scraper(url)
    data = await scraper.fetch(url)
    if not data:
        await msg.edit_text("❌ Gagal scrape produk. URL valid?")
        return

    product = repo.add_product(
        user_id=user.id,
        platform=platform,
        url=url,
        name=data.name,
        image_url=data.image_url,
        initial_price=data.price,
        target_price=target,
        drop_percent=config.DEFAULT_DROP_PERCENT,
    )

    sched.schedule_product(product.id, config.DEFAULT_INTERVAL_MIN, ctx.application)

    target_line = f"🎯 Target: Rp {target:,.0f}\n" if target else f"📉 Mode: alert kalau drop ≥ {config.DEFAULT_DROP_PERCENT}%\n"
    await msg.edit_text(
        f"✅ Produk ditambahkan!\n\n"
        f"*{data.name}*\n"
        f"💰 Rp {data.price:,.0f}\n"
        f"{target_line}"
        f"🆔 ID: `{product.id}`",
        parse_mode="Markdown",
    )


async def list_products(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    items = repo.list_user_products(user.id)
    if not items:
        await update.message.reply_text("Belum ada produk. Tambahkan dengan `/add <url>`", parse_mode="Markdown")
        return

    lines = ["📋 *Daftar Produk:*\n"]
    for p in items:
        target = f"🎯 Rp {p.target_price:,.0f}" if p.target_price else f"📉 {p.drop_percent:.0f}%"
        lines.append(f"`{p.id}` — {p.name[:40]}\n     💰 Awal: Rp {p.initial_price:,.0f} | {target}\n")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def remove_product(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Format: `/remove <id>`", parse_mode="Markdown")
        return
    try:
        pid = int(ctx.args[0])
    except ValueError:
        await update.message.reply_text("ID harus angka.")
        return

    ok = repo.remove_product(pid, update.effective_user.id)
    if ok:
        sched.unschedule_product(pid)
        await update.message.reply_text(f"✅ Produk {pid} dihapus.")
    else:
        await update.message.reply_text("❌ Produk tidak ditemukan atau bukan milikmu.")


async def set_target(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text("Format: `/settarget <id> <harga>`", parse_mode="Markdown")
        return
    try:
        pid = int(ctx.args[0])
        price = float(ctx.args[1].replace(".", "").replace(",", ""))
    except ValueError:
        await update.message.reply_text("Argumen tidak valid.")
        return
    ok = repo.update_product_target(pid, update.effective_user.id, target_price=price)
    await update.message.reply_text("✅ Target diperbarui." if ok else "❌ Produk tidak ditemukan.")


async def set_drop(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text("Format: `/setdrop <id> <persen>`", parse_mode="Markdown")
        return
    try:
        pid = int(ctx.args[0])
        pct = float(ctx.args[1])
    except ValueError:
        await update.message.reply_text("Argumen tidak valid.")
        return
    ok = repo.update_product_target(pid, update.effective_user.id, drop_percent=pct)
    await update.message.reply_text("✅ Drop % diperbarui." if ok else "❌ Produk tidak ditemukan.")


async def set_interval(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text("Format: `/setinterval <id> <menit>`", parse_mode="Markdown")
        return
    try:
        pid = int(ctx.args[0])
        mins = int(ctx.args[1])
    except ValueError:
        await update.message.reply_text("Argumen tidak valid.")
        return
    if mins < config.MIN_INTERVAL_MIN:
        await update.message.reply_text(f"Minimum interval {config.MIN_INTERVAL_MIN} menit.")
        return
    ok = repo.update_product_target(pid, update.effective_user.id, interval_min=mins)
    if ok:
        sched.schedule_product(pid, mins, ctx.application)
        await update.message.reply_text(f"✅ Interval di-set {mins} menit.")
    else:
        await update.message.reply_text("❌ Produk tidak ditemukan.")


async def chart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Format: `/chart <id>`", parse_mode="Markdown")
        return
    try:
        pid = int(ctx.args[0])
    except ValueError:
        await update.message.reply_text("ID harus angka.")
        return

    product = repo.get_product(pid)
    if not product or product.user_id != update.effective_user.id:
        await update.message.reply_text("❌ Produk tidak ditemukan.")
        return

    msg = await update.message.reply_text("⏳ Generate chart...")
    path = generate_chart(pid)
    if not path:
        await msg.edit_text("❌ Belum ada cukup data untuk dibuat chart.")
        return
    with open(path, "rb") as f:
        await update.message.reply_photo(photo=f, caption=f"📊 Tren harga 30 hari — {product.name[:50]}")
    await msg.delete()


async def check_now(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Format: `/check <id>`", parse_mode="Markdown")
        return
    try:
        pid = int(ctx.args[0])
    except ValueError:
        await update.message.reply_text("ID harus angka.")
        return

    product = repo.get_product(pid)
    if not product or product.user_id != update.effective_user.id:
        await update.message.reply_text("❌ Produk tidak ditemukan.")
        return

    msg = await update.message.reply_text("⏳ Cek harga...")
    scraper = get_scraper(product.url)
    data = await scraper.fetch(product.url)
    if not data:
        await msg.edit_text("❌ Gagal scrape.")
        return

    repo.record_price(pid, data.price)
    delta = data.price - product.initial_price
    sign = "📈" if delta > 0 else ("📉" if delta < 0 else "➡️")
    await msg.edit_text(
        f"*{data.name[:50]}*\n\n"
        f"💰 Sekarang: Rp {data.price:,.0f}\n"
        f"{sign} Vs awal (Rp {product.initial_price:,.0f}): Rp {delta:+,.0f}",
        parse_mode="Markdown",
    )
