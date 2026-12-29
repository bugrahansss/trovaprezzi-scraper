"""Search Trovaprezzi.it and read product price comparisons with Python."""

from .client import ScrapeError, TrovaprezziScraper
from .parser import (
    OFFER_FIELDS, PRODUCT_FIELDS, SEARCH_FIELDS, PageError, is_product_page,
    parse_offers, parse_price, parse_product, parse_search, product_url, search_url,
)

__version__ = "0.1.0"
__all__ = [
    "TrovaprezziScraper", "ScrapeError", "PageError", "parse_search", "parse_product",
    "parse_offers", "parse_price", "is_product_page", "search_url", "product_url",
    "PRODUCT_FIELDS", "SEARCH_FIELDS", "OFFER_FIELDS",
]
