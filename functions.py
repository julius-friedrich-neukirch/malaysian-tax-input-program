"""Helper functions for the Malaysian Tax Input Program (YA 2026) - Julius Neukirch (837249)."""

import math
import os
import pprint
import re
import shutil
import textwrap
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd

# Constants

USERS_FILE = "users.csv"
RECORDS_FILE = "tax_records.csv"

YEAR_OF_ASSESSMENT = 2026

# Columns of users.csv
USER_COLUMNS = ["User ID", "IC Number", "Date Registered"]

# dict keys / CSV columns of tax_records.csv
RECORD_KEYS = [
    "User ID",
    "Test Case ID",
    "Record Type",
    "Year of Assessment",
    "Annual Income",
    "Total Tax Relief",
    "Chargeable Income",
    "Tax Before Rebate",
    "Tax Rebate",
    "Final Tax Payable",
    "Date Saved",
]

MONEY_COLUMNS = [
    "Annual Income",
    "Total Tax Relief",
    "Chargeable Income",
    "Tax Before Rebate",
    "Tax Rebate",
    "Final Tax Payable",
]

# tells individual records and test cases apart
RECORD_TYPE_INDIVIDUAL = "Individual"
RECORD_TYPE_TEST = "Test Case"
NO_TEST_CASE = "N/A"

# YA 2026 tax bands: (lower, upper, rate); None = no upper limit
TAX_BANDS = [
    (0, 5_000, 0.00),
    (5_000, 20_000, 0.01),
    (20_000, 35_000, 0.03),
    (35_000, 50_000, 0.06),
    (50_000, 70_000, 0.11),
    (70_000, 100_000, 0.19),
    (100_000, 400_000, 0.25),
    (400_000, 600_000, 0.26),
    (600_000, 2_000_000, 0.28),
    (2_000_000, None, 0.30),
]

# Individual tax rebate (YA 2026)
REBATE_AMOUNT = 400.00
REBATE_INCOME_LIMIT = 35_000.00

# largest amount accepted
MAX_AMOUNT = 1_000_000_000.00

# assignment test cases: [ID, income, relief]
TEST_CASES = [
    ["T01", 9_000, 9_000],
    ["T02", 40_000, 9_000],
    ["T03", 65_000, 14_000],
    ["T04", 120_000, 18_000],
    ["T05", 83_000, 12_000],
]

MAX_LOGIN_ATTEMPTS = 3


# General helpers

