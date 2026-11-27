"""
Quotes scraper for https://quotes.toscrape.com/js/ (JavaScript practice site)

Part B: Content JavaScript se banta hai, is liye real browser (Playwright) use karte hain.
Run (project root se):  python -m scrapers.quotes_scraper
"""
import logging
import time
from urllib.parse import urljoin

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

import config
from scrapers.utils import setup_logging

logger = logging.getLogger(__name__)


def open_page(page, url):
    """URL kholo aur quotes ke render hone ka intezar karo (delay + retries ke saath)."""
    for attempt in range(1, config.MAX_RETRIES + 1):
        time.sleep(config.DELAY_SECONDS)                          # polite delay
        try:
            page.goto(url, timeout=config.REQUEST_TIMEOUT * 1000)  # Playwright milliseconds mein
            # SAB SE ZAROORI: JS ke quotes banane ka intezar
            page.wait_for_selector("div.quote", timeout=10_000)
            return
        except PlaywrightError as err:                            # timeout + network errors
            if attempt == config.MAX_RETRIES:
                logger.error("FAILED %s (%s)", url, err)
                raise
            wait = config.BACKOFF_SECONDS * (2 ** (attempt - 1))
            logger.warning("Attempt %d/%d failed for %s. Retrying in %.0fs...",
                           attempt, config.MAX_RETRIES, url, wait)
            time.sleep(wait)


def extract_quotes(page):
    """Current page ke saare quotes nikalo (rendered DOM se)."""
    quotes = []
    for block in page.locator("div.quote").all():
        quotes.append({
            "quote": block.locator("span.text").inner_text().strip(),
            "author": block.locator("small.author").inner_text().strip(),
            "tags": block.locator("a.tag").all_inner_texts(),     # list: ['change', 'world']
        })
    return quotes


def scrape_quotes():
    """Part B ka poora kaam: browser kholo, saare pages ke quotes nikalo, browser band karo."""
    all_quotes = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config.HEADLESS)
        page = browser.new_page(user_agent=config.USER_AGENT)

        url = config.QUOTES_START_URL
        page_num = 0
        try:
            while url:
                page_num += 1
                open_page(page, url)
                quotes = extract_quotes(page)
                all_quotes.extend(quotes)
                logger.info("[Page %d] %d quotes | total so far: %d",
                            page_num, len(quotes), len(all_quotes))

                if config.QUOTES_MAX_PAGES and page_num >= config.QUOTES_MAX_PAGES:
                    logger.info("Max pages (%d) reached, stopping.", config.QUOTES_MAX_PAGES)
                    break

                # Next button ho to uska full URL, warna None (loop khatam)
                next_link = page.locator("li.next a")
                url = urljoin(page.url, next_link.get_attribute("href")) if next_link.count() else None
        finally:
            browser.close()    # error aaye tab bhi browser band ho

    logger.info("Quotes done: %d quotes from %d pages", len(all_quotes), page_num)
    return all_quotes


# ---------------- Test run ----------------
if __name__ == "__main__":
    setup_logging()
    quotes = scrape_quotes()

    print("\nFirst quote:")
    for key, value in quotes[0].items():
        print(f"  {key:7}: {value}")