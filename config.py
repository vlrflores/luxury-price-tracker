# config.py
# ─────────────────────────────────────────────────────────
# Product watchlist configuration.
# Replace the URLs with real product pages you want to track.
# Each product needs: id, brand, name, and url.
# ─────────────────────────────────────────────────────────

PRODUCTS = [
    # ── ARKET ────────────────────────────────────────────
    {
        "id": "arket-relaxed-shirt",
        "brand": "ARKET",
        "name": "Relaxed Linen Shirt",
        "url": "https://www.arket.com/en-gb/mens/shirts/relaxed-linen-shirt-1234567.html",
    },
    {
        "id": "arket-wool-coat",
        "brand": "ARKET",
        "name": "Wool Blend Overcoat",
        "url": "https://www.arket.com/en-gb/mens/jackets-coats/wool-blend-overcoat-2345678.html",
    },

    # ── THE ROW ──────────────────────────────────────────
    {
        "id": "therow-slouch-bag",
        "brand": "The Row",
        "name": "Slouch Tote",
        "url": "https://www.therow.com/en-us/products/slouch-tote-p1234",
    },
    {
        "id": "therow-cashmere-sweater",
        "brand": "The Row",
        "name": "Cashmere Crew Sweater",
        "url": "https://www.therow.com/en-us/products/cashmere-crew-sweater-p5678",
    },

    # ── COS ──────────────────────────────────────────────
    {
        "id": "cos-tailored-trousers",
        "brand": "COS",
        "name": "Tailored Straight Trousers",
        "url": "https://www.cosfashion.com/en-gb/product/tailored-straight-trousers-1234567.html",
    },
    {
        "id": "cos-leather-jacket",
        "brand": "COS",
        "name": "Leather Biker Jacket",
        "url": "https://www.cosfashion.com/en-gb/product/leather-biker-jacket-2345678.html",
    },

    # ── SANDRO ───────────────────────────────────────────
    {
        "id": "sandro-knit-cardigan",
        "brand": "Sandro",
        "name": "Fine Knit Cardigan",
        "url": "https://www.sandro-paris.com/en-us/product/fine-knit-cardigan-L1234.html",
    },
    {
        "id": "sandro-silk-blouse",
        "brand": "Sandro",
        "name": "Silk Wrap Blouse",
        "url": "https://www.sandro-paris.com/en-us/product/silk-wrap-blouse-L5678.html",
    },

    # ── SÉZANE ───────────────────────────────────────────
    {
        "id": "sezane-breton-top",
        "brand": "Sézane",
        "name": "Classic Breton Top",
        "url": "https://www.sezane.com/en-us/product/classic-breton-top-12345",
    },
    {
        "id": "sezane-wool-coat",
        "brand": "Sézane",
        "name": "Wool Belted Coat",
        "url": "https://www.sezane.com/en-us/product/wool-belted-coat-67890",
    },
]

# ─────────────────────────────────────────────────────────
# Scraper settings
# ─────────────────────────────────────────────────────────

# How many seconds to wait between API calls (rate limiting)
DELAY_BETWEEN_REQUESTS = 2

# Output file for price history
PRICES_OUTPUT_FILE = "prices.json"

# Request timeout in seconds
REQUEST_TIMEOUT = 15

# User-Agent header (mimics a real browser)
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
