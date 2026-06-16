"""
End-to-end test: Extract text from the sample CERC PDF, summarize via Gemini,
and save the output (both JSON and HTML email) for verification.
"""
import os
import sys
import json

# Fix Windows console encoding for Hindi/Unicode text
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

print("=" * 70)
print("REGULATORY SUMMARY REPORT - END-TO-END TEST")
print("=" * 70)

# Step 1: Check prerequisites
print(f"\n1. PDF exists: {os.path.exists(PDF_PATH)}")
if not os.path.exists(PDF_PATH):
    print(f"   ERROR: PDF not found at {PDF_PATH}")
    sys.exit(1)

# Step 2: Extract full text
print("\n3. Extracting text from PDF (all pages)...")
doc_text = extract_text_from_document(PDF_PATH)
print(f"   Extracted {len(doc_text)} characters from PDF")

# Step 3: Summarize with Gemini
print("\n4. Sending to Gemini for structured summarization...")
print("   (This may take 15-30 seconds for a full 31-page document)")
raw_result = summarize_text(doc_text)

if not raw_result:
    print("   ERROR: Gemini returned None")
    sys.exit(1)

print(f"   Got response: {len(raw_result)} chars")

# Step 4: Parse the response
print("\n5. Parsing JSON response...")
summary = parse_summary_text(raw_result)

# Pretty print the parsed summary
print("\n" + "=" * 70)
print("PARSED SUMMARY REPORT")
print("=" * 70)
for key, value in summary.items():
    if isinstance(value, list):
        print(f"\n{key}:")
        for i, item in enumerate(value, 1):
            print(f"  {i}. {item}")
    else:
        print(f"\n{key}: {value}")

# Save raw JSON to file for inspection
output_dir = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(output_dir, exist_ok=True)

json_output_path = os.path.join(output_dir, 'test_summary_output.json')
with open(json_output_path, 'w', encoding='utf-8') as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
print(f"\n6. Raw JSON saved to: {json_output_path}")

# Step 5: Test email generation (save to file, don't actually send)
print("\n7. Testing email template rendering...")

# Create a mock item matching the scraper output format
test_item = {
    "Source": "CERC",
    "Date": "14.01.2026",
    "Title": "Order in Petition No. 78/MP/2023 - Change in Law (GST)",
    "Link": "https://cercind.gov.in/orders/78-MP-2023.pdf",
    "LocalPDF": PDF_PATH
}

# Temporarily unset SMTP to force file output
original_smtp = os.environ.get('SMTP_HOST')
os.environ.pop('SMTP_HOST', None)

send_single_email(test_item, "test@example.com")

# Restore
if original_smtp:
    os.environ['SMTP_HOST'] = original_smtp

print(f"\n   HTML email saved to: {os.path.join(output_dir, 'latest_email_alert.html')}")

print("\n" + "=" * 70)
print("TEST COMPLETE - Check the output files:")
print(f"  1. JSON: {json_output_path}")
print(f"  2. HTML: {os.path.join(output_dir, 'latest_email_alert.html')}")
print("=" * 70)
