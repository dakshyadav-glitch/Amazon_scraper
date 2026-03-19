import requests
from bs4 import BeautifulSoup
import time
import logging
import csv
import random
import os

# ==========================================
# 1. PROFESSIONAL LOGGING SETUP
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-7s | %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# ==========================================
# 2. CRAWLER CONFIGURATION
# ==========================================
INPUT_FILE = "electronics_urls.txt"
CSV_FILENAME = "amazon_electronics_breadcrumbs.csv"
MAX_RETRIES = 3

# Pool of User-Agents to rotate
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:122.0) Gecko/20100101 Firefox/122.0'
]


def get_random_headers():
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    }

# ==========================================
# 3. EXTRACTION ENGINE
# ==========================================


def fetch_product_page(url):
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(
                url, headers=get_random_headers(), timeout=10)

            # Check for CAPTCHA
            if "api-services-support@amazon.com" in response.text or "Robot Check" in response.text:
                logger.warning(
                    f"---CAPTCHA detected on attempt {attempt + 1}. Backing off...")
                time.sleep(random.uniform(10.0, 15.0))
                continue

            if response.status_code == 200:
                return BeautifulSoup(response.text, 'html.parser')
            else:
                logger.warning(
                    f"Bad status {response.status_code} on attempt {attempt + 1}.")
                time.sleep(random.uniform(3.0, 6.0))

        except Exception as e:
            logger.error(f"❌ Network error: {e}")
            time.sleep(random.uniform(3.0, 6.0))

    return None


def run_phase2_extractor():
    logger.info(
        "Starting Phase 2: Canonical Breadcrumb Extraction (Resumable)...")
    logger.info("-" * 80)

    if not os.path.exists(INPUT_FILE):
        logger.error(f"File {INPUT_FILE} not found! Please run Phase 1 first.")
        return

    # Deduplicate URLs
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        unique_urls = list({line.strip() for line in f if line.strip()})

    total_urls = len(unique_urls)
    logger.info(f"Loaded {total_urls} UNIQUE product URLs for extraction.")

    # Resumable Logic Check
    processed_urls = set()
    if os.path.exists(CSV_FILENAME):
        with open(CSV_FILENAME, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader, None)
            for row in reader:
                if row:
                    processed_urls.add(row[0])

        logger.info(
            f"Found {len(processed_urls)} already processed products. Resuming...")
    else:
        with open(CSV_FILENAME, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["URL", "Category", "B1", "B2",
                            "B3", "B4", "B5", "B6", "B7", "B8"])

    successful_extracts = 0
    skipped_count = 0

    for index, url in enumerate(unique_urls, start=1):
        if url in processed_urls:
            skipped_count += 1
            continue

        logger.info(f"[{index}/{total_urls}] Fetching: {url}")

        soup = fetch_product_page(url)
        if not soup:
            logger.error(f"⏭Skipping {url} after max retries.")
            continue

        real_breadcrumbs = []
        bc_container = soup.find(
            'div', id='wayfinding-breadcrumbs_feature_div')

        if bc_container:
            links = bc_container.find_all('a', class_='a-link-normal')
            real_breadcrumbs = [link.get_text(strip=True) for link in links]

        if not real_breadcrumbs:
            logger.warning(f"No breadcrumbs found on page for {url}")

        # -------------------------------------------------------------
        # SHIFT FIX: B1 starts at index 1 to avoid duplicating Category
        # -------------------------------------------------------------
        category = real_breadcrumbs[0] if real_breadcrumbs else "Unknown"

        csv_row = [url, category]

        # Loop from 1 to 8 (which grabs indexes 1 through 8, filling 8 columns)
        for i in range(1, 9):
            if i < len(real_breadcrumbs):
                csv_row.append(real_breadcrumbs[i])
            else:
                csv_row.append("")

        # Write to CSV
        with open(CSV_FILENAME, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(csv_row)

        breadcrumb_string = " > ".join(
            real_breadcrumbs) if real_breadcrumbs else "NONE"
        logger.info(f"SAVED: {breadcrumb_string}")
        successful_extracts += 1

        time.sleep(random.uniform(2.0, 4.5))

    logger.info("PHASE 2 COMPLETE!")
    logger.info(
        f"Previously skipped: {skipped_count} | Newly extracted: {successful_extracts} | Total: {total_urls}")


if __name__ == "__main__":
    run_phase2_extractor()
