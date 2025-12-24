"""
Amazon India laptop scraper.

This module scrapes laptop listing pages from Amazon India and extracts
structured data such as name, brand, RAM, processor, price, rating, and
number of products sold. It handles pagination automatically and returns
a list of dictionaries for downstream storage or analysis.

Note:
- This script is for educational and personal use.
- Respect Amazon's terms of service and consider adding delays / rotation
  if you use it at scale.
"""

import re
from bs4 import BeautifulSoup
import requests
from requests import Timeout, RequestException

BASE_URL = "https://www.amazon.in"

START_URL = "https://www.amazon.in/s?i=computers&rh=n%3A1375424031&s=popularity-rank&fs=true&qid=1766486297&xpid=0eyvptrIA2Z1P&ref=sr_pg_1"

# Headers to mimic a real browser
headers = {
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/143.0.0.0 Safari/537.36"
    )
}


def make_request(url):
    """
    Send an HTTP GET request and return a BeautifulSoup-parsed document.

    Parameters
    ----------
    url : str
        The target URL to send a GET request to.

    Returns
    -------
    bs4.BeautifulSoup or None
        Parsed HTML document if the request succeeds, otherwise None.
    """


    try:
        resp = requests.get(url, headers=headers, timeout=15)

        resp.raise_for_status()

    except Timeout:

        print(f"[TIMEOUT] {url}")

        return None

    except RequestException as e:

        print(f"[REQUEST ERROR] {url} -> {e}")

        return None

    return BeautifulSoup(resp.text, "html.parser")


def get_next_page_url(soup):
    """
    Extract the URL for the next page in Amazon search pagination.

    Parameters
    ----------
    soup : bs4.BeautifulSoup
        Parsed HTML of the current search results page.

    Returns
    -------
    str or None
        URL of the next page, or None if there is no next page.
    """

    current = soup.find("span", attrs={"aria-current": "page"})

    if not current:

        return None

    try:

        curr_page = int(current.get_text(strip=True))

    except ValueError:

        return None

    label = f"Go to page {curr_page + 1}"

    a = soup.find("a", attrs={"aria-label": label})

    if not a or not a.get("href"):

        return None

    href = a["href"]

    if href.startswith("http"):

        return href

    return BASE_URL + href


UNWANTED_PREFIXES = [
    r"certified\s*&?\s*tested",
    r"certified\s+refab",
    r"certified\s+refurbished",
    r"refurbished",
    r"renewed",
]

UNWANTED_SUFFIXES = [
    r"professional\s+business\s+laptop",
    r"professional\s+busines",
    r"business\s+laptop",
    r"gaming\s+laptop",
]


def extract_title(laptop):
    """
    Extract the raw product title from a single listing block.

    Parameters
    ----------
    laptop : bs4.element.Tag
        The HTML container for a single laptop listing.

    Returns
    -------
    str
        Product title text, or an empty string if not found.
    """

    tag = laptop.find("h2", class_="a-size-base-plus a-spacing-none a-color-base a-text-normal")

    return tag.get_text(strip=True) if tag else ""


def clean_title(raw):
    """
    Clean a raw title by removing unwanted prefixes, suffixes, and extra spaces.

    Parameters
    ----------
    raw : str
        Raw product title.

    Returns
    -------
    str
        Cleaned product title.
    """

    if not raw:

        return ""

    title = raw.strip()

    for pat in UNWANTED_PREFIXES:
        title = re.sub(rf"^{pat}\s*\|\s*|^{pat}\s+",title, flags=re.IGNORECASE)

    for pat in UNWANTED_SUFFIXES:

        title = re.sub(
            rf",?\s*{pat}\s*$", title, flags=re.IGNORECASE)

    title = re.sub(r"\s+", " ", title)

    return title.strip(" -|,")


def extract_name(title):
    """
    Extract a concise name from the title (usually first 3 tokens).

    Parameters
    ----------
    title : str
        Raw or cleaned product title.

    Returns
    -------
    str
        Short name string, or empty string if tokens are missing.
    """

    clean = clean_title(title)

    clean = clean.split("|", 1)[0]

    clean = clean.split(",", 1)[0]

    tokens = clean.split()

    if tokens:

        return " ".join(tokens[:3])

    return ""


def extract_brand(title):
    """
    Extract the brand name from the product title.

    Parameters
    ----------
    title : str
        Raw or cleaned product title.

    Returns
    -------
    str
        Brand name (first token), or empty string if no tokens exist.
    """

    clean = clean_title(title)

    if "_Model" in clean:

        first_part = clean.split("_Model", 1)[0]

    else:

        first_part = clean.split("|", 1)[0]

    tokens = first_part.split()

    return tokens[0] if tokens else ""


def extract_ram(title):
    """
    Extract RAM capacity (e.g., '8 GB') from the product title.

    Parameters
    ----------
    title : str
        Product title.

    Returns
    -------
    str
        RAM capacity with 'GB' suffix, or empty string if not found.
    """

    if not title:

        return ""

    m = re.search(r"(\d+)\s*GB(?=[^A-Za-z0-9]*(RAM|Memory|DDR|LPDDR|Unified)?)",title, flags=re.IGNORECASE)

    if not m:

        m = re.search(r"(\d+)\s*GB", title, flags=re.IGNORECASE)

    if m:

        return f"{m.group(1)} GB"

    return ""


