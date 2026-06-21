from datetime import datetime
import pytest
from app.rules import calculate_points

def test_base_points_weekday():
    # 2026-06-22 is a Monday (weekday)
    weekday = datetime(2026, 6, 22, 12, 0, 0)
    
    assert calculate_points("Deposit", weekday) == 10
    assert calculate_points("Purchase", weekday) == 5
    assert calculate_points("Referral", weekday) == 20
    assert calculate_points("Withdrawal", weekday) == 2

def test_weekend_multiplier():
    # 2026-06-20 is a Saturday (weekend)
    saturday = datetime(2026, 6, 20, 12, 0, 0)
    # 2026-06-21 is a Sunday (weekend)
    sunday = datetime(2026, 6, 21, 12, 0, 0)
    
    assert calculate_points("Deposit", saturday) == 20
    assert calculate_points("Purchase", saturday) == 10
    assert calculate_points("Referral", saturday) == 40
    assert calculate_points("Withdrawal", saturday) == 4
    
    assert calculate_points("Deposit", sunday) == 20
    assert calculate_points("Purchase", sunday) == 10
    assert calculate_points("Referral", sunday) == 40
    assert calculate_points("Withdrawal", sunday) == 4

def test_invalid_event_type():
    weekday = datetime(2026, 6, 22, 12, 0, 0)
    with pytest.raises(ValueError, match="Invalid event type"):
        calculate_points("InvalidType", weekday)

def test_point_capping(monkeypatch):
    # Mock load_rules_config to return custom config with base points = 30
    import app.rules
    
    def mock_load_rules_config():
        return {
            "base_points": {
                "BigPromo": 30
            },
            "bonus_rules": {
                "weekend_multiplier": {
                    "enabled": True,
                    "multiplier": 2
                }
            },
            "max_points_cap": 50
        }
        
    monkeypatch.setattr(app.rules, "load_rules_config", mock_load_rules_config)
    
    saturday = datetime(2026, 6, 20, 12, 0, 0)
    assert calculate_points("BigPromo", saturday) == 50
