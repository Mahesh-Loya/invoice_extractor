# ⚡ Quick Start Guide

## Run Your Invoice Extractor

### 1. Activate Virtual Environment
```powershell
.\venv\Scripts\Activate.ps1
```

### 2. Process One Invoice
```powershell
python invoice_extractor_final.py
```

### 3. View Output
```powershell
Get-Content final_output.json
```

---

## Common Commands

### Install New Package
```powershell
pip install package_name
```

### Check Installed Packages
```powershell
pip list
```

### Update Requirements File
```powershell
pip freeze > requirements.txt
```

### Install from Requirements
```powershell
pip install -r requirements.txt
```

---

## Testing with Different PDFs

### Single PDF
1. Copy your invoice PDF to the project folder
2. Rename it to `invoice.pdf` OR
3. Edit `invoice_extractor_final.py` and change:
   ```python
   process_single_invoice("YOUR_FILE.pdf", "output.json")
   ```

### Multiple PDFs (Batch)
1. Create a folder called `invoices`
2. Put all PDFs in that folder
3. Edit `main()` function:
   ```python
   def main():
       process_batch("invoices")
   ```

---

## File Structure
```
✅ invoice_extractor_final.py  ← Production version (use this!)
✅ final_output.json           ← Result
📚 LEARNING_GUIDE.md           ← Full tutorial
📚 FINAL_README.md             ← Complete reference
```

---

## Quick Regex Patterns

### Invoice Numbers
```python
r"Invoice Number # (\w+)"
```

### Dates (DD-MM-YYYY)
```python
r"Date: (\d{2}-\d{2}-\d{4})"
```

### Prices
```python
r"Total ₹ ([\d.]+)"
```

### Multiple Items
```python
matches = re.findall(pattern, text)
```

---

## Need Help?

1. Check `FINAL_README.md` for detailed guide
2. Use https://regex101.com/ to test regex patterns
3. Print the extracted text to see what you're working with:
   ```python
   print(text)
   ```
