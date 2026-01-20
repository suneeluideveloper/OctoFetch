from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class PowerMinScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://powermin.gov.in/en")
        print(f"Scraping {url}...")
        data = []
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            response = self.session.get(url, headers=headers, verify=False, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try multiple selectors
            announcement_block = soup.find('div', {'class': 'view-announcement'})
            if not announcement_block:
                announcement_block = soup.find('div', {'class': 'region-current-notices'})
            
            if not announcement_block:
                 # Fallback: find any tab-pane active
                announcement_block = soup.find('div', {'id': 'tab1'})

            if not announcement_block:
                print("Announcement block not found on PowerMin")
                # Debug: print logic of page
                # print(soup.prettify()[:1000]) 
                return data

            items = announcement_block.find_all('li')
            for item in items:
                try:
                    # Date: <div class="date">Nov<span>28</span></div>
                    date_div = item.find('div', {'class': 'date'})
                    date_str = "N/A"
                    if date_div:
                        month = date_div.text.replace(date_div.find('span').text if date_div.find('span') else '', '').strip()
                        day = date_div.find('span').text.strip() if date_div.find('span') else ''
                        # Basic construction, might miss year but good enough for now, or use current year
                        # Or checking if year is in title
                        date_str = f"{day} {month}"

                    # Description/Link: <div class="des"><span class="col-md-10"><a href="...">...</a></span></div>
                    des_div = item.find('div', {'class': 'des'})
                    if not des_div:
                        continue
                        
                    link_tag = des_div.find('a')
                    if not link_tag:
                        continue

                    title = clean_text(link_tag.text)
                    link = link_tag.get('href')
                    
                    if link and not link.startswith('http'):
                         link = "https://powermin.gov.in" + link

                    if title:
                        data.append({
                            'Date': date_str,
                            'Title': title,
                            'Link': link,
                            'Source': self.site_config.get('name', 'PowerMin')
                        })
                except Exception as item_e:
                    print(f"Error parsing item in PowerMin: {item_e}")
                    continue

        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return data
