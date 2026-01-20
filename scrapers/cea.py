from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class CEAScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://cea.nic.in/tenders/?lang=en")
        print(f"Scraping {url}...")
        data = []
        try:
            response = self.session.get(url, verify=False, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # The table is inside a div with class box-container
            container = soup.find('div', {'class': 'box-container'})
            if not container:
                 # Fallback search if container class changed
                 container = soup
            
            table = container.find('table', {'class': 'table'})
            if not table:
                print(f"Table not found on {url}")
                return data

            rows = table.find_all('tr')
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) < 6: # Ensure enough columns
                    continue
                
                try:
                    # Date is in index 1 ("Uploaded On")
                    date = clean_text(cols[1].text)
                    
                    # Title is in index 3, but sometimes in index 2 ("Number")
                    title = clean_text(cols[3].text)
                    if not title:
                        title = clean_text(cols[2].text)
                    
                    # Link is in index 5 ("Download | View ...")
                    # There might be multiple links, we usually want the first 'Download' one
                    links = cols[5].find_all('a')
                    full_link = "N/A"
                    for link in links:
                        href = link.get('href')
                        if href:
                             # Some might be javascript:void(0) or similar
                            if 'javascript' in href:
                                continue
                            full_link = href
                            break # Take the first valid link
                    
                    if title and title != "N/A" and full_link != "N/A":
                         data.append({
                            'Date': date,
                            'Title': title,
                            'Link': full_link,
                            'Source': self.site_config.get('name', 'CEA')
                        })

                except Exception as row_e:
                    print(f"Error parsing row in CEA: {row_e}")
                    continue

        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return data
