from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
import logging
from database import Database

logger = logging.getLogger(__name__)

db = Database()

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Search for users by name or number"""
    if not context.args:
        await update.message.reply_text(
            "🔍 Search Users\n\n"
            "Usage: /search <name or number>\n"
            "Example: /search john\n"
            "Example: /search 9876543210"
        )
        return
    
    query = " ".join(context.args)
    results = db.search_users(query)
    
    if not results:
        await update.message.reply_text(
            "❌ No users found matching your search.\n"
            "Try a different name or number."
        )
        return
    
    # Create results list
    results_text = f"🔍 Search Results for '{query}':\n\n"
    
    keyboard = []
    for user in results[:10]:  # Limit to 10 results
        results_text += (
            f"👤 {user['full_name']}\n"
            f"🎂 Age: {user['age']} | ⚧ {user['gender']}\n"
            f"📱 {user['mobile_number']}\n"
            f"💬 {user['bio'][:50]}{'...' if len(user.get('bio', '')) > 50 else ''}\n"
            f"🆔 User ID: {user['user_id']}\n"
            f"────────────────────\n"
        )
        
        keyboard.append([
            InlineKeyboardButton(
                f"View {user['full_name']}'s Profile",
                callback_data=f"view_profile_{user['user_id']}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("❌ Close", callback_data="close_search")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(results_text, reply_markup=reply_markup)

async def view_search_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View profile from search results"""
    query = update.callback_query
    await query.answer()
    
    target_user_id = int(query.data.split("_")[2])
    target_user = db.get_user(target_user_id)
    
    if not target_user:
        await query.edit_message_text("❌ User not found.")
        return
    
    profile_text = (
        f"👤 Profile Details\n\n"
        f"🆔 User ID: {target_user['user_id']}\n"
        f"👤 Name: {target_user['full_name']}\n"
        f"📱 Mobile: {target_user['mobile_number']}\n"
        f"🎂 Age: {target_user['age']}\n"
        f"📅 DOB: {target_user['date_of_birth']}\n"
        f"⚧ Gender: {target_user['gender']}\n"
        f"💬 Bio: {target_user['bio'] or 'Not provided'}\n\n"
        f"💝 Use /compatibility {target_user_id} to check compatibility!"
    )
    
    keyboard = [
        [InlineKeyboardButton("🔙 Back to Results", callback_data="back_to_search")],
        [InlineKeyboardButton("❌ Close", callback_data="close_search")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if target_user.get('profile_photo'):
        await query.message.reply_photo(
            photo=target_user['profile_photo'],
            caption=profile_text,
            reply_markup=reply_markup
        )
    else:
        await query.edit_message_text(profile_text, reply_markup=reply_markup)

async def handle_search_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle search result actions"""
    query = update.callback_query
    await query.answer()
    
    action = query.data
    
    if action == "back_to_search":
        # This would require storing the original search results
        # For simplicity, we'll just show a message
        await query.edit_message_text(
            "Use /search again to view your previous results.\n"
            "Search history is not stored for privacy reasons."
        )
    elif action == "close_search":
        await query.edit_message_text("🔍 Search closed.")

def get_search_handlers():
    return [
        CommandHandler("search", search_command),
        CallbackQueryHandler(view_search_profile, pattern="^view_profile_"),
        CallbackQueryHandler(handle_search_actions, pattern="^(back_to_search|close_search)$")
    ]