def round_money(amount):
    """Round money to 2 decimal places (half up)."""
    return float(Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def format_rm(amount):
    """Format an amount as 'RM 1,234.50'."""
    return f"RM {amount:,.2f}"


def print_header(title):
    """Print a title between two lines."""
    line = "=" * 64
    print(f"\n{line}\n{title.center(64)}\n{line}")


def get_menu_choice(prompt, valid_choices):
    """Ask until the user enters one of the valid choices."""
    while True:
        choice = input(prompt).strip()
        if choice in valid_choices:
            return choice
        print(f"  [!] Invalid choice. Please enter one of: {', '.join(valid_choices)}.")


def get_yes_no(prompt):
    """Ask a Y/N question; return True for yes."""
    while True:
        answer = input(prompt).strip().upper()
        if answer in ("Y", "YES"):
            return True
        if answer in ("N", "NO"):
            return False
        print("  [!] Please answer Y or N.")


# Validation of user information

def validate_user_id(user_id):
    """Check the User ID format; return (valid, message)."""
    if not user_id:
        return False, "User ID cannot be empty."
    if not 4 <= len(user_id) <= 15:
        return False, "User ID must be 4 to 15 characters long."
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", user_id):
        return False, ("User ID must start with a letter and contain only "
                       "letters, digits or underscores (no spaces).")
    return True, ""


def clean_ic_number(ic_number):
    """Remove dashes and spaces from an IC number."""
    return ic_number.replace("-", "").replace(" ", "").strip()


def validate_ic_number(ic_number):
    """Check the IC is 12 digits starting with a valid YYMMDD date."""
    ic = clean_ic_number(ic_number)
    if not ic.isdigit():
        return False, "IC number must contain digits only (dashes are allowed)."
    if len(ic) != 12:
        return False, f"IC number must have exactly 12 digits (you entered {len(ic)})."
    try:
        datetime.strptime(ic[:6], "%y%m%d")
    except ValueError:
        return False, "The first six digits of the IC number must be a valid date (YYMMDD)."
    return True, ""


def get_password_from_ic(ic_number):
    """Password = last four digits of the IC number."""
    return clean_ic_number(ic_number)[-4:]


def mask_ic_number(ic_number):
    """Hide all but the last four IC digits."""
    ic = clean_ic_number(ic_number)
    return "*" * (len(ic) - 4) + ic[-4:]


def parse_amount(text):
    """Turn input like '40,000' or 'RM 40000' into a float; raise ValueError if invalid."""
    cleaned = text.strip().upper()
    if cleaned.startswith("RM"):          # RM before the number
        cleaned = cleaned[2:]
    elif cleaned.endswith("RM"):          # or after it
        cleaned = cleaned[:-2]
    cleaned = cleaned.replace(",", "").strip()
    if cleaned == "":
        raise ValueError("Amount cannot be empty.")
    try:
        amount = float(cleaned)
    except ValueError:
        raise ValueError(f"'{text.strip()}' is not a valid number.") from None
    if not math.isfinite(amount):
        raise ValueError("Amount must be a real number.")
    if amount < 0:
        raise ValueError("Amount cannot be negative.")
    if amount > MAX_AMOUNT:
        raise ValueError(f"Amount cannot exceed {format_rm(MAX_AMOUNT)}.")
    return round_money(amount)


def get_valid_amount(prompt):
    """Ask until a valid non-negative amount is entered."""
    while True:
        try:
            return parse_amount(input(prompt))
        except ValueError as error:
            print(f"  [!] {error} Please try again.")


# User registration and authentication (users.csv)

def backup_damaged_file(file_path):
    """Keep a copy of a damaged CSV before it is replaced."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    root, ext = os.path.splitext(file_path)
    backup_path = f"{root}_damaged_{stamp}{ext}"
    try:
        shutil.copy(file_path, backup_path)
        print(f"  [i] A copy of the damaged file was saved as '{backup_path}'.")
    except OSError as error:
        print(f"  [!] Could not back up '{file_path}': {error}")


def load_users(file_path=USERS_FILE):
    """Load users.csv into a DataFrame (empty if missing or damaged)."""
    empty = pd.DataFrame(columns=USER_COLUMNS)
    if not os.path.exists(file_path):
        return empty
    try:
        users = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return empty
    except (pd.errors.ParserError, UnicodeDecodeError, OSError) as error:
        print(f"  [!] Could not read '{file_path}': {error}")
        backup_damaged_file(file_path)
        return empty

    if not {"User ID", "IC Number"}.issubset(users.columns):
        print(f"  [!] '{file_path}' does not have the expected columns.")
        backup_damaged_file(file_path)
        return empty
    if "Date Registered" not in users.columns:
        users["Date Registered"] = ""
    return users[USER_COLUMNS]


def find_user(user_id, users):
    """Return the user's row as a dict, or None (not case-sensitive)."""
    if users.empty:
        return None
    matches = users[users["User ID"].str.upper() == user_id.strip().upper()]
    if matches.empty:
        return None
    return matches.iloc[0].to_dict()


def is_ic_registered(ic_number, users):
    """Check whether an IC number is already registered."""
    if users.empty:
        return False
    return clean_ic_number(ic_number) in users["IC Number"].map(clean_ic_number).values


def register_user(user_id, ic_number, file_path=USERS_FILE):
    """Validate and save a new user to users.csv."""
    valid, message = validate_user_id(user_id)
    if not valid:
        return False, message
    valid, message = validate_ic_number(ic_number)
    if not valid:
        return False, message

    users = load_users(file_path)
    if find_user(user_id, users) is not None:
        return False, f"User ID '{user_id}' is already registered. Please log in instead."
    if is_ic_registered(ic_number, users):
        return False, "This IC number is already registered under another User ID."

    # list -> dict -> DataFrame
    new_user_list = [user_id, clean_ic_number(ic_number),
                     datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
    new_user_dict = dict(zip(USER_COLUMNS, new_user_list))
    new_user_df = pd.DataFrame([new_user_dict])

    all_users = new_user_df if users.empty else pd.concat([users, new_user_df],
                                                          ignore_index=True)
    try:
        all_users.to_csv(file_path, index=False)
    except OSError as error:
        return False, f"Could not save to '{file_path}': {error}"
    return True, (f"Registration successful! Your password is the last four "
                  f"digits of your IC number ({mask_ic_number(ic_number)}).")


def authenticate_user(user_id, password, file_path=USERS_FILE):
    """Check the User ID and password against users.csv."""
    if not user_id.strip() or not password.strip():
        return False, "User ID and password cannot be empty."
    if not os.path.exists(file_path):
        return False, "No registered users found. Please register first."

    users = load_users(file_path)
    user = find_user(user_id, users)
    if user is None:
        return False, "User ID not found."
    if password.strip() != get_password_from_ic(user["IC Number"]):
        return False, "Incorrect password."
    return True, user["User ID"]


# Tax calculation (YA 2026)

def calculate_chargeable_income(annual_income, total_relief):
    """Chargeable income = income - relief (not below 0)."""
    return round_money(max(annual_income - total_relief, 0.0))


def format_band(lower, upper):
    """Band label like '5,001 - 20,000'."""
    if upper is None:
        return f"Above {lower:,}"
    start = 0 if lower == 0 else lower + 1
    return f"{start:,} - {upper:,}"


def get_tax_breakdown(chargeable_income):
    """Tax for each band the chargeable income falls into."""
    breakdown = []
    for lower, upper, rate in TAX_BANDS:
        if chargeable_income <= lower:
            break
        top = chargeable_income if upper is None else min(chargeable_income, upper)
        taxable_amount = top - lower
        band_name = format_band(lower, upper)
        breakdown.append({
            "Band": band_name,
            "Rate": rate,
            "Taxable Amount": round_money(taxable_amount),
            "Tax": round_money(taxable_amount * rate),
        })
    return breakdown


def calculate_tax_before_rebate(chargeable_income):
    """Total progressive tax before the rebate."""
    return round_money(float(sum(band["Tax"] for band in get_tax_breakdown(chargeable_income))))


def calculate_tax_rebate(chargeable_income, tax_before_rebate):
    """RM400 rebate if chargeable income <= RM35,000, capped at the tax."""
    if chargeable_income <= REBATE_INCOME_LIMIT:
        return round_money(min(REBATE_AMOUNT, tax_before_rebate))
    return 0.00


def calculate_final_tax(tax_before_rebate, tax_rebate):
    """Final tax = tax - rebate (not below 0)."""
    return round_money(max(tax_before_rebate - tax_rebate, 0.0))


def create_tax_record_list(user_id, annual_income, total_relief,
                           test_case_id=NO_TEST_CASE,
                           year=YEAR_OF_ASSESSMENT):
    """Calculate the tax and return inputs and results as a list."""
    annual_income = round_money(float(annual_income))
    total_relief = round_money(float(total_relief))
    chargeable_income = calculate_chargeable_income(annual_income, total_relief)
    tax_before_rebate = calculate_tax_before_rebate(chargeable_income)
    tax_rebate = calculate_tax_rebate(chargeable_income, tax_before_rebate)
    final_tax = calculate_final_tax(tax_before_rebate, tax_rebate)
    record_type = RECORD_TYPE_INDIVIDUAL if test_case_id == NO_TEST_CASE else RECORD_TYPE_TEST

    return [
        user_id,
        test_case_id,
        record_type,
        year,
        annual_income,
        total_relief,
        chargeable_income,
        tax_before_rebate,
        tax_rebate,
        final_tax,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    ]


def convert_list_to_dict(record_list, keys=None):
    """Turn a record list into a dict using RECORD_KEYS."""
    keys = RECORD_KEYS if keys is None else keys
    if len(record_list) != len(keys):
        raise ValueError("The record list does not match the number of keys.")
    return dict(zip(keys, record_list))


def convert_to_dataframe(record_dicts):
    """Turn a list of record dicts into a DataFrame."""
    return pd.DataFrame(record_dicts, columns=RECORD_KEYS)


# Displaying results

def display_tax_result(record):
    """Print a calculation result with the band breakdown."""
    print_header(f"TAX CALCULATION RESULT - YA {record['Year of Assessment']}")
    print(f"  User ID                 : {record['User ID']}")
    if record["Test Case ID"] != NO_TEST_CASE:
        print(f"  Test Case ID            : {record['Test Case ID']}")
    print(f"  Annual Income           : {format_rm(record['Annual Income']):>18}")
    print(f"  Less: Total Tax Relief  : {format_rm(record['Total Tax Relief']):>18}")
    print(f"  Chargeable Income       : {format_rm(record['Chargeable Income']):>18}")

    print("\n  Progressive tax computation:")
    print(f"    {'Band (RM)':<24}{'Rate':>6}{'Taxable (RM)':>16}{'Tax (RM)':>12}")
    for band in get_tax_breakdown(record["Chargeable Income"]):
        print(f"    {band['Band']:<24}{band['Rate']:>6.0%}"
              f"{band['Taxable Amount']:>16,.2f}{band['Tax']:>12,.2f}")

    print(f"\n  Tax Before Rebate       : {format_rm(record['Tax Before Rebate']):>18}")
    print(f"  Less: Tax Rebate        : {format_rm(record['Tax Rebate']):>18}")
    print("  " + "-" * 45)
    print(f"  FINAL TAX PAYABLE       : {format_rm(record['Final Tax Payable']):>18}")
    print("  " + "-" * 45)


def format_records_for_display(records):
    """Shorten headings and format money columns for printing."""
    display = records.copy()
    for column in MONEY_COLUMNS:
        display[column] = display[column].map(lambda value: f"{value:,.2f}")
    display = display.rename(columns={
        "Test Case ID": "Case",
        "Record Type": "Type",
        "Year of Assessment": "YA",
        "Annual Income": "Income (RM)",
        "Total Tax Relief": "Relief (RM)",
        "Chargeable Income": "Chargeable (RM)",
        "Tax Before Rebate": "Tax Before (RM)",
        "Tax Rebate": "Rebate (RM)",
        "Final Tax Payable": "Final Tax (RM)",
    })
    return display.drop(columns=["Date Saved"])


def display_records(records, title="TAX RECORDS"):
    """Print tax records as a table."""
    print_header(title)
    if records is None or records.empty:
        print("  No records to display.")
        return
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(format_records_for_display(records).to_string(index=False))
    print(f"\n  Total records: {len(records)}")


def display_tax_rates():
    """Print the YA 2026 rate table and rebate rule."""
    print_header("YA 2026 RESIDENT INDIVIDUAL TAX RATES")
    print(f"  {'Chargeable Income (RM)':<28}{'Rate':>6}")
    for lower, upper, rate in TAX_BANDS:
        band = format_band(lower, upper)
        print(f"  {band:<28}{rate:>6.0%}")
    print(f"\n  Individual rebate: {format_rm(REBATE_AMOUNT)} if chargeable income "
          f"does not exceed {format_rm(REBATE_INCOME_LIMIT)}.")
    print("  Total tax relief must already include the RM9,000 individual relief.")


# CSV storage and retrieval (tax_records.csv)

def load_records(file_path=RECORDS_FILE, show_message=True):
    """Load tax_records.csv into a DataFrame (empty if missing or damaged)."""
    empty = pd.DataFrame(columns=RECORD_KEYS)
    if not os.path.exists(file_path):
        if show_message:
            print(f"  [i] '{file_path}' was not found. No tax records have been saved yet.")
        return empty
    try:
        records = pd.read_csv(file_path, dtype={"User ID": str, "Test Case ID": str},
                              keep_default_na=False)
    except pd.errors.EmptyDataError:
        return empty
    except (pd.errors.ParserError, UnicodeDecodeError, OSError) as error:
        print(f"  [!] Could not read '{file_path}': {error}")
        backup_damaged_file(file_path)
        return empty

    missing = [column for column in RECORD_KEYS if column not in records.columns]
    if missing:
        print(f"  [!] '{file_path}' is missing columns: {', '.join(missing)}")
        backup_damaged_file(file_path)
        return empty

    try:
        for column in MONEY_COLUMNS:
            records[column] = pd.to_numeric(records[column]).astype(float)
        records["Year of Assessment"] = pd.to_numeric(records["Year of Assessment"]).astype(int)
    except (ValueError, TypeError) as error:
        print(f"  [!] '{file_path}' contains invalid numbers: {error}")
        backup_damaged_file(file_path)
        return empty
    return records[RECORD_KEYS]


def save_records(record_dicts, file_path=RECORDS_FILE):
    """Add records to tax_records.csv, keeping old ones (test cases are replaced)."""
    if not record_dicts:
        return False, "There are no records to save."

    new_records = convert_to_dataframe(record_dicts)
    existing = load_records(file_path, show_message=False)

    new_test_ids = new_records.loc[new_records["Record Type"] == RECORD_TYPE_TEST,
                                   "Test Case ID"].tolist()
    if not existing.empty and new_test_ids:
        old_copies = ((existing["Record Type"] == RECORD_TYPE_TEST)
                      & existing["Test Case ID"].isin(new_test_ids))
        existing = existing[~old_copies]

    combined = new_records if existing.empty else pd.concat([existing, new_records],
                                                            ignore_index=True)
    try:
        combined.to_csv(file_path, index=False, float_format="%.2f")
    except OSError as error:
        return False, f"Could not save to '{file_path}': {error}"
    return True, (f"{len(new_records)} record(s) saved to '{file_path}' "
                  f"(file now holds {len(combined)} record(s)).")


def get_user_records(user_id, file_path=RECORDS_FILE):
    """A user's own (non-test) records."""
    records = load_records(file_path)
    if records.empty:
        return records
    mask = ((records["User ID"].str.upper() == user_id.upper())
            & (records["Record Type"] == RECORD_TYPE_INDIVIDUAL))
    return records[mask].reset_index(drop=True)


def get_test_case_records(file_path=RECORDS_FILE):
    """Saved test cases T01-T05."""
    records = load_records(file_path)
    if records.empty:
        return records
    tests = records[records["Record Type"] == RECORD_TYPE_TEST]
    return tests.sort_values("Test Case ID").reset_index(drop=True)


# Five tax calculation test cases

def run_test_cases(user_id, file_path=RECORDS_FILE):
    """Run T01-T05 and show each step: list, dict, DataFrame, CSV, retrieve."""
    print_header("STEP 1: TEST CASE INPUTS AND RESULTS AS PYTHON LISTS")
    record_lists = []
    for test_case_id, income, relief in TEST_CASES:
        record_list = create_tax_record_list(user_id, income, relief,
                                             test_case_id=test_case_id)
        record_lists.append(record_list)
        print(f"  {record_list}")

    print_header("STEP 2: LISTS CONVERTED INTO DICTIONARIES")
    record_dicts = [convert_list_to_dict(record_list) for record_list in record_lists]
    for record in record_dicts:
        print(textwrap.indent(pprint.pformat(record, width=110, sort_dicts=False), "  "))

    print_header("STEP 3: LIST OF DICTIONARIES CONVERTED INTO A DATAFRAME")
    test_df = convert_to_dataframe(record_dicts)
    with pd.option_context("display.width", 200, "display.max_columns", None,
                           "display.float_format", "{:,.2f}".format):
        print(test_df[["Test Case ID"] + MONEY_COLUMNS].to_string(index=False))

    print_header("STEP 4: SAVING THE DATAFRAME TO CSV")
    saved, message = save_records(record_dicts, file_path)
    print(f"  {'[OK]' if saved else '[!]'} {message}")

    retrieved = get_test_case_records(file_path)
    display_records(retrieved, "STEP 5: TEST CASES RETRIEVED FROM CSV USING PANDAS")
    return retrieved
