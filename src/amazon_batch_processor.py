"""
Amazon Invoice Batch Processor
Process multiple Amazon invoices at once
"""
import pdfplumber
import re
import json
import os
from pathlib import Path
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
    """Extract line items from Amazon invoice - handles multiple formats."""
    items_list = []
    lines = text.split('\n')
    
    # Format 1: Product format with multi-line description (has HSN code)
    # Look for lines with HSN code (indicates a product item)
    for i, line in enumerate(lines):
        if 'HSN:' in line and i > 0:
            # Look backward to find the item details
            # The line before HSN usually has the product code: "Women (Beige) | B0D9626HTZ"
            # The line(s) before that have: "1 Product Name... ₹price 1 ₹price 9% CGST ₹tax ₹total"
            
            # Find the line with prices (has multiple ₹ and CGST/SGST)
            price_line = None
            price_line_idx = None
            for j in range(max(0, i-3), i):
                if '₹' in lines[j] and 'CGST' in lines[j]:
                    price_line = lines[j]
                    price_line_idx = j
                    break
            
            if price_line:
                # Extract the total price (last ₹ amount on the line)
                total_match = re.search(r'₹([\d,]+\.?\d*)\s*$', price_line)
                
                # Extract quantity (number between two ₹ amounts)
                qty_match = re.search(r'₹[\d,]+\.?\d*\s+(\d+)\s+₹', price_line)
                
                if total_match and qty_match:
                    # Now get the product name - collect all lines from start of item to price line
                    product_name_lines = []
                    for k in range(max(0, price_line_idx-5), price_line_idx):
                        line_text = lines[k].strip()
                        # Stop if we hit table header or another item
                        if line_text.startswith('Sl.') or line_text.startswith('No'):
                            continue
                        # Check if this line starts with a number (serial number)
                        if re.match(r'^\d+\s+\w', line_text):
                            # This is the start of the item, collect from here
                            for m in range(k, price_line_idx):
                                desc_line = lines[m].strip()
                                # Remove the ₹ and price part from the last line
                                if m == price_line_idx - 1:
                                    desc_line = re.sub(r'₹.*$', '', desc_line).strip()
                                product_name_lines.append(desc_line)
                            break
                    
                    if product_name_lines:
                        # Join all description lines and clean up
                        full_name = ' '.join(product_name_lines)
                        # Remove serial number from start
                        full_name = re.sub(r'^\d+\s+', '', full_name)
                        
                        items_list.append({
                            "name": full_name[:200],  # Limit length
                            "quantity": qty_match.group(1),
                            "price": total_match.group(1).replace(',', '')
                        })
    
    # Format 2: Simple single-line format (marketplace fees, no HSN)
    # Pattern: "1 Marketplace Fees ₹4.24 ₹4.24 18% IGST ₹0.76 ₹5.00"
    # Check ALL lines, not just when items_list is empty (invoice may have both types!)
    simple_pattern = r'(\d+)\s+(Marketplace Fees)\s+₹([\d,]+\.?\d*)\s+₹[\d,]+\.?\d*\s+\d+%\s+\w+\s+₹[\d,]+\.?\d*\s+₹([\d,]+\.?\d*)'
    
    for line in lines:
        match = re.search(simple_pattern, line)
        if match:
            items_list.append({
                "name": match.group(2).strip(),
                "quantity": "1",  # Usually 1 for service fees
                "price": match.group(4).replace(',', '')
            })
    
    return items_list