def extract_processor(title):
    """
    Extract processor information from the product title.

    Parameters
    ----------
    title : str
        Product title.

    Returns
    -------
    str
        Processor string (e.g., 'Intel Core i5-1235U'), or empty string.
    """
    clean = clean_title(title)

    cpu_patterns = [
        r"(Intel\s+Core\s+i[3579]-?\d+[A-Za-z0-9]*)",
        r"(Intel\s+Core\s+7\s+Processor\s+\d+[A-Za-z0-9]*)",
        r"(Ryzen\s+\d\s+\d+[A-Za-z0-9]*)",
        r"(Ryzen\s+\d)",
        r"(i[3579]-?\d+[A-Za-z0-9]*)",
    ]

    for pat in cpu_patterns:

        m = re.search(pat, clean, flags=re.IGNORECASE)

        if m:
            
            return m.group(1).strip()

    paren = re.search(r"\(([^)]*)\)", clean)

    if paren:

        inside = paren.group(1)

        segments = re.split(r"[,/|]", inside)

        for s in segments:

            txt = s.strip()

            if re.search(r"\b(i3|i5|i7|i9|ryzen|core|intel|amd)\b", txt, re.IGNORECASE):

                return txt

    segments = re.split(r"[,/|]", clean)

    for s in segments:

        txt = s.strip()

        if re.search(r"\b(i3|i5|i7|i9|ryzen|core|intel|amd)\b", txt, re.IGNORECASE):

            return txt

    return ""


def extract_description(title):
    """
    Extract a more detailed description portion from the product title.

    Parameters
    ----------
    title : str
        Product title.

    Returns
    -------
    str
        Description segment, usually the part after the short name.
    """
    clean = clean_title(title)

    name = extract_name(title)

    if not clean:

        return ""

    first_seg = clean.split("|", 1)[0]

    if name and first_seg.startswith(name):

        return first_seg[len(name):].strip(" ,.-/")

    return first_seg


def extract_image_tag(laptop):
    """
    Extract the product image URL from a listing.

    Parameters
    ----------
    laptop : bs4.element.Tag
        HTML container for a single laptop listing.

    Returns
    -------
    str
        Image URL, or empty string if not found.
    """
    img_tag = laptop.find("img", class_="s-image")

    return img_tag.get("src") if img_tag else ""


def extract_price(laptop):
    """
    Extract the product price.

    Parameters
    ----------
    laptop : bs4.element.Tag
        HTML container for a single laptop listing.

    Returns
    -------
    str
        Price as a string without currency symbol, or empty string.
    """
    price_tag = laptop.find("span", class_="a-price-whole")

    if not price_tag or not price_tag.contents:

        return ""

    raw = str(price_tag.contents[0])

    s = raw.replace("₹", "").strip()

    return s


def extract_rating(laptop):
    """
    Extract the rating information from a listing.

    Parameters
    ----------
    laptop : bs4.element.Tag
        HTML container for a single laptop listing.

    Returns
    -------
    Any or None
        Raw rating span contents, or None if no rating is present.
    """
    tag = laptop.find("span", class_="a-size-small a-color-base")

    if not tag:

        return None

    return tag.contents


def extract_products_sold(laptop):
    """
    Extract the number of products sold from the listing metadata.

    Parameters
    ----------
    laptop : bs4.element.Tag
        HTML container for a single laptop listing.

    Returns
    -------
    str
        Numeric part of 'bought' text (e.g., '2000'), or empty string.
    """
    spans = laptop.find_all("span", class_="a-size-base a-color-secondary")

    for sp in spans:

        text = sp.get_text(strip=True)

        if "bought" in text.lower():

            m = re.search(r"(\d+)", text.replace(",", ""))

            if m:

                return m.group(1)

    return ""


def extract_laptop_data(laptop):
    """
    Extract all relevant laptop details into a dictionary.

    Parameters
    ----------
    laptop : bs4.element.Tag
        HTML container for a single laptop listing.

    Returns
    -------
    dict or None
        Dictionary with laptop attributes, or None if title is missing.
    """

    title = extract_title(laptop)

    if not title:

        return None

    return {
            "name": extract_name(title),
            "brand": extract_brand(title),
            "ram": extract_ram(title),
            "processor": extract_processor(title),
            "description": extract_description(title),
            "image_url": extract_image_tag(laptop),
            "price": extract_price(laptop),
            "rating": extract_rating(laptop),
            "products_sold": extract_products_sold(laptop),
            }


def scrape_all_pages(url=START_URL):
    """
    Scrape all paginated search results starting from the given URL.

    Parameters
    ----------
    url : str, optional
        Initial search results URL. Defaults to START_URL.

    Returns
    -------
    list[dict]
        List of dictionaries containing laptop data for all pages.
    """
    all_rows = []

    current_url = url

    while current_url:

        print(f"Scraping page: {current_url}")

        soup = make_request(current_url)

        if not soup:

            break

        laptops = soup.find_all(role="listitem")

        for laptop in laptops:

            row = extract_laptop_data(laptop)

            if row:

                all_rows.append(row)

        next_url = get_next_page_url(soup)

        if not next_url:
            break

        current_url = next_url

    return all_rows
