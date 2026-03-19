# For kitchen


import requests
from bs4 import BeautifulSoup
import time
import logging
import random
from urllib.parse import urljoin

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
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
}

BASE_URL = "https://www.amazon.in"
START_URL = "https://www.amazon.in/gp/bestsellers/kitchen/"
OUTPUT_FILE = "kitchen_urls.txt"

# ==========================================
# 3. CORE ENGINE
# ==========================================


def run_phase1_crawler():
    stack = [START_URL]
    visited = set()
    leaves_found = 0

    logger.info("🚀 Starting Phase 1: Full Traversal & URL Extraction...")
    logger.info("-" * 80)

    # Clear the output file at the start of a new run
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write("")

    while stack:
        url = stack.pop()

        # Clean the URL to prevent infinite loops from session tracking parameters
        clean_url = url.split('/ref=')[0].split('?')[0]

        if clean_url in visited:
            continue
        visited.add(clean_url)

        logger.info(f"Visiting: {clean_url}")

        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code != 200:
                logger.warning(
                    f"Blocked or failed at {clean_url} (Status: {response.status_code})")
                time.sleep(5)  # Back off if Amazon throws a temporary block
                continue
        except Exception as e:
            logger.error(f"Network error fetching {clean_url}: {e}")
            time.sleep(5)
            continue

        soup = BeautifulSoup(response.text, 'html.parser')

        # 1. Find the current category in the left menu
        current_span = soup.find('span', {'aria-current': 'page'})

        # Fallback if 'aria-current' is missing, look for the 'zg-selected' class
        if not current_span:
            current_span = soup.find(
                'span', class_=lambda c: c and 'zg-selected' in c)

        is_leaf_node = True

        # 2. Check for child categories
        if current_span:
            parent_li = current_span.find_parent('li')
            if parent_li:
                next_li = parent_li.find_next_sibling('li')

                if next_li and next_li.find('ul'):
                    is_leaf_node = False
                    child_links = next_li.find('ul').find_all('a')

                    # Push to stack in reverse so top items are processed first
                    for link in reversed(child_links):
                        child_href = link.get('href')
                        if child_href:
                            full_child_url = BASE_URL + \
                                child_href if child_href.startswith(
                                    '/') else child_href
                            stack.append(full_child_url)

        # 3. If it's a leaf node, extract the #1 ASIN and save it
        if is_leaf_node:
            first_product = soup.find('div', id='gridItemRoot')

            if first_product:
                asin_element = first_product.find(
                    lambda tag: tag.has_attr('data-asin'))
                if asin_element:
                    asin = asin_element['data-asin']
                    product_url = f"https://www.amazon.in/dp/{asin}"

                    # Append strictly the URL to the text file
                    with open(OUTPUT_FILE, 'a', encoding='utf-8') as f:
                        f.write(product_url + "\n")

                    leaves_found += 1
                    logger.info(f"🟢 SAVED LEAF #{leaves_found}: {product_url}")
            else:
                logger.warning(
                    f"🟡 Reached a leaf node, but no product found: {clean_url}")

        # Polite, randomized delay to keep your IP from getting banned without proxies
        time.sleep(random.uniform(1.5, 3.5))

    logger.info("🎉 FULL RUN COMPLETE! All nodes traversed successfully.")
    logger.info(f"Total #1 Best Sellers extracted: {leaves_found}")


if __name__ == "__main__":
    run_phase1_crawler()
