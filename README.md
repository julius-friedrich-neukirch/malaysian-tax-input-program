# Malaysian Tax Input Program (YA 2026)

SQITK5043 Business Analytics Programming – Individual Project  
Author: Julius Neukirch (837249) · Lecturer: Dr. Aamir Adeeb

A console program in Python that lets a resident individual register, log in, calculate
Malaysian personal income tax for Year of Assessment 2026, save the result and view
saved records. Data is organised with Python lists and dictionaries, converted to pandas
DataFrames and stored in CSV files.

## Files

| File | Purpose |
|---|---|
| `main.py` | Main program: menus, registration, login and the tax menu |
| `functions.py` | All user-defined functions: validation, authentication, tax calculation, list/dict/DataFrame processing, CSV storage and display |
| `requirements.txt` | Python package needed (pandas) |
| `docs/flowchart.drawio` | Program flowchart (open with draw.io / diagrams.net) |
| `users.csv` | Created automatically on first registration (User ID, IC number). **Not uploaded to GitHub.** |
| `tax_records.csv` | Created automatically when a record is saved |

## Requirements

* Python 3.10 or newer
* pandas (tested with pandas 2.2 and 3.0)

## How to run

```bash
pip install -r requirements.txt
python main.py
```

1. Choose **1 Register** and enter a User ID and a 12-digit IC number.
2. Choose **2 Login**. The password is the **last four digits of your IC number**.
3. In the tax menu you can:
   1. calculate your income tax and save it,
   2. view your saved records,
   3. run the five assignment test cases T01–T05 (shows list → dictionary → DataFrame → CSV),
   4. view the saved test case records,
   5. view the YA 2026 tax rates,
   6. log out.

## Tax rules used (YA 2026, resident individual)

* Chargeable income = annual income − total tax relief (never below 0).
  The total relief entered already includes the RM9,000 individual relief.
* Progressive rates: 0% (first 5,000), 1%, 3%, 6%, 11%, 19%, 25%, 26%, 28%, 30% (above 2,000,000).
* RM400 individual rebate when chargeable income ≤ RM35,000. The rebate cannot exceed the tax
  (unused rebate is not refundable).
* Final tax payable = tax before rebate − rebate (never below 0).

## Test case results

| Test | Annual Income | Tax Relief | Chargeable Income | Tax Before Rebate | Rebate | Final Tax |
|---|---:|---:|---:|---:|---:|---:|
| T01 | 9,000.00 | 9,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| T02 | 40,000.00 | 9,000.00 | 31,000.00 | 480.00 | 400.00 | 80.00 |
| T03 | 65,000.00 | 14,000.00 | 51,000.00 | 1,610.00 | 0.00 | 1,610.00 |
| T04 | 120,000.00 | 18,000.00 | 102,000.00 | 9,900.00 | 0.00 | 9,900.00 |
| T05 | 83,000.00 | 12,000.00 | 71,000.00 | 3,890.00 | 0.00 | 3,890.00 |

## Privacy

`users.csv` contains IC numbers, so it is listed in `.gitignore` and is not published.
Use made-up IC numbers when testing.
