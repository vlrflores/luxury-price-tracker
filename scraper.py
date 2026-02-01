# src/scraper.py
# ─────────────────────────────────────────────────────────
# Main scraper module.
#
# Flow:
#   1. Load product list from config.py
#   2. For each product, fetch its HTML page
#   3. Send the HTML to Gemini with an extraction prompt
#   4. Parse the JSON response, validate it
#   5. Append the result to prices.json
#   6. Print a summary table
#
# Usage:
#   python src/scraper.py
# ─────────────────────────────────────────────────────────

import sys
import os
import json
import time
from datetime import datetime, timezone

import requests

# Make sure we can import from the project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import PRODUCTS, DELAY_BETWEEN_REQUESTS, PRICES_OUTPUT_FILE, REQUEST_TIMEOUT, USER_AGENT
from src.llm_client import GeminiClient, extract_json_from_text


# ─────────────────────────────────────────────────────────
# THE EXTRACTION PROMPT
#
# This is the key piece that makes LLM scraping work.
# We tell the model exactly what to look for and what format
# to return. Being explicit about the JSON schema prevents
# the model from hallucinating or returning inconsistent shapes.
# ─────────────────────────────────────────────────────────

EXTRACTION_PROMPT = """
You are a product data extraction assistant. Your job is to read the HTML of a luxury fashion product page and extract key metrics.

Extract the following fields and return ONLY a valid JSON object — no explanation, no markdown, just the raw JSON:

{
    "current_price": <number or null>,
    "currency": "<3-letter currency code like USD, GBP, EUR, or null>",
    "original_price": <number or null — the price before any discount, or null if no discount>,
    "is_on_sale": <true or false>,
    "discount_percent": <number or null — calculated discount %, or null if not on sale>,
    "availability": "<one of: 'in_stock', 'out_of_stock', 'limited' — use 'limited' if the page says 'only X left' or 'almost gone'>"
}

Rules:
- Prices should be plain numbers without currency symbols (e.g., 189.00 not £189.00).
- If you cannot find a field, use null.
- If there is no discount, original_price and discount_percent should be null and is_on_sale should be false.
- Availability defaults to 'in_stock' if no stock warning is shown.
- Return ONLY the JSON object. No other text.
"""


# ─────────────────────────────────────────────────────────
# Core functions
# ─────────────────────────────────────────────────────────

def fetch_html(url: str) -> str | None:
    """
    Fetch the raw HTML of a product page.

    Returns None if the request fails, so we can skip gracefully.
    """
    headers = {"User-Agent": USER_AGENT}
    try:
        response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"  ✗ HTTP error fetching {url}: {e}")
        return None


def parse_llm_response(raw_text: str, product: dict) -> dict | None:
    """
    Parse and validate the JSON that the LLM returned.

    Returns a structured dict ready to save, or None if parsing fails.
    """
    try:
        cleaned = extract_json_from_text(raw_text)
        data = json.loads(cleaned)

        # Basic validation — make sure we got the key fields
        required_keys = {"current_price", "currency", "availability"}
        if not required_keys.issubset(data.keys()):
            print(f"  ⚠ Missing required keys in LLM response. Got: {list(data.keys())}")
            return None

        # Validate availability enum
        valid_availability = {"in_stock", "out_of_stock", "limited"}
        if data.get("availability") not in valid_availability:
            print(f"  ⚠ Invalid availability value: {data.get('availability')}")
            data["availability"] = "in_stock"  # fallback

        # Build the final record
        record = {
            "id": product["id"],
            "brand": product["brand"],
            "name": product["name"],
            "url": product["url"],
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "current_price": data.get("current_price"),
            "currency": data.get("currency"),
            "original_price": data.get("original_price"),
            "is_on_sale": data.get("is_on_sale", False),
            "discount_percent": data.get("discount_percent"),
            "availability": data.get("availability", "in_stock"),
        }
        return record

    except json.JSONDecodeError as e:
        print(f"  ✗ Failed to parse JSON from LLM: {e}")
        print(f"    Raw response preview: {raw_text[:200]}...")
        return None


def load_price_history(filepath: str) -> list[dict]:
    """Load existing price history from the JSON file."""
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def save_price_history(filepath: str, history: list[dict]):
    """Save the full price history back to the JSON file."""
    with open(filepath, "w") as f:
        json.dump(history, f, indent=2)


