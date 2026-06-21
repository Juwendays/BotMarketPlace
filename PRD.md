# Product Requirements Document — Tokopedia/Shopee Price Tracker Bot

**Project name:** price-tracker-bot
**Author:** Juwendays
**Date:** 2026-06-21
**Status:** Draft v1.0

---

## 1. Overview

Bot otomatis berbasis Python untuk memantau harga produk di **Tokopedia** dan **Shopee Indonesia**, lalu mengirim notifikasi ke **Telegram** ketika harga turun di bawah target user atau turun ≥ X% dari harga acuan.

User menambahkan produk dengan menempelkan URL Tokopedia/Shopee ke bot Telegram. Bot scrape harga berkala, simpan riwayat ke database, dan kirim alert kalau ada penurunan.

---

## 2. Goals & Non-Goals

### Goals
- Track harga produk dari URL Tokopedia & Shopee.
- Kirim alert Telegram saat: (a) harga ≤ target user, atau (b) drop ≥ N% dari harga awal/rata-rata 7 hari.
- Simpan riwayat harga untuk grafik tren (per-produk).
- Multi-user friendly — beberapa orang bisa pakai bot yang sama, masing-masing punya watchlist sendiri.
- Resilient terhadap anti-bot challenge (Cloudflare, captcha) dengan retry + rotasi user-agent.

### Non-Goals (v1)
- Tidak auto-checkout / auto-beli. Hanya alert.
- Tidak support marketplace lain (Bukalapak, Blibli, Lazada) — bisa ditambah v2.
- Tidak ada dashboard web. Semua interaksi via Telegram.
- Tidak ada prediksi harga / AI forecasting.
- Tidak track stock availability (hanya harga).

---

## 3. Users & Use Case

**Primary user:** Diri sendiri + teman/keluarga yang doyan window-shopping di Tokopedia/Shopee, mau dapat alert kalau barang incaran turun harga (terutama saat flash sale, payday sale, 11.11, dll).

**Use cases:**
1. *Andi* mau beli iPhone 15 tapi nunggu di bawah Rp 12jt. Kirim link ke bot, set target 12.000.000. Dapat ping saat kondisi terpenuhi.
2. *Sari* incar tas branded. Tidak punya target spesifik, mau tahu kalau drop ≥ 15% dari harga sekarang.
3. *User* mau lihat tren harga 30 hari terakhir → ketik `/chart <product>` di Telegram, dapat gambar grafik.

---

## 4. Functional Requirements

### FR-1: Telegram Bot Commands
- `/start` — register user, kirim help.
- `/add <url> [target_price]` — tambah produk. Target opsional; default pakai drop-% mode.
- `/list` — tampilkan semua produk yang di-track user.
- `/remove <id>` — hapus dari watchlist.
- `/settarget <id> <price>` — ubah target harga.
- `/setdrop <id> <percent>` — ubah threshold drop (mis. 10 = alert kalau turun 10%).
- `/chart <id>` — kirim grafik tren harga 30 hari.
- `/check <id>` — paksa cek harga sekarang.
- `/help` — daftar command.

### FR-2: Product Scraping
- Detect platform dari URL (`tokopedia.com` vs `shopee.co.id`).
- Extract: nama produk, harga sekarang, harga coret (kalau ada), URL gambar, seller, rating.
- Strategi scraping:
  - **Tokopedia:** GraphQL endpoint via `httpx` + header browser. Fallback ke Playwright kalau diblokir.
  - **Shopee:** API endpoint `/api/v4/item/get` dengan extract `shopid` + `itemid` dari URL. Fallback ke Playwright.
- Rotasi user-agent + delay random 2–5 detik antar request.
- Cache product metadata (nama, gambar) — refresh tiap 24 jam.

### FR-3: Price Monitoring Schedule
- Default polling interval: **setiap 30 menit** per produk.
- Konfigurabel per produk: `INTERVAL_MINUTES = 30`.
- Saat event sale besar (11.11, 12.12, payday), bisa override jadi 5 menit via `/setinterval`.
- Pakai APScheduler (in-process) untuk jadwal.

