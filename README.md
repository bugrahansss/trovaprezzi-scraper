# trovaprezzi-scraper

Search [Trovaprezzi.it](https://www.trovaprezzi.it/), Italy's price comparison site, and read each product's price comparison with Python: lowest and highest price, number of offers, availability, specs, and the shop offers with item price, shipping and total.

Requests go through [Scrape.do](https://scrape.do/?utm_source=github&utm_medium=readme&utm_campaign=trovaprezzi-scraper). Trovaprezzi sits behind Cloudflare; through Scrape.do every page comes back as the full server-rendered HTML for 1 credit.

```bash
pip install trovaprezzi-scraper
export SCRAPEDO_TOKEN=your_token

trovaprezzi-scraper search friggitrice ad aria -f csv -o results.csv
trovaprezzi-scraper product /console/prezzi-scheda-prodotto/sony_ps5_pro
trovaprezzi-scraper offers /console/prezzi-scheda-prodotto/sony_ps5_pro -f csv -o offers.csv
trovaprezzi-scraper products --search robot aspirapolvere --max 10 -f csv -o robots.csv
```

```python
from trovaprezzi_scraper import TrovaprezziScraper

scraper = TrovaprezziScraper()          # reads SCRAPEDO_TOKEN
for hit in scraper.search("friggitrice ad aria")[:5]:
    p = scraper.product(hit["url"])
    cheapest = min(p["offers"], key=lambda o: o["total"])
    print(p["name"], p["low_price"], p["offer_count"], cheapest["merchant"], cheapest["total"])
```

## Where the data is

| Page | What it holds |
|---|---|
| Search `categoria.aspx?libera=...` | JSON-LD `SearchResultsPage` + `ItemList`: up to 15 product pages with their lowest price, plus 20 shop offers in the HTML |
| Product `/<category>/prezzi-scheda-prodotto/<slug>` | JSON-LD `Product` with an `AggregateOffer` (`lowPrice`, `highPrice`, `offerCount`, availability), brand, breadcrumb and spec rows; HTML offer list (`li.listing_item`) with shop, price, shipping, total |

### Product fields

`name, brand, category, low_price, high_price, offer_count, offers_shown, availability, currency, url`, plus `specs` (dict) and `offers` (list) in JSON output.

### Offer fields

`offer_id, title, merchant, price, shipping, total, free_shipping, available, merchant_reviews`

## Things that will trip you up

- **An exact product name skips the results page.** Searching `iphone 17` lands straight on the iPhone 17 product page. `search()` detects this and returns that product as a single row; `parse_search()` raises `PageError` on a product page.
- **`lowPrice` ignores shipping.** It is the lowest item price. In a live run, 2 of 21 products had no offer at that total: the Dreame L40 Ultra showed `lowPrice` 399.00 € but the cheapest offer cost 415.50 € with shipping. Sort offers by `total` if you care what a buyer pays.
- **The page shows at most 20 offers.** iPhone 17 had `offerCount` 181 and 20 listed offers. `offers_shown` tells you how many you got.
- **Searches mix categories.** `robot aspirapolvere` returned stick and wet vacuums alongside robots. Filter on `category` before comparing prices.
- **Italian number format.** `1.799,00 €` is 1799.00. `parse_price()` handles it, and `Sped. gratuita` (free shipping) becomes 0.0.

## Responsible use

robots.txt allows search and product pages and asks for a 1 second crawl delay; the client waits 2 seconds between requests by default and never requests `/goto/` offer links, which robots.txt disallows. Keep to price data, not shop reviews or user details. Read Trovaprezzi's terms before commercial or large-scale use. This is not legal advice.

## Development

```bash
pip install -e . pytest
pytest            # offline, fictional fixtures
```

MIT licence.
