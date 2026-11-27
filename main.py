"""
Sample project: E-commerce product scraping (demo, practice sites only)

Poora pipeline ek command se: scrape -> raw save -> clean -> export
Run:
    python main.py                 # scrape + clean + export
    python main.py --skip-scrape   # sirf output/raw_*.json se clean + export (fast)
"""
import argparse
import logging
import time

from processing.cleaning import clean_books, clean_quotes
from processing.exporter import export_csv_and_json, export_excel, load_raw_json, save_raw_json
from scrapers.books_scraper import scrape_books
from scrapers.quotes_scraper import scrape_quotes
from scrapers.utils import create_session, setup_logging

logger = logging.getLogger("main")


def main():
    parser = argparse.ArgumentParser(description="Books + Quotes scraping demo")
    parser.add_argument("--skip-scrape", action="store_true",
                        help="Scraping chhodo, saved raw JSON se clean + export karo")
    args = parser.parse_args()

    setup_logging()
    start = time.time()
    logger.info("=" * 55)
    logger.info("Pipeline started")

    # 1) Scrape (ya purana raw data load)
    if args.skip_scrape:
        logger.info("Skipping scrape: loading raw JSON from output/")
        raw_books = load_raw_json("raw_books.json")
        raw_quotes = load_raw_json("raw_quotes.json")
    else:
        logger.info("PART A: Books (books.toscrape.com, requests + BeautifulSoup)")
        raw_books = scrape_books(create_session())
        logger.info("PART B: Quotes (quotes.toscrape.com/js, Playwright)")
        raw_quotes = scrape_quotes()

        # 2) Raw backup
        save_raw_json(raw_books, "raw_books.json")
        save_raw_json(raw_quotes, "raw_quotes.json")

    # 3) Clean
    books = clean_books(raw_books)
    quotes = clean_quotes(raw_quotes)

    # 4) Export
    export_csv_and_json(books, "books")
    export_csv_and_json(quotes, "quotes")
    excel_path = export_excel(books, quotes)

    mins, secs = divmod(int(time.time() - start), 60)
    logger.info("DONE in %dm %ds | %d books, %d quotes -> %s",
                mins, secs, len(books), len(quotes), excel_path)


if __name__ == "__main__":
    main()