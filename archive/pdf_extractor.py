# BEGINNER'S GUIDE - PDF Text Extraction
# ======================================
# This file will teach you how to extract text from PDF files step by step.
# We'll start from the absolute basics and build up gradually.
# """

# # This will be filled step by step as we learn!

import pdfplumber
import re
import json

print("Pdf plumber is installed")
print("I am ready to extract text from PDF files!")

pdf = pdfplumber.open("invoice.pdf")

first_page = pdf.pages[0]

text = first_page.extract_text()

# print("\nExtracted Text from the first page of the PDF:\n")
# print(text)  # Commented out to avoid encoding issues with ₹ symbol
print("\nText extracted successfully! Now extracting fields...")

pdf.close()

# print("\n --- FINDING INVOICE NUMBER ---")

# if "Invoice Number" in text:
#     print("Found 'Invoice Number' in the text!")

#     position = text.find("Invoice Number")

#     after_label  = text[position:position+50]
#     print("\nText near 'Invoice Number':\n")
#     print(after_label)

print("\n --- EXTRACTING INVOICE NUMBER USING REGEX ---")

pattern  = r"Invoice Number # (\w+)"

match = re.search(pattern, text)

if match:
    invoice_number = match.group(1)
    print(f"Extracted Invoice Number: {invoice_number}")
else:
    print("Invoice Number not found in the text.")

print("\n --- EXTRACTING ORDER ID ---")

pattern_order = r"Order ID: (\w+)"
match_order = re.search(pattern_order, text)

if match_order:
    order_id = match_order.group(1)
    print(f"Extracted Order ID: {order_id}")
else:    
    print("Order ID not found in the text.")

# Extract Total Amount
print("\n--- EXTRACTING TOTAL AMOUNT ---")

# Pattern: Look for "Grand Total" followed by ₹ and a number
pattern_total = r"Grand Total ₹ ([\d.]+)"
match_total = re.search(pattern_total, text)

if match_total:
    total_amount = match_total.group(1)
    print(f"✓ Total Amount: ₹{total_amount}")
else:
    print("✗ Total Amount not found")


print("\n--- EXTRACTING INVOICE DATE ---")
pattern_date = r"Invoice Date: (\d{2}-\d{2}-\d{4})"
match_date = re.search(pattern_date, text)

if match_date:
    invoice_date = match_date.group(1)
    print(f"Extracted Invoice Date: {invoice_date}")
else:
    print("Invoice Date not found in the text.")


# === EXTRACTING ITEMS FROM TABLE ===
print("\n--- EXTRACTING ITEMS ---")

# Create an empty list to store all items
items_list = []

# Define regex pattern to match item lines
# This pattern finds: SAC code + item name + quantity + prices
pattern_item = r"SAC: \d+ (.+?) (\d+) ([\d.]+) [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"

# Find ALL matches in the text (not just first one)
matches = re.findall(pattern_item, text)

# Tell user how many items we found
print(f"Found {len(matches)} item(s)")

# Loop through each match (each item found)
for match in matches:
    # Extract data from capture groups
    item_name = match[0].strip()  # Group 1: item name, .strip() removes spaces
    quantity = match[1]            # Group 2: quantity
    price = match[3]               # Group 4: total price (we skip group 3)
    
    # Create a dictionary for this item
    item = {
        "name": item_name,
        "quantity": quantity,
        "price": price
    }
    
    # Add this item to our list
    items_list.append(item)
    
    # Show user what we extracted
    print(f"  - {item_name} | Qty: {quantity} | Price: ₹{price}")

# Summary
print(f"\nTotal items extracted: {len(items_list)}")

# === EXTRACT REMAINING FIELDS QUICKLY ===

# Seller Name
seller_match = re.search(r"Sold By: (.+?),", text)
seller_name = seller_match.group(1) if seller_match else "Not found"

# Billing Address (multi-line extraction)
billing_match = re.search(r"Billing Address\s+(.+?)\s+Phone:", text, re.DOTALL)
billing_address = billing_match.group(1).strip() if billing_match else "Not found"

# Shipping Address (from Ship-from)
shipping_match = re.search(r"Ship-from Address: (.+?),\s+GSTIN", text, re.DOTALL)
shipping_address = shipping_match.group(1).strip() if shipping_match else "Not found"

# Subtotal (taxable value)
subtotal_match = re.search(r"Taxable\s+.*?\n.*?\s+([\d.]+)\s+[\d.]+\s+[\d.]+", text)
subtotal = subtotal_match.group(1) if subtotal_match else "0.00"

# Tax (IGST)
tax_match = re.search(r"IGST.*?\s+([\d.]+)", text)
tax = tax_match.group(1) if tax_match else "0.00"

print(f"\n✓ Seller: {seller_name}")
print(f"✓ Billing Address: {billing_address[:50]}...")
print(f"✓ Shipping: {shipping_address[:50]}...")
print(f"✓ Subtotal: ₹{subtotal}")
print(f"✓ Tax: ₹{tax}")


# Create a dictionary with all extracted data
print("\n=== CREATING JSON OUTPUT ===")

invoice_data = {
    "vendor": "Flipkart",
    "invoice_number": invoice_number,
    "order_id": order_id,
    "invoice_date": invoice_date,
    "seller_name": seller_name,
    "billing_address": billing_address,
    "shipping_address": shipping_address,
    "items": items_list,
    "subtotal": subtotal,
    "tax": tax,
    "total_amount": total_amount
}

# Convert to JSON format
json_output = json.dumps(invoice_data, indent=2)

print("\nFinal JSON Output:")
print(json_output)

# Save to a file
with open("extracted_data.json", "w") as file:
    file.write(json_output)
    
print("\n✓ Data saved to 'extracted_data.json'")