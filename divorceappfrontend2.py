import os
from datetime import datetime
import requests

# Base URL dynamically pulled from environment variable or local default
BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

def api_post(endpoint: str, payload: dict):
    try:
        response = requests.post(f"{BASE_URL}{endpoint}", json=payload)
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"Could not connect to server at {BASE_URL}"}

def api_get(endpoint: str, params: dict = None):
    try:
        response = requests.get(f"{BASE_URL}{endpoint}", params=params)
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"Could not connect to server at {BASE_URL}"}

def register_user_cli():
    print("\n--- Register User ---")
    full_name = input("Full Name: ")
    national_id = input("National ID: ")
    address = input("Address: ")
    role = input("Role (Spouse/Legal Expert/Relative) [Spouse]: ") or "Spouse"
    
    payload = {"full_name": full_name, "national_id": national_id, "address": address, "role": role}
    res = api_post("/users/", payload)
    print("Response:", res)

def log_expense_cli():
    print("\n--- Log Expense ---")
    payer = input("Payer Name: ")
    category = input("Category (e.g. School Fees, Child Support): ")
    amount = float(input("Amount (KES): "))
    description = input("Description: ")

    payload = {"payer": payer, "category": category, "amount": amount, "description": description}
    res = api_post("/tracking/expenses", payload)
    print("Response:", res)

def generate_report_cli():
    print("\n--- Generate Court Report ---")
    national_id = input("Enter User National ID: ")
    res = api_get(f"/tracking/report/{national_id}")
    if "error" in res or "detail" in res:
        print("Error:", res)
        return

    print("\n" + "=" * 50)
    print(f"COURT REPORT FOR: {res['user_name']} (ID: {res['national_id']})")
    print(f"Generated At: {res['generated_at']}")
    print("-" * 50)
    print("Scheduled Events:")
    for ev in res.get("scheduled_events", []):
        print(f"  - {ev['date']}: {ev['title']} [{ev['event_type']}]")
    print("\nLogged Expenses:")
    for exp in res.get("logged_expenses", []):
        print(f"  - {exp['timestamp']} | {exp['category']}: KES {exp['amount']} (Paid by {exp['payer']})")
    print("-" * 50)
    print(f"TOTAL COMMITMENT: KES {res['total_financial_commitment_kes']}")
    print("=" * 50)

def main():
    print("=== KENYAN DIVORCE MANAGEMENT & ADVOCACY APP ===")
    while True:
        print("\nSelect Menu Option:")
        print("1. Register User")
        print("2. Log New Expense")
        print("3. View Court Report")
        print("4. Exit")
        
        choice = input("\nOption (1-4): ").strip()
        if choice == "1":
            register_user_cli()
        elif choice == "2":
            log_expense_cli()
        elif choice == "3":
            generate_report_cli()
        elif choice in ["4", "exit"]:
            print("Exiting application...")
            break
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    main()