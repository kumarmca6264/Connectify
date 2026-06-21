import json
import os
from datetime import datetime

# Path to the config file relative to this file
CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config",
    "rules_config.json"
)

def load_rules_config() -> dict:
    """Loads the rules configuration from JSON, with hardcoded fallbacks."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # Secure fallback defaults
        return {
            "base_points": {
                "Deposit": 10,
                "Purchase": 5,
                "Referral": 20,
                "Withdrawal": 2
            },
            "bonus_rules": {
                "weekend_multiplier": {
                    "enabled": true,
                    "multiplier": 2
                },
                "first_time_bonus": {
                    "enabled": true,
                    "points": 15
                }
            },
            "max_points_cap": 50
        }

def calculate_points(event_type: str, timestamp: datetime, is_first_time: bool = False) -> int:
    """
    Calculates final points for a transaction event based on:
    - Base points per event type loaded from config
    - Stackable weekend multiplier loaded from config
    - Stackable first-time user bonus loaded from config
    - Max points cap loaded from config
    """
    config = load_rules_config()
    
    base_points_map = config.get("base_points", {})
    if event_type not in base_points_map:
        raise ValueError(f"Invalid event type: {event_type}")
        
    base = base_points_map[event_type]
    
    # Calculate base points * multiplier
    multiplier = 1
    bonus_rules = config.get("bonus_rules", {})
    
    # Apply weekend multiplier if enabled
    weekend_rule = bonus_rules.get("weekend_multiplier", {})
    if weekend_rule.get("enabled", False):
        if timestamp.weekday() in (5, 6):  # Saturday (5) or Sunday (6)
            multiplier = weekend_rule.get("multiplier", 2)
            
    points = base * multiplier
    
    # Apply stackable first-time user bonus if user is new
    first_time_rule = bonus_rules.get("first_time_bonus", {})
    if is_first_time and first_time_rule.get("enabled", False):
        points += first_time_rule.get("points", 0)
    
    # Cap final points
    cap = config.get("max_points_cap", 50)
    if points > cap:
        points = cap
        
    return points
