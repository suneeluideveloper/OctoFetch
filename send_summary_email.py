"""
Send the summary report for the CERC PDF to the configured email address.
Extracts text, generates AI summary, and sends the formatted email.
"""
import os
import sys

# Fix Windows console encoding
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from scrapers.utils import (
    extract_text_from_document,
    summarize_text,
    parse_summary_text,
    send_single_email
)

# Path to the sample CERC PDF
PDF_PATH = r"C:\Users\Kuhu\Downloads\78-MP-2023 14..01.2026.pdf"
RECIPIENT_EMAIL = "suneel.mishra04@gmail.com"

print("=" * 70)
print("SENDING REGULATORY SUMMARY REPORT VIA EMAIL")
print("=" * 70)

# Verify SMTP is configured
smtp_host = os.environ.get('SMTP_HOST')
smtp_user = os.environ.get('SMTP_USER')
smtp_pass = os.environ.get('SMTP_PASS')
api_key = os.environ.get('GEMINI_API_KEY')

print(f"\nSMTP configured: {bool(smtp_host and smtp_user and smtp_pass)}")
print(f"Gemini API key present: {bool(api_key)}")
print(f"Recipient: {RECIPIENT_EMAIL}")
print(f"PDF: {PDF_PATH}")

if not os.path.exists(PDF_PATH):
    print(f"ERROR: PDF not found at {PDF_PATH}")
    sys.exit(1)

# Step 1: Extract full text
print("\n1. Extracting text from PDF (all pages)...")
doc_text = extract_text_from_document(PDF_PATH)
print(f"   Extracted {len(doc_text)} characters")

# Step 2: Generate AI summary
print("\n2. Generating AI summary via Gemini (with retry for rate limits)...")
raw_summary = summarize_text(doc_text)

if raw_summary:
    print(f"   SUCCESS: Got {len(raw_summary)} chars from Gemini")
    summary = parse_summary_text(raw_summary)
    print(f"   Subject: {summary.get('subject_line')}")
    print(f"   Body: {summary.get('regulatory_body')}")
    print(f"   Type: {summary.get('document_type')}")
else:
    print("   WARNING: Gemini API unavailable. Email will be sent with fallback content.")

# Step 3: Send the email
print(f"\n3. Sending email to {RECIPIENT_EMAIL}...")

item = {
    "Source": "CERC",
    "Date": "14.01.2026",
    "Title": "Order in Petition No. 78/MP/2023 - Change in Law (GST Rate Revision)",
    "Link": "https://cercind.gov.in/orders/78-MP-2023.pdf",
    "LocalPDF": PDF_PATH
}

send_single_email(item, RECIPIENT_EMAIL)

print("\n" + "=" * 70)
print("DONE")
print("=" * 70)
