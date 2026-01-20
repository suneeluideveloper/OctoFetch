import os
import urllib3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from scrapers.utils import get_session, send_email, download_pdf, send_single_email, parse_date
from scrapers.storage import load_history, save_data
from scrapers.uperc import UPERCScraper
from scrapers.derc import DERCScraper
from scrapers.cea import CEAScraper
from scrapers.powermin import PowerMinScraper
from scrapers.nrldc import NRLDCScraper
from scrapers.grid_india import GridIndiaScraper
from scrapers.cercind import CERCScraper
from datetime import datetime, timedelta

# Load environment variables from .env file
load_dotenv()

# Suppress InsecureRequestWarning as we are using verify=False
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
PDF_DIR = os.path.join(DATA_DIR, 'pdf attached')
OUTPUT_FILE = os.path.join(DATA_DIR, 'consolidated_data.xlsx')
RECIPIENT_EMAIL = "suneel.mishra04@gmail.com"

from threading import Lock

# Global lock for file operations
history_lock = Lock()

def process_scraper(scraper, session):
    """
    Runs a single scraper: fetches data, dedupes, downloads PDFs (in parallel), and returns new items.
    Returns: (sheet_name, new_items)
    """
    scraper_name = scraper.__class__.__name__
    sheet_name = scraper_name.replace('Scraper', '')
    new_items_for_scraper = []

    try:
        start_time = time.time()
        print(f"Running {scraper_name}...")
        
        # Load history for this specific sheet (Serialized to prevent file contention)
        with history_lock:
             existing_links = load_history(OUTPUT_FILE, sheet_name)
        
        # Fetch Data
        items = scraper.fetch_data()
        
        # Filter new items
        cutoff_date = datetime.now() - timedelta(days=15)
        candidates = []
        
        for item in items:
            link = item.get('Link')
            if link:
                clean_link = str(link).strip()
                if clean_link not in existing_links:
                    # Check Date
                    item_date_str = item.get('Date')
                    item_date = parse_date(item_date_str)
                    
                    if item_date:
                        if item_date < cutoff_date:
                            # Skip old items
                            print(f"[{sheet_name}] Skipping old item: {item.get('Title')} ({item_date_str})")
                            continue
                    
                    candidates.append(item)
                    existing_links.add(clean_link) # Temporary add to prevent dupes in same run

        if not candidates:
            print(f"[{sheet_name}] No new items found. (Took {time.time() - start_time:.2f}s)")
            return sheet_name, []

        print(f"[{sheet_name}] Found {len(candidates)} new items. Starting PDF downloads...")

        # Function to handle single PDF download
        def process_attachment(item):
            link = item.get('Link')
            title = item.get('Title', 'Doc')
            # Create a filename prefix: Source_Date_TitleSnippet
            date_str = item.get('Date', 'NoDate').replace('/', '-').replace('\\', '-')
            # specific fix for characters invalid in filenames
            safe_title = "".join([c for c in title if c.isalnum() or c in (' ')]).strip()[:50]
            file_prefix = f"{sheet_name}_{date_str}_{safe_title}"
            
            pdf_path = download_pdf(session, link, PDF_DIR, file_prefix)
            if pdf_path:
                item['LocalPDF'] = pdf_path
            return item

        # Download PDFs in parallel for these new items
        # Using 5 workers per scraper for downloads
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_item = {executor.submit(process_attachment, item): item for item in candidates}
            for future in as_completed(future_to_item):
                processed_item = future.result()
                new_items_for_scraper.append(processed_item)

        print(f"[{sheet_name}] Finished processing {len(new_items_for_scraper)} items. (Took {time.time() - start_time:.2f}s)")
        return sheet_name, new_items_for_scraper

    except Exception as e:
        print(f"Error executing {scraper_name}: {e}")
        return sheet_name, []

