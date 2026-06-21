import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request, Security
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.security.api_key import APIKeyHeader
from sqlalchemy.orm import Session

from app.database import engine, Base, SessionLocal, get_db
from app.models import Reward
from app import models, schemas, crud, rules

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def get_api_key(header_value: str = Security(api_key_header)):
    secret_key = os.environ.get("CONNECTIFY_API_KEY", "connectify-secret-key-123")
    if not header_value or header_value != secret_key:
        raise LoyaltyException(status_code=401, message="Unauthorized: Invalid API Key")
    return header_value

class LoyaltyException(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message

def seed_rewards(db: Session):
    """Pre-populate the database with the required sample rewards."""
    sample_rewards = [
        {"reward_name": "Coffee Coupon", "cost": 50},
        {"reward_name": "Movie Ticket", "cost": 100},
        {"reward_name": "Gift Card", "cost": 200},
    ]
    for r_data in sample_rewards:
        exists = db.query(Reward).filter(Reward.reward_name == r_data["reward_name"]).first()
        if not exists:
            db.add(Reward(**r_data))
    db.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create all tables
    Base.metadata.create_all(bind=engine)
    # Seed rewards
    db = SessionLocal()
    try:
        seed_rewards(db)
    finally:
        db.close()
    yield

app = FastAPI(
    title="Loyalty Points Engine",
    description="A backend REST API service that manages customer transaction events, points calculation, immutable ledgers, reward redemption, and event reversals.",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def read_dashboard():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(current_dir, "index.html")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    return HTMLResponse(content=content)

@app.exception_handler(LoyaltyException)
async def loyalty_exception_handler(request: Request, exc: LoyaltyException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": exc.message}
    )

@app.post("/events", response_model=schemas.EventResponse, status_code=201)
async def process_event(event: schemas.EventCreate, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # 1. Validate event type
    valid_event_types = ["Deposit", "Purchase", "Referral", "Withdrawal"]
    if event.event_type not in valid_event_types:
        raise LoyaltyException(status_code=400, message="Invalid event type")
    
    # 2. Check for duplicate event (Idempotency)
    existing_event = crud.get_event_by_id(db, event.event_id)
    if existing_event:
        raise LoyaltyException(status_code=409, message="Event already processed")
        
    # 3. Calculate points (applying stackable first-time user bonus if user is new)
    is_first_time = crud.is_first_time_user(db, event.user_id)
    try:
        points = rules.calculate_points(event.event_type, event.timestamp, is_first_time=is_first_time)
    except ValueError as e:
        raise LoyaltyException(status_code=400, message=str(e))
        
    # 4. Save Event
    event_dict = event.model_dump()
    crud.create_event(db, event_dict)
    
    # 5. Add Ledger entry (Credit points)
    crud.add_ledger_entry(
        db=db,
        user_id=event.user_id,
        event_id=event.event_id,
        transaction_type="Credit",
        points=points
    )
    
    return schemas.EventResponse(
        event_id=event.event_id,
        user_id=event.user_id,
        event_type=event.event_type,
        amount=event.amount,
        timestamp=event.timestamp,
        points_awarded=points,
        status="processed"
    )

@app.get("/users/{user_id}/balance", response_model=schemas.BalanceResponse)
async def get_balance(user_id: str, db: Session = Depends(get_db)):
    balance = crud.get_user_balance(db, user_id)
    return schemas.BalanceResponse(user_id=user_id, balance=balance)

@app.get("/users/{user_id}/ledger", response_model=list[schemas.LedgerEntryResponse])
async def get_ledger(user_id: str, db: Session = Depends(get_db)):
    entries = crud.get_user_ledger(db, user_id)
    return [
        schemas.LedgerEntryResponse(
            ledger_id=entry.id,
            user_id=entry.user_id,
            event_id=entry.event_id,
            transaction_type=entry.transaction_type,
            points=entry.points,
            created_at=entry.created_at
        )
        for entry in entries
    ]

@app.post("/redeem", response_model=schemas.RedemptionResponse)
async def redeem_reward(req: schemas.RedemptionRequest, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # 1. Get the reward
    reward = crud.get_reward_by_name(db, req.reward_name)
    if not reward:
        raise LoyaltyException(status_code=404, message="Reward not found")
        
    # 2. Check current balance
    balance = crud.get_user_balance(db, req.user_id)
    if balance < reward.cost:
        raise LoyaltyException(status_code=400, message="Insufficient points")
        
    # 3. Create debit ledger entry (points cost is negative)
    crud.add_ledger_entry(
        db=db,
        user_id=req.user_id,
        event_id=None,
        transaction_type="Debit",
        points=-reward.cost
    )
    
    new_balance = balance - reward.cost
    
    return schemas.RedemptionResponse(
        user_id=req.user_id,
        reward_name=req.reward_name,
        points_redeemed=reward.cost,
        new_balance=new_balance
    )

@app.post("/reverse/{event_id}", response_model=schemas.ReversalResponse)
async def reverse_event(event_id: str, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # 1. Get original event
    event = crud.get_event_by_id(db, event_id)
    if not event:
        raise LoyaltyException(status_code=404, message="Event not found")
        
    # 2. Check if already reversed
    if crud.is_event_reversed(db, event_id):
        raise LoyaltyException(status_code=400, message="Event already reversed")
        
    # 3. Get original ledger entry
    original_ledger = crud.get_original_ledger_entry(db, event_id)
    if not original_ledger:
        raise LoyaltyException(status_code=404, message="Original ledger entry not found")
        
    # 4. Add Reversal ledger entry (points equal to negative of original credit points)
    reversal_points = -original_ledger.points
    crud.add_ledger_entry(
        db=db,
        user_id=event.user_id,
        event_id=event_id,
        transaction_type="Reversal",
        points=reversal_points
    )
    
    new_balance = crud.get_user_balance(db, event.user_id)
    
    return schemas.ReversalResponse(
        event_id=event_id,
        points_reversed=abs(reversal_points),
        new_balance=new_balance,
        message="Event reversed successfully"
    )
