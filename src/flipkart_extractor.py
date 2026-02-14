"""
Flipkart Invoice Extraction System
Dedicated system for processing Flipkart invoices only
"""
import pdfplumber
import re
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


def extract_text_from_pdf(pdf_path):
    """Extract text from ALL pages of PDF."""
    try:
        pdf = pdfplumber.open(pdf_path)
        # Extract text from ALL pages, not just first page
        all_text = ""
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                all_text += page_text + "\n\n"  # Add separator between pages
        pdf.close()
        return all_text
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
    """Extract line items from Flipkart invoice - handles multiple formats."""
    items_list = []
    
    # Format 1: Platform Fee with SAC code (Page 1)
    # Pattern: "SAC: 998599 Platform Fee 1 1.00 0.00 0.85 0.15 1.00"
    sac_pattern = r"SAC: \d+ (.+?) (\d+) ([\d.]+) [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"
    sac_matches = re.findall(sac_pattern, text)
    for match in sac_matches:
        items_list.append({
            "name": match[0].strip(),
            "quantity": match[1],
            "price": match[3]
        })
    
    # Format 2: GT Charges (Page 2)
    # Pattern: "GT Charges 996511 1.0 ₹81.00 ₹81.00 ₹0.00 ₹0.00 ₹81.00"
    gt_pattern = r"GT Charges\s+\d+\s+([\d.]+)\s+₹[\d.]+\s+₹[\d.]+\s+₹[\d.]+\s+₹[\d.]+\s+₹([\d.]+)"
    gt_matches = re.findall(gt_pattern, text)
    for match in gt_matches:
        items_list.append({
            "name": "GT Charges",
            "quantity": match[0],
            "price": match[1]
        })
    
    # Format 3: Actual Products with HSN code (Page 4)
    # Multi-line format: product name spans lines, followed by price
    # Pattern: "MISKIS Solid Women Grey Track Pants HSN: 61091000 | IGST: 5.00% |
    #          1 238.00 -17.00 210.48 10.52 0.00 221.00"
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if 'HSN:' in line and i < len(lines) - 1:
            # Extract product name (everything before HSN)
            product_line = line
            product_name = re.sub(r'HSN:.*$', '', product_line).strip()
            
            # Look at next line for price details
            next_line = lines[i + 1] if i + 1 < len(lines) else ""
            # Pattern: "1 238.00 -17.00 210.48 10.52 0.00 221.00"
            price_pattern = r"^(\d+)\s+[\d.]+\s+[\d.-]+\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+([\d.]+)"
            price_match = re.search(price_pattern, next_line)
            
            if price_match and product_name:
                items_list.append({
                    "name": product_name[:150],
                    "quantity": price_match.group(1),
                    "price": price_match.group(2)
                })
    
    return items_list


def extract_flipkart_invoice(pdf_path):
    """Extract all data from Flipkart invoice."""
    print(f"\n=== Processing Flipkart Invoice ===")
    print(f"File: {pdf_path}")
    
    # Extract text
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return None
    
    print("Text extracted successfully")
    
    # Extract items first (we'll need this for total calculation)
    items = extract_items(text)
    
    # Calculate total from all items
    try:
        total_from_items = sum(float(item['price']) for item in items)
    except:
        total_from_items = 0.0
    
    # Extract all tax values (IGST + CGST + SGST)
    igst_matches = re.findall(r"IGST.*?\s+([\d.]+)", text)
    cgst_matches = re.findall(r"CGST.*?\s+([\d.]+)", text)
    sgst_matches = re.findall(r"SGST.*?\s+([\d.]+)", text)
    
    # Calculate total tax from all matches
    try:
        total_tax = 0.0
        for igst in igst_matches:
            total_tax += float(igst)
        for cgst in cgst_matches:
            total_tax += float(cgst)
        for sgst in sgst_matches:
            total_tax += float(sgst)
    except:
        total_tax = 0.0
    
    # Calculate subtotal (total - tax)
    subtotal = total_from_items - total_tax
    
    # Extract all fields
    invoice_data = {
        "vendor": "Flipkart",
        "invoice_number": safe_extract(r"Invoice Number # (\w+)", text),
        "order_id": safe_extract(r"Order ID: (\w+)", text),
        "invoice_date": safe_extract(r"Invoice Date: (\d{2}-\d{2}-\d{4})", text),
        "seller_name": safe_extract(r"Sold By: (.+?),", text, default="Unknown"),
        "billing_address": safe_extract(r"Billing Address\s+(.+?)\s+Phone:", text, default="Not found"),
        "shipping_address": "Extracted from PDF",
        "items": items,
        "subtotal": f"{subtotal:.2f}",
        "tax": f"{total_tax:.2f}",
        "total_amount": f"{total_from_items:.2f}"
    }
    
    return invoice_data


