"""
Data cleaning (pandas): raw scraped data -> saaf, consistent DataFrames.
"""
import logging

import pandas as pd

logger = logging.getLogger(__name__)

# Final column order (jo column maujood ho wahi aayega)
BOOK_COLUMNS = [
    "title", "category", "price", "rating", "availability", "stock_count",
    "upc", "description", "product_url", "image_url",
]
QUOTE_COLUMNS = ["quote", "author", "tags"]


# ---------------- Chhote helpers ----------------
def _standardize_columns(df):
    """Column names consistent banao: ' Stock Count ' -> 'stock_count'."""
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )
    return df


def _clean_text(series):
    """Faltu spaces/newlines hatao; khaali text ko <NA> banao."""
    return (
        series.astype("string")
        .str.replace(r"\s+", " ", regex=True)   # double spaces, tabs, newlines -> ek space
        .str.strip()                             # aage/peeche ke spaces
        .replace("", pd.NA)                      # "" -> khaali value
    )


def _clean_price(series):
    """'£51.77', 'Â£51.77', ' 51.77 ', 51.77 -> 51.77 (number)."""
    digits_only = series.astype("string").str.replace(r"[^0-9.]", "", regex=True)
    return pd.to_numeric(digits_only, errors="coerce").round(2)   # ghalat value -> NaN


def _report(df, name, before):
    """Cleaning ka hisaab log karo: rows, duplicates, missing values."""
    logger.info("%s cleaned: %d rows (%d duplicates removed)", name, len(df), before - len(df))
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if not missing.empty:
        logger.warning("%s missing values: %s", name, missing.to_dict())


# ---------------- Main cleaning functions ----------------
def clean_books(raw_books):
    """Raw books (list of dicts) -> clean DataFrame."""
    df = _standardize_columns(pd.DataFrame(raw_books))
    before = len(df)

    for col in ["title", "category", "availability", "upc", "description"]:
        if col in df.columns:
            df[col] = _clean_text(df[col])

    df["price"] = _clean_price(df["price"])
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").astype("Int64")
    if "stock_count" in df.columns:
        df["stock_count"] = pd.to_numeric(df["stock_count"], errors="coerce").astype("Int64")

    df = df.drop_duplicates(subset=["product_url"])

    sort_by = [c for c in ["category", "title"] if c in df.columns]
    df = df[[c for c in BOOK_COLUMNS if c in df.columns]].sort_values(sort_by).reset_index(drop=True)

    _report(df, "Books", before)
    return df


def clean_quotes(raw_quotes):
    """Raw quotes (list of dicts) -> clean DataFrame."""
    df = _standardize_columns(pd.DataFrame(raw_quotes))
    before = len(df)

    # tags list -> "change, deep-thoughts, thinking" (Excel/CSV mein list nahi chalti)
    df["tags"] = df["tags"].apply(lambda t: ", ".join(t) if isinstance(t, list) else t)

    for col in QUOTE_COLUMNS:
        df[col] = _clean_text(df[col])

    df["quote"] = df["quote"].str.strip('“”"').str.strip()   # fancy quotation marks hatao

    df = df.drop_duplicates(subset=["quote", "author"])
    df = df[QUOTE_COLUMNS].reset_index(drop=True)

    _report(df, "Quotes", before)
    return df