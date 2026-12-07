"""Extract text from Apple 10-K PDF."""
import pdfplumber

pdf_path = "data/sec_filings_in_pdf/aapl-20260328.pdf"

with pdfplumber.open(pdf_path) as pdf:
    print(f"Total pages: {len(pdf.pages)}")
    
    # Extract text from first 20 pages (usually contains financial statements)
    full_text = []
    for i, page in enumerate(pdf.pages[:30]):
        text = page.extract_text()
        if text:
            full_text.append(f"--- PAGE {i+1} ---\n{text}")
    
    result = "\n\n".join(full_text)
    print(result[:10000])  # Print first 10000 chars
    
    # Save full text to file
    with open("data/sec_filings_in_pdf/apple_10k_extracted.txt", "w", encoding="utf-8") as f:
        f.write(result)
    print(f"\n\nFull text saved to data/sec_filings_in_pdf/apple_10k_extracted.txt ({len(result)} chars)")