def save_to_json(data, output_file):
    """Save extracted data to JSON."""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def save_to_excel(data, output_file):
    """Save extracted data to Excel with proper formatting."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"
    
    # Define styles
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    info_fill = PatternFill(start_color="E7E6E6", end_color="E7E6E6", fill_type="solid")
    info_font = Font(bold=True, size=10)
    total_fill = PatternFill(start_color="FFC000", end_color="FFC000", fill_type="solid")
    total_font = Font(bold=True, size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Invoice Header Info
    row = 1
    ws.merge_cells(f'A{row}:E{row}')
    ws[f'A{row}'] = f"{data['vendor']} INVOICE"
    ws[f'A{row}'].font = Font(bold=True, size=14)
    ws[f'A{row}'].alignment = Alignment(horizontal='center')
    row += 1
    
    # Invoice Details
    ws[f'A{row}'] = "Invoice Number:"
    ws[f'A{row}'].font = info_font
    ws[f'B{row}'] = data.get('invoice_number', 'N/A')
    row += 1
    
    ws[f'A{row}'] = "Order ID:"
    ws[f'A{row}'].font = info_font
    ws[f'B{row}'] = data.get('order_id', 'N/A')
    row += 1
    
    ws[f'A{row}'] = "Invoice Date:"
    ws[f'A{row}'].font = info_font
    ws[f'B{row}'] = data.get('invoice_date', 'N/A')
    row += 1
    
    ws[f'A{row}'] = "Seller:"
    ws[f'A{row}'].font = info_font
    ws[f'B{row}'] = data.get('seller_name', 'N/A')
    row += 2
    
    # Items Table Header
    headers = ['Sr.', 'Item Description', 'Quantity', 'Unit Price (₹)', 'Total (₹)']
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border
    row += 1
    
    # Items Data
    items_start_row = row
    for idx, item in enumerate(data.get('items', []), 1):
        col = 1
        # Serial Number
        cell = ws.cell(row=row, column=col)
        cell.value = idx
        cell.alignment = Alignment(horizontal='center')
        cell.border = border
        col += 1
        
        # Item Name
        cell = ws.cell(row=row, column=col)
        cell.value = item.get('name', 'N/A')
        cell.border = border
        col += 1
        
        # Quantity
        cell = ws.cell(row=row, column=col)
        cell.value = item.get('quantity', '0')
        cell.alignment = Alignment(horizontal='center')
        cell.border = border
        col += 1
        
        # Unit Price
        cell = ws.cell(row=row, column=col)
        cell.value = float(item.get('price', 0))
        cell.number_format = '₹#,##0.00'
        cell.alignment = Alignment(horizontal='right')
        cell.border = border
        col += 1
        
        # Total (same as unit price for now)
        cell = ws.cell(row=row, column=col)
        cell.value = float(item.get('price', 0))
        cell.number_format = '₹#,##0.00'
        cell.alignment = Alignment(horizontal='right')
        cell.border = border
        
        row += 1
    
    # Summary rows
    row += 1
    
    # Subtotal
    ws[f'D{row}'] = "Subtotal:"
    ws[f'D{row}'].font = Font(bold=True)
    ws[f'D{row}'].alignment = Alignment(horizontal='right')
    ws[f'E{row}'] = float(data.get('subtotal', 0))
    ws[f'E{row}'].number_format = '₹#,##0.00'
    ws[f'E{row}'].alignment = Alignment(horizontal='right')
    ws[f'E{row}'].border = border
    row += 1
    
    # Tax
    ws[f'D{row}'] = "Tax:"
    ws[f'D{row}'].font = Font(bold=True)
    ws[f'D{row}'].alignment = Alignment(horizontal='right')
    ws[f'E{row}'] = float(data.get('tax', 0))
    ws[f'E{row}'].number_format = '₹#,##0.00'
    ws[f'E{row}'].alignment = Alignment(horizontal='right')
    ws[f'E{row}'].border = border
    row += 1
    
    # Grand Total
    ws[f'D{row}'] = "GRAND TOTAL:"
    ws[f'D{row}'].font = total_font
    ws[f'D{row}'].fill = total_fill
    ws[f'D{row}'].alignment = Alignment(horizontal='right')
    ws[f'D{row}'].border = border
    ws[f'E{row}'] = float(data.get('total_amount', 0))
    ws[f'E{row}'].number_format = '₹#,##0.00'
    ws[f'E{row}'].font = total_font
    ws[f'E{row}'].fill = total_fill
    ws[f'E{row}'].alignment = Alignment(horizontal='right')
    ws[f'E{row}'].border = border
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 6
    ws.column_dimensions['B'].width = 50
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 18
    ws.column_dimensions['E'].width = 18
    
    # Save workbook
    wb.save(output_file)
    print(f"  Excel saved: {output_file}")
    print(f"Saved to: {output_file}")


def main():
    """Main execution for Flipkart."""
    print("╔══════════════════════════════════╗")
    print("║  Flipkart Invoice Extractor      ║")
    print("╚══════════════════════════════════╝")
    
    # Process Flipkart invoice
    data = extract_flipkart_invoice("../invoices/invoice.pdf")
    
    if data:
        # Display summary
        print("\n=== Extraction Summary ===")
        print(f"Vendor: {data['vendor']}")
        print(f"Invoice Number: {data['invoice_number']}")
        print(f"Order ID: {data['order_id']}")
        print(f"Date: {data['invoice_date']}")
        print(f"Items Found: {len(data['items'])}")
        
        # Show items
        for i, item in enumerate(data['items'], 1):
            print(f"  {i}. {item['name']} - Qty: {item['quantity']} - Price: Rs.{item['price']}")
        
        print(f"\nSubtotal: Rs.{data['subtotal']}")
        print(f"Tax: Rs.{data['tax']}")
        print(f"Total: Rs.{data['total_amount']}")
        
        # Save to JSON
        print("\n=== Saving Output ===")
        save_to_json(data, "../outputs/flipkart_output.json")
        
        # Save to Excel
        excel_file = "../outputs/flipkart_invoice.xlsx"
        save_to_excel(data, excel_file)
        
        print("\n✅ DONE!")
    else:
        print("Failed to extract data")


if __name__ == "__main__":
    main()