class ScraperRunner:
    def __init__(self):
        self.is_running = False
        self.last_run_time = None
        self.latest_results = []
        self.progress = 0

    def run(self, site_id=None):
        if self.is_running:
            return "Already running"
        
        self.is_running = True
        self.progress = 0
        self.latest_results = []
        
        try:
            if not os.path.exists(DATA_DIR):
                os.makedirs(DATA_DIR)

            session = get_session()
            
            # Load sites from configuration
            import json
            sites = []
            if os.path.exists(os.path.join(os.path.dirname(__file__), 'sites.json')):
                with open(os.path.join(os.path.dirname(__file__), 'sites.json'), 'r') as f:
                    sites = json.load(f)
            
            # Filter to single site if site_id is provided
            if site_id:
                sites = [s for s in sites if s.get('id') == site_id]
                if sites:
                    print(f"Running scraper for single site: {sites[0].get('name')}")
                else:
                    print(f"Site with id {site_id} not found")
                    self.progress = 100
                    self.is_running = False
                    return []
            
            scrapers = []
            
            # Helper to get scraper class by type
            scraper_mapping = {
                "CEA": CEAScraper,
                "UPERC": UPERCScraper,
                "DERC": DERCScraper,
                "NRLDC": NRLDCScraper,
                "PowerMin": PowerMinScraper,
                "GridIndia": GridIndiaScraper,
                "CERC": CERCScraper
            }

            for site in sites:
                scraper_class = scraper_mapping.get(site.get("type"))
                if scraper_class:
                    # Pass the site config to the scraper
                    # We might need to ensure scraper classes can accept config
                    # For now, we will update the classes to accept 'site_config' in init or just pass it here if we change __init__
                    # Let's assume we modify __init__ to accept kwargs or a specific config object.
                    # Or simpler: we just set the attribute after instantiation if we don't want to change signature too much yet,
                    # but cleaner to pass it in constructor.
                    
                    # I will refactor BaseScraper to accept config.
                    scrapers.append(scraper_class(session, site_config=site))

            new_items_total = []
            
            print("Starting scrapers execution...")
            start_total = time.time()
            self.last_run_time = time.strftime("%Y-%m-%d %H:%M:%S")

            results_to_save = {}
            total_scrapers = len(scrapers)

            if total_scrapers == 0:
                print("No scrapers to run.")
                self.progress = 100
                self.is_running = False
                return []

            with ThreadPoolExecutor(max_workers=10) as executor:
                future_to_scraper = {executor.submit(process_scraper, scraper, session): scraper for scraper in scrapers}
                
                completed = 0
                for future in as_completed(future_to_scraper):
                    try:
                        sheet_name, items = future.result()
                        if items:
                            if sheet_name not in results_to_save:
                                results_to_save[sheet_name] = []
                            results_to_save[sheet_name].extend(items)
                            new_items_total.extend(items)
                        
                        completed += 1
                        # Scraping accounts for 80% of progress
                        self.progress = int((completed / total_scrapers) * 80)
                        print(f"Progress: {self.progress}%", flush=True)

                    except Exception as exc:
                        print(f"Scraper execution failed: {exc}", flush=True)
                        completed += 1
                        self.progress = int((completed / total_scrapers) * 80)

            if results_to_save:
                print("Saving data to Excel...")
                for sheet_name, items in results_to_save.items():
                    try:
                        save_data(items, OUTPUT_FILE, sheet_name)
                    except Exception as e:
                        print(f"Failed to save data for {sheet_name}: {e}")

            elapsed = time.time() - start_total
            print(f"Total execution time: {elapsed:.2f}s")
            
            # Ensure we are at least at 80%
            self.progress = 80

            if new_items_total:
                print(f"Total new items found across all sites: {len(new_items_total)}")
                print("Sending email notifications...")
                
                # Send individual emails in parallel
                total_emails = len(new_items_total)
                print(f"Sending {total_emails} emails in parallel...")
                
                with ThreadPoolExecutor(max_workers=5) as email_executor:
                    # Create a future for each email
                    future_to_email = {
                        email_executor.submit(send_single_email, item, RECIPIENT_EMAIL): item 
                        for item in new_items_total
                    }
                    
                    completed_emails = 0
                    for future in as_completed(future_to_email):
                        item = future_to_email[future]
                        try:
                            future.result()
                        except Exception as e:
                            print(f"Failed to send email for {item.get('Title', 'Unknown')}: {e}")
                        
                        completed_emails += 1
                        # Emailing accounts for remaining 20% (80 -> 100)
                        additional_progress = int((completed_emails / total_emails) * 20)
                        self.progress = 80 + additional_progress
                        print(f"Progress: {self.progress}%", flush=True)

                self.latest_results = new_items_total
            else:
                print("No new items found across all sources.")
            
            self.progress = 100
            return new_items_total

        finally:
            self.is_running = False

runner = ScraperRunner()

def main():
    runner.run()

if __name__ == "__main__":
    main()
