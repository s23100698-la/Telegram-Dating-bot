import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    ADMIN_ID = int(os.getenv('ADMIN_ID', '0'))
    
    # Database configuration
    DB_NAME = "dating_bot.db"
    
    # Bot settings
    MAX_PROFILES_PER_MATCH = 5
    CHAT_SESSION_TIMEOUT = 3600  # 1 hour in seconds
