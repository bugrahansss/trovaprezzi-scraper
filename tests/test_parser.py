"""Offline tests. Fixtures use fictional data only."""

from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from trovaprezzi_scraper import (
    PageError, TrovaprezziScraper, is_product_page, parse_offers, parse_price,
    parse_product, parse_search, product_url, search_url,
)

FIX = Path(__file__).parent / "fixtures"


def read(name):
    return (FIX / name).read_text(encoding="utf-8")


def test_prices_use_italian_format():
    assert parse_price("1.799,00 €") == 1799.0
    assert parse_price("+ Sped. 8,05 €") == 8.05
    assert parse_price("Sped. gratuita") == 0.0
    assert parse_price("") is None


def test_product_page():
    p = parse_product(read("product_page.html"))
    assert p["name"] == "Examplewerk Example Earbuds 2"
    assert p["brand"] == "Examplewerk"
    assert (p["low_price"], p["high_price"], p["offer_count"]) == (1189.0, 1436.5, 30)
    assert p["offers_shown"] == 3  # the page lists fewer offers than offerCount
    assert p["availability"] == "InStock"
    assert p["category"] == "Audio > Example Earbuds 2"
    assert p["url"].endswith("/example_earbuds_2")
    assert p["specs"] == {"Colore": "Bianco"}


def test_offers():
    o = parse_offers(read("product_page.html"))
    assert [x["merchant"] for x in o] == ["Example Shop", "Example Store", "Example Market"]
    assert o[0]["total"] == 1198.90 and o[0]["shipping"] == 9.9 and o[0]["merchant_reviews"] == 120
    assert o[1]["free_shipping"] is True and o[1]["title"] == "Example Earbuds 2 & custodia"
    assert o[2]["available"] is False
    # lowPrice is the lowest item price; the cheapest total can be another shop
    assert min(o, key=lambda x: x["total"])["merchant"] == "Example Store"


def test_search_page():
    rows = parse_search(read("search_page.html"))
    assert [r["position"] for r in rows] == [1, 2]
    assert rows[1]["price"] == 49.9 and rows[1]["url"].endswith("example_earbuds_lite")
    assert not is_product_page(read("search_page.html"))
    assert is_product_page(read("product_page.html"))
    with pytest.raises(PageError):
        parse_search(read("product_page.html"))
    with pytest.raises(PageError):
        parse_product(read("not_a_page.html"))


def test_urls():
    q = parse_qs(urlparse(search_url("friggitrice ad aria")).query)
    assert q["libera"] == ["friggitrice ad aria"]
    assert product_url("/console/prezzi-scheda-prodotto/x?y=1") == "https://www.trovaprezzi.it/console/prezzi-scheda-prodotto/x"


class FakeResponse:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


class FakeSession:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def get(self, url, params=None, timeout=None):
        self.calls.append(params["url"])
        return FakeResponse(self.pages.pop(0))


def test_search_that_lands_on_a_product(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    s = TrovaprezziScraper(token="x", session=FakeSession([read("product_page.html")]))
    rows = s.search("example earbuds 2")
    assert rows == [{"position": 1, "name": "Examplewerk Example Earbuds 2", "price": 1189.0,
                     "currency": "EUR", "url": "https://www.trovaprezzi.it/audio/prezzi-scheda-prodotto/example_earbuds_2"}]
