from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class CERCScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://cercind.gov.in/public-notice.html")
        category = self.name # Configured name, e.g., "CERC Public Notices"
        
        print(f"Scraping {category} ({url})...")
        data = []
        
        # for category, url in urls.items(): # Removed loop
        try:
            response = self.session.get(url, verify=False, timeout=5)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check for table rows first (more structured)
            rows = soup.find_all('tr')
            found_in_rows = False
            
            # Use a specific logic for Recent Orders which has a large table
            if "order" in category.lower():
                 for row in rows:
                    cols = row.find_all('td')
                    # Usually recent orders have Date, Petition No, Subject
                    if len(cols) >= 3:
                        # Try to find link in any col
                        link_tag = row.find('a')
                        if link_tag and link_tag.get('href'):
                            href = link_tag.get('href')
                            title = clean_text(row.text) # Use full row text for context
                            
                            # try extracting date from first col
                            date_str = clean_text(cols[0].text)
                            
                            if not href.lower().endswith('.pdf') and 'order' not in title.lower():
                                continue
                                
                            if not href.startswith('http'):
                                href = "https://cercind.gov.in/" + href.lstrip('/')
                                
                            data.append({
                                'Date': date_str,
                                'Title': title[:200], # Limit title length
                                'Link': href,
                                'Source': category
                            })
                            found_in_rows = True
            
            # Generic fallback for other pages (lists of links)
            if not found_in_rows:
                links = soup.find_all('a')
                for link in links:
                    href = link.get('href')
                    if not href: continue
                    
                    # Filter relevant links
                    is_pdf = href.lower().endswith('.pdf')
                    # For some pages, non-pdfs might be relevant pages, but start with PDFs
                    if is_pdf or 'public notice' in link.text.lower() or 'regulation' in link.text.lower():
                        title = clean_text(link.text)
                        if not title:
                            title = category
                        
                        if not href.startswith('http'):
                            href = "https://cercind.gov.in/" + href.lstrip('/')
                            
                        data.append({
                            'Date': 'N/A',
                            'Title': title,
                            'Link': href,
                            'Source': category
                        })
                        
        except Exception as e:
            print(f"Error scraping {category}: {e}")
        
        return data
