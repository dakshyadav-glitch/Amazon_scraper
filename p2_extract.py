import requests
from bs4 import BeautifulSoup
import time
import csv
import random

# --- CONFIGURATION ---
INPUT_FILE = "leaf_nodes.txt"
OUTPUT_FILE = "amazon_bestsellers_data.csv"
MAX_RETRIES = 3  # How many times to retry a URL if blocked


# A pool of modern User-Agents to rotate
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:122.0) Gecko/20100101 Firefox/122.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/122.0.0.0"
]


def get_random_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1"
    }


def get_random_proxy():
    if not PROXY_POOL:
        return None
    proxy_url = random.choice(PROXY_POOL)
    return {"http": proxy_url, "https": proxy_url}


def extract_page_data(url):
    for attempt in range(MAX_RETRIES):
        headers = get_random_headers()
        proxies = get_random_proxy()

        print(f"   Attempt {attempt + 1}: Fetching {url}")
        try:
            response = requests.get(
                url, headers=headers, proxies=proxies, timeout=10)
            response.raise_for_status()

            # --- CAPTCHA DETECTION ---
            if "api-services-support@amazon.com" in response.text or "Robot Check" in response.text:
                print(
                    "   [!] Blocked by Amazon CAPTCHA. Rotating proxy and retrying...")
                time.sleep(random.uniform(2, 5))
                continue  # Try the loop again

            return BeautifulSoup(response.text, 'html.parser')

        except Exception as e:
            print(f"   [!] Request failed: {e}")
            time.sleep(random.uniform(2, 5))

    print(f"   [X] Failed to fetch {url} after {MAX_RETRIES} attempts.")
    return None


def run_breadcrumb_extractor():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        product_urls = [line.strip() for line in file if line.strip()]

    extracted_data = []
    max_breadcrumbs = 0

    for url in product_urls:
        soup = extract_page_data(url)
        if not soup:
            continue

        breadcrumbs = []
        breadcrumb_container = soup.find(
            'div', id='wayfinding-breadcrumbs_feature_div')

        if breadcrumb_container:
            # Elegant extraction: Just grab the links, ignore the separators
            links = breadcrumb_container.find_all('a', class_='a-link-normal')
            breadcrumbs = [link.get_text(strip=True) for link in links]
        else:
            print(
                "   [!] Breadcrumb container not found. It might be a unique product layout.")

        print(f"   -> Success! Breadcrumbs: {breadcrumbs}\n")

        if len(breadcrumbs) > max_breadcrumbs:
            max_breadcrumbs = len(breadcrumbs)

        extracted_data.append({
            "url": url,
            "category": breadcrumbs[-1] if breadcrumbs else "Unknown",
            "breadcrumbs": breadcrumbs
        })

        # Add a randomized delay to mimic human behavior
        time.sleep(random.uniform(1.5, 4.0))

    # CSV Writing Logic (Unchanged from previous script)
    print(f"\nWriting {len(extracted_data)} rows to {OUTPUT_FILE}...")
    headers = ["URL", "Category"] + \
        [f"Breadcrumb_{i+1}" for i in range(max_breadcrumbs)]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(headers)
        for item in extracted_data:
            row = [item["url"], item["category"]]
            for i in range(max_breadcrumbs):
                if i < len(item["breadcrumbs"]):
                    row.append(item["breadcrumbs"][i])
                else:
                    row.append("")
            writer.writerow(row)
    print("ETL Extraction Complete!")


if __name__ == "__main__":
    run_breadcrumb_extractor()
