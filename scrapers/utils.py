"""
Shared helpers: logging setup aur polite HTTP fetch (delay + retries).
"""
import logging
import time

import requests

import config

logger = logging.getLogger(__name__)

# In status codes par retry karna theek hai (temporary masle)
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def setup_logging():
    """Logs terminal aur output/scraper.log dono mein, time ke saath."""
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.StreamHandler(),                                  # terminal
            logging.FileHandler(config.LOG_FILE, encoding="utf-8"),   # file
        ],
    )


def create_session():
    """Session: ek connection baar baar use hota hai, aur User-Agent ek dafa set hota hai."""
    session = requests.Session()
    session.headers.update({"User-Agent": config.USER_AGENT})
    return session


def fetch(session, url):
    """
    Polite fetch: har request se pehle delay, aur temporary errors par retry.
    Kamyabi par Response return karta hai, warna aakhri error raise karta hai.
    """
    for attempt in range(1, config.MAX_RETRIES + 1):
        time.sleep(config.DELAY_SECONDS)          # rate limiting: kabhi tez mat bhaago
        try:
            response = session.get(url, timeout=config.REQUEST_TIMEOUT)

            if response.status_code in RETRYABLE_STATUS:
                raise requests.HTTPError(f"HTTP {response.status_code}", response=response)

            response.raise_for_status()           # 404 jaise errors yahan raise honge
            response.encoding = "utf-8"
            return response

        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as err:
            status = err.response.status_code if err.response is not None else None
            retryable = status is None or status in RETRYABLE_STATUS

            if not retryable or attempt == config.MAX_RETRIES:
                logger.error("FAILED %s (%s)", url, err)
                raise

            # Exponential backoff: 2s, 4s, 8s...
            wait = config.BACKOFF_SECONDS * (2 ** (attempt - 1))
            # 429 par server khud bata sakta hai ke kitna rukna hai
            retry_after = err.response.headers.get("Retry-After") if status == 429 else None
            if retry_after and retry_after.isdigit():
                wait = float(retry_after)

            logger.warning(
                "Attempt %d/%d failed for %s (%s). Retrying in %.0fs...",
                attempt, config.MAX_RETRIES, url, err, wait,
            )
            time.sleep(wait)