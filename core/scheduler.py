"""APScheduler glue — one job per active product."""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.ext import Application

from core.alerter import check_and_alert
from db import repo
from scrapers import get_scraper
from utils.logger import log

scheduler = AsyncIOScheduler(timezone="Asia/Jakarta")


async def _scrape_and_check(product_id: int, app: Application) -> None:
    product = repo.get_product(product_id)
    if not product or not product.active:
        return

    scraper = get_scraper(product.url)
    if not scraper:
        log.warning(f"[scheduler] no scraper for {product.url}")
        return

    data = await scraper.fetch(product.url)
    if not data:
        log.warning(f"[scheduler] scrape failed: product={product_id}")
        return

    repo.record_price(product_id, data.price)
    log.info(f"[scheduler] product={product_id} price=Rp {data.price:,.0f}")
    await check_and_alert(app, product, data.price)


def schedule_product(product_id: int, interval_min: int, app: Application) -> None:
    job_id = f"product_{product_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
    scheduler.add_job(
        _scrape_and_check,
        "interval",
        minutes=interval_min,
        id=job_id,
        kwargs={"product_id": product_id, "app": app},
        next_run_time=None,
    )
    log.info(f"[scheduler] scheduled product={product_id} every {interval_min}m")


def unschedule_product(product_id: int) -> None:
    job_id = f"product_{product_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        log.info(f"[scheduler] unscheduled product={product_id}")


def schedule_all_active(app: Application) -> None:
    for p in repo.all_active_products():
        schedule_product(p.id, p.interval_min, app)


def start() -> None:
    if not scheduler.running:
        scheduler.start()


def shutdown() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
