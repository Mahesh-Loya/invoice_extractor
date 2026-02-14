# 📄 Invoice Extraction System

A production-ready Python system for extracting structured data from **Flipkart** and **Amazon** invoice PDFs, with exports to **JSON** and **Excel**.

---

## 🎯 Features

✅ **Flipkart Invoice Support** - Complete data extraction from all pages  
✅ **Amazon Invoice Support** - Handles multiple formats (products + marketplace fees)  
✅ **Multi-Page Processing** - Extracts items from all pages automatically  
✅ **Batch Processing** - Process multiple invoices at once  
✅ **Dual Output Format** - JSON (structured data) + Excel (formatted spreadsheet)  
✅ **Professional Excel** - Color-coded, bordered tables with currency formatting  
✅ **Error Handling** - Graceful handling of missing fields  
✅ **100% Local** - No paid APIs, all processing offline  

---

## 📁 Project Structure

```
invoice_extractor/
│
├── invoices/          # 📄 Place your PDF invoices here
│   ├── invoice.pdf                (Flipkart)
│   ├── invoice_amazon.pdf         (Amazon)
│   ├── invoice_amazon2.pdf
│   └── invoice_amazon3.pdf
│
├── outputs/           # 📊 Extracted results (JSON + Excel)
│   ├── flipkart_output.json
│   ├── flipkart_invoice.xlsx
│   ├── invoice_amazon_output.json
│   ├── invoice_amazon_invoice.xlsx
│   └── all_amazon_invoices.json
│
├── src/               # 🐍 Python extraction scripts
│   ├── flipkart_extractor.py      (Process Flipkart invoice)
│   ├── amazon_extractor.py        (Process single Amazon invoice)
│   └── amazon_batch_processor.py  (Process all Amazon invoices)
│
├── archive/           # 🗂️ Learning versions (development history)
├── venv/              # 🔧 Virtual environment
└── README.md          # 📖 This file
```

---

## ⚙️ Installation

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/invoice_extractor.git
cd invoice_extractor
```

### 2. Create Virtual Environment
```bash
python -m venv venv
```

### 3. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
venv\Scripts\activate.bat
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install pdfplumber openpyxl
```

---

## 🚀 Usage

### Process Flipkart Invoice:
```bash
cd src
python flipkart_extractor.py
```
Output: `outputs/flipkart_output.json` + `outputs/flipkart_invoice.xlsx`

### Process All Amazon Invoices (Batch):
```bash
cd src
python amazon_batch_processor.py
```
Output: Individual JSON + Excel files for each invoice

### Check Results
- **JSON files** in `outputs/` folder (structured data)
- **Excel files** in `outputs/` folder (formatted spreadsheets)

---

## 📊 Extracted Data

Each invoice extracts:
- ✅ Invoice Number
- ✅ Order ID
- ✅ Invoice Date
- ✅ Seller Name
- ✅ Billing Address
- ✅ Shipping Address
- ✅ Line Items (name, quantity, price)
- ✅ Subtotal
- ✅ Tax
- ✅ Total Amount

---

## 📝 Output Formats

### JSON Output (Structured Data)
```json
{
  "vendor": "Amazon",
  "invoice_number": "BOM5-4507609",
  "order_id": "402-6925927-9409914",
  "invoice_date": "06.02.2026",
  "seller_name": "Amazon Seller Services Private Limited",
  "items": [
    {
      "name": "Fastrack Smart Watch",
      "quantity": "1",
      "price": "1299.00"
    },
    {
      "name": "Marketplace Fees",
      "quantity": "1",
      "price": "2.25"
    }
  ],
  "subtotal": "1102.75",
  "tax": "198.50",
  "total_amount": "1301.25"
}
```

### Excel Output (Formatted Spreadsheet)
- **Professional formatting**: Color-coded headers (blue), totals (yellow)
- **Invoice details**: Number, Order ID, Date, Seller
- **Items table**: Sr., Description, Quantity, Unit Price, Total
- **Summary**: Subtotal, Tax, Grand Total
- **Currency formatting**: ₹ symbol with proper number format
- **Borders and alignment**: Clean, readable layout

---

## 🎯 Supported Invoice Types

### Python Scripts (src/)
| File | Purpose |
|------|---------|
| `flipkart_extractor.py` | Process single Flipkart invoice |
| `amazon_extractor.py` | Process single Amazon invoice |
| `amazon_batch_processor.py` | Process all Amazon invoices at once |

### Documentation (docs/)
| File | Content |
|------|---------|
| `FINAL_README.md` | Complete technical guide |
| `AMAZON_SUMMARY.md` | Amazon processing summary |
| `LEARNING_GUIDE.md` | Step-by-step learning tutorial |
| `QUICK_START.md` | Quick reference guide |

---

## 💡 Adding New Invoices

1. **Place PDF** in `invoices/` folder
2. **For Flipkart:** Rename to `invoice.pdf` or update script
3. **For Amazon:** Name as `invoice_amazon*.pdf` 
4. **Run extractor** from `src/` folder
5. **Check output** in `outputs/` folder

---

## 🛠️ Technical Stack

- **Language:** Python 3.13+
- **PDF Processing:** pdfplumber (text extraction)
- **Excel Generation:** openpyxl (workbook creation)
- **Pattern Matching:** Regular expressions (re module)
- **Data Format:** JSON + XLSX
- **Processing:** 100% local, no external APIs

### Supported Invoice Formats:
- ✅ **Flipkart**: Platform Fee, GT Charges, Products (multi-page)
- ✅ **Amazon**: Marketplace Fees, Products, Services (multi-format)

---

## 🎯 Project Highlights

- 📄 **Multi-page extraction** from single PDF
- 🔄 **Batch processing** for multiple invoices
- 📊 **Dual output** (JSON + Excel)
- 🎨 **Professional formatting** in Excel
- 🛡️ **Error handling** for missing fields
- ⚡ **Fast processing** (local, no API calls)

---

## 📝 Requirements

See `requirements.txt`:
```
pdfplumber==0.11.9
openpyxl==3.1.5
```

Install with: `pip install -r requirements.txt`

---

## ✅ Features Checklist

- [x] Flipkart support (multi-page)
- [x] Amazon support (product invoices)
- [x] Amazon support (marketplace fees)
- [x] Multi-page extraction
- [x] Batch processing
- [x] JSON export
- [x] Excel export
- [x] Error handling
- [x] Clean architecture

---

## 📞 Contributing

Contributions welcome! Feel free to fork and submit pull requests.

---

## 📄 License

This project is open source and available for educational purposes.

---

**Last Updated:** February 14, 2026  
**Version:** 1.0  
**Status:** Production Ready ✅