def compute_price_change(product_id: str, current_price: float | None, history: list[dict]) -> float | None:
    """
    Compare current price to the most recent previous scrape for this product.
    Returns the % change, or None if no previous record or no valid prices.
    """
    if current_price is None:
        return None

    # Find the most recent previous record for this product
    previous = None
    for record in reversed(history):
        if record["id"] == product_id and record.get("current_price") is not None:
            previous = record
            break

    if previous is None or previous["current_price"] is None:
        return None

    prev_price = previous["current_price"]
    if prev_price == 0:
        return None

    return round(((current_price - prev_price) / prev_price) * 100, 2)


# ─────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  LUXURY PRICE TRACKER — LLM-Powered Scraper")
    print(f"  {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)
    print()

    # Initialize the LLM client
    print("🔧 Initializing Gemini client...")
    client = GeminiClient()
    print(f"   Using model: {client.model_name}")
    print()

    # Load existing price history
    # Resolve path relative to project root (where you run the script from)
    prices_path = os.path.join(os.path.dirname(__file__), "..", PRICES_OUTPUT_FILE)
    prices_path = os.path.normpath(prices_path)
    history = load_price_history(prices_path)
    print(f"📂 Loaded {len(history)} existing price records from {PRICES_OUTPUT_FILE}")
    print()

    # Track results for the summary table
    results = []

    # ── Scrape each product ──────────────────────────────
    for i, product in enumerate(PRODUCTS, 1):
        print(f"[{i}/{len(PRODUCTS)}] {product['brand']} — {product['name']}")

        # Step 1: Fetch HTML
        print(f"  📥 Fetching page...")
        html = fetch_html(product["url"])
        if html is None:
            print(f"  ⛔ Skipping — could not fetch page.")
            results.append({**product, "status": "fetch_failed", "current_price": None})
            print()
            continue

        print(f"  📄 Got {len(html):,} chars of HTML")

        # Step 2: Send to LLM
        print(f"  🤖 Sending to {client.model_name} for extraction...")
        try:
            raw_response = client.extract(html, EXTRACTION_PROMPT)
        except Exception as e:
            print(f"  ⛔ LLM extraction failed: {e}")
            results.append({**product, "status": "llm_failed", "current_price": None})
            print()
            continue

        # Step 3: Parse response
        print(f"  🔍 Parsing LLM response...")
        record = parse_llm_response(raw_response, product)
        if record is None:
            print(f"  ⛔ Skipping — could not parse LLM output.")
            results.append({**product, "status": "parse_failed", "current_price": None})
            print()
            continue

        # Step 4: Compute price change vs. previous scrape
        price_change = compute_price_change(product["id"], record["current_price"], history)
        record["price_change_pct"] = price_change

        # Step 5: Append to history
        history.append(record)

        # Track for summary
        results.append({
            **product,
            "status": "success",
            "current_price": record["current_price"],
            "currency": record["currency"],
            "availability": record["availability"],
            "is_on_sale": record["is_on_sale"],
            "price_change_pct": price_change,
        })

        # Print inline result
        price_str = f"{record['currency']} {record['current_price']}" if record["current_price"] else "N/A"
        change_str = f" ({price_change:+.1f}%)" if price_change is not None else ""
        print(f"  ✅ {price_str}{change_str} | {record['availability']}")
        print()

        # Polite delay between requests
        if i < len(PRODUCTS):
            time.sleep(DELAY_BETWEEN_REQUESTS)

    # ── Save updated history ─────────────────────────────
    save_price_history(prices_path, history)
    print(f"💾 Saved {len(history)} total records to {PRICES_OUTPUT_FILE}")
    print()

    # ── Summary table ────────────────────────────────────
    print("=" * 60)
    print("  SUMMARY")
    print("=" * 60)
    print(f"  {'Brand':<12} {'Product':<28} {'Price':<14} {'Status'}")
    print(f"  {'─'*12} {'─'*28} {'─'*14} {'─'*12}")
    for r in results:
        price = f"{r.get('currency', '')} {r.get('current_price', '')}" if r.get("current_price") else "—"
        status = r.get("status", "unknown")
        if status == "success":
            avail = r.get("availability", "")
            status = f"✅ {avail}"
        else:
            status = f"⛔ {status}"
        print(f"  {r['brand']:<12} {r['name']:<28} {price:<14} {status}")
    print()

    success_count = sum(1 for r in results if r["status"] == "success")
    print(f"  Done: {success_count}/{len(PRODUCTS)} products scraped successfully.")
    print()


if __name__ == "__main__":
    main()
