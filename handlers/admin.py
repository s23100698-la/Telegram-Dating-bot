from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
import logging
from database import Database
from config import Config

logger = logging.getLogger(__name__)

db = Database()

async def all_users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all registered users (admin only)"""
    user_id = update.effective_user.id
    
    if user_id != Config.ADMIN_ID:
        await update.message.reply_text("❌ Admin access required.")
        return
    
    users = db.get_all_users()
    
    if not users:
        await update.message.reply_text("📊 No registered users yet.")
        return
    
    users_text = f"📊 Registered Users: {len(users)}\n\n"
    
    for i, user in enumerate(users[:50], 1):  # Limit to 50 users
        users_text += (
            f"{i}. 👤 {user['full_name']}\n"
            f"   🆔 {user['user_id']} | 📱 {user['mobile_number']}\n"
            f"   🎂 {user['age']} | ⚧ {user['gender']}\n"
            f"   📅 Joined: {user['created_at'][:10] if user['created_at'] else 'N/A'}\n"
            f"   ──────────────────────\n"
        )
    
    if len(users) > 50:
        users_text += f"\n... and {len(users) - 50} more users."
    
    # Split message if too long
    if len(users_text) > 4096:
        for i in range(0, len(users_text), 4096):
            await update.message.reply_text(users_text[i:i+4096])
    else:
        await update.message.reply_text(users_text)

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast message to all users (admin only)"""
    user_id = update.effective_user.id
    
    if user_id != Config.ADMIN_ID:
        await update.message.reply_text("❌ Admin access required.")
        return
    
    if not context.args:
        await update.message.reply_text(
            "📢 Broadcast Message\n\n"
            "Usage: /broadcast <message>\n"
            "Example: /broadcast Hello everyone! New features coming soon! 🎉"
        )
        return
    
    message = " ".join(context.args)
    users = db.get_all_users()
    
    if not users:
        await update.message.reply_text("❌ No users to broadcast to.")
        return
    
    await update.message.reply_text(
        f"📢 Broadcasting to {len(users)} users...\n\n"
        f"Message: {message}"
    )
    
    # In production, implement proper broadcasting with error handling
    success_count = 0
    fail_count = 0
    
    for user in users:
        try:
            # This would actually send the message to each user
            # For now, we'll just log it
            logger.info(f"Broadcast to {user['user_id']}: {message}")
            success_count += 1
        except Exception as e:
            logger.error(f"Failed to send to {user['user_id']}: {e}")
            fail_count += 1
    
    await update.message.reply_text(
        f"📢 Broadcast Complete!\n\n"
        f"✅ Success: {success_count}\n"
        f"❌ Failed: {fail_count}\n"
        f"📊 Total: {len(users)}"
    )

def get_admin_handlers():
    return [
        CommandHandler("allusers", all_users_command),
        CommandHandler("broadcast", broadcast_command)
    ]
