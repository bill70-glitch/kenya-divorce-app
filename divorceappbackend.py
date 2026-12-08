from fastapi import Depends, FastAPI, HTTPException, Request,status
import os
from datetime import datetime, timedelta
from typing import Dict, List
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, Table
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session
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
# --- SQLAlchemy Database Setup ---
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./divorce_app.db")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# --- SQLAlchemy Database Table Models ---
user_connections = Table(
    "user_connections",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
    Column("connected_user_id", Integer, ForeignKey("users.id"), primary_key=True),
)


class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    national_id = Column(String, unique=True, index=True, nullable=False)
    address = Column(String, nullable=False)
    role = Column(String, nullable=False)

    connected_users = relationship(
        "UserDB",
        secondary=user_connections,
        primaryjoin=id == user_connections.c.user_id,
        secondaryjoin=id == user_connections.c.connected_user_id,
    )


class ConnectionRequestDB(Base):
    __tablename__ = "connection_requests"
    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(String, index=True, nullable=False)
    recipient_id = Column(String, index=True, nullable=False)
    status = Column(String, default="pending", nullable=False)


class CalendarEventDB(Base):
    __tablename__ = "calendar_events"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    date = Column(String, nullable=False)
    event_type = Column(String, nullable=False)


class ExpenseDB(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    payer = Column(String, index=True, nullable=False)
    description = Column(String, nullable=False)
    timestamp = Column(String, nullable=False)


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
# --- Object-Oriented Core System ---
class DivorceManagementSystem:
    def register_user(self, user: UserCreate, db: Session) -> dict:
        existing = db.query(UserDB).filter(UserDB.national_id == user.national_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="User with this National ID already exists.")

        db_user = UserDB(
            full_name=user.full_name,
            national_id=user.national_id,
            address=user.address,
            role=user.role,
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)

        return {
            "full_name": db_user.full_name,
            "national_id": db_user.national_id,
            "address": db_user.address,
            "role": db_user.role,
            "connected_users": [u.national_id for u in db_user.connected_users],
        }

    def send_connection_request(self, data: ConnectionRequest, db: Session) -> str:
        sender = db.query(UserDB).filter(UserDB.national_id == data.sender_id).first()
        recipient = db.query(UserDB).filter(UserDB.national_id == data.recipient_id).first()
        if not sender or not recipient:
            raise HTTPException(status_code=404, detail="Sender or Recipient not found.")

        existing_req = (
            db.query(ConnectionRequestDB)
            .filter(
                ConnectionRequestDB.sender_id == data.sender_id,
                ConnectionRequestDB.recipient_id == data.recipient_id,
                ConnectionRequestDB.status == "pending",
            )
            .first()
        )
        if existing_req:
            return "Connection request already pending."

        new_req = ConnectionRequestDB(
            sender_id=data.sender_id,
            recipient_id=data.recipient_id,
            status="pending",
        )
        db.add(new_req)
        db.commit()
        return f"Connection request successfully sent to {recipient.full_name}."

    def accept_connection_request(self, data: ConnectionRequest, db: Session) -> str:
        req = (
            db.query(ConnectionRequestDB)
            .filter(
                ConnectionRequestDB.sender_id == data.sender_id,
                ConnectionRequestDB.recipient_id == data.recipient_id,
                ConnectionRequestDB.status == "pending",
            )
            .first()
        )
        if not req:
            raise HTTPException(status_code=400, detail="No pending request found from this sender.")

        sender = db.query(UserDB).filter(UserDB.national_id == data.sender_id).first()
        recipient = db.query(UserDB).filter(UserDB.national_id == data.recipient_id).first()
        if not sender or not recipient:
            raise HTTPException(status_code=404, detail="Sender or Recipient not found.")

        if sender not in recipient.connected_users:
            recipient.connected_users.append(sender)
        if recipient not in sender.connected_users:
            sender.connected_users.append(recipient)

        req.status = "accepted"
        db.commit()
        return f"Successfully connected {recipient.full_name} and {sender.full_name}."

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

    def add_calendar_event(self, event: CalendarEventCreate, db: Session) -> dict:
        db_event = CalendarEventDB(
            title=event.title,
            date=event.date,
            event_type=event.event_type,
        )
        db.add(db_event)
        db.commit()
        db.refresh(db_event)
        return {
            "title": db_event.title,
            "date": db_event.date,
            "event_type": db_event.event_type,
        }

    def log_expense(self, expense: ExpenseCreate, db: Session) -> dict:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        db_expense = ExpenseDB(
            category=expense.category,
            amount=expense.amount,
            payer=expense.payer,
            description=expense.description,
            timestamp=ts,
        )
        db.add(db_expense)
        db.commit()
        db.refresh(db_expense)
        return {
            "category": db_expense.category,
            "amount": db_expense.amount,
            "payer": db_expense.payer,
            "description": db_expense.description,
            "timestamp": db_expense.timestamp,
        }

    def generate_court_report(self, national_id: str, db: Session) -> dict:
        user = db.query(UserDB).filter(UserDB.national_id == national_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        events = db.query(CalendarEventDB).all()
        expenses = db.query(ExpenseDB).all()
        total_spent = sum(item.amount for item in expenses)

        return {
            "user_name": user.full_name,
            "national_id": national_id,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "scheduled_events": [
                {"title": e.title, "date": e.date, "event_type": e.event_type}
                for e in events
            ],
            "logged_expenses": [
                {
                    "category": e.category,
                    "amount": e.amount,
                    "payer": e.payer,
                    "description": e.description,
                    "timestamp": e.timestamp,
                }
                for e in expenses
            ],
            "total_financial_commitment_kes": total_spent,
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
    return templates.TemplateResponse(request=request, name="index.html")
# --- API Endpoints ---
@app.post("/users/", status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    return system.register_user(user, db)


@app.post("/relations/request")
def send_connection_request(data: ConnectionRequest, db: Session = Depends(get_db)):
    return {"message": system.send_connection_request(data, db)}


@app.post("/relations/accept")
def accept_connection_request(data: ConnectionRequest, db: Session = Depends(get_db)):
    return {"message": system.accept_connection_request(data, db)}


@app.get("/advisory/guidance")
def get_legal_advisory(filing_date_str: str, is_amicable: bool = True):
    return system.get_legal_advisory(filing_date_str, is_amicable)


@app.post("/tracking/events")
def add_calendar_event(event: CalendarEventCreate, db: Session = Depends(get_db)):
    return {
        "message": "Calendar event added successfully",
        "event": system.add_calendar_event(event, db),
    }


@app.post("/tracking/expenses")
def log_expense(expense: ExpenseCreate, db: Session = Depends(get_db)):
    return {
        "message": "Expense logged successfully",
        "expense": system.log_expense(expense, db),
    }


@app.get("/tracking/report/{national_id}")
def generate_court_report(national_id: str, db: Session = Depends(get_db)):
    return system.generate_court_report(national_id, db)
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("divorceappbackend:app", host="0.0.0.0", port=port, reload=True)