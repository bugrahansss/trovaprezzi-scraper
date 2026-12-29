"""Parse Trovaprezzi.it search pages and product pages.

Both page types are server-rendered. Each carries:

* a JSON-LD ``@graph``: on product pages a ``Product`` node with an
  ``AggregateOffer`` (lowest and highest price, offer count, availability),
  the brand and spec rows; on search pages a ``SearchResultsPage`` plus an
  ``ItemList`` of matching product pages with their lowest price;
* an HTML offer list (``li.listing_item``): one row per shop offer with the
  shop name, item price, shipping, total and availability.

Prices on the page use Italian formatting: ``1.799,00 €``.
"""

from __future__ import annotations

import html as _html
import json
import re
from typing import Dict, List, Optional
from urllib.parse import quote_plus, urljoin

BASE = "https://www.trovaprezzi.it"

PRODUCT_FIELDS = [
    "name", "brand", "category", "low_price", "high_price", "offer_count",
    "offers_shown", "availability", "currency", "url",
]
SEARCH_FIELDS = ["position", "name", "price", "currency", "url"]
OFFER_FIELDS = [
    "offer_id", "title", "merchant", "price", "shipping", "total",
    "free_shipping", "available", "merchant_reviews",
]

_LD_RE = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
_OFFER_RE = re.compile(
    r'<li id="offer-(\d+)" class="([^"]*listing_item[^"]*)"(.*?)(?=<li id="offer-|</ul>)', re.S
)


class PageError(ValueError):
    """Raised when a page is not a Trovaprezzi page we can read."""


def search_url(query: str) -> str:
    """The URL the site's own search box submits to."""
    return f"{BASE}/categoria.aspx?libera={quote_plus(query.strip())}&id=-1&prezzomin=&prezzomax="


def product_url(ref: str) -> str:
    """Accept a full URL or a path such as '/console/prezzi-scheda-prodotto/sony_ps5_pro'."""
    ref = ref.strip().split("#")[0].split("?")[0]
    if ref.startswith("http"):
        return ref
    return urljoin(BASE, "/" + ref.lstrip("/"))


def parse_price(text: Optional[str]) -> Optional[float]:
    """'1.799,00 €' -> 1799.0, 'Sped. gratuita' -> 0.0, '' -> None."""
    if text is None:
        return None
    text = _html.unescape(text)
    if "gratuit" in text.lower():
        return 0.0
    m = re.search(r"(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)", text)
    if not m:
        return None
    return float(m.group(1).replace(".", "").replace(",", "."))


def _graph(page: str) -> List[dict]:
    nodes: List[dict] = []
    for block in _LD_RE.findall(page):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, dict):
            nodes.extend(data.get("@graph", [data]))
        elif isinstance(data, list):
            nodes.extend(data)
    return nodes


def _node(nodes: List[dict], kind: str) -> Optional[dict]:
    for node in nodes:
        if node.get("@type") == kind:
            return node
    return None


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _canonical(page: str) -> Optional[str]:
    m = re.search(r'<link rel="canonical" href="([^"]+)"', page)
    return m.group(1) if m else None


def is_product_page(page: str) -> bool:
    """A search for an exact product name lands on that product's page."""
    return _node(_graph(page), "Product") is not None and _node(_graph(page), "SearchResultsPage") is None


def parse_offers(page: str) -> List[Dict]:
    """The shop offers listed on a product page or a search page."""
    rows = []
    for offer_id, classes, body in _OFFER_RE.findall(page):
        title = re.search(r'class="item_name[^"]*"[^>]*>(.*?)</a>', body, re.S)
        merchant = re.search(r"<span class='merchant_name'>(.*?)</span>", body, re.S)
        price = re.search(r'class="item_basic_price">(.*?)</div>', body, re.S)
        ship = re.search(r'class="item_delivery_price([^"]*)">(.*?)</div>', body, re.S)
        total = re.search(r'class="item_total_price">(.*?)</div>', body, re.S)
        avail = re.search(r'class="item_availability">.*?<span class="([^"]+)"', body, re.S)
        reviews = re.search(r'class="merchant_reviews" href="[^"]*">\((\d+)\)</a>', body)
        rows.append({
            "offer_id": offer_id,
            "title": _text(title.group(1)) if title else None,
            "merchant": _text(merchant.group(1)) if merchant else None,
            "price": parse_price(_text(price.group(1))) if price else None,
            "shipping": parse_price(_text(ship.group(2))) if ship else None,
            "total": parse_price(_text(total.group(1))) if total else None,
            "free_shipping": bool(ship and "free_shipping" in ship.group(1)),
            "available": (avail.group(1) == "available") if avail else None,
            "merchant_reviews": int(reviews.group(1)) if reviews else None,
        })
    return rows


def parse_search(page: str) -> List[Dict]:
    """Product pages matching a search, with their lowest price (JSON-LD ItemList)."""
    nodes = _graph(page)
    if _node(nodes, "SearchResultsPage") is None:
        if _node(nodes, "Product") is not None:
            raise PageError("This search landed on a product page: use parse_product")
        raise PageError("No search results in this page")
    items = (_node(nodes, "ItemList") or {}).get("itemListElement", [])
    rows = []
    for item in items:
        prod = item.get("item", {})
        offer = prod.get("offers") or {}
        rows.append({
            "position": item.get("position"),
            "name": prod.get("name"),
            "price": offer.get("price"),
            "currency": offer.get("priceCurrency"),
            "url": prod.get("url"),
        })
    return rows


def parse_product(page: str, url: Optional[str] = None) -> Dict:
    """Price range, offer count and shop offers of one product page."""
    nodes = _graph(page)
    prod = _node(nodes, "Product")
    if prod is None or _node(nodes, "SearchResultsPage") is not None:
        raise PageError("Not a product page")
    agg = prod.get("offers") or {}
    crumbs = [i.get("name") for i in (_node(nodes, "BreadcrumbList") or {}).get("itemListElement", [])]
    brand = prod.get("brand")
    offers = parse_offers(page)
    avail = agg.get("availability") or ""
    return {
        "name": prod.get("name"),
        "brand": brand.get("name") if isinstance(brand, dict) else brand,
        "category": " > ".join(c for c in crumbs[1:] if c) or None,
        "low_price": agg.get("lowPrice"),
        "high_price": agg.get("highPrice"),
        "offer_count": agg.get("offerCount"),
        "offers_shown": len(offers),
        "availability": avail.rsplit("/", 1)[-1] or None,
        "currency": agg.get("priceCurrency"),
        "url": url or _canonical(page),
        "specs": {p.get("name"): p.get("value") for p in prod.get("additionalProperty", []) if p.get("name")},
        "offers": offers,
    }
