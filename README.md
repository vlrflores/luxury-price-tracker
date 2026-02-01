# Luxury Brand Price Tracker
> An LLM-powered web scraping tool that monitors product metrics across luxury fashion brands.

## What This Project Is

This tool uses **Google's Gemini API** (free tier available) as an LLM backbone to intelligently scrape and parse product pages from luxury fashion brands. Traditional scraping relies on brittle CSS selectors that break when a site updates its HTML — LLMs solve this by *understanding* the page content semantically.

### Brands Monitored
| Brand    | Website                  |
|----------|--------------------------|
| ARKET    | arket.com                |
| The Row  | therow.com               |
| COS      | cosfashion.com           |
| Sandro   | sandro-paris.com         |
| Sézane   | sezane.com               |

### Metrics Tracked Per Product
- **Current Price** — live price in original currency
- **Price History** — sparkline of tracked price changes over time
- **Availability** — in stock / out of stock / limited
- **Price Change** — % delta from last scrape
- **Last Updated** — timestamp of most recent scrape

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                    CLI / Scheduler                    │  ← run manually or via cron
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│                  scraper.py (main)                    │
│  - Fetches raw HTML via requests                     │
│  - Sends HTML + prompt to Gemini LLM                 │
│  - LLM returns structured JSON (price, stock, etc.)  │
│  - Validates & persists to prices.json               │
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│                   prices.json                         │  ← append-only price log
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│              frontend/index.html                      │  ← static dashboard
│  - Reads prices.json                                 │
│  - Renders cards, sparklines, badges                 │
└─────────────────────────────────────────────────────┘
```

### Why Use an LLM for Scraping?

| Traditional Scraping          | LLM-Powered Scraping             |
|-------------------------------|----------------------------------|
| Relies on exact CSS selectors | Understands page semantically    |
| Breaks when HTML changes      | Resilient to layout changes      |
| Needs per-site maintenance    | One prompt works across sites    |
| Fast                          | Slower (API call per page)       |

The tradeoff is speed vs. maintainability. For a small watchlist like this (5 brands × ~5 items = 25 pages), the API latency is totally acceptable.

---

## Setup

### 1. Get a Gemini API Key (Free)
- Go to [https://aistudio.google.com](https://aistudio.google.com)
- Sign in with a Google account
- Click **"Get API Key"** → copy it

### 2. Clone & Install
```bash
git clone <your-repo-url>
cd luxury-price-tracker
pip install -r requirements.txt
```

### 3. Configure
```bash
# Copy the example env file
cp .env.example .env

# Edit .env and paste your Gemini API key
# Also optionally edit config.py to change which products to track
```

### 4. Run the Scraper
```bash
python src/scraper.py
```
This will:
1. Loop through all configured product URLs
2. Fetch each page's HTML
3. Send it to Gemini with a structured extraction prompt
4. Parse the JSON response
5. Append results to `prices.json`
6. Print a summary table to the terminal

### 5. View the Dashboard
Open `frontend/index.html` in your browser. It reads from `prices.json` automatically.

---

## Scheduling (Optional)

### macOS / Linux (cron)
Run every 6 hours:
```bash
crontab -e
# Add this line:
0 */6 * * * cd /path/to/luxury-price-tracker && python src/scraper.py
```

### GitHub Actions (free CI)
See `.github/workflows/scrape.yml` — runs the scraper on a schedule and commits updated `prices.json` back to the repo.

---

## Project Structure
```
luxury-price-tracker/
├── .env.example            ← template for your API key
├── .github/
│   └── workflows/
│       └── scrape.yml      ← GitHub Actions scheduler
├── config.py               ← product URLs & brand config
├── frontend/
│   └── index.html          ← static dashboard (single file)
├── prices.json             ← auto-generated price log
├── requirements.txt        ← Python dependencies
├── src/
│   ├── scraper.py          ← main scraping logic + LLM calls
│   └── llm_client.py       ← Gemini API wrapper
└── README.md               ← this file
```

---

## Customization

### Add a New Product
Edit `config.py` and add an entry to the `PRODUCTS` list:
```python
{
    "id": "unique-slug",
    "brand": "Brand Name",
    "name": "Product Name",
    "url": "https://example.com/product-page",
}
```

### Change the LLM Prompt
The extraction prompt lives in `src/scraper.py` in the `EXTRACTION_PROMPT` constant. You can adjust it to extract different fields.

### Switch to a Different LLM
Swap out `src/llm_client.py` with any API that accepts text input and returns text. The interface is just two methods: `extract(html, prompt) -> str`.

---

## Costs
- **Gemini 1.5 Flash** (default): Free tier includes 15 RPM, 1M tokens/min. Scraping 25 pages uses ~25 API calls with ~2K-10K tokens each — well within free limits.
- **Storage**: `prices.json` grows by ~1KB per scrape cycle. Months of history = a few MB.

## License
MIT
