import logging
from typing import Optional

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

def validate_mobile_number(number: str) -> bool:
    """Validate mobile number format"""
    # Basic validation - can be enhanced
    return number.replace('+', '').replace(' ', '').isdigit() and len(number) >= 10

def validate_age(age: int) -> bool:
    """Validate age (18-100)"""
    return 18 <= age <= 100

def calculate_compatibility_score(user1: dict, user2: dict) -> int:
    """Calculate compatibility score between two users"""
    score = 0
    
    # Age compatibility (closer age = higher score)
    age_diff = abs(user1['age'] - user2['age'])
    if age_diff <= 2:
        score += 30
    elif age_diff <= 5:
        score += 20
    elif age_diff <= 10:
        score += 10
    
    # Zodiac compatibility (placeholder)
    score += 20  # Base zodiac score
    
    # Bio length similarity
    bio1_len = len(user1.get('bio', ''))
    bio2_len = len(user2.get('bio', ''))
    if abs(bio1_len - bio2_len) <= 20:
        score += 10
    
    return min(score, 100)

def generate_ai_bio(user_data: dict) -> str:
    """Generate AI-crafted bio (placeholder function)"""
    # This is a placeholder - integrate with OpenAI API if needed
    base_bio = f"Hi! I'm {user_data['full_name']}, a {user_data['age']} year old {user_data['gender'].lower()}."
    
    interests = ["traveling", "reading", "music", "sports", "movies", "cooking"]
    import random
    user_interests = random.sample(interests, 2)
    
    return f"{base_bio} I enjoy {user_interests[0]} and {user_interests[1]}. Looking for meaningful connections! ✨"

def get_zodiac_sign(date_of_birth: str) -> str:
    """Get zodiac sign from date of birth (placeholder)"""
    # Simplified zodiac calculation
    # In production, implement proper zodiac calculation
    return "Leo"  # Placeholder
