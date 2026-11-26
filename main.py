"""Malaysian Tax Input Program (YA 2026) - Julius Neukirch (837249). Run: python main.py"""

import functions as fn


def register_menu():
    """Register a new user."""
    fn.print_header("NEW USER REGISTRATION")
    print("  User ID : 4-15 characters, starts with a letter (letters, digits, _).")
    print("  IC No.  : 12 digits, e.g. 900101-14-5678 (dashes optional).")
    print("  Your password will be the LAST FOUR DIGITS of your IC number.\n")

    # ask until the User ID is valid and free
    users = fn.load_users()
    while True:
        user_id = input("Enter a new User ID: ").strip()
        valid, message = fn.validate_user_id(user_id)
        if not valid:
            print(f"  [!] {message}")
        elif fn.find_user(user_id, users) is not None:
            print(f"  [!] User ID '{user_id}' is already registered. "
                  "Please choose another or log in.")
            return
        else:
            break

    # ask until the IC is valid
    while True:
        ic_number = input("Enter your 12-digit IC number: ").strip()
        valid, message = fn.validate_ic_number(ic_number)
        if valid:
            break
        print(f"  [!] {message}")

    success, message = fn.register_user(user_id, ic_number)
    print(f"  {'[OK]' if success else '[!]'} {message}")


def login_menu():
    """Log in with up to three attempts; return the User ID or None."""
    fn.print_header("USER LOGIN")
    for attempt in range(1, fn.MAX_LOGIN_ATTEMPTS + 1):
        user_id = input("User ID : ").strip()
        password = input("Password (last 4 digits of IC): ").strip()
        success, result = fn.authenticate_user(user_id, password)
        if success:
            print(f"  [OK] Login successful. Welcome, {result}!")
            return result
        if "No registered users" in result:
            print(f"  [!] {result}")
            return None
        remaining = fn.MAX_LOGIN_ATTEMPTS - attempt
        print(f"  [!] Login failed: {result} Attempts left: {remaining}")
    print("  [!] Too many failed attempts. Returning to the main menu.")
    return None


def calculate_tax_menu(user_id):
    """Calculate tax for the user and optionally save it."""
    fn.print_header(f"INCOME TAX CALCULATION - YA {fn.YEAR_OF_ASSESSMENT}")
    print("  Enter amounts in RM (e.g. 65000 or 65,000.00).")
    print("  Total tax relief must INCLUDE the RM9,000 individual relief.\n")

    annual_income = fn.get_valid_amount("Annual income (RM)          : ")
    while True:
        total_relief = fn.get_valid_amount("Total eligible tax relief (RM): ")
        if total_relief <= annual_income:
            break
        print("  [i] Tax relief is higher than annual income; chargeable income will be RM 0.00.")
        if fn.get_yes_no("  Keep this relief amount? (Y/N): "):
            break

    # list -> dict
    record_list = fn.create_tax_record_list(user_id, annual_income, total_relief)
    record = fn.convert_list_to_dict(record_list)
    fn.display_tax_result(record)

    if fn.get_yes_no("\nSave this record to tax_records.csv? (Y/N): "):
        # dict -> DataFrame -> CSV
        saved, message = fn.save_records([record])
        print(f"  {'[OK]' if saved else '[!]'} {message}")
    else:
        print("  Record not saved.")


def user_menu(user_id):
    """Tax menu for a logged-in user."""
    while True:
        fn.print_header(f"TAX MENU - logged in as {user_id}")
        print("  1. Calculate my income tax (YA 2026)")
        print("  2. View my saved tax records")
        print("  3. Run the five tax calculation test cases (T01-T05)")
        print("  4. View saved test case records")
        print("  5. View YA 2026 tax rates")
        print("  6. Logout")
        choice = fn.get_menu_choice("Choose an option (1-6): ",
                                    ["1", "2", "3", "4", "5", "6"])

        if choice == "1":
            calculate_tax_menu(user_id)
        elif choice == "2":
            fn.display_records(fn.get_user_records(user_id),
                               f"SAVED TAX RECORDS OF {user_id}")
        elif choice == "3":
            fn.run_test_cases(user_id)
        elif choice == "4":
            fn.display_records(fn.get_test_case_records(), "SAVED TEST CASE RECORDS")
        elif choice == "5":
            fn.display_tax_rates()
        else:
            print(f"  Goodbye, {user_id}. You have been logged out.")
            return


def main():
    """Main menu loop."""
    fn.print_header("MALAYSIAN TAX INPUT PROGRAM (YA 2026)")
    while True:
        print("\nMAIN MENU")
        print("  1. Register (new user)")
        print("  2. Login (registered user)")
        print("  3. Exit")
        choice = fn.get_menu_choice("Choose an option (1-3): ", ["1", "2", "3"])

        if choice == "1":
            register_menu()
        elif choice == "2":
            user_id = login_menu()
            if user_id:                 # logged in
                user_menu(user_id)
        else:
            print("Thank you for using the Malaysian Tax Input Program. Goodbye!")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\nProgram stopped by user. Goodbye!")
