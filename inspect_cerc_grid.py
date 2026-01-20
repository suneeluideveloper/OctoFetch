
import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def check_url(url, name):
    print(f"\n--- Checking {name}: {url} ---")
    try:
        response = requests.get(url, verify=False, timeout=10, headers={
            'User-Agent': 'Mozilla/5.0'
        })
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            # Check for tables or links
            rows = soup.find_all('tr')
            links = soup.find_all('a')
            print(f"Structure: {len(rows)} rows, {len(links)} links.")
            
            # Sample content
            if rows:
                print(f"Sample Row: {rows[min(5, len(rows)-1)].get_text(strip=True)[:100]}")
    except Exception as e:
        print(f"Error: {e}")

urls = {
    "grid-india": "https://grid-india.in/en/announcements/notices",
    "cercind Draft": "https://cercind.gov.in/Draft_reg.html",
    "cercind Disc": "https://cercind.gov.in/Disc_Paper.html",
    "cercind Work": "https://cercind.gov.in/Work_Paper.html",
    "cercind Study": "https://cercind.gov.in/Study_Rep.html",
    "cercind MoP": "https://cercind.gov.in/MoP_Rules.html",
    "cercind Current": "https://cercind.gov.in/Current_reg.html", 
    "cercind Annual": "https://cercind.gov.in/annual_report.html",
    "cercind recent": "https://cercind.gov.in/recent_orders.html"
}

if __name__ == "__main__":
    for name, url in urls.items():
        check_url(url, name)
