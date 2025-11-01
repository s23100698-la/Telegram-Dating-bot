from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
import logging
from database import Database

logger = logging.getLogger(__name__)

db = Database()

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user profile"""
    user_id = update.effective_user.id
    
    user = db.get_user(user_id)
    if not user:
        await update.message.reply_text(
            "❌ You're not registered yet! Use /start to create your profile."
        )
        return
    
    profile_text = (
        "👤 Your Profile\n\n"
        f"🆔 User ID: {user['user_id']}\n"
        f"👤 Name: {user['full_name']}\n"
        f"📱 Mobile: {user['mobile_number']}\n"
        f"🎂 Age: {user['age']}\n"
        f"📅 DOB: {user['date_of_birth']}\n"
        f"⚧ Gender: {user['gender']}\n"
        f"💬 Bio: {user['bio'] or 'Not provided'}\n"
        f"📅 Joined: {user['created_at'][:10] if user['created_at'] else 'N/A'}\n\n"
        "Use /match to find potential matches! 💕"
    )
    
    if user['profile_photo']:
        await update.message.reply_photo(
            photo=user['profile_photo'],
            caption=profile_text
        )
    else:
        await update.message.reply_text(profile_text)

def get_profile_handlers():
    return [CommandHandler("profile", profile_command)]
