"""
Diagnostic test to check PDF extraction and Gemini API
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from scrapers.utils import extract_text_from_pdf, summarize_text, parse_summary_text

# Find a sample PDF
PDF_DIR = os.path.join(os.path.dirname(__file__), 'data', 'pdf attached')

print("=" * 60)
print("PDF SUMMARY DIAGNOSTIC TEST")
print("=" * 60)

# Check Gemini API key
api_key = os.environ.get('GEMINI_API_KEY')
print(f"\n1. GEMINI_API_KEY present: {bool(api_key)}")
if api_key:
    print(f"   Key starts with: {api_key[:10]}...")

# Find a PDF to test
print(f"\n2. Looking for PDFs in: {PDF_DIR}")
if os.path.exists(PDF_DIR):
    pdfs = [f for f in os.listdir(PDF_DIR) if f.endswith('.pdf')]
    print(f"   Found {len(pdfs)} PDFs")
    
    if pdfs:
        test_pdf = os.path.join(PDF_DIR, pdfs[0])
        print(f"\n3. Testing PDF: {pdfs[0]}")
        
        # Test extraction
        print("\n4. Extracting text from PDF...")
        text = extract_text_from_pdf(test_pdf)
        
        if text:
            print(f"   SUCCESS: Extracted {len(text)} characters")
            print(f"   First 200 chars: {text[:200]}...")
        else:
            print("   FAILED: No text extracted")
            sys.exit(1)
        
        # Test Gemini API
        print("\n5. Testing Gemini API summarization...")
        result = summarize_text(text)
        
        if result:
            print(f"   SUCCESS: Got response ({len(result)} chars)")
            print(f"   Raw response: {result[:500]}...")
            
            # Test parsing
            print("\n6. Parsing response...")
            parsed = parse_summary_text(result)
            print(f"   Context: {parsed.get('context', 'N/A')}")
            print(f"   Key Relaxations: {parsed.get('key_relaxations', [])}")
            print(f"   Applicable Entities: {parsed.get('applicable_entities', 'N/A')}")
        else:
            print("   FAILED: Gemini API returned None (quota exceeded or error)")
            print("   Check the console output above for error details")
    else:
        print("   No PDFs found to test")
else:
    print(f"   Directory not found: {PDF_DIR}")

print("\n" + "=" * 60)
print("DIAGNOSTIC COMPLETE")
print("=" * 60)
