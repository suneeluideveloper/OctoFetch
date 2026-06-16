import os
import sys
from dotenv import load_dotenv
from scrapers.utils import send_single_email

# Fix Windows console encoding
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Load env vars
load_dotenv()

PDF_PATH = r"C:\Users\Kuhu\Downloads\78-MP-2023 14..01.2026.pdf"
RECIPIENT_EMAIL = "suneel.mishra04@gmail.com"

print("=" * 70)
print("VERIFYING PURE-PYTHON SUMMARY REPORT EMAIL TRANSMISSION")
print("=" * 70)

if not os.path.exists(PDF_PATH):
    print(f"ERROR: PDF not found at {PDF_PATH}")
    sys.exit(1)

# Real item matching the sample CERC PDF
item = {
    "Source": "CERC",
    "Date": "14.01.2026",
    "Title": "Order in Petition No. 78/MP/2023 - Change in Law (GST Rate Revision)",
    "Link": "https://cercind.gov.in/orders/78-MP-2023.pdf",
    "LocalPDF": PDF_PATH
}

print(f"Sending real parsed summary email to: {RECIPIENT_EMAIL}...")
send_single_email(item, RECIPIENT_EMAIL)
print("\n" + "=" * 70)
print("VERIFICATION RUN COMPLETE")
print("=" * 70)
