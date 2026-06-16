import re
from bs4 import BeautifulSoup
from .base import BaseScraper
from .utils import clean_text

class CERCScraper(BaseScraper):
    def fetch_data(self):
        url = self.site_config.get('url', "https://cercind.gov.in/public-notice.html")
        category = self.name # Configured name, e.g., "CERC Public Notices"
        
        print(f"Scraping {category} ({url})...")
        data = []
        
        try:
            response = self.session.get(url, verify=False, timeout=5)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            rows = soup.find_all('tr')
            found_in_rows = False
            
            # Specific logic for Recent Orders (6-column table layout)
            if "order" in category.lower():
                for row in rows:
                    cols = row.find_all('td')
                    if len(cols) >= 4:
                        # Extract link from subject column (usually index 2)
                        link_tag = cols[2].find('a')
                        if link_tag and link_tag.get('href'):
                            href = link_tag.get('href')
                            subject_text = clean_text(link_tag.text)
                            petition_no = clean_text(cols[1].text)
                            
                            # Clean up title: combine petition number and subject
                            title = f"Petition No. {petition_no} - {subject_text}" if petition_no else subject_text
                            
                            # Date of order is in Column 4 (index 3)
                            date_str = clean_text(cols[3].text)
                            
                            if not href.lower().endswith('.pdf') and 'order' not in title.lower():
                                continue
                                
                            if not href.startswith('http'):
                                href = "https://cercind.gov.in/" + href.lstrip('/')
                                
                            data.append({
                                'Date': date_str,
                                'Title': title[:200],
                                'Link': href,
                                'Source': category
                            })
                            found_in_rows = True
            
            # Table row parsing logic for Draft Regulations, MoP Rules, etc.
            if not found_in_rows and rows:
                for row in rows:
                    cols = row.find_all('td')
                    if len(cols) < 2:
                        continue
                        
                    first_col_text = clean_text(cols[0].text)
                    # Skip header rows or banner rows
                    if not first_col_text or first_col_text.lower() in ['sl.no.', 's.no', 'sl.no', 'sr. no.'] or (len(cols) == 2 and cols[0].get('colspan')):
                        continue
                        
                    links = row.find_all('a')
                    if not links:
                        continue
                        
                    # Target column is usually index 1
                    target_col = cols[1] if len(cols) > 1 else cols[0]
                    
                    # Decompose link tags from a copy of the target column to extract main title
                    td_copy = BeautifulSoup(str(target_col), 'html.parser')
                    for a in td_copy.find_all('a'):
                        a.decompose()
                    main_title = clean_text(td_copy.text)
                    # Clean up any leading index numbers
                    main_title = re.sub(r'^\d+\.?\s*', '', main_title)
                    
                    # Look for date in the row
                    row_date = "N/A"
                    if len(cols) >= 4:
                        # MoP Rules has Gazette Date in column 4 (index 3)
                        date_cand = clean_text(cols[3].text)
                        if date_cand and len(date_cand) >= 6:
                            row_date = date_cand
                            
                    if row_date == "N/A":
                        # Search entire row text for date pattern (e.g. 30.12.2025 or 29.12.2025)
                        all_row_text = clean_text(row.text)
                        date_match = re.search(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})', all_row_text)
                        if date_match:
                            row_date = date_match.group(1)
                        else:
                            date_match_2 = re.search(r'(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+,?\s+\d{4})', all_row_text)
                            if date_match_2:
                                row_date = date_match_2.group(1)
                                
                    for link in links:
                        href = link.get('href')
                        if not href:
                            continue
                            
                        # Clean/Normalize href
                        clean_href = href.split('?')[0].split('#')[0].strip()
                        if not clean_href or href.startswith('#') or href.startswith('javascript:'):
                            continue
                            
                        # Ignore main index/listing pages to prevent downloading HTML as PDF
                        listing_pages = [
                            'draft_reg.html', 'current_reg.html', 'public-notice.html', 
                            'annual_report.html', 'recent_orders.html', 'disc_paper.html', 
                            'work_paper.html', 'study_rep.html', 'mop_rules.html',
                            'index.html', 'contact.html', 'about.html', 'feedback.html',
                            'sitemap.html'
                        ]
                        if any(clean_href.lower().endswith(page) for page in listing_pages):
                            continue
                            
                        # Ensure the link points to a document/resource
                        allowed_exts = ['.pdf', '.docx', '.doc', '.xlsx', '.xls', '.htm', '.html']
                        if not any(clean_href.lower().endswith(ext) for ext in allowed_exts):
                            continue
                            
                        # Skip administrative links
                        link_text = clean_text(link.text)
                        if any(k in link_text.lower() for k in ['comments', 'presentation', 'submission']):
                            continue
                            
                        # Format the full title
                        if len(link_text) < 50 and main_title:
                            full_title = f"{main_title} - {link_text}"
                        else:
                            full_title = link_text or main_title
                            
                        full_title = clean_text(full_title)
                        
                        if not href.startswith('http'):
                            href = "https://cercind.gov.in/" + href.lstrip('/')
                            
                        data.append({
                            'Date': row_date,
                            'Title': full_title[:200],
                            'Link': href,
                            'Source': category
                        })
                        found_in_rows = True

            # Generic fallback for pages without clean table rows (lists of links)
            if not found_in_rows:
                links = soup.find_all('a')
                for link in links:
                    href = link.get('href')
                    if not href: continue
                    
                    # Clean/Normalize href
                    clean_href = href.split('?')[0].split('#')[0].strip()
                    if not clean_href or href.startswith('#') or href.startswith('javascript:'):
                        continue
                        
                    # Ignore main index/listing pages
                    listing_pages = [
                        'draft_reg.html', 'current_reg.html', 'public-notice.html', 
                        'annual_report.html', 'recent_orders.html', 'disc_paper.html', 
                        'work_paper.html', 'study_rep.html', 'mop_rules.html',
                        'index.html', 'contact.html', 'about.html', 'feedback.html',
                        'sitemap.html'
                    ]
                    if any(clean_href.lower().endswith(page) for page in listing_pages):
                        continue
                        
                    is_pdf = clean_href.lower().endswith('.pdf')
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

