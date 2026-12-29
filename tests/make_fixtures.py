"""Build the fictional fixtures (Examplewerk, Example Shop, example.com data only)."""
import json
from pathlib import Path

FIX = Path(__file__).parent / "fixtures"


def offer(oid, title, merchant, price, ship, total, avail="available", reviews=None):
    ship_cls = " free_shipping" if ship == "Sped. gratuita" else ""
    rev = f'<a class="merchant_reviews" href="/negozi/x/opinioni">({reviews})</a>' if reviews else ""
    return f'''<li id="offer-{oid}" class="listing_item clearfix shipping_ok">
<div class="item_name_desc"><a class="item_name no_desc" rel="nofollow" href="#"> {title} </a></div>
<div class="item_merchant"><span class='merchant_name'>{merchant}</span>{rev}</div>
<div class="item_price "><div class="item_basic_price"> {price} </div>
<div class="item_delivery_price{ship_cls}"> {ship} </div>
<div class="item_total_price"> <span>Tot.</span> {total} </div>
<div class="item_availability"> Disponibilità<span class="{avail}" title="x"></span> </div></div>
</li>
'''


def ld(graph):
    return '<script type="application/ld+json">' + json.dumps({"@context": "http://schema.org", "@graph": graph}) + "</script>"


crumbs = {"@type": "BreadcrumbList", "itemListElement": [
    {"@type": "ListItem", "position": 1, "name": "Home"},
    {"@type": "ListItem", "position": 2, "name": "Audio"},
    {"@type": "ListItem", "position": 3, "name": "Example Earbuds 2"}]}
product = {"@type": "Product", "name": "Examplewerk Example Earbuds 2",
           "offers": {"@type": "AggregateOffer", "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
                      "lowPrice": 1189.0, "highPrice": 1436.5, "offerCount": 30},
           "brand": {"@type": "Thing", "name": "Examplewerk"},
           "additionalProperty": [{"@type": "PropertyValue", "name": "Colore", "value": "Bianco"}]}
pdp = ("<html><head><title>Examplewerk Example Earbuds 2 | Confronta prezzi</title>"
       '<link rel="canonical" href="https://www.trovaprezzi.it/audio/prezzi-scheda-prodotto/example_earbuds_2">'
       + ld([crumbs, product]) + '</head><body><ul class="listing_container list">'
       + offer("1001", "Example Earbuds 2 Bianco", "Example Shop", "1.189,00 €", "+ Sped. 9,90 €", "1.198,90 €", reviews=120)
       + offer("1002", "Example Earbuds 2 &amp; custodia", "Example Store", "1.195,50 €", "Sped. gratuita", "1.195,50 €")
       + offer("1003", "Example Earbuds 2 (import)", "Example Market", "1.436,50 €", "+ Sped. 4,99 €", "1.441,49 €", avail="not_available")
       + "</ul></body></html>")
search = ("<html><head><title>example earbuds | Prezzi e offerte</title>"
          + ld([{"@type": "SearchResultsPage"}, {"@type": "ItemList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "item": {"@type": "Product", "name": "Examplewerk Example Earbuds 2",
                "url": "https://www.trovaprezzi.it/audio/prezzi-scheda-prodotto/example_earbuds_2",
                "offers": {"@type": "Offer", "price": 1189.0, "priceCurrency": "EUR"}}},
              {"@type": "ListItem", "position": 2, "item": {"@type": "Product", "name": "Examplewerk Example Earbuds Lite",
                "url": "https://www.trovaprezzi.it/audio/prezzi-scheda-prodotto/example_earbuds_lite",
                "offers": {"@type": "Offer", "price": 49.9, "priceCurrency": "EUR"}}}]}])
          + '</head><body><ul class="listing_container list">'
          + offer("2001", "Example Earbuds Lite nero", "Example Shop", "49,90 €", "Sped. gratuita", "49,90 €")
          + "</ul></body></html>")
FIX.mkdir(exist_ok=True)
(FIX / "product_page.html").write_text(pdp, encoding="utf-8")
(FIX / "search_page.html").write_text(search, encoding="utf-8")
(FIX / "not_a_page.html").write_text("<html><title>Just a moment...</title></html>", encoding="utf-8")
