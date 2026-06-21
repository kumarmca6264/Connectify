from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

class EventCreate(BaseModel):
    event_id: str = Field(..., min_length=1, description="Unique event identifier")
    user_id: str = Field(..., min_length=1, description="Unique user identifier")
    event_type: str = Field(..., min_length=1, description="Must be Deposit, Purchase, Referral, or Withdrawal")
    amount: float = Field(..., gt=0, description="Amount of transaction")
    timestamp: datetime = Field(..., description="Timestamp of the event")

class EventResponse(BaseModel):
    event_id: str
    user_id: str
    event_type: str
    amount: float
    timestamp: datetime
    points_awarded: int
    status: str

class BalanceResponse(BaseModel):
    user_id: str
    balance: int

class LedgerEntryResponse(BaseModel):
    ledger_id: int
    user_id: str
    event_id: Optional[str] = None
    transaction_type: str
    points: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class RedemptionRequest(BaseModel):
    user_id: str = Field(..., min_length=1, description="Unique user identifier")
    reward_name: str = Field(..., min_length=1, description="Name of reward to redeem")

class RedemptionResponse(BaseModel):
    user_id: str
    reward_name: str
    points_redeemed: int
    new_balance: int

class ReversalResponse(BaseModel):
    event_id: str
    points_reversed: int
    new_balance: int
    message: str
