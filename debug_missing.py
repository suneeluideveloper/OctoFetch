
import requests
import sys
import os
from bs4 import BeautifulSoup
import urllib3

# Add current dir to path to import scrapers
sys.path.append(os.getcwd())
from scrapers.utils import get_session

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def get_soup(url):
    try:
        print(f"Fetching {url}...")
        # Use the custom session
        session = get_session()
        response = session.get(url, verify=False, timeout=20)
        print(f"Status Code: {response.status_code}")
        return BeautifulSoup(response.content, 'html.parser')
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

def debug_grid_india():
    url = "https://grid-india.in/tenders/open-tender/"
    soup = get_soup(url)
    if not soup: return

    print("\n--- Grid-India Debug ---")
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables.")
    
    if tables:
        rows = tables[0].find_all('tr')
        print(f"Table 1 has {len(rows)} rows.")
        for i, row in enumerate(rows[:3]):
            print(f"Row {i}: {row.get_text(strip=True)[:100]}")
    
    # Check for list items if tables failed in main logic
    lis = soup.find_all('li')
    tender_lis = [li for li in lis if 'tender' in (li.find('a')['href'] if li.find('a') else '').lower()]
    print(f"Found {len(tender_lis)} list items with 'tender' link.")

def debug_nrldc():
    url = "https://nrldc.in/tender"
    soup = get_soup(url)
    if not soup: return

    print("\n--- NRLDC Debug ---")
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables.")
    
    links = soup.find_all('a')
    pdf_links = [a['href'] for a in links if a.get('href') and '.pdf' in a.get('href')]
    print(f"Found {len(pdf_links)} PDF links directly.")
    
    # Print first few links to see structure
    for a in links[:5]:
        print(f"Link: {a.get_text(strip=True)} -> {a.get('href')}")

if __name__ == "__main__":
    debug_grid_india()
    debug_nrldc()
