from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class NRLDCScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://nrldc.in/tender")
        print(f"Scraping {url}...")
        data = []
        try:
            response = self.session.get(url, verify=False, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Assuming standard table or list structure.
            # We'll look for tables first.
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                # skip header
                for row in rows[1:]:
                    cols = row.find_all('td')
                    if not cols:
                        continue
                    
                    # Heuristic to find link and title
                    # Usually Title is in 2nd col, Date in last or first
                    # We will grab all text and link
                    
                    link_tag = row.find('a')
                    if not link_tag:
                        continue
                        
                    link = link_tag.get('href')
                    title = clean_text(link_tag.text)
                    if not title:
                         title = clean_text(row.text) # Fallback to row text
                    
                    # Try to find date in columns
                    date_str = "N/A"
                    for col in cols:
                        txt = clean_text(col.text)
                        # primitive date check
                        if any(x in txt for x in ['2023', '2024', '2025', '/']): 
                             date_str = txt
                             break
                    
                    if link and not link.startswith('http'):
                        link = "https://nrldc.in" + link

                    if title:
                        data.append({
                            'Date': date_str,
                            'Title': title,
                            'Link': link,
                            'Source': self.site_config.get('name', 'NRLDC')
                        })

        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return data