### FR-4: Alert Logic
Trigger alert kalau salah satu kondisi terpenuhi:
1. **Target mode:** `current_price <= target_price`
2. **Drop-% mode:** `current_price <= reference_price * (1 - drop_percent/100)`
   - `reference_price` = max(harga awal saat di-add, rata-rata 7 hari terakhir)
3. **Lowest-ever mode (opsional):** harga sekarang adalah terendah dalam 30 hari.

Anti-spam: setelah alert kirim, jangan alert lagi untuk produk yang sama selama **6 jam** kecuali harga turun lebih jauh ≥ 2%.

### FR-5: Notification Format
Pesan Telegram (dengan gambar produk):
```
🔥 HARGA TURUN!

[Nama produk]
🏪 Tokopedia | ⭐ 4.8 (1.2k)

💰 Rp 11.499.000  (target: Rp 12.000.000)
📉 Turun 12% dari Rp 13.000.000
📊 Terendah 30 hari

[Beli Sekarang] (button → URL)
[Stop Tracking] (callback)
```

### FR-6: Data Storage
- SQLite database `price_tracker.db`.
- Tables:
  - `users` (telegram_id, username, created_at)
  - `products` (id, user_id, platform, url, name, image_url, target_price, drop_percent, interval_min, active, created_at)
  - `price_history` (product_id, price, scraped_at)
  - `alerts_sent` (product_id, price, sent_at)

### FR-7: Chart Generation
- Pakai `matplotlib` untuk plot price_history 30 hari.
- Kirim sebagai gambar via Telegram `send_photo`.
- Tampilkan: harga sekarang, harga tertinggi, harga terendah, garis target.

### FR-8: Error Handling & Logging
- Log semua scraping result + error ke `bot.log` (rotating).
- Kalau 3 kali scrape gagal berturut-turut → kirim warning ke user.
- Kalau URL invalid / produk dihapus → mark produk `active=False`, notify user.

---

## 5. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Language | Python 3.10+ |
| Platform | Linux VPS (Ubuntu 22.04) atau lokal Windows/Mac |
| Latency | Alert terkirim < 10 detik setelah scrape detect price drop |
| Reliability | Auto-restart on crash (systemd / pm2) |
| Anti-detection | Rotasi UA, random delay, fallback ke Playwright |
| Storage | SQLite v1, bisa migrasi ke PostgreSQL kalau > 100 user |
| Secrets | Telegram token + opsional proxy creds di `.env` |
| Compliance | Hormati `robots.txt` & rate limit. Tidak dijual sebagai layanan publik. |

---

## 6. Tech Stack

- **Python 3.10+**
- **python-telegram-bot** v21+ — Telegram bot framework
- **httpx** — async HTTP client (request scraping)
- **playwright** — fallback browser automation untuk anti-bot
- **APScheduler** — penjadwalan polling
- **SQLAlchemy** + **SQLite** — ORM & DB
- **matplotlib** — grafik harga
- **python-dotenv** — config
- **loguru** — logging

---

## 7. Configuration (defaults)

```python
TELEGRAM_BOT_TOKEN     = os.getenv("TELEGRAM_BOT_TOKEN")
DEFAULT_INTERVAL_MIN   = 30
MIN_INTERVAL_MIN       = 5         # batas bawah supaya tidak spam scraping
MAX_PRODUCTS_PER_USER  = 20
ALERT_COOLDOWN_HOURS   = 6
DEFAULT_DROP_PERCENT   = 10
REFERENCE_WINDOW_DAYS  = 7
HISTORY_RETENTION_DAYS = 90
SCRAPE_TIMEOUT_SEC     = 15
SCRAPE_RETRY_COUNT     = 3
USE_PLAYWRIGHT_FALLBACK = True
DB_PATH                = "price_tracker.db"
LOG_FILE               = "bot.log"
```

---

## 8. Architecture & Flow

```
        ┌─────────────────┐
        │  Telegram User  │
        └────────┬────────┘
                 │ /add <url>
                 ▼
        ┌─────────────────┐
        │  Telegram Bot   │  (python-telegram-bot)
        │   Handlers      │
        └────┬────────┬───┘
             │        │
   register  │        │ schedule
   product   ▼        ▼
        ┌─────────┐  ┌─────────────┐
        │ SQLite  │  │ APScheduler │
        └────▲────┘  └──────┬──────┘
             │              │ every N min
             │              ▼
             │       ┌──────────────┐
             │       │   Scraper    │ ──► Tokopedia / Shopee
             │       │ (httpx +     │
             │       │  Playwright) │
             │       └──────┬───────┘
             │              │
             └──────────────┤  save price
                            ▼
                     ┌────────────┐
                     │  Alerter   │ ──► Telegram (if triggered)
                     └────────────┘
```

