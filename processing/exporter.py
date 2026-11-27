"""
Export: clean DataFrames -> formatted Excel (Summary + Books + Quotes), CSV aur JSON.
"""
import json
import logging

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

import config

logger = logging.getLogger(__name__)

# ---------------- Styling ----------------
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")      # dark blue
TITLE_FONT = Font(bold=True, size=13, color="1F4E78")
MAX_COL_WIDTH = 60

# Excel mein client-friendly headers (CSV/JSON mein snake_case hi rahega)
DISPLAY_NAMES = {
    "title": "Title", "category": "Category", "price": "Price (GBP)",
    "rating": "Rating (1-5)", "availability": "Availability", "stock_count": "Stock Count",
    "upc": "UPC", "description": "Description", "product_url": "Product URL",
    "image_url": "Image URL", "quote": "Quote", "author": "Author", "tags": "Tags",
}


# ---------------- Raw JSON (backup) ----------------
def save_raw_json(data, filename):
    """Scraped data ko bina cleaning ke save karo (backup)."""
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    path = config.OUTPUT_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info("Raw data saved: %s (%d records)", path.name, len(data))


def load_raw_json(filename):
    with open(config.OUTPUT_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


# ---------------- CSV + JSON ----------------
def export_csv_and_json(df, base_name):
    csv_path = config.OUTPUT_DIR / f"{base_name}.csv"
    json_path = config.OUTPUT_DIR / f"{base_name}.json"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")        # -sig: Excel mein £ sahi dikhe
    df.to_json(json_path, orient="records", indent=2, force_ascii=False)
    logger.info("CSV + JSON saved: %s, %s", csv_path.name, json_path.name)


# ---------------- Summary tables ----------------
def build_summary_tables(books, quotes):
    """Summary sheet ke liye chhoti tables: (title, DataFrame) ki list."""
    metrics = [
        ("Total books", len(books)),
        ("Total quotes", len(quotes)),
        ("Average price (GBP)", round(float(books["price"].mean()), 2)),
        ("Cheapest book (GBP)", float(books["price"].min())),
        ("Most expensive book (GBP)", float(books["price"].max())),
        ("Average rating (1-5)", round(float(books["rating"].mean()), 2)),
    ]
    if "category" in books.columns:
        metrics.append(("Categories", int(books["category"].nunique())))
    if "stock_count" in books.columns:
        metrics.append(("Total units in stock", int(books["stock_count"].sum())))
    metrics.append(("Unique quote authors", int(quotes["author"].nunique())))
    tables = [("Key metrics", pd.DataFrame(metrics, columns=["Metric", "Value"], dtype=object))]
    if "category" in books.columns:
        by_cat = (
            books.groupby("category")
            .agg(books=("title", "count"), avg_price=("price", "mean"))
            .round(2)
            .sort_values("books", ascending=False)
            .reset_index()
        )
        by_cat.columns = ["Category", "Books", "Avg Price (GBP)"]
        tables.append(("Books per category", by_cat))

    counts = books["rating"].value_counts().sort_index()
    ratings = pd.DataFrame({"Rating": counts.index.astype(int), "Books": counts.values})
    ratings["Stars"] = ratings["Rating"].apply(lambda r: "★" * r)
    ratings["% of Books"] = (ratings["Books"] / ratings["Books"].sum() * 100).round(1)
    tables.append(("Rating distribution", ratings))

    top_authors = quotes["author"].value_counts().head(10).rename_axis("Author").reset_index(name="Quotes")
    tables.append(("Top 10 quote authors", top_authors))
    return tables


# ---------------- Excel formatting helpers ----------------
def _style_header_row(ws, row, first_col, n_cols):
    for col in range(first_col, first_col + n_cols):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL


def _display_len(value):
    """Screen par text ki chaurai: ★ jaise wide characters ko double gino."""
    text = str(value)
    return len(text) + text.count("★")


def _auto_width(ws):
    """Har column ki width uske sab se lambe text ke hisaab se (max 60)."""
    for col_cells in ws.columns:
        longest = max((_display_len(c.value) for c in col_cells if c.value is not None), default=0)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = min(longest + 2, MAX_COL_WIDTH)

def _format_data_sheet(ws):
    """Books/Quotes sheet: header, freeze, filters, widths, £ format, clickable links."""
    _style_header_row(ws, row=1, first_col=1, n_cols=ws.max_column)
    ws.freeze_panes = "A2"                  # scroll karte waqt header upar ruka rahe
    ws.auto_filter.ref = ws.dimensions      # har header par filter dropdown
    _auto_width(ws)

    headers = [c.value for c in ws[1]]
    for name in headers:
        letter = get_column_letter(headers.index(name) + 1)
        if name == "Price (GBP)":
            for cell in ws[letter][1:]:
                cell.number_format = '"£"#,##0.00'
        elif name in ("Product URL", "Image URL"):
            for cell in ws[letter][1:]:
                if cell.value:
                    cell.hyperlink = cell.value
                    cell.style = "Hyperlink"


def _write_summary(writer, tables):
    """Summary sheet: saari chhoti tables saath saath, beech mein 1 khaali column."""
    sheet = "Summary"
    col = 0
    for title, df in tables:
        df.to_excel(writer, sheet_name=sheet, startrow=2, startcol=col, index=False)
        ws = writer.sheets[sheet]
        ws.cell(row=1, column=col + 1, value=title).font = TITLE_FONT
        _style_header_row(ws, row=3, first_col=col + 1, n_cols=len(df.columns))

        # Decimal numbers hamesha 2 digits mein: 43.2 -> 43.20 (counts jaise 40 waise hi rahenge)
        for r in range(4, 4 + len(df)):                       # data row 4 se shuru hota hai
            for c in range(col + 1, col + 1 + len(df.columns)):
                cell = ws.cell(row=r, column=c)
                if isinstance(cell.value, float):
                    cell.number_format = "0.00"

        col += len(df.columns) + 1
    _auto_width(writer.sheets[sheet])

# ---------------- Main Excel export ----------------
def export_excel(books, quotes, filename="scraped_data.xlsx"):
    path = config.OUTPUT_DIR / filename
    try:
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            _write_summary(writer, build_summary_tables(books, quotes))   # Summary pehli sheet
            for sheet_name, df in (("Books", books), ("Quotes", quotes)):
                df.rename(columns=DISPLAY_NAMES).to_excel(writer, sheet_name=sheet_name, index=False)
                _format_data_sheet(writer.sheets[sheet_name])
    except PermissionError:
        logger.error("Excel file likhi nahi ja saki. Kya %s Excel mein khuli hai? Band karke dobara chalao.", path.name)
        raise
    logger.info("Excel saved: %s (sheets: Summary, Books, Quotes)", path.name)
    return path