from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class DERCScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://www.derc.gov.in/notices/public-notice")
        print(f"Scraping {url}...")
        data = []
        try:
            response = self.session.get(url, verify=False, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Select the specific view table
            table = soup.select_one('table.views-table')
            if not table:
                print(f"Table not found on {url}")
                return data

            rows = table.select('tbody tr')
            for row in rows:
                try:
                    # Date
                    date_elem = row.select_one('td.views-field-field-date span.date-display-single')
                    date = clean_text(date_elem.text) if date_elem else "N/A"
                    
                    # Title
                    title_elem = row.select_one('td.views-field-title')
                    title = clean_text(title_elem.text) if title_elem else "N/A"
                    
                    # Link
                    link_elem = row.select_one('td.views-field-field-upload-attachement a')
                    if link_elem and link_elem.get('href'):
                        href = link_elem.get('href')
                         # Handle relative URLs (typically Drupal sites use relative paths)
                        if not href.startswith('http'):
                             # Assuming base URL is domain root, check if it starts with /
                             if href.startswith('/'):
                                 full_link = f"https://www.derc.gov.in{href}"
                             else:
                                 full_link = f"https://www.derc.gov.in/{href}"
                        else:
                            full_link = href
                    else:
                        full_link = "N/A"

                    # Only add if we have a title or link to avoid empty rows
                    if title != "N/A" or full_link != "N/A":
                        data.append({
                            'Date': date,
                            'Title': title,
                            'Link': full_link,
                            'Source': self.site_config.get('name', 'DERC')
                        })
                except Exception as row_e:
                    print(f"Error parsing row in DERC: {row_e}")
                    continue

        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return data
