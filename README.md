# price-tracker-bot

Telegram bot untuk memantau harga produk di **Tokopedia** & **Shopee Indonesia**. Kirim alert otomatis kalau harga turun. Detail lengkap di [PRD.md](./PRD.md).

## Quick start

### 1. Buat Telegram bot
- Chat [@BotFather](https://t.me/BotFather) di Telegram → `/newbot` → ikuti instruksi
- Copy token yang diberikan

### 2. Install
```bash
cd price-tracker-bot
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium    # untuk fallback browser scraping
```

### 3. Configure
```bash
cp .env.example .env
# edit .env, isi TELEGRAM_BOT_TOKEN
```

### 4. Run
```bash
python bot.py
```

Buka bot kamu di Telegram → `/start`.

## Telegram commands

| Command | Fungsi |
|---|---|
| `/add <url> [target]` | Tambah produk ke pantauan |
| `/list` | Lihat semua produk |
| `/remove <id>` | Hapus dari pantauan |
| `/settarget <id> <harga>` | Set target harga |
| `/setdrop <id> <persen>` | Set threshold drop % |
| `/setinterval <id> <menit>` | Atur interval cek (min 5 menit) |
| `/chart <id>` | Grafik harga 30 hari |
| `/check <id>` | Cek harga sekarang |

## Project layout

```
bot.py              # entry — handler registration + scheduler bootstrap
config.py           # constants + env loading
handlers/
  commands.py       # /add /list /remove /chart etc.
  callbacks.py      # inline button handlers
scrapers/
  base.py           # Scraper interface + httpx/Playwright helpers
  tokopedia.py      # Tokopedia HTML/JSON-LD parser
  shopee.py         # Shopee /api/v4/item/get
db/
  models.py         # SQLAlchemy User/Product/PriceHistory/AlertSent
  repo.py           # CRUD helpers
core/
  scheduler.py      # APScheduler — one job per product
  alerter.py        # decide + send Telegram alert
  chart.py          # matplotlib chart gen
utils/
  logger.py         # loguru sink
  url_parser.py     # detect platform + extract IDs
```

## Catatan teknis

- **Anti-bot:** scraper coba `httpx` dulu (cepat), kalau gagal jatuh ke **Playwright headless**. Tokopedia & Shopee sering update struktur — kalau scrape mulai gagal, cek `bot.log` lalu update parser di `scrapers/`.
- **Rate-limit:** delay random 2–5 detik antar request, rotasi user-agent dari 4 UA modern.
- **Database:** SQLite (`price_tracker.db`) — dibuat otomatis saat first run.
- **Logs:** rotating file di `bot.log` (5 MB × 3) + stdout.
- **Compliance:** bot ini untuk pemakaian pribadi. Jangan dipakai untuk reseller bot / harvest data komersial.

## Deployment (VPS Linux)

```bash
# di VPS Ubuntu 22.04
sudo apt install python3-pip python3-venv
git clone <repo> && cd price-tracker-bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install --with-deps chromium

# jalankan sebagai systemd service
sudo tee /etc/systemd/system/price-bot.service <<EOF
[Unit]
Description=Price Tracker Bot
After=network.target
[Service]
WorkingDirectory=/path/to/price-tracker-bot
ExecStart=/path/to/price-tracker-bot/.venv/bin/python bot.py
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable --now price-bot
sudo journalctl -fu price-bot
```
