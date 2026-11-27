"""
Project settings: saari settings ek jagah.
Code chhede bina yahan se behavior badlo.
"""
from pathlib import Path

# ---------------- Paths ----------------
PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_FILE = OUTPUT_DIR / "scraper.log"

# ---------------- HTTP / politeness ----------------
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AzeemScrapingDemo/1.0 (learning project)"
)
REQUEST_TIMEOUT = 15      # seconds: itni der mein jawab na aaye to fail
DELAY_SECONDS = 1.0       # har request se pehle wait (polite scraping)
MAX_RETRIES = 3           # fail hone par kul kitni koshishein
BACKOFF_SECONDS = 2.0     # retry wait: 2s, phir 4s, phir 8s...

# ---------------- Part A: Books ----------------
BOOKS_START_URL = "https://books.toscrape.com/"
BOOKS_MAX_PAGES = None          # TEST: 2 pages (40 books). Final run: None (= saare 50)
BOOKS_SCRAPE_DETAILS = True   # har book ke detail page se UPC, category, stock, description
BOOKS_DETAILS_LIMIT = None    # None = jitni books mili un sab ki details

# ---------------- Part B: Quotes ----------------
QUOTES_START_URL = "https://quotes.toscrape.com/js/"
QUOTES_MAX_PAGES = None      # TEST: 2 pages (20 quotes). Final run: None (= saare 10)
HEADLESS = False          # False = browser screen par nazar aayega