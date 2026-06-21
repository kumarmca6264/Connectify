from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
from typing import Optional, List
from app.models import Event, LedgerEntry, Reward

def get_event_by_id(db: Session, event_id: str) -> Optional[Event]:
    return db.query(Event).filter(Event.event_id == event_id).first()

def create_event(db: Session, event_data: dict) -> Event:
    db_event = Event(**event_data)
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event

def get_user_balance(db: Session, user_id: str) -> int:
    result = db.query(func.sum(LedgerEntry.points)).filter(LedgerEntry.user_id == user_id).scalar()
    return int(result) if result is not None else 0

def get_user_ledger(db: Session, user_id: str) -> List[LedgerEntry]:
    return db.query(LedgerEntry).filter(LedgerEntry.user_id == user_id).order_by(LedgerEntry.created_at.desc()).all()

def add_ledger_entry(db: Session, user_id: str, event_id: Optional[str], transaction_type: str, points: int) -> LedgerEntry:
    entry = LedgerEntry(
        user_id=user_id,
        event_id=event_id,
        transaction_type=transaction_type,
        points=points,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None)
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

def get_reward_by_name(db: Session, reward_name: str) -> Optional[Reward]:
    return db.query(Reward).filter(Reward.reward_name == reward_name).first()

def is_event_reversed(db: Session, event_id: str) -> bool:
    reversal = db.query(LedgerEntry).filter(
        LedgerEntry.event_id == event_id,
        LedgerEntry.transaction_type == "Reversal"
    ).first()
    return reversal is not None

def get_original_ledger_entry(db: Session, event_id: str) -> Optional[LedgerEntry]:
    return db.query(LedgerEntry).filter(
        LedgerEntry.event_id == event_id,
        LedgerEntry.transaction_type == "Credit"
    ).first()

def is_first_time_user(db: Session, user_id: str) -> bool:
    """Returns True if the user has no transaction events processed yet."""
    return db.query(Event).filter(Event.user_id == user_id).count() == 0
