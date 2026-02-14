"""
Amazon Invoice Extraction System
Dedicated system for processing Amazon invoices only
"""
import pdfplumber
import re
import json


def extract_text_from_pdf(pdf_path):
    """Extract text from PDF."""
    try:
        pdf = pdfplumber.open(pdf_path)
        text = pdf.pages[0].extract_text()
        pdf.close()
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None


def safe_extract(pattern, text, default=None):
    """Safely extract using regex."""
    try:
        match = re.search(pattern, text)
        return match.group(1) if match else default
    except:
        return default


def extract_items(text):
    """Extract line items from Amazon invoice."""
    items_list = []
    
    # Amazon items can span multiple lines
    # Pattern: Look for lines with "|" separator which has prices
    # Example: "...Rose Pink) | ₹1,355.08 1 ₹1,355.08 9% CGST ₹121.96 ₹1,599.00"
    
    lines = text.split('\n')
    for i, line in enumerate(lines):
        # Find lines with pipe separator and rupee symbol (price lines)
        if '|' in line and '₹' in line:
            # Extract the line before the pipe (has item description)
            parts = line.split('|')
            
            # Get the description part (before |)
            desc_part = parts[0].strip()
            
            # Get the price part (after |)
            price_part = parts[1].strip() if len(parts) > 1 else ""
            
            # Look back 2-3 lines to get the full product name
            # (Amazon items start with serial number on earlier line)
            full_description = ""
            for j in range(max(0, i-3), i+1):
                prev_line = lines[j].strip()
                # Check if line starts with a number (serial number)
                if re.match(r'^\d+\s+\w', prev_line):
                    # Found the start, collect all lines until current
                    for k in range(j, i+1):
                        full_description += " " + lines[k].split('|')[0].strip()
                    break
            
            # Extract serial number and name
            serial_match = re.match(r'^(\d+)\s+(.+)', full_description.strip())
            if serial_match:
                product_name = serial_match.group(2).strip()
                
                # Extract quantity and final price
                qty_match = re.search(r'₹[\d,]+\.?\d*\s+(\d+)\s+', price_part)
                price_match = re.search(r'₹([\d,]+\.?\d*)\s*$', price_part)
                
                if qty_match and price_match:
                    items_list.append({
                        "name": product_name[:150],
                        "quantity": qty_match.group(1),
                        "price": price_match.group(1).replace(',', '')
                    })
    
    return items_list


def extract_amazon_invoice(pdf_path):
    """Extract all data from Amazon invoice."""
    print(f"\n=== Processing Amazon Invoice ===")
    print(f"File: {pdf_path}")
    
    # Extract text
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return None
    
    print("Text extracted successfully")
    
    # Extract seller name
    seller_match = re.search(r"Sold By :\s+Billing Address.*?\n(.+?)\n", text, re.DOTALL)
    seller_name = seller_match.group(1).strip() if seller_match else "Unknown"
    
    # Extract billing address (the customer address after "Billing Address :")
    billing_match = re.search(r"Billing Address :\s+(.+?)\s+(?:Shipping Address|State/UT Code)", text, re.DOTALL)
    billing_address = billing_match.group(1).strip() if billing_match else "Not found"
    
    # Extract shipping address
    shipping_match = re.search(r"Shipping Address :\s+(.+?)\s+(?:State/UT Code|Place of supply)", text, re.DOTALL)
    shipping_address = shipping_match.group(1).strip() if shipping_match else "Not found"
    
    # Extract tax (CGST + SGST)
    cgst = safe_extract(r"CGST\s+₹([\d,]+\.?\d*)", text, default="0.00")
    sgst = safe_extract(r"SGST\s+₹([\d,]+\.?\d*)", text, default="0.00")
    
    # Calculate total tax
    try:
        cgst_val = float(cgst.replace(',', '')) if cgst else 0.0
        sgst_val = float(sgst.replace(',', '')) if sgst else 0.0
        total_tax = cgst_val + sgst_val
    except:
        total_tax = 0.0
    
    # Extract amounts
    # Total amount - looking for the pattern after "Invoice Value:" or in "TOTAL:" line
    total_match = safe_extract(r"TOTAL:\s+₹[\d,]+\.?\d*₹([\d,]+\.?\d*)", text)
    if not total_match:
        # Try alternative pattern from Invoice Value line (may be on next line)
        total_match = safe_extract(r"Invoice Value:.*?\n.*?([\d,]+\.?\d*)\s+\w+\s*$", text, default="0.00")
    
    invoice_data = {
        "vendor": "Amazon",
        "invoice_number": safe_extract(r"Invoice Number\s*:\s*([A-Z0-9-]+)", text),
        "order_id": safe_extract(r"Order Number:\s*([A-Z0-9-]+)", text),
        "invoice_date": safe_extract(r"Invoice Date\s*:\s*(\d{2}\.\d{2}\.\d{4})", text),
        "seller_name": seller_name,
        "billing_address": billing_address,
        "shipping_address": shipping_address,
        "items": extract_items(text),
        "subtotal": safe_extract(r"₹([\d,]+\.?\d*)\s+\d+\s+₹([\d,]+\.?\d*)", text, default="0.00"),
        "tax": f"{total_tax:.2f}",
        "total_amount": total_match.replace(',', '') if total_match else "0.00"
    }
    
    return invoice_data


def save_to_json(data, output_file):
    """Save extracted data to JSON."""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Saved to: {output_file}")


def main():
    """Main execution for Amazon."""
    print("╔══════════════════════════════════╗")
    print("║  Amazon Invoice Extractor        ║")
    print("╚══════════════════════════════════╝")
    
    # Process Amazon invoice
    data = extract_amazon_invoice("../invoices/invoice_amazon.pdf")
    
    if data:
        # Display summary
        print("\n=== Extraction Summary ===")
        print(f"Vendor: {data['vendor']}")
        print(f"Invoice Number: {data['invoice_number']}")
        print(f"Order ID: {data['order_id']}")
        print(f"Date: {data['invoice_date']}")
        print(f"Seller: {data['seller_name']}")
        print(f"Items Found: {len(data['items'])}")
        
        # Show items
        for i, item in enumerate(data['items'], 1):
            print(f"  {i}. {item['name'][:50]}... - Qty: {item['quantity']} - Price: Rs.{item['price']}")
        
        print(f"\nSubtotal: Rs.{data['subtotal']}")
        print(f"Tax: Rs.{data['tax']}")
        print(f"Total: Rs.{data['total_amount']}")
        
        # Save to JSON
        print("\n=== Saving Output ===")
        save_to_json(data, "../outputs/amazon_output.json")
        
        print("\nDONE!")
    else:
        print("Failed to extract data")


if __name__ == "__main__":
    main()
