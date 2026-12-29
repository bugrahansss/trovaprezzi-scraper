"""Compare each product's advertised lowest price with the cheapest total including shipping."""
from trovaprezzi_scraper import TrovaprezziScraper

scraper = TrovaprezziScraper()
for hit in scraper.search("robot aspirapolvere")[:10]:
    p = scraper.product(hit["url"])
    if not p["offers"]:
        continue
    best = min(p["offers"], key=lambda o: o["total"])
    gap = round(best["total"] - p["low_price"], 2)
    print(f'{p["name"][:40]:40} lowPrice {p["low_price"]:>8} cheapest total {best["total"]:>8} ({best["merchant"]}) gap {gap}')
