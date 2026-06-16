import pypdf
import sys

pdf_path = r'C:\Users\Kuhu\Downloads\78-MP-2023  14..01.2026.pdf'
reader = pypdf.PdfReader(pdf_path)

output_file = r'd:\First Work\scraper_bot\pdf_preview_output.txt'
with open(output_file, 'w', encoding='utf-8') as out:
    out.write(f"Total pages: {len(reader.pages)}\n")
    
    for i, page in enumerate(reader.pages[:15]):
        text = page.extract_text()
        out.write(f"\n{'='*80}\n")
        out.write(f"--- Page {i+1} ---\n")
        out.write(f"{'='*80}\n")
        out.write((text[:3000] if text else "[No text extracted]") + "\n")

print(f"Output written to {output_file}")
