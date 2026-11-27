"""
Books scraper for https://books.toscrape.com (practice site made for scraping)

Part A: saare listing pages se books ki list.
Run (project root se):  python -m scrapers.books_scraper
"""
import logging
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup

import config
from scrapers.utils import create_session, fetch, setup_logging

logger = logging.getLogger(__name__)

# Rating word se number
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

# "In stock (22 available)" -> 22
STOCK_PATTERN = re.compile(r"\((\d+) available\)")

# ---------------- Parsing helpers ----------------
def get_soup(session, url):
    """Polite fetch karke BeautifulSoup object return karta hai."""
    response = fetch(session, url)
    return BeautifulSoup(response.text, "lxml")


def parse_price(text):
    """'£51.77' -> 51.77 (float)"""
    cleaned = text.replace("£", "").replace("Â", "").strip()
    return float(cleaned)


def parse_rating(p_tag):
    """<p class="star-rating Three"> -> 3"""
    for css_class in p_tag.get("class", []):
        if css_class in RATING_MAP:
            return RATING_MAP[css_class]
    return None


def parse_book_card(card, page_url):
    """Ek <article class="product_pod"> se saari fields ki dictionary."""
    link = card.select_one("h3 a")
    img = card.select_one("div.image_container img")

    return {
        "title": link["title"].strip(),
        "price": parse_price(card.select_one("p.price_color").get_text()),
        "rating": parse_rating(card.select_one("p.star-rating")),
        "availability": card.select_one("p.availability").get_text(strip=True),
        "product_url": urljoin(page_url, link["href"]),
        "image_url": urljoin(page_url, img["src"]),
    }


def parse_listing_page(soup, page_url):
    """Listing page ke saare book cards parse karta hai."""
    cards = soup.select("article.product_pod")
    return [parse_book_card(card, page_url) for card in cards]


def get_next_page_url(soup, page_url):
    """'next' button ka full URL, ya None agar aakhri page ho."""
    next_link = soup.select_one("li.next a")
    if next_link is None:
        return None
    return urljoin(page_url, next_link["href"])

def parse_detail_page(soup):
    """Book detail page se UPC, category, stock count aur description."""
    # 1) Product info table -> {"UPC": "...", "Availability": "...", ...}
    table = {
        row.th.get_text(strip=True): row.td.get_text(strip=True)
        for row in soup.select("table.table-striped tr")
    }

    # 2) Stock count: "In stock (22 available)" -> 22
    match = STOCK_PATTERN.search(table.get("Availability", ""))
    stock_count = int(match.group(1)) if match else None

    # 3) Category: breadcrumb ka aakhri link (Home > Books > Poetry)
    crumbs = soup.select("ul.breadcrumb li a")
    category = crumbs[-1].get_text(strip=True) if crumbs else None

    # 4) Description: "Product Description" div ke FORAN baad wala <p>
    #    (kuch books ki description hoti hi nahi, is liye None check)
    desc_tag = soup.select_one("#product_description + p")
    description = None
    if desc_tag:
        description = desc_tag.get_text(strip=True).removesuffix("...more").strip()

    return {
        "upc": table.get("UPC"),
        "category": category,
        "stock_count": stock_count,
        "description": description,
    }


def add_details(session, books, limit=None):
    """Har book ke detail page par jakar extra fields add karta hai."""
    targets = books[:limit] if limit else books
    total = len(targets)
    failed = 0

    for i, book in enumerate(targets, start=1):
        try:
            soup = get_soup(session, book["product_url"])
            book.update(parse_detail_page(soup))
        except Exception as err:
            # Ek book fail ho to poora run crash na ho: log karo, khaali chhodo, aage barho
            failed += 1
            logger.error("Detail failed for %s: %s", book["product_url"], err)
            book.update({"upc": None, "category": None, "stock_count": None, "description": None})

        logger.info("[Detail %d/%d] %3.0f%% | %s", i, total, i / total * 100, book["title"][:50])

    logger.info("Details done: %d ok, %d failed", total - failed, failed)
    return targets

# ---------------- Main scraping logic ----------------
def scrape_all_listing_pages(session, start_url, max_pages=None):
    """'next' follow karte hue saare listing pages scrape karta hai."""
    all_books = []
    url = start_url
    page_num = 0

    while url:
        page_num += 1
        soup = get_soup(session, url)
        books = parse_listing_page(soup, url)
        all_books.extend(books)
        logger.info("[Page %d] %d books | total so far: %d", page_num, len(books), len(all_books))

        if max_pages and page_num >= max_pages:
            logger.info("Max pages (%d) reached, stopping.", max_pages)
            break

        url = get_next_page_url(soup, url)

    logger.info("Listing done: %d books from %d pages", len(all_books), page_num)
    return all_books

def scrape_books(session):
    """Part A ka poora kaam: listing pages, phir (optional) detail pages."""
    books = scrape_all_listing_pages(session, config.BOOKS_START_URL, config.BOOKS_MAX_PAGES)
    if config.BOOKS_SCRAPE_DETAILS:
        books = add_details(session, books, config.BOOKS_DETAILS_LIMIT)
    return books
# ---------------- Test run ----------------
if __name__ == "__main__":
    setup_logging()
    session = create_session()
    books = scrape_books(session)

    print("\nFirst book (all fields):")
    for key, value in books[0].items():
        if key == "description" and value:
            value = value[:80] + "..."        # lambi description chhoti karke dikhao
        print(f"  {key:13}: {value}")