import os
import csv
import time
import random
import logging
import requests
from bs4 import BeautifulSoup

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
# 2. CONFIGURATION & ANTI-BOT ARMOR
# ==========================================
BASE_URL = "https://www.amazon.in"
START_URL = "https://www.amazon.in/gp/bestsellers/electronics/"
CSV_FILENAME = "amazon_electronics_unified.csv"
CACHE_FILENAME = "scout_cache_electronics.csv"

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3.1 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3.1 Mobile/15E148 Safari/604.1'
]


def get_safe_headers():
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept-Language': 'en-IN,en;q=0.9,hi;q=0.8',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Referer': 'https://www.google.com/',
        'DNT': '1',
        'Upgrade-Insecure-Requests': '1'
    }

# ==========================================
# 3. THE DEEP-DIVER ENGINE
# ==========================================


def extract_true_breadcrumbs(product_url, nav_breadcrumbs):
    """Visits the product page to get true canonical breadcrumbs. Drops if blocked 3 times."""
    for attempt in range(3):
        try:
            time.sleep(random.uniform(3.0, 6.0))
            response = requests.get(
                product_url, headers=get_safe_headers(), timeout=10)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                breadcrumb_div = soup.find(
                    'div', id='wayfinding-breadcrumbs_feature_div')

                if breadcrumb_div:
                    links = breadcrumb_div.find_all(
                        'a', class_='a-link-normal')
                    clean_breadcrumbs = [link.text.strip()
                                         for link in links if link.text.strip()]
                    if clean_breadcrumbs:
                        return clean_breadcrumbs  # Success!

            logger.warning(
                f"CAPTCHA on product page. Cooling down 15s... (Attempt {attempt+1}/3)")
            time.sleep(15)

        except Exception as e:
            logger.error(f"Network error on {product_url}: {e}")
            time.sleep(15)

    # STRICT QUALITY GATE: Return None instead of fake navigational breadcrumbs
    logger.error(
        f"❌ Could not deep-dive {product_url}. Dropping from current run.")
    return None

# ==========================================
# 4. THE MASTER ORCHESTRATOR
# ==========================================


def run_unified_scraper():
    logger.info("🚀 Starting the UNIFIED Engine...")
    logger.info("-" * 100)

    # --- MEMORY BANK LOAD ---
    processed_urls = set()
    file_exists = os.path.isfile(CSV_FILENAME)

    if file_exists:
        with open(CSV_FILENAME, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader, None)
            for row in reader:
                if len(row) > 0:
                    processed_urls.add(row[0])
        logger.info(
            f"🧠 Memory loaded: {len(processed_urls)} already extracted products.")
    else:
        with open(CSV_FILENAME, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["URL", "Category", "Department",
                            "B1", "B2", "B3", "B4", "B5", "B6", "B7"])

    # --- CACHE CROSSROADS ---
    if os.path.isfile(CACHE_FILENAME):
        logger.info(
            "⚡ CACHE FOUND! Engaging Fast-Track Mode (Bypassing tree traversal)...")
        run_fast_track_mode(processed_urls)
    else:
        logger.info(
            "🗺️ NO CACHE FOUND. Engaging Builder Mode (Mapping the tree)...")
        run_builder_mode(processed_urls)

    logger.info("🎉 UNIFIED RUN COMPLETE!")

# ==========================================
# 5. FAST-TRACK MODE (Instant Retries)
# ==========================================


def run_fast_track_mode(processed_urls):
    with open(CACHE_FILENAME, 'r', encoding='utf-8') as cache_file:
        reader = csv.reader(cache_file)
        next(reader, None)  # Skip header

        for row in reader:
            if not row:
                continue
            product_url = row[0]
            nav_breadcrumb = row[1:]

            # Instantly skip if it is already in the main CSV
            if product_url in processed_urls:
                continue

            logger.info(f"🔍 Retrying missing deep-dive: {nav_breadcrumb[-1]}")
            final_breadcrumbs = extract_true_breadcrumbs(
                product_url, nav_breadcrumb)

            # Strict Quality Gate Check
            if final_breadcrumbs is None:
                continue

            with open(CSV_FILENAME, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([product_url] + final_breadcrumbs)

            processed_urls.add(product_url)
            logger.info(
                f"✨ SAVED: {final_breadcrumbs[0][:10]}... > {final_breadcrumbs[-1][:20]}")

# ==========================================
# 6. BUILDER MODE (The DFS Scout)
# ==========================================


def run_builder_mode(processed_urls):
    # Initialize Cache File
    with open(CACHE_FILENAME, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["URL", "Nav Breadcrumbs..."])

    stack = [{"url": START_URL, "breadcrumb": ["Electronics"]}]
    visited_directories = set()

    while stack:
        current_node = stack.pop()
        url = current_node["url"]
        nav_breadcrumb = current_node["breadcrumb"]

        if url in visited_directories:
            continue
        visited_directories.add(url)

        try:
            response = requests.get(
                url, headers=get_safe_headers(), timeout=10)
            if response.status_code != 200:
                continue
        except Exception:
            continue

        soup = BeautifulSoup(response.text, 'html.parser')
        current_span = soup.find('span', {'aria-current': 'page'})

        is_leaf_node = True

        if current_span:
            parent_li = current_span.find_parent('li')
            if parent_li:
                next_li = parent_li.find_next_sibling('li')

                if next_li and next_li.find('ul'):
                    is_leaf_node = False
                    child_links = next_li.find('ul').find_all('a')

                    for link in reversed(child_links):
                        child_name = link.text.strip()
                        child_href = link.get('href')
                        full_child_url = BASE_URL + \
                            child_href if child_href.startswith(
                                '/') else child_href

                        stack.append({
                            "url": full_child_url,
                            "breadcrumb": nav_breadcrumb + [child_name]
                        })

        if is_leaf_node:
            product_url = "NO_PRODUCT_FOUND"
            first_product = soup.find('div', id='gridItemRoot')

            if first_product:
                asin_element = first_product.find(
                    lambda tag: tag.has_attr('data-asin'))
                if asin_element:
                    product_url = f"https://www.amazon.in/dp/{asin_element['data-asin']}"

            if product_url == "NO_PRODUCT_FOUND":
                logger.info("⏭️ Skipped empty leaf node.")
                continue

            # INSTANT CACHE WRITE: Save to the map room before anything else
            with open(CACHE_FILENAME, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([product_url] + nav_breadcrumb)

            # Memory Check
            if product_url in processed_urls:
                logger.info(
                    f"⏭️ Scout mapped: {nav_breadcrumb[-1]} (Already deeply scraped)")
                continue

            # Deep-Dive!
            logger.info(
                f"🔍 Scout found leaf: {nav_breadcrumb[-1]}. Deep-Diving...")
            final_breadcrumbs = extract_true_breadcrumbs(
                product_url, nav_breadcrumb)

            # Strict Quality Gate Check
            if final_breadcrumbs is None:
                continue

            with open(CSV_FILENAME, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([product_url] + final_breadcrumbs)

            processed_urls.add(product_url)
            logger.info(
                f"✨ SAVED: {final_breadcrumbs[0][:10]}... > {final_breadcrumbs[-1][:20]}")

        time.sleep(random.uniform(1.5, 3.0))


if __name__ == "__main__":
    run_unified_scraper()
