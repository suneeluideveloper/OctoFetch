import os
import sys
from dotenv import load_dotenv

# Mocking pypdf to avoid needing a real PDF file for this test
import unittest.mock as mock

# Load env vars
load_dotenv()

# Import after mocking if we were mocking modules, but here we mock the function in utils
# However, we need to import utils first to patch it.
import scrapers.utils as utils

# Dummy text simulating a legal notice
DUMMY_PDF_TEXT = """
PUBLIC NOTICE
Reference No: 123/2023
Subject: Modification of Tariff Rates for FY 2025-26

In accordance with Section 62 of the Electricity Act, 2003, the Commission hereby notifies all stakeholders that a public hearing regarding the proposed tariff listed in Petition No. 456 will be held on January 25th, 2025.
Objections or suggestions may be filed within 15 days of this notice.
The proposed hike is 5% for commercial consumers and 0% for domestic consumers.
By Order of the Commission.
Secretary.
"""

def mock_extract_text(pdf_path):
    print(f"[Mock] Extracting text from {pdf_path}")
    return DUMMY_PDF_TEXT

# Patch the extract function
utils.extract_text_from_pdf = mock_extract_text

# Dummy item
item = {
    "Source": "Test Source (Summary)",
    "Date": "2025-01-14",
    "Title": "Tariff Revision Notice",
    "Link": "http://example.com/notice.pdf",
    "LocalPDF": "dataset/dummy_notice.pdf" # Path doesn't matter since we mock extraction
}

# Test Summarization Logic directly
print("\n[Test] Running summarize_text with dummy data...")
try:
    summary = utils.summarize_text(DUMMY_PDF_TEXT)
    print("\n--- Generated Summary ---")
    print(summary)
    print("-------------------------\n")
except Exception as e:
    print(f"Summarization failed: {e}")

print("Testing send_single_email with PDF summary...")
recipient = os.environ.get('SMTP_USER', 'suneel.uideveloper@gmail.com')

try:
    utils.send_single_email(item, recipient)
    print("\nTest completed successfully.")
except Exception as e:
    print(f"\nTest failed: {e}")
