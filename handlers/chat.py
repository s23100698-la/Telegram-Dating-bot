from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
import logging
from database import Database

logger = logging.getLogger(__name__)

db = Database()

# Store active chat sessions in memory (in production, use Redis or database)
active_chats = {}

async def chat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start chat with matches"""
    user_id = update.effective_user.id
    
    # Get user's matches
    matches = db.get_user_matches(user_id)
    
    if not matches:
        await update.message.reply_text(
            "😔 You don't have any matches yet.\n"
            "Use /match to find potential matches! 💕"
        )
        return
    
    # Create match selection keyboard
    keyboard = []
    for match in matches:
        keyboard.append([
            InlineKeyboardButton(
                f"💬 Chat with {match['full_name']}",
                callback_data=f"start_chat_{match['user_id']}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_chat")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "💬 Select a match to start chatting:\n\n"
        "💡 Messages are anonymous and secure.",
        reply_markup=reply_markup
    )

async def start_chat_session(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start a chat session with a match"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    target_user_id = int(query.data.split("_")[2])
    
    # Get user and target info
    user = db.get_user(user_id)
    target_user = db.get_user(target_user_id)
    
    if not user or not target_user:
        await query.edit_message_text("❌ User not found.")
        return
    
    # Store chat session
    chat_id = f"{min(user_id, target_user_id)}_{max(user_id, target_user_id)}"
    active_chats[chat_id] = {
        'user1': user_id,
        'user2': target_user_id,
        'active': True
    }
    
    # Store user's current chat
    context.user_data['active_chat'] = {
        'chat_id': chat_id,
        'with_user': target_user_id,
        'with_name': target_user['full_name']
    }
    
    await query.edit_message_text(
        f"💬 Chat started with {target_user['full_name']}!\n\n"
        f"✍️ Type your messages normally - they'll be sent anonymously.\n"
        f"🔒 Your privacy is protected.\n"
        f"❌ Use /endchat to end this conversation.\n\n"
        f"--- Chat Started ---"
    )
    
    # Notify the other user if they have an active session
    # In production, implement proper notification system

async def handle_chat_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle chat messages between matched users"""
    user_id = update.effective_user.id
    
    # Check if user is in active chat
    active_chat = context.user_data.get('active_chat')
    if not active_chat:
        return  # Not in active chat, ignore message
    
    chat_id = active_chat['chat_id']
    target_user_id = active_chat['with_user']
    
    # Check if chat session exists and is active
    if chat_id not in active_chats or not active_chats[chat_id]['active']:
        await update.message.reply_text("❌ This chat session has ended.")
        context.user_data.pop('active_chat', None)
        return
    
    # Get target user
    target_user = db.get_user(target_user_id)
    if not target_user:
        await update.message.reply_text("❌ User not found.")
        return
    
    # Prepare message to forward
    user = db.get_user(user_id)
    message_text = update.message.text
    
    # Create anonymous message format
    anonymous_message = f"💬 From your match:\n\n{message_text}"
    
    # In production, you would send this to the other user
    # For now, we'll echo it back with a note
    await update.message.reply_text(
        f"📨 Message sent to {target_user['full_name']}:\n\n{message_text}\n\n"
        f"💡 This is a demo - in production, this would be delivered anonymously."
    )
    
    logger.info(f"Chat message from {user_id} to {target_user_id}: {message_text}")

async def end_chat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """End current chat session"""
    user_id = update.effective_user.id
    
    active_chat = context.user_data.get('active_chat')
    if not active_chat:
        await update.message.reply_text("❌ You're not in an active chat session.")
        return
    
    chat_id = active_chat['chat_id']
    target_user_name = active_chat['with_name']
    
    # End chat session
    if chat_id in active_chats:
        active_chats[chat_id]['active'] = False
    
    # Clear user's active chat
    context.user_data.pop('active_chat', None)
    
    await update.message.reply_text(
        f"❌ Chat ended with {target_user_name}.\n"
        f"Use /chat to start a new conversation."
    )

async def cancel_chat_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel chat selection"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text("❌ Chat selection cancelled.")

def get_chat_handlers():
    return [
        CommandHandler("chat", chat_command),
        CommandHandler("endchat", end_chat_command),
        CallbackQueryHandler(start_chat_session, pattern="^start_chat_"),
        CallbackQueryHandler(cancel_chat_selection, pattern="^cancel_chat$"),
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_chat_message)
    ]
