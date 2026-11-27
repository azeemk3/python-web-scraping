# Sample Project: E-commerce Product Scraping (Python)

> **Sample / demo project.** Built on public practice websites that are made for learning web scraping
> ([books.toscrape.com](https://books.toscrape.com) and [quotes.toscrape.com/js](https://quotes.toscrape.com/js/)).
> This is **not client work**.

## What it does
- Scrapes **all 1,000 products** from an e-commerce style catalogue across **50 pages** (pagination)
- Visits **every product page** for extra details: UPC, category, stock count, description
- Scrapes a **JavaScript-rendered** website using a real browser (Playwright)
- Cleans the data with **pandas** (prices to numbers, ratings to 1–5, duplicates removed, consistent columns)
- Exports a **formatted Excel report**, plus **CSV** and **JSON**

## Features
| Feature | Details |
|---|---|
| Pagination | Follows the "next" button until the last page |
| Detail pages | 1,000 product pages; a single failed page never stops the run |
| JavaScript sites | Playwright (Chromium) waits for content to render before reading it |
| Polite scraping | Delay before every request, one request at a time, custom User-Agent |
| Error handling | Automatic retries with exponential backoff (timeouts, 429, 5xx); no retry on 404 |
| Logging | Timestamped progress in the terminal and in `output/scraper.log` |
| Configurable | Delay, retries, page limits and browser mode in `config.py` |
| Fast re-export | Raw data is saved first; `--skip-scrape` rebuilds all output files in seconds |

## Data collected
- **Books (1,000 rows):** title, category, price (GBP), rating (1–5), availability, stock count, UPC, description, product URL, image URL
- **Quotes (100 rows):** quote, author, tags

## Excel report
- **Summary** sheet: key metrics, books per category, rating distribution, top quote authors
- **Books** and **Quotes** sheets: styled header, frozen header row, filters, auto column widths, £ price format, clickable links

## Tech stack
Python 3.12 · requests · BeautifulSoup4 · lxml · Playwright · pandas · openpyxl

## Project structure
```
├── main.py                 # runs the whole pipeline with one command
├── config.py               # all settings in one place
├── requirements.txt
├── scrapers/
│   ├── books_scraper.py    # Part A: static site (requests + BeautifulSoup)
│   ├── quotes_scraper.py   # Part B: JavaScript site (Playwright)
│   └── utils.py            # logging, HTTP session, polite fetch with retries
├── processing/
│   ├── cleaning.py         # pandas data cleaning
│   └── exporter.py         # formatted Excel + CSV + JSON export
└── output/                 # scraped_data.xlsx, books.csv/.json, quotes.csv/.json, scraper.log
```

## How to run (Windows / PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium

python main.py                 # full run: scrape + clean + export
python main.py --skip-scrape   # rebuild Excel/CSV/JSON from saved raw data
```

## Sample output
| Title | Category | Price (GBP) | Rating | Stock | UPC |
|---|---|---|---|---|---|
| A Light in the Attic | Poetry | £51.77 | 3 | 22 | a897fe39b1053632 |

| Quote | Author | Tags |
|---|---|---|
| The world as we have created it is a process of our thinking. It cannot be changed without changing our thinking. | Albert Einstein | change, deep-thoughts, thinking, world |

**Full run:** 1,000 books across FILL categories, 100 quotes, average price £FILL, runtime ~28 minutes (with polite delays).

![Terminal while scraping](docs/screenshots/01_terminal_scraping.png)
![Excel summary sheet](docs/screenshots/03_excel_summary.png)

## Notes on the source data
- "Default" and "Add a comment" are real category names on the source website.
- Some descriptions have joined words (e.g. `own.A tragic`). This is how the text appears on the website; the scraper keeps source text as-is instead of guessing.
- 2 books have no description and 3 quotes have no tags on the source website; these cells are left empty (reported in the log).

## Responsible scraping
Only practice websites built for scraping were used. The scraper waits between requests, sends one request at a time, and collects no personal data.