---

## 9. Risk & Edge Cases

| # | Edge case | Handling |
|---|---|---|
| 1 | Tokopedia/Shopee ubah struktur HTML/API | Strategy class per platform, mudah update; alert admin via Telegram |
| 2 | Bot di-block (Cloudflare 403, captcha) | Switch ke Playwright headless + residential proxy (opsional) |
| 3 | Produk sold out / dihapus seller | Mark `active=False`, kirim notif "produk tidak tersedia" |
| 4 | Harga "fake drop" (seller naikin coret price) | Acuan = lowest harga 7 hari, bukan harga coret |
| 5 | User add 100 produk → load berat | Cap `MAX_PRODUCTS_PER_USER = 20` |
| 6 | Scrape gagal saat user `/check` manual | Return error message yang ramah, jangan timeout silent |
| 7 | Database korup / locked | SQLite WAL mode + auto-backup harian |
| 8 | VPS reboot | systemd service auto-restart, scheduler resume dari DB |
| 9 | Spam dari multi-user pakai bot yang sama | Rate-limit per user: max 30 command / menit |

---

## 10. Project Structure

```
price-tracker-bot/
├── PRD.md
├── README.md
├── requirements.txt
├── .env.example
├── config.py
├── bot.py                  # entry point, register handlers + scheduler
├── handlers/
│   ├── __init__.py
│   ├── commands.py         # /add /list /remove /chart etc
│   └── callbacks.py        # inline button handlers
├── scrapers/
│   ├── __init__.py
│   ├── base.py             # abstract Scraper
│   ├── tokopedia.py
│   └── shopee.py
├── db/
│   ├── __init__.py
│   ├── models.py           # SQLAlchemy models
│   └── repo.py             # CRUD helpers
├── core/
│   ├── alerter.py          # decide & send alerts
│   ├── scheduler.py        # APScheduler setup
│   └── chart.py            # matplotlib chart gen
├── utils/
│   ├── logger.py
│   └── url_parser.py
└── price_tracker.db        # gitignored
```

---

## 11. Success Criteria

- [ ] User bisa add produk Tokopedia/Shopee via Telegram dalam < 5 detik.
- [ ] Bot berhasil scrape harga ≥ 95% percobaan dalam 24 jam pertama.
- [ ] Alert sampai ke user dalam < 10 detik setelah harga drop terdeteksi.
- [ ] Bot survive 7 hari uptime tanpa crash di VPS.
- [ ] `/chart` mengirim grafik harga yang readable.
- [ ] Anti-spam cooldown bekerja — tidak ada duplikat alert dalam 6 jam.

---

## 12. Roadmap (post-v1)

- **v1.1:** Support Bukalapak + Lazada.
- **v1.2:** Web dashboard (read-only) — lihat semua watchlist + chart di browser.
- **v1.3:** Notifikasi multi-channel (Discord, email, Whatsapp via Twilio).
- **v1.4:** Group sharing — share watchlist ke grup Telegram.
- **v2.0:** Auto-checkout (high risk, optional opt-in dengan limit nominal).
- **v2.1:** Price drop prediction pakai LLM (analisa pola sale + event kalender).

---

## 13. Open Questions

1. **Hosting:** VPS Linux (Contabo/Vultr ~$5/bln) atau jalankan di PC sendiri 24/7?
2. **Proxy:** Apakah perlu siapkan budget residential proxy ($10–30/bln) untuk anti-block, atau cukup rotasi UA dulu?
3. **Multi-user:** Buka untuk umum (siapa saja bisa pakai bot) atau whitelist (cuma user yang di-approve)?
4. **Marketplace prioritas:** v1 fokus Tokopedia dulu, atau langsung dual-platform sejak awal?
5. **Notifikasi gambar produk:** kirim foto produk di alert (lebih menarik tapi makan bandwidth) atau text saja?
