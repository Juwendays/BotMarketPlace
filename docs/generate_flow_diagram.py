"""Generate architecture flow diagram for price-tracker-bot as PNG and SVG."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

COLOR_USER = "#4A90E2"
COLOR_BOT = "#7B61FF"
COLOR_STORAGE = "#F5A623"
COLOR_SCHEDULER = "#50C878"
COLOR_SCRAPER = "#E94B6A"
COLOR_EXTERNAL = "#2C3E50"
COLOR_ALERT = "#FF6B35"
COLOR_BG = "#FAFAFA"
COLOR_TEXT = "#FFFFFF"
COLOR_EDGE = "#34495E"

fig, ax = plt.subplots(figsize=(16, 12), dpi=150)
ax.set_xlim(0, 16)
ax.set_ylim(0, 12)
ax.set_facecolor(COLOR_BG)
fig.patch.set_facecolor(COLOR_BG)
ax.axis("off")


def box(x, y, w, h, label, color, fontsize=11, text_color=COLOR_TEXT, sub=None):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.05,rounding_size=0.15",
        linewidth=1.5,
        facecolor=color,
        edgecolor=COLOR_EDGE,
        zorder=2,
    )
    ax.add_patch(patch)
    if sub:
        ax.text(x + w / 2, y + h / 2 + 0.18, label,
                ha="center", va="center", fontsize=fontsize,
                color=text_color, fontweight="bold", zorder=3)
        ax.text(x + w / 2, y + h / 2 - 0.28, sub,
                ha="center", va="center", fontsize=fontsize - 3,
                color=text_color, style="italic", zorder=3)
    else:
        ax.text(x + w / 2, y + h / 2, label,
                ha="center", va="center", fontsize=fontsize,
                color=text_color, fontweight="bold", zorder=3)


def arrow(x1, y1, x2, y2, label=None, color=COLOR_EDGE, style="->", curve=0.0, label_offset=(0, 0.2)):
    a = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style,
        mutation_scale=18,
        linewidth=1.8,
        color=color,
        connectionstyle=f"arc3,rad={curve}",
        zorder=1,
    )
    ax.add_patch(a)
    if label:
        mx, my = (x1 + x2) / 2 + label_offset[0], (y1 + y2) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center",
                fontsize=8.5, color=COLOR_EDGE,
                bbox=dict(boxstyle="round,pad=0.25",
                          facecolor=COLOR_BG, edgecolor="none", alpha=0.9),
                zorder=4)


# Title
ax.text(8, 11.4, "Price Tracker Bot — Architecture & Flow",
        ha="center", va="center", fontsize=18, fontweight="bold", color=COLOR_EDGE)
ax.text(8, 10.95, "Tokopedia & Shopee → Telegram price drop alerts",
        ha="center", va="center", fontsize=11, color=COLOR_EDGE, style="italic")

# Telegram User (top center)
box(6.5, 9.2, 3, 1.1, "Telegram User", COLOR_USER, sub="/add /list /chart /check")

# Telegram Bot Handlers
box(6.5, 7.3, 3, 1.2, "Telegram Bot", COLOR_BOT,
    sub="handlers/commands.py")

# SQLite DB (left)
box(0.8, 4.8, 3, 1.4, "SQLite DB", COLOR_STORAGE,
    sub="users · products\nprice_history · alerts_sent", fontsize=11)

# APScheduler (right of bot)
box(11.5, 7.3, 3.5, 1.2, "APScheduler", COLOR_SCHEDULER,
    sub="core/scheduler.py · every 30 min")

# Scraper (middle)
box(11.5, 4.8, 3.5, 1.4, "Scraper", COLOR_SCRAPER,
    sub="httpx → Playwright fallback\nrotate UA · 2-5s delay", fontsize=10)

# External marketplaces
box(12.0, 2.4, 1.4, 0.9, "Tokopedia", COLOR_EXTERNAL, fontsize=9.5)
box(13.6, 2.4, 1.4, 0.9, "Shopee", COLOR_EXTERNAL, fontsize=9.5)

# Alerter
box(6.5, 4.8, 3, 1.4, "Alerter", COLOR_ALERT,
    sub="target_price · drop %\n6h anti-spam cooldown", fontsize=10)

# Chart generator
box(0.8, 2.4, 3, 1.0, "Chart Generator", COLOR_STORAGE,
    sub="matplotlib · 30-day trend", fontsize=9.5)

# Notification (bottom)
box(6.5, 2.4, 3, 1.0, "Telegram Notification", COLOR_ALERT,
    sub="photo + inline buttons", fontsize=10)

# === Arrows ===
# User -> Bot
arrow(8, 9.2, 8, 8.5, "command")

# Bot -> SQLite (register product)
arrow(6.5, 7.7, 3.8, 5.7, "register product", curve=-0.15, label_offset=(0.3, 0.1))

# Bot -> APScheduler (schedule job)
arrow(9.5, 7.9, 11.5, 7.9, "schedule job")

# APScheduler -> Scraper (every N min)
arrow(13.2, 7.3, 13.2, 6.2, "every N min")

# Scraper -> Tokopedia
arrow(12.5, 4.8, 12.6, 3.3, "scrape", curve=0.0, label_offset=(-0.45, 0.1))
# Scraper -> Shopee
arrow(14.0, 4.8, 14.0, 3.3, "scrape", curve=0.0, label_offset=(0.45, 0.1))

# Marketplace -> Scraper (price)
arrow(13.0, 3.3, 12.0, 4.8, "price", curve=0.2, label_offset=(-0.5, -0.05))

# Scraper -> SQLite (save price)
arrow(11.5, 5.5, 3.8, 5.5, "save price", curve=-0.1, label_offset=(0, 0.25))

# Scraper -> Alerter (check)
arrow(11.5, 5.0, 9.5, 5.2, "new price", curve=0.1)

# SQLite -> Alerter (history)
arrow(3.8, 5.3, 6.5, 5.3, "history", curve=0.1, label_offset=(0, 0.2))

# Alerter -> Notification
arrow(8, 4.8, 8, 3.4, "if triggered")

# Notification -> User (back up)
arrow(9.5, 2.9, 9.5, 9.2, "alert!", curve=0.4, color=COLOR_ALERT, label_offset=(0.6, 0))

# SQLite -> Chart -> Notification (for /chart command)
arrow(2.3, 4.8, 2.3, 3.4, "30d data")
arrow(3.8, 2.9, 6.5, 2.9, "PNG", curve=0.0, label_offset=(0, 0.2))

# === Legend ===
legend_x, legend_y = 0.5, 0.4
legend_items = [
    ("User layer", COLOR_USER),
    ("Bot / handlers", COLOR_BOT),
    ("Storage", COLOR_STORAGE),
    ("Scheduling", COLOR_SCHEDULER),
    ("Scraping", COLOR_SCRAPER),
    ("Alerting", COLOR_ALERT),
    ("External", COLOR_EXTERNAL),
]
for i, (lbl, col) in enumerate(legend_items):
    cx = legend_x + i * 2.15
    rect = FancyBboxPatch((cx, legend_y), 0.35, 0.35,
                          boxstyle="round,pad=0.02,rounding_size=0.08",
                          facecolor=col, edgecolor=COLOR_EDGE, linewidth=1)
    ax.add_patch(rect)
    ax.text(cx + 0.5, legend_y + 0.18, lbl,
            ha="left", va="center", fontsize=9, color=COLOR_EDGE)

# Footer
ax.text(15.5, 0.15, "price-tracker-bot · v1.0", ha="right", va="bottom",
        fontsize=8, color=COLOR_EDGE, style="italic")

plt.tight_layout()

png_path = os.path.join(OUT_DIR, "architecture_flow.png")
svg_path = os.path.join(OUT_DIR, "architecture_flow.svg")
plt.savefig(png_path, dpi=160, bbox_inches="tight", facecolor=COLOR_BG)
plt.savefig(svg_path, bbox_inches="tight", facecolor=COLOR_BG)
print(f"Saved: {png_path}")
print(f"Saved: {svg_path}")
