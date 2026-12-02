import os
from datetime import datetime, timedelta
from typing import Dict, List
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# --- Pydantic Data Models ---
class UserCreate(BaseModel):
    full_name: str
    national_id: str
    address: str
    role: str = "Spouse"

class ConnectionRequest(BaseModel):
    sender_id: str
    recipient_id: str

class CalendarEventCreate(BaseModel):
    title: str
    date: str  # Format: YYYY-MM-DD
    event_type: str

class ExpenseCreate(BaseModel):
    category: str
    amount: float
    payer: str
    description: str

# --- Object-Oriented Core System ---
class DivorceManagementSystem:
    def __init__(self):
        self.users_db: Dict[str, dict] = {}
        self.requests_db: Dict[str, List[str]] = {}
        self.calendar_events_db: List[dict] = []
        self.expenses_db: List[dict] = []

    def register_user(self, user: UserCreate) -> dict:
        if user.national_id in self.users_db:
            raise HTTPException(status_code=400, detail="User with this National ID already exists.")
        
        self.users_db[user.national_id] = {
            "full_name": user.full_name,
            "national_id": user.national_id,
            "address": user.address,
            "role": user.role,
            "connected_users": []
        }
        return self.users_db[user.national_id]

    def send_connection_request(self, data: ConnectionRequest) -> str:
        if data.sender_id not in self.users_db or data.recipient_id not in self.users_db:
            raise HTTPException(status_code=404, detail="Sender or Recipient not found.")
        
        if data.recipient_id not in self.requests_db:
            self.requests_db[data.recipient_id] = []
        
        if data.sender_id in self.requests_db[data.recipient_id]:
            return "Connection request already pending."
            
        self.requests_db[data.recipient_id].append(data.sender_id)
        return f"Connection request successfully sent to {self.users_db[data.recipient_id]['full_name']}."

    def accept_connection_request(self, data: ConnectionRequest) -> str:
        if data.recipient_id in self.requests_db and data.sender_id in self.requests_db[data.recipient_id]:
            self.requests_db[data.recipient_id].remove(data.sender_id)
            self.users_db[data.recipient_id]["connected_users"].append(data.sender_id)
            self.users_db[data.sender_id]["connected_users"].append(data.recipient_id)
            return f"Successfully connected {self.users_db[data.recipient_id]['full_name']} and {self.users_db[data.sender_id]['full_name']}."
        
        raise HTTPException(status_code=400, detail="No pending request found from this sender.")

    def get_legal_advisory(self, filing_date_str: str, is_amicable: bool = True) -> dict:
        try:
            filing_date = datetime.strptime(filing_date_str, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")
        
        waiting_days = 60
        expected_decree_date = filing_date + timedelta(days=waiting_days)
        
        if is_amicable:
            guidance = [
                "Disclose all assets transparently.",
                "Agree on co-parenting schedules and visitation rights.",
                "Submit agreed terms to court to minimize legal fees and delays."
            ]
        else:
            guidance = [
                "Compile evidence for litigation dates, business interests, and asset ownership.",
                "Use built-in tracking tools to document parenting time and expenses.",
                "Consult legal experts via the app advisory module."
            ]
            
        return {
            "filing_date": filing_date_str,
            "mandatory_waiting_period_days": waiting_days,
            "expected_decree_date": expected_decree_date.strftime("%Y-%m-%d"),
            "is_amicable": is_amicable,
            "advisory_guidance": guidance
        }

    def add_calendar_event(self, event: CalendarEventCreate) -> dict:
        event_data = event.model_dump()
        self.calendar_events_db.append(event_data)
        return event_data

    def log_expense(self, expense: ExpenseCreate) -> dict:
        expense_data = expense.model_dump()
        expense_data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.expenses_db.append(expense_data)
        return expense_data

    def generate_court_report(self, national_id: str) -> dict:
        if national_id not in self.users_db:
            raise HTTPException(status_code=404, detail="User not found.")
        
        user = self.users_db[national_id]
        total_spent = sum(item["amount"] for item in self.expenses_db)
        
        return {
            "user_name": user["full_name"],
            "national_id": national_id,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "scheduled_events": self.calendar_events_db,
            "logged_expenses": self.expenses_db,
            "total_financial_commitment_kes": total_spent
        }

# --- Initialize App & OOP Object ---
app = FastAPI(title="Kenyan Divorce Management API")
system = DivorceManagementSystem()
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Web Frontend Route ---
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# --- API Endpoints ---
@app.post("/users/", status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate):
    created_user = system.register_user(user)
    return {"message": "User registered successfully", "user": created_user}

@app.post("/relations/request")
def send_connection_request(data: ConnectionRequest):
    return {"message": system.send_connection_request(data)}

@app.post("/relations/accept")
def accept_connection_request(data: ConnectionRequest):
    return {"message": system.accept_connection_request(data)}

@app.get("/advisory/guidance")
def get_legal_advisory(filing_date_str: str, is_amicable: bool = True):
    return system.get_legal_advisory(filing_date_str, is_amicable)

@app.post("/tracking/events")
def add_calendar_event(event: CalendarEventCreate):
    return {"message": "Calendar event added successfully", "event": system.add_calendar_event(event)}

@app.post("/tracking/expenses")
def log_expense(expense: ExpenseCreate):
    return {"message": "Expense logged successfully", "expense": system.log_expense(expense)}

@app.get("/tracking/report/{national_id}")
def generate_court_report(national_id: str):
    return system.generate_court_report(national_id)

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("divorceappbackend:app", host="0.0.0.0", port=port, reload=True)