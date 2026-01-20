import os
from dotenv import load_dotenv
from scrapers.utils import send_single_email

# Load env vars
load_dotenv()

# Dummy item
item = {
    "Source": "Test Source",
    "Date": "2023-10-27",
    "Title": "Test Notification Title",
    "Link": "http://example.com/test_doc.pdf",
    "LocalPDF": "path/to/test_doc.pdf"
}

print("Testing send_single_email with dummy item...")
recipient = os.environ.get('SMTP_USER', 'suneel.uideveloper@gmail.com')
send_single_email(item, recipient)
print("Test complete.")
