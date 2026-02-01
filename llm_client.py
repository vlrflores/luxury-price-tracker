# src/llm_client.py
# ─────────────────────────────────────────────────────────
# LLM client wrapper for Google Gemini API.
#
# This module abstracts the LLM call so you can swap out
# providers (OpenAI, Anthropic, local Ollama, etc.) by only
# changing this file. The rest of the scraper just calls:
#     client.extract(html, prompt) -> str
# ─────────────────────────────────────────────────────────

import os
import json
import time
import google.generativeai as genai


class GeminiClient:
    """
    Thin wrapper around the Gemini API.

    Why a class?
    - Encapsulates the API key and model config.
    - Makes it trivial to swap to a different LLM later.
    - Adds retry logic in one place.
    """

    def __init__(self, api_key: str | None = None, model: str = "gemini-1.5-flash"):
        """
        Args:
            api_key: Gemini API key. Falls back to GEMINI_API_KEY env var.
            model:   Model name. gemini-1.5-flash is free and fast.
        """
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "No API key found. Set GEMINI_API_KEY env var or pass api_key=..."
            )

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model)
        self.model_name = model

    def extract(self, html: str, prompt: str, max_retries: int = 3) -> str:
        """
        Send HTML + a prompt to the LLM and return the raw text response.

        The prompt instructs the model to return structured JSON.
        We return the raw string here — the caller is responsible
        for parsing and validating the JSON.

        Args:
            html:        Raw HTML of the product page.
            prompt:      Extraction instructions (see scraper.py).
            max_retries: How many times to retry on failure.

        Returns:
            Raw text response from the model (expected to be JSON).
        """
        # Truncate HTML to stay within token limits.
        # Most product pages have their key info in the first ~40KB.
        # Gemini 1.5 Flash supports 1M tokens, but less is cheaper/faster.
        max_html_chars = 40_000
        if len(html) > max_html_chars:
            html = html[:max_html_chars]
            html += "\n\n<!-- HTML truncated for token efficiency -->"

        full_prompt = f"{prompt}\n\n---HTML CONTENT---\n{html}\n---END HTML---"

        for attempt in range(1, max_retries + 1):
            try:
                response = self.model.generate_content(full_prompt)
                return response.text
            except Exception as e:
                print(f"  ⚠ LLM call failed (attempt {attempt}/{max_retries}): {e}")
                if attempt < max_retries:
                    wait = 2 ** attempt  # exponential backoff: 2s, 4s, 8s
                    print(f"  ⏳ Retrying in {wait}s...")
                    time.sleep(wait)
                else:
                    raise

    def __repr__(self):
        return f"GeminiClient(model={self.model_name})"


# ─────────────────────────────────────────────────────────
# Helper to clean LLM JSON output
# ─────────────────────────────────────────────────────────

def extract_json_from_text(text: str) -> str:
    """
    LLMs sometimes wrap JSON in markdown code fences like:
        ```json
        { ... }
        ```
    This strips that wrapper so we can parse it cleanly.
    """
    text = text.strip()

    # Remove markdown code fence if present
    if text.startswith("```"):
        # Remove opening fence (```json or just ```)
        text = text.split("\n", 1)[-1]
    if text.endswith("```"):
        text = text.rsplit("\n", 1)[0]

    return text.strip()