def extract_amazon_invoice(pdf_path):
    """Extract all data from Amazon invoice."""
    print(f"\nProcessing: {os.path.basename(pdf_path)}")
    
    # Extract text
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return None
    
    # Extract seller name
    seller_match = re.search(r"Sold By :\s+Billing Address.*?\n(.+?)\n", text, re.DOTALL)
    if seller_match:
        seller_full = seller_match.group(1).strip()
        # Remove buyer name (typically lowercase name after company name)
        # Pattern: Company Name BUYER_NAME -> extract only Company Name
        seller_name = re.sub(r'\s+[a-z]+\s+[a-z]+\s*$', '', seller_full).strip()
        # If still has lowercase at end, it means buyer name, remove it
        seller_name = re.sub(r'\s+[a-z]+\s*$', '', seller_name).strip()
    else:
        seller_name = "Unknown"
    
    # Extract billing address
    billing_match = re.search(r"Billing Address :\s+(.+?)\s+(?:Shipping Address|State/UT Code)", text, re.DOTALL)
    billing_address = billing_match.group(1).strip() if billing_match else "Not found"
    
    # Extract shipping address
    shipping_match = re.search(r"Shipping Address :\s+(.+?)\s+(?:State/UT Code|Place of supply)", text, re.DOTALL)
    shipping_address = shipping_match.group(1).strip() if shipping_match else "Not found"
    
    # Extract items first (we'll need this for total calculation)
    items = extract_items(text)
    
    # Calculate total from all items
    try:
        total_from_items = sum(float(item['price']) for item in items)
    except:
        total_from_items = 0.0
    
    # Extract tax (CGST + SGST or IGST) - sum from all TOTAL: lines
    # Since we have multiple invoices, we need to extract all tax values
    cgst_matches = re.findall(r"CGST\s+₹([\d,]+\.?\d*)", text)
    sgst_matches = re.findall(r"SGST\s+₹([\d,]+\.?\d*)", text)
    igst_matches = re.findall(r"IGST\s+₹([\d,]+\.?\d*)", text)
    
    # Calculate total tax from all matches
    try:
        total_tax = 0.0
        for cgst in cgst_matches:
            total_tax += float(cgst.replace(',', ''))
        for sgst in sgst_matches:
            total_tax += float(sgst.replace(',', ''))
        for igst in igst_matches:
            total_tax += float(igst.replace(',', ''))
    except:
        total_tax = 0.0
    
    # Calculate subtotal (total - tax)
    subtotal = total_from_items - total_tax
    
    invoice_data = {
        "vendor": "Amazon",
        "invoice_number": safe_extract(r"Invoice Number\s*:\s*([A-Z0-9-]+)", text),
        "order_id": safe_extract(r"Order Number:\s*([A-Z0-9-]+)", text),
        "invoice_date": safe_extract(r"Invoice Date\s*:\s*(\d{2}\.\d{2}\.\d{4})", text),
        "seller_name": seller_name,
        "billing_address": billing_address,
        "shipping_address": shipping_address,
        "items": items,
        "subtotal": f"{subtotal:.2f}",
        "tax": f"{total_tax:.2f}",
        "total_amount": f"{total_from_items:.2f}"
    }
    
    return invoice_data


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


def process_all_amazon_invoices():
    """Process all Amazon invoice PDFs in current directory."""
    print("╔════════════════════════════════════════╗")
    print("║  Amazon Invoice Batch Processor       ║")
    print("╚════════════════════════════════════════╝")
    
    # Find all Amazon invoice PDFs
    pdf_files = sorted(Path('../invoices').glob('invoice_amazon*.pdf'))
    
    if not pdf_files:
        print("\nNo Amazon invoices found!")
        return
    
    print(f"\nFound {len(pdf_files)} Amazon invoice(s)")
    print("=" * 50)
    
    results = []
    success_count = 0
    
    for pdf_file in pdf_files:
        data = extract_amazon_invoice(str(pdf_file))
        
        if data:
            # Display summary
            print(f"  Invoice: {data['invoice_number']}")
            print(f"  Order ID: {data['order_id']}")
            print(f"  Items: {len(data['items'])}")
            print(f"  Total: Rs.{data['total_amount']}")
            
            # Save individual JSON
            json_output = f"../outputs/{pdf_file.stem}_output.json"
            with open(json_output, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"  JSON: {json_output}")
            
            # Save individual Excel
            excel_output = f"../outputs/{pdf_file.stem}_invoice.xlsx"
            save_to_excel(data, excel_output)
            print(f"  Excel: {excel_output}")
            
            results.append(data)
            success_count += 1
        else:
            print(f"  FAILED to process")
        
        print("-" * 50)
    
    # Save combined results
    if results:
        with open("../outputs/all_amazon_invoices.json", 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\nCombined results saved to: all_amazon_invoices.json")
    
    print(f"\n=== Summary ===")
    print(f"Processed: {success_count}/{len(pdf_files)} invoices")
    print(f"Total amount across all invoices: Rs.{sum([float(r['total_amount']) for r in results]):.2f}")
    print("\nDONE!")


if __name__ == "__main__":
    process_all_amazon_invoices()
