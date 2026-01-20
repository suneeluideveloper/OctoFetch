from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class GridIndiaScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://grid-india.in/tenders/open-tender/")
        print(f"Scraping {url}...")
        print("WARNING: Grid-India uses a React-based application. Scraping via simple requests returns no data. Please use a browser-based scraper or visit the site manually.")
        data = []
        try:
            response = self.session.get(url, verify=False, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for tables or lists
            tables = soup.find_all('table')
            found_data = False
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    if row.find('th'): continue # Header

                    link_tag = row.find('a')
                    if not link_tag: continue

                    title = clean_text(link_tag.text)
                    link = link_tag.get('href')
                    
                    # Try to find date
                    date_str = "N/A"
                    cols = row.find_all('td')
                    if cols and len(cols) > 1:
                         # Assume date might be in first or last col
                         date_str = clean_text(cols[0].text)

                    if link:
                        if not link.startswith('http'):
                            link = "https://grid-india.in" + link
                        
                        data.append({
                            'Date': date_str,
                            'Title': title,
                            'Link': link,
                            'Source': self.site_config.get('name', 'Grid-India')
                        })
                        found_data = True
            
            if not found_data:
                # Retry with list items if no table data found
                items = soup.find_all('li')
                for item in items:
                    a = item.find('a')
                    if a and 'tender' in (a.get('href') or '').lower():
                        data.append({
                            'Date': 'N/A',
                            'Title': clean_text(a.text),
                            'Link': a.get('href'),
                            'Source': self.site_config.get('name', 'Grid-India')
                        })

        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return data
