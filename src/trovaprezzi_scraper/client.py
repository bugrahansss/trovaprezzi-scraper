"""Fetch Trovaprezzi.it pages through the Scrape.do API.

Trovaprezzi sits behind Cloudflare. Through Scrape.do a plain request
(no extra parameters) returns the full server-rendered page for 1 credit.
robots.txt asks for a 1 second crawl delay; this client waits 2 seconds
between requests by default and never follows /goto/ offer links, which
robots.txt disallows.
"""

from __future__ import annotations

import os
import time
from typing import Iterable, List, Optional

import requests

from .parser import PageError, is_product_page, parse_offers, parse_product, parse_search, product_url, search_url

API_URL = "https://api.scrape.do/"
TOKEN_ENV = "SCRAPEDO_TOKEN"


class ScrapeError(RuntimeError):
    """Raised when a page cannot be fetched."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class TrovaprezziScraper:
    """Search Trovaprezzi.it and read product price comparisons.

    >>> scraper = TrovaprezziScraper(token="YOUR_SCRAPEDO_TOKEN")
    >>> scraper.search("friggitrice ad aria")[:3]
    >>> scraper.product("/console/prezzi-scheda-prodotto/sony_ps5_pro")["low_price"]
    """

    def __init__(self, token: Optional[str] = None, delay: float = 2.0, timeout: float = 120.0,
                 retries: int = 2, session: Optional[requests.Session] = None):
        self.token = token or os.environ.get(TOKEN_ENV, "")
        if not self.token:
            raise ValueError(f"A Scrape.do API token is required. Pass token=... or set {TOKEN_ENV}.")
        self.delay = max(1.0, delay)
        self.timeout = timeout
        self.retries = max(0, retries)
        self.session = session or requests.Session()
        self._last = 0.0

    def fetch(self, url: str) -> str:
        """Raw HTML of ``url``. Anything but a 200 is an error."""
        params = {"token": self.token, "url": url}
        last_error: Optional[ScrapeError] = None
        for attempt in range(self.retries + 1):
            wait = self._last + self.delay - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            try:
                response = self.session.get(API_URL, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = ScrapeError(f"Request failed: {exc}")
            else:
                self._last = time.monotonic()
                if response.status_code == 200 and response.text:
                    return response.text
                last_error = ScrapeError(f"Request failed with status {response.status_code}",
                                         status_code=response.status_code)
                if 400 <= response.status_code < 500 and response.status_code != 429:
                    break
            self._last = time.monotonic()
            if attempt < self.retries:
                time.sleep(2 * (attempt + 1))
        assert last_error is not None
        raise last_error

    def search(self, query: str) -> List[dict]:
        """Product pages matching ``query`` with their lowest price.

        An exact product name lands straight on that product's page; then the
        single product is returned as one row.
        """
        page = self.fetch(search_url(query))
        if is_product_page(page):
            p = parse_product(page)
            return [{"position": 1, "name": p["name"], "price": p["low_price"],
                     "currency": p["currency"], "url": p["url"]}]
        return parse_search(page)

    def search_offers(self, query: str) -> List[dict]:
        """The shop offers listed on the first page of a search."""
        return parse_offers(self.fetch(search_url(query)))

    def product(self, ref: str) -> dict:
        """Price range, offer count, specs and shop offers of one product page."""
        url = product_url(ref)
        return parse_product(self.fetch(url), url)

    def products(self, refs: Iterable[str]) -> List[dict]:
        rows = []
        for ref in refs:
            try:
                rows.append(self.product(ref))
            except (ScrapeError, PageError) as exc:
                rows.append({"url": product_url(ref), "error": str(exc)})
        return rows
