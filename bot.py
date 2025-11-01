#!/usr/bin/env python3
"""
Telegram Dating Bot
A complete dating bot with matching, chat, and profile features.
"""

import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from config import Config
from handlers.registration import get_registration_handler
from handlers.profile import get_profile_handlers
from handlers.matching import get_matching_handlers
from handlers.chat import get_chat_handlers
from handlers.search import get_search_handlers
from handlers.admin import get_admin_handlers

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def help_command(update, context):
    """Show help message with all commands"""
    help_text = """
🤖 Dating Bot Help Guide

👤 Profile Commands:
/start - Register or update your profile
/profile - View your profile
/aiintro - Generate AI-crafted bio

💕 Matching Commands:
/match - Find potential matches
/compatibility <user_id> - Check compatibility
/search <name/number> - Search users manually

💬 Chat Commands:
/chat - Start chat with matches
/endchat - End current chat

🛠️ Admin Commands:
/allusers - List all users (admin only)
/broadcast <message> - Broadcast message (admin only)

❓ Help:
/help - Show this help message

💡 Tips:
• Use ❤️ Like and ❌ Skip buttons when matching
• Keep your bio interesting and genuine
• Be respectful in chats
• Report any issues to admin

Happy dating! 💕
"""
    await update.message.reply_text(help_text)

async def error_handler(update, context):
    """Handle errors in the bot"""
    logger.error(f"Exception while handling an update: {context.error}")

def main():
    """Start the bot"""
    if not Config.BOT_TOKEN:
        logger.error("BOT_TOKEN not found in environment variables!")
        return
    
    # Create application
    application = Application.builder().token(Config.BOT_TOKEN).build()
    
    # Add conversation handlers
    application.add_handler(get_registration_handler())
    
    # Add command handlers
    application.add_handler(CommandHandler("help", help_command))
    
    # Add feature handlers
    for handler in get_profile_handlers():
        application.add_handler(handler)
    
    for handler in get_matching_handlers():
        application.add_handler(handler)
    
    for handler in get_chat_handlers():
        application.add_handler(handler)
    
    for handler in get_search_handlers():
        application.add_handler(handler)
    
    for handler in get_admin_handlers():
        application.add_handler(handler)
    
    # Add error handler
    application.add_error_handler(error_handler)
    
    # Start the bot
    logger.info("🤖 Dating Bot is starting...")
    print("""
    🤖 Telegram Dating Bot Started!
    
    Features:
    ✅ User Registration
    ✅ Profile Management  
    ✅ Smart Matching
    ✅ Anonymous Chat
    ✅ User Search
    ✅ Admin Panel
    
    Bot is now running... Press Ctrl+C to stop.
    """)
    
    # Run the bot until Ctrl+C is pressed
    application.run_polling()

if __name__ == '__main__':
    main()
