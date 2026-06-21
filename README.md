# Loyalty Points Engine

A backend REST API service built with **FastAPI**, **SQLAlchemy**, and **SQLite**. The system processes transaction events, calculates points according to configurable business rules, maintains an immutable ledger, supports reward redemptions, and handles transaction reversals with full audit logs.

> [!IMPORTANT]
> The engineering take-home assignment write-up detailing design decisions, trade-offs, and AI tool usage is available in:
> **[writeup.md](file:///e:/Kumar/Connectify/writeup.md)**

---

## Features

- **Event Ingestion & Processing**: Process transaction events (`Deposit`, `Purchase`, `Referral`, `Withdrawal`) and automatically award points.
- **Idempotency (Duplicate Prevention)**: Rejects duplicate event submissions (identifying by `event_id`) with `HTTP 409 Conflict`.
- **Rules Engine**:
  - Base rules per event type:
    - `Deposit` = 10 points
    - `Purchase` = 5 points
    - `Referral` = 20 points
    - `Withdrawal` = 2 points
  - Weekend multiplier: Saturday and Sunday events receive a `2x` multiplier.
  - Points Cap: Points awarded per event are capped at `50` points.
- **Immutable Ledger**: Supports `Credit`, `Debit`, and `Reversal` transactions. Balances are derived directly from the ledger logs, ensuring auditability and history integrity.
- **Rewards Redemption**: Users can redeem their points for rewards (`Coffee Coupon` = 50 pts, `Movie Ticket` = 100 pts, `Gift Card` = 200 pts) with real-time balance validation.
- **Event Reversal**: Reverses previously processed events (adds a `Reversal` ledger entry with negative points and keeps original transaction history intact).
- **Interactive Documentation**: Swagger UI documentation out-of-the-box.

---

## Directory Structure

```text
connectify/
├── app/
│   ├── __init__.py      # Package indicator
│   ├── database.py      # SQLAlchemy engine and session setup
│   ├── models.py        # SQLAlchemy models (Events, Ledger, Rewards)
│   ├── schemas.py       # Pydantic schemas (request/response validation)
│   ├── rules.py         # Points calculation logic (Rules Engine)
│   ├── crud.py          # Database operations layer
│   ├── index.html       # Admin dashboard HTML template
│   └── main.py          # FastAPI application & endpoint routing
├── config/
│   └── rules_config.json# Configurable business rules config file
├── tests/
│   ├── __init__.py      # Testing package indicator
│   ├── test_rules.py    # Unit tests for points calculations
│   └── test_endpoints.py# Integration tests for REST API endpoints
├── requirements.txt     # List of python package dependencies
├── writeup.md           # Assignment design decisions & AI write-up
└── README.md            # Project description and guide
```

---

## Getting Started

### Prerequisites

- Python 3.8+ (tested on Python 3.13)
- `pip` package manager

### Installation

1. Clone or navigate to the project directory:
   ```bash
   cd Connectify
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Running the Application

Start the FastAPI development server:

```bash
python -m uvicorn app.main:app --reload
```

Once running, the following pages are available:
- **API Swagger Documentation**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Alternative ReDoc Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## API Endpoints

### 1. Process Event
- **URL**: `POST /events`
- **Request Body**:
  ```json
  {
    "event_id": "EVT-100",
    "user_id": "USER-99",
    "event_type": "Referral",
    "amount": 0.0,
    "timestamp": "2026-06-20T15:00:00"
  }
  ```
- **Response** (201 Created):
  ```json
  {
    "event_id": "EVT-100",
    "user_id": "USER-99",
    "event_type": "Referral",
    "amount": 0.0,
    "timestamp": "2026-06-20T15:00:00",
    "points_awarded": 40,
    "status": "processed"
  }
  ```

### 2. Get User Balance
- **URL**: `GET /users/{user_id}/balance`
- **Response**:
  ```json
  {
    "user_id": "USER-99",
    "balance": 40
  }
  ```

### 3. Get User Ledger
- **URL**: `GET /users/{user_id}/ledger`
- **Response**:
  ```json
  [
    {
      "ledger_id": 1,
      "user_id": "USER-99",
      "event_id": "EVT-100",
      "transaction_type": "Credit",
      "points": 40,
      "created_at": "2026-06-20T15:53:15"
    }
  ]
  ```

### 4. Redeem Reward
- **URL**: `POST /redeem`
- **Request Body**:
  ```json
  {
    "user_id": "USER-99",
    "reward_name": "Coffee Coupon"
  }
  ```
- **Response**:
  ```json
  {
    "user_id": "USER-99",
    "reward_name": "Coffee Coupon",
    "points_redeemed": 50,
    "new_balance": 10
  }
  ```

### 5. Reverse Event
- **URL**: `POST /reverse/{event_id}`
- **Response**:
  ```json
  {
    "event_id": "EVT-100",
    "points_reversed": 40,
    "new_balance": 0,
    "message": "Event reversed successfully"
  }
  ```

---

## Testing

Execute the test suite to run both unit and integration tests:

```bash
python -m pytest
```

The test coverage covers:
- Rules calculation weekend multiplier & maximum point capping logic.
- Event submission and duplicate idempotency response verification.
- Insufficient points & missing reward errors during redemptions.
- Event reversal and duplicate reversal prevention workflows.
