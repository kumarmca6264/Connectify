import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app, seed_rewards

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(name="session")
def session_fixture():
    # Setup test database tables
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    # Seed the sample rewards
    seed_rewards(db)
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(name="client")
def client_fixture(session):
    from app.main import get_api_key
    def override_get_db():
        try:
            yield session
        finally:
            pass
    def override_get_api_key():
        return "mocked-api-key"
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_api_key] = override_get_api_key
    yield TestClient(app)
    app.dependency_overrides.clear()

def test_process_event_success(client):
    # Weekday event (Monday, 2026-06-22)
    payload = {
        "event_id": "EVT-001",
        "user_id": "USER-A",
        "event_type": "Deposit",
        "amount": 100.0,
        "timestamp": "2026-06-22T12:00:00"
    }
    response = client.post("/events", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["event_id"] == "EVT-001"
    # Weekday Deposit: 10 base points + 15 first-time user bonus = 25 pts
    assert data["points_awarded"] == 25
    assert data["status"] == "processed"

def test_process_event_duplicate_idempotency(client):
    payload = {
        "event_id": "EVT-DUP",
        "user_id": "USER-A",
        "event_type": "Purchase",
        "amount": 50.0,
        "timestamp": "2026-06-22T12:00:00"
    }
    # First submit
    res1 = client.post("/events", json=payload)
    assert res1.status_code == 201
    
    # Second submit
    res2 = client.post("/events", json=payload)
    assert res2.status_code == 409
    assert res2.json() == {"message": "Event already processed"}

def test_process_event_invalid_type(client):
    payload = {
        "event_id": "EVT-INV",
        "user_id": "USER-A",
        "event_type": "Transfer",  # Unsupported event type
        "amount": 50.0,
        "timestamp": "2026-06-22T12:00:00"
    }
    response = client.post("/events", json=payload)
    assert response.status_code == 400
    assert response.json() == {"message": "Invalid event type"}

def test_weekend_bonus_calculation(client):
    # Saturday event (2026-06-20)
    payload = {
        "event_id": "EVT-SAT",
        "user_id": "USER-A",
        "event_type": "Referral",
        "amount": 10.0,  # Must be positive
        "timestamp": "2026-06-20T12:00:00"
    }
    response = client.post("/events", json=payload)
    assert response.status_code == 201
    data = response.json()
    # Referral base 20 * 2 multiplier = 40 + 15 first-time user bonus = 55 -> capped at 50
    assert data["points_awarded"] == 50

def test_get_balance_and_ledger(client):
    user_id = "USER-LEDGER-TEST"
    
    # Check initial balance is 0
    res_bal1 = client.get(f"/users/{user_id}/balance")
    assert res_bal1.status_code == 200
    assert res_bal1.json() == {"user_id": user_id, "balance": 0}
    
    # Submit first event (weekday deposit = 10 pts + 15 first-time bonus = 25 pts)
    client.post("/events", json={
        "event_id": "E1",
        "user_id": user_id,
        "event_type": "Deposit",
        "amount": 10.0,
        "timestamp": "2026-06-22T12:00:00"
    })
    
    # Submit second event (weekend purchase = 10 pts, not first-time anymore)
    client.post("/events", json={
        "event_id": "E2",
        "user_id": user_id,
        "event_type": "Purchase",
        "amount": 20.0,
        "timestamp": "2026-06-21T12:00:00"
    })
    
    # Check balance is 35
    res_bal2 = client.get(f"/users/{user_id}/balance")
    assert res_bal2.status_code == 200
    assert res_bal2.json()["balance"] == 35
    
    # Check ledger list
    res_ledger = client.get(f"/users/{user_id}/ledger")
    assert res_ledger.status_code == 200
    ledger_entries = res_ledger.json()
    assert len(ledger_entries) == 2
    assert ledger_entries[0]["event_id"] == "E2"
    assert ledger_entries[0]["points"] == 10
    assert ledger_entries[1]["event_id"] == "E1"
    assert ledger_entries[1]["points"] == 25

def test_redeem_reward_validation_and_success(client):
    user_id = "USER-REDEEM"
    
    # Try to redeem Gift Card (cost 200) with 0 balance
    res_err1 = client.post("/redeem", json={"user_id": user_id, "reward_name": "Gift Card"})
    assert res_err1.status_code == 400
    assert res_err1.json() == {"message": "Insufficient points"}
    
    # Try to redeem non-existent reward
    res_err2 = client.post("/redeem", json={"user_id": user_id, "reward_name": "Tesla Model S"})
    assert res_err2.status_code == 404
    assert res_err2.json() == {"message": "Reward not found"}
    
    # Add points by submitting events: 5 weekend referrals
    # 1st referral: 20 * 2 = 40 + 15 first-time bonus = 55 (capped at 50)
    # 2nd, 3rd, 4th, 5th referrals: 40 points each
    # Total points = 50 + 40 * 4 = 210 points
    for i in range(5):
        client.post("/events", json={
            "event_id": f"REF-{i}",
            "user_id": user_id,
            "event_type": "Referral",
            "amount": 10.0,
            "timestamp": "2026-06-20T12:00:00"
        })
        
    # Balance should be 210
    assert client.get(f"/users/{user_id}/balance").json()["balance"] == 210
    
    # Redeem Coffee Coupon (cost 50)
    res_coffee = client.post("/redeem", json={"user_id": user_id, "reward_name": "Coffee Coupon"})
    assert res_coffee.status_code == 200
    data_coffee = res_coffee.json()
    assert data_coffee["points_redeemed"] == 50
    assert data_coffee["new_balance"] == 160
    
    # Ledger should show the debit entry
    ledger = client.get(f"/users/{user_id}/ledger").json()
    assert ledger[0]["transaction_type"] == "Debit"
    assert ledger[0]["points"] == -50
    assert ledger[0]["event_id"] is None

def test_event_reversal_workflow(client):
    user_id = "USER-REVERSAL"
    event_id = "EVT-REVERSE-ME"
    
    # Try to reverse non-existent event
    res_err1 = client.post(f"/reverse/{event_id}")
    assert res_err1.status_code == 404
    assert res_err1.json() == {"message": "Event not found"}
    
    # Post the event (weekday Referral = 20 points + 15 first-time bonus = 35 pts)
    client.post("/events", json={
        "event_id": event_id,
        "user_id": user_id,
        "event_type": "Referral",
        "amount": 5.0,
        "timestamp": "2026-06-22T12:00:00"
    })
    
    # Reverse the event
    res_rev = client.post(f"/reverse/{event_id}")
    assert res_rev.status_code == 200
    data_rev = res_rev.json()
    assert data_rev["event_id"] == event_id
    assert data_rev["points_reversed"] == 35
    assert data_rev["new_balance"] == 0
    assert data_rev["message"] == "Event reversed successfully"
    
    # Check ledger includes credit and reversal entries
    ledger = client.get(f"/users/{user_id}/ledger").json()
    assert len(ledger) == 2
    assert ledger[0]["transaction_type"] == "Reversal"
    assert ledger[0]["points"] == -35
    assert ledger[1]["transaction_type"] == "Credit"
    assert ledger[1]["points"] == 35
    
    # Try to reverse the same event again
    res_err2 = client.post(f"/reverse/{event_id}")
    assert res_err2.status_code == 400
    assert res_err2.json() == {"message": "Event already reversed"}

def test_api_key_authentication(session):
    def override_get_db():
        yield session
    app.dependency_overrides[get_db] = override_get_db
    
    # Try unauthorized request
    client = TestClient(app)
    payload = {
        "event_id": "EVT-AUTH-TEST",
        "user_id": "USER-AUTH",
        "event_type": "Deposit",
        "amount": 10.0,
        "timestamp": "2026-06-22T12:00:00"
    }
    response = client.post("/events", json=payload)
    assert response.status_code == 401
    assert response.json() == {"message": "Unauthorized: Invalid API Key"}
    
    # Authorized request with header X-API-Key
    headers = {"X-API-Key": "connectify-secret-key-123"}
    response = client.post("/events", json=payload, headers=headers)
    assert response.status_code == 201
    
    app.dependency_overrides.clear()

def test_first_time_user_bonus(client):
    # First event for USER-FIRST (Weekday Deposit = 10 pts + 15 first-time bonus = 25 pts)
    payload1 = {
        "event_id": "EVT-F1",
        "user_id": "USER-FIRST",
        "event_type": "Deposit",
        "amount": 10.0,
        "timestamp": "2026-06-22T12:00:00"
    }
    res1 = client.post("/events", json=payload1)
    assert res1.status_code == 201
    assert res1.json()["points_awarded"] == 25  # 10 base + 15 bonus
    
    # Second event for USER-FIRST (Weekday Deposit = 10 pts, no first-time bonus)
    payload2 = {
        "event_id": "EVT-F2",
        "user_id": "USER-FIRST",
        "event_type": "Deposit",
        "amount": 10.0,
        "timestamp": "2026-06-22T13:00:00"
    }
    res2 = client.post("/events", json=payload2)
    assert res2.status_code == 201
    assert res2.json()["points_awarded"] == 10

def test_validation_constraints(client):
    # Try negative amount (should fail)
    payload1 = {
        "event_id": "EVT-VAL-1",
        "user_id": "USER-VAL",
        "event_type": "Deposit",
        "amount": -5.0, # Negative amount
        "timestamp": "2026-06-22T12:00:00"
    }
    res1 = client.post("/events", json=payload1)
    assert res1.status_code == 422
    
    # Try empty user_id (should fail)
    payload2 = {
        "event_id": "EVT-VAL-2",
        "user_id": "", # Empty user_id
        "event_type": "Deposit",
        "amount": 10.0,
        "timestamp": "2026-06-22T12:00:00"
    }
    res2 = client.post("/events", json=payload2)
    assert res2.status_code == 422
