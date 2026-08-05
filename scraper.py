"""Command-line product scraper for MDComputers search results."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


BASE_URL = "https://mdcomputers.in/"
SEARCH_ROUTE = "product/search"
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
}


class ScraperError(RuntimeError):
    """Raised when a search page cannot be downloaded or understood."""


@dataclass(frozen=True)
class Product:
    name: str
    current_price: str
    original_price: str
    availability: str
    product_url: str
    image_url: str


def clean_text(value: str) -> str:
    """Collapse whitespace in scraped text."""
    return re.sub(r"\s+", " ", value).strip()


def first_text(card: Tag, selectors: Iterable[str]) -> str:
    for selector in selectors:
        element = card.select_one(selector)
        if element:
            text = clean_text(element.get_text(" ", strip=True))
            if text:
                return text
    return ""


def first_attr(card: Tag, selectors: Iterable[str], attribute: str) -> str:
    for selector in selectors:
        element = card.select_one(selector)
        if element and element.get(attribute):
            return clean_text(str(element[attribute]))
    return ""


def _product_cards(soup: BeautifulSoup) -> list[Tag]:
    """Find product cards across the OpenCart themes used by MDComputers."""
    for selector in (
        ".product-layout",
        ".product-thumb",
        ".product-grid-item",
        "[data-product-id]",
    ):
        cards = [node for node in soup.select(selector) if isinstance(node, Tag)]
        if cards:
            return cards
    return []


def parse_products(html: str, base_url: str = BASE_URL) -> list[Product]:
    """Parse products from one MDComputers search-result HTML document."""
    soup = BeautifulSoup(html, "html.parser")
    products: list[Product] = []
    seen_urls: set[str] = set()

    for card in _product_cards(soup):
        name = first_text(
            card,
            ("h3 a", "h4 a", ".name a", ".product-name a", ".caption a"),
        )
        product_url = first_attr(
            card,
            ("h3 a", "h4 a", ".name a", ".product-name a", ".caption a"),
            "href",
        )
        if not name or not product_url:
            continue

        product_url = urljoin(base_url, product_url)
        if product_url in seen_urls:
            continue

        current_price = first_text(
            card,
            (".price-new", ".price .ins .amount", ".price .special", ".price"),
        )
        original_price = first_text(
            card,
            (".price-old", ".price .del .amount", ".price .old-price"),
        )
        availability = first_text(
            card,
            (".stock-status", ".availability", ".stock", "[data-stock]"),
        )
        if not availability:
            cart_button = card.select_one("button[onclick*='cart'], .button-cart, .btn-cart")
            if cart_button:
                disabled = cart_button.has_attr("disabled") or "disabled" in cart_button.get(
                    "class", []
                )
                availability = "Out of stock" if disabled else "Available"
            else:
                availability = "Not listed"

        image_url = first_attr(
            card,
            (".image img", ".product-image img", "img"),
            "data-src",
        ) or first_attr(card, (".image img", ".product-image img", "img"), "src")

        products.append(
            Product(
                name=name,
                current_price=current_price or "Not listed",
                original_price=original_price,
                availability=availability,
                product_url=product_url,
                image_url=urljoin(base_url, image_url) if image_url else "",
            )
        )
        seen_urls.add(product_url)

    return products


class MDComputersScraper:
    def __init__(self, timeout: float = 20.0, delay: float = 1.0) -> None:
        self.timeout = timeout
        self.delay = max(0.0, delay)
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        retry = Retry(
            total=3,
            backoff_factor=0.8,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))

    def fetch_page(self, search_term: str, page: int) -> str:
        params = {"route": SEARCH_ROUTE, "search": search_term, "page": page}
        try:
            response = self.session.get(BASE_URL, params=params, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ScraperError(f"Could not download search page {page}: {exc}") from exc

        body_lower = response.text[:200_000].lower()
        if "attention required! | cloudflare" in body_lower or "cf-error-details" in body_lower:
            raise ScraperError(
                "MDComputers/Cloudflare blocked this request. Try again later or from a "
                "normal residential connection; do not attempt to bypass a CAPTCHA."
            )
        return response.text

    def search(self, search_term: str, max_pages: int = 1) -> list[Product]:
        if not search_term.strip():
            raise ValueError("Search term cannot be empty")
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")

        results: list[Product] = []
        seen_urls: set[str] = set()
        for page in range(1, max_pages + 1):
            logging.info("Downloading page %d", page)
            html = self.fetch_page(search_term, page)
            page_products = parse_products(html)
            if not page_products:
                logging.info("No products found on page %d; stopping", page)
                break

            for product in page_products:
                if product.product_url not in seen_urls:
                    results.append(product)
                    seen_urls.add(product.product_url)

            if page < max_pages:
                time.sleep(self.delay)
        return results


def save_results(products: list[Product], output: Path, output_format: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = [asdict(product) for product in products]
    if output_format == "json":
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    fieldnames = list(Product.__dataclass_fields__)
    with output.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Scrape product details from MDComputers search results."
    )
    parser.add_argument("search_term", nargs="+", help='Search term, e.g. "external harddrive"')
    parser.add_argument("--pages", type=int, default=1, help="Maximum pages to scrape (default: 1)")
    parser.add_argument("--delay", type=float, default=1.0, help="Delay between pages in seconds")
    parser.add_argument("--timeout", type=float, default=20.0, help="Request timeout in seconds")
    parser.add_argument("--format", choices=("csv", "json"), default="csv")
    parser.add_argument("--output", type=Path, help="Output path (default: products.csv/json)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    search_term = " ".join(args.search_term)
    output = args.output or Path(f"products.{args.format}")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        products = MDComputersScraper(timeout=args.timeout, delay=args.delay).search(
            search_term, max_pages=args.pages
        )
        save_results(products, output, args.format)
    except (ScraperError, ValueError, OSError) as exc:
        logging.error("%s", exc)
        return 1

    logging.info("Saved %d product(s) to %s", len(products), output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
