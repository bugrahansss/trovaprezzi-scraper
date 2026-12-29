"""Command line entry point.

    trovaprezzi-scraper search "friggitrice ad aria" -f csv -o results.csv
    trovaprezzi-scraper product /console/prezzi-scheda-prodotto/sony_ps5_pro -f csv
    trovaprezzi-scraper offers /console/prezzi-scheda-prodotto/sony_ps5_pro -f csv
    trovaprezzi-scraper products --search "airpods" --max 10 -f csv -o airpods.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import List

from . import __version__
from .client import TOKEN_ENV, ScrapeError, TrovaprezziScraper
from .parser import OFFER_FIELDS, PRODUCT_FIELDS, SEARCH_FIELDS, PageError


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="trovaprezzi-scraper",
                                description="Search Trovaprezzi.it and read product price comparisons into JSON or CSV.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search", help="Product pages matching a search, with their lowest price")
    s.add_argument("query", nargs="+")
    pr = sub.add_parser("product", help="Price range and offer count of product pages")
    pr.add_argument("refs", nargs="+", help="Product URLs or paths")
    o = sub.add_parser("offers", help="Shop offers of one product page")
    o.add_argument("ref")
    ps = sub.add_parser("products", help="Search, then read each product page")
    ps.add_argument("--search", required=True, nargs="+")
    ps.add_argument("--max", type=int, default=10)
    for x in (s, pr, o, ps):
        x.add_argument("-t", "--token", help=f"Scrape.do API token (default: ${TOKEN_ENV})")
        x.add_argument("--delay", type=float, default=2.0, help="Seconds between requests (min 1)")
        x.add_argument("-f", "--format", choices=("json", "csv"), default="json")
        x.add_argument("-o", "--output")
    return p


def _write(rows: List[dict], fields: List[str], fmt: str, output: str = None) -> None:
    handle = open(output, "w", encoding="utf-8", newline="") if output else sys.stdout
    try:
        if fmt == "json":
            json.dump(rows, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        else:
            w = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    finally:
        if output:
            handle.close()


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        scraper = TrovaprezziScraper(token=args.token, delay=args.delay)
        if args.command == "search":
            rows, fields = scraper.search(" ".join(args.query)), SEARCH_FIELDS
        elif args.command == "product":
            rows, fields = scraper.products(args.refs), PRODUCT_FIELDS
        elif args.command == "offers":
            rows, fields = scraper.product(args.ref)["offers"], OFFER_FIELDS
        else:
            hits = scraper.search(" ".join(args.search))[: args.max]
            rows, fields = scraper.products([h["url"] for h in hits]), PRODUCT_FIELDS
    except (ValueError, ScrapeError, PageError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.format == "csv" and args.command != "offers":
        rows = [{k: v for k, v in r.items() if k not in ("specs", "offers")} for r in rows]
    _write(rows, fields, args.format, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
