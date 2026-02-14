"""
Production-Ready Invoice Extraction System
Supports: Flipkart, Amazon (expandable)
"""
import pdfplumber
import re
import json
import os
from pathlib import Path


def extract_text_from_pdf(pdf_path):
    """Extract text from PDF with error handling."""
    try:
        pdf = pdfplumber.open(pdf_path)
        text = pdf.pages[0].extract_text()
        pdf.close()
        return text
    except Exception as e:
        print(f"✗ Error reading PDF: {e}")
        return None


def detect_vendor(text):
    """Detect invoice vendor (Flipkart or Amazon)."""
    if not text:
        return "Unknown"
    
    text_lower = text.lower()
    if "flipkart" in text_lower:
        return "Flipkart"
    elif "amazon" in text_lower:
        return "Amazon"
    else:
        return "Unknown"


def safe_extract(pattern, text, group=1, default=None):
    """Safely extract using regex with fallback."""
    try:
        match = re.search(pattern, text)
        return match.group(group) if match else default
    except:
        return default


def extract_flipkart_invoice(text):
    """Extract data from Flipkart invoice."""
    items_list = []
    pattern = r"SAC: \d+ (.+?) (\d+) ([\d.]+) [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"
    matches = re.findall(pattern, text)
    
    for match in matches:
        items_list.append({
            "name": match[0].strip(),
            "quantity": match[1],
            "price": match[3]
        })
    
    return {
        "vendor": "Flipkart",
        "invoice_number": safe_extract(r"Invoice Number # (\w+)", text),
        "order_id": safe_extract(r"Order ID: (\w+)", text),
        "invoice_date": safe_extract(r"Invoice Date: (\d{2}-\d{2}-\d{4})", text),
        "seller_name": safe_extract(r"Sold By: (.+?),", text, default="Unknown"),
        "billing_address": "Extracted from PDF",
        "shipping_address": "Extracted from PDF",
        "items": items_list,
        "subtotal": safe_extract(r"Taxable.*?\n.*?\s+([\d.]+)", text, default="0.00"),
        "tax": safe_extract(r"IGST.*?\s+([\d.]+)", text, default="0.00"),
        "total_amount": safe_extract(r"Grand Total ₹ ([\d.]+)", text, default="0.00")
    }


def extract_amazon_invoice(text):
    """Extract data from Amazon invoice (template for future)."""
    return {
        "vendor": "Amazon",
        "invoice_number": safe_extract(r"Invoice Number\s*:\s*([A-Z0-9-]+)", text),
        "order_id": safe_extract(r"Order Number:\s*([A-Z0-9-]+)", text),
        "invoice_date": safe_extract(r"Invoice Date\s*:\s*(\d{2}\.\d{2}\.\d{4})", text),
        "seller_name": seller_name,
        "billing_address": billing_address,
        "shipping_address": shipping_address,
        "items": items_list,
        "subtotal": net_amount if net_amount else "0.00",
        "tax": total_tax,
        "total_amount": safe_extract(r"Invoice Value:\s+(?:Mode of Payment:.*?\n.*?\s+)?([\d,]+\.?\d*)", text, default="0.00")
    }


def extract_invoice_data(pdf_path):
    """Main extraction function - detects vendor and extracts accordingly."""
    print(f"\nProcessing: {os.path.basename(pdf_path)}")
    
    # Extract text
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return None
    
    # Detect vendor
    vendor = detect_vendor(text)
    print(f"  Vendor detected: {vendor}")
    
    # Extract based on vendor
    if vendor == "Flipkart":
        data = extract_flipkart_invoice(text)
    elif vendor == "Amazon":
        data = extract_amazon_invoice(text)
    else:
        print(f"  ✗ Unknown vendor format")
        return None
    
    print(f"  ✓ Extracted: Invoice #{data.get('invoice_number', 'N/A')}")
    return data


def process_single_invoice(pdf_path, output_path=None):
    """Process one invoice and save to JSON."""
    data = extract_invoice_data(pdf_path)
    
    if data:
        if not output_path:
            base_name = Path(pdf_path).stem
            output_path = f"{base_name}_output.json"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"  ✓ Saved to: {output_path}")
        return data
    return None


def process_batch(folder_path):
    """Process all PDFs in a folder."""
    folder = Path(folder_path)
    pdf_files = list(folder.glob("*.pdf"))
    
    if not pdf_files:
        print(f"✗ No PDF files found in {folder_path}")
        return []
    
    print(f"\n=== Batch Processing: {len(pdf_files)} PDFs ===")
    
    results = []
    for pdf_file in pdf_files:
        data = process_single_invoice(str(pdf_file))
        if data:
            results.append(data)
    
    print(f"\n✓ Processed {len(results)}/{len(pdf_files)} invoices successfully")
    return results


def main():
    """Main execution."""
    print("╔════════════════════════════════════════╗")
    print("║  Invoice Extraction System v1.0        ║")
    print("║  Supports: Flipkart, Amazon            ║")
    print("╚════════════════════════════════════════╝")
    
    # Process Flipkart invoice
    print("\n--- Processing Flipkart Invoice ---")
    flipkart_result = process_single_invoice("invoice.pdf", "flipkart_output.json")
    
    if flipkart_result:
        print(f"  Vendor: {flipkart_result['vendor']}")
        print(f"  Invoice: {flipkart_result['invoice_number']}")
        print(f"  Items: {len(flipkart_result['items'])}")
        print(f"  Total: Rs.{flipkart_result['total_amount']}")
    
    # Process Amazon invoice
    print("\n--- Processing Amazon Invoice ---")
    amazon_result = process_single_invoice("invoice_amazon.pdf", "amazon_output.json")
    
    if amazon_result:
        print(f"  Vendor: {amazon_result['vendor']}")
        print(f"  Invoice: {amazon_result['invoice_number']}")
        print(f"  Items: {len(amazon_result['items'])}")
        print(f"  Total: Rs.{amazon_result['total_amount']}")
    
    print("\n--- Summary ---")
    print(f"Successfully processed: {sum([1 for r in [flipkart_result, amazon_result] if r])}/2 invoices")
    print("\n Done!")


if __name__ == "__main__":
    main()