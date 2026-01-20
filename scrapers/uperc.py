import re
from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class UPERCScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://www.uperc.org/WhatNew.aspx")
        print(f"Scraping {url}...")
        data = []
        try:
            response = self.session.get(url, verify=False, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            table = soup.find('table', {'id': 'ctl00_ContentPlaceHolder1_grdWhatsNew'})
            
            if not table:
                print(f"Table not found on {url}")
                return data

            rows = table.find_all('tr')
            for row in rows:
                link_tag = row.find('a', {'class': 'aaa'})
                if link_tag:
                    title = clean_text(link_tag.text)
                    href = link_tag.get('href')
                    if href:
                         # Handle relative URLs
                        if not href.startswith('http'):
                            full_link = f"https://www.uperc.org/{href}"
                        else:
                            full_link = href
                    else:
                        continue

                    # Extract date
                    date_match = re.search(r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', title)
                    date = date_match.group(1) if date_match else "N/A"

                    data.append({
                        'Date': date,
                        'Title': title,
                        'Link': full_link,
                        'Source': 'UPERC'
                    })
        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return data
