"""Entry point — wire Telegram handlers + APScheduler."""
import sys

from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler,
)

import config
from core import scheduler as sched
from db.models import init_db
from handlers import callbacks, commands
from utils.logger import log


def build_app() -> Application:
    if not config.TELEGRAM_BOT_TOKEN:
        log.error("TELEGRAM_BOT_TOKEN missing. Copy .env.example to .env and fill it.")
        sys.exit(1)

    app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", commands.start))
    app.add_handler(CommandHandler("help", commands.help_cmd))
    app.add_handler(CommandHandler("add", commands.add_product))
    app.add_handler(CommandHandler("list", commands.list_products))
    app.add_handler(CommandHandler("remove", commands.remove_product))
    app.add_handler(CommandHandler("settarget", commands.set_target))
    app.add_handler(CommandHandler("setdrop", commands.set_drop))
    app.add_handler(CommandHandler("setinterval", commands.set_interval))
    app.add_handler(CommandHandler("chart", commands.chart))
    app.add_handler(CommandHandler("check", commands.check_now))

    app.add_handler(CallbackQueryHandler(callbacks.stop_tracking, pattern=r"^stop:"))

    return app


async def _post_init(app: Application) -> None:
    sched.schedule_all_active(app)
    sched.start()
    log.info("Scheduler started.")


async def _post_shutdown(app: Application) -> None:
    sched.shutdown()
    log.info("Scheduler stopped.")


def main() -> int:
    init_db()
    log.info("Database initialized.")

    app = build_app()
    app.post_init = _post_init
    app.post_shutdown = _post_shutdown

    log.info("Bot starting — press Ctrl+C to stop.")
    app.run_polling(allowed_updates=["message", "callback_query"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
