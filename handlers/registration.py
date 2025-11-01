from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters, CallbackQueryHandler
import logging
from database import Database
from utils.helpers import validate_mobile_number, validate_age

logger = logging.getLogger(__name__)

# Conversation states
NAME, MOBILE, AGE, DOB, GENDER, PHOTO, BIO = range(7)

db = Database()

async def start_registration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start registration process"""
    user_id = update.effective_user.id
    
    # Check if user already exists
    existing_user = db.get_user(user_id)
    if existing_user:
        await update.message.reply_text(
            "🎉 You're already registered!\n"
            "Use /profile to view your profile or /match to find matches!"
        )
        return ConversationHandler.END
    
    await update.message.reply_text(
        "👋 Welcome to Dating Bot!\n\n"
        "Let's create your profile. This will only take a minute.\n\n"
        "📝 What's your full name?"
    )
    return NAME

async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's full name"""
    context.user_data['full_name'] = update.message.text
    
    await update.message.reply_text(
        "📱 Great! Now, what's your mobile number?\n"
        "Format: +919876543210 or 9876543210"
    )
    return MOBILE

async def get_mobile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's mobile number"""
    mobile_number = update.message.text
    
    if not validate_mobile_number(mobile_number):
        await update.message.reply_text(
            "❌ Please enter a valid mobile number.\n"
            "Format: +919876543210 or 9876543210"
        )
        return MOBILE
    
    context.user_data['mobile_number'] = mobile_number
    
    await update.message.reply_text("🎂 How old are you? (18-100)")
    return AGE

async def get_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's age"""
    try:
        age = int(update.message.text)
        if not validate_age(age):
            await update.message.reply_text("❌ Age must be between 18 and 100. Please enter a valid age:")
            return AGE
    except ValueError:
        await update.message.reply_text("❌ Please enter a valid number for age:")
        return AGE
    
    context.user_data['age'] = age
    
    await update.message.reply_text(
        "📅 What's your date of birth?\n"
        "Format: DD/MM/YYYY (e.g., 15/08/1995)"
    )
    return DOB

async def get_dob(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's date of birth"""
    context.user_data['date_of_birth'] = update.message.text
    
    # Gender selection keyboard
    keyboard = [
        [
            InlineKeyboardButton("♂️ Male", callback_data="Male"),
            InlineKeyboardButton("♀️ Female", callback_data="Female"),
            InlineKeyboardButton("⚧ Other", callback_data="Other")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "⚧ What's your gender?",
        reply_markup=reply_markup
    )
    return GENDER

async def get_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's gender from button selection"""
    query = update.callback_query
    await query.answer()
    
    context.user_data['gender'] = query.data
    
    await query.edit_message_text(
        "📸 Now, please send your profile photo!\n"
        "Or type /skip to continue without photo."
    )
    return PHOTO

async def get_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's profile photo"""
    if update.message.photo:
        # Get the largest photo
        photo_file = await update.message.photo[-1].get_file()
        context.user_data['profile_photo'] = photo_file.file_id
    else:
        context.user_data['profile_photo'] = None
    
    await update.message.reply_text(
        "💬 Optional: Write a short bio about yourself!\n"
        "Or type /skip to continue."
    )
    return BIO

async def skip_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Skip photo upload"""
    context.user_data['profile_photo'] = None
    
    await update.message.reply_text(
        "💬 Optional: Write a short bio about yourself!\n"
        "Or type /skip to continue."
    )
    return BIO

async def get_bio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user's bio and complete registration"""
    context.user_data['bio'] = update.message.text
    return await complete_registration(update, context)

async def skip_bio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Skip bio and complete registration"""
    context.user_data['bio'] = ""
    return await complete_registration(update, context)

async def complete_registration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Complete registration process"""
    user_data = context.user_data
    user = update.effective_user
    
    # Prepare user data for database
    registration_data = {
        'user_id': user.id,
        'username': user.username,
        'full_name': user_data['full_name'],
        'mobile_number': user_data['mobile_number'],
        'age': user_data['age'],
        'date_of_birth': user_data['date_of_birth'],
        'gender': user_data['gender'],
        'profile_photo': user_data.get('profile_photo'),
        'bio': user_data.get('bio', '')
    }
    
    # Save to database
    if db.add_user(registration_data):
        # Send confirmation with profile photo if available
        caption = (
            "🎉 Registration Complete!\n\n"
            f"👤 Name: {user_data['full_name']}\n"
            f"📱 Mobile: {user_data['mobile_number']}\n"
            f"🎂 Age: {user_data['age']}\n"
            f"📅 DOB: {user_data['date_of_birth']}\n"
            f"⚧ Gender: {user_data['gender']}\n"
            f"💬 Bio: {user_data.get('bio', 'Not provided')}\n\n"
            "Use /match to start finding matches! 💕"
        )
        
        if user_data.get('profile_photo'):
            await update.message.reply_photo(
                photo=user_data['profile_photo'],
                caption=caption
            )
        else:
            await update.message.reply_text(caption)
    else:
        await update.message.reply_text(
            "❌ Registration failed. Please try again with /start"
        )
    
    # Clear conversation data
    context.user_data.clear()
    return ConversationHandler.END

async def cancel_registration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel registration process"""
    context.user_data.clear()
    await update.message.reply_text("❌ Registration cancelled.")
    return ConversationHandler.END

# Registration conversation handler
def get_registration_handler():
    return ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^/start$'), start_registration)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            MOBILE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_mobile)],
            AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_age)],
            DOB: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_dob)],
            GENDER: [CallbackQueryHandler(get_gender)],
            PHOTO: [
                MessageHandler(filters.PHOTO, get_photo),
                MessageHandler(filters.Regex(r'^/skip$'), skip_photo)
            ],
            BIO: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_bio),
                MessageHandler(filters.Regex(r'^/skip$'), skip_bio)
            ]
        },
        fallbacks=[MessageHandler(filters.Regex(r'^/cancel$'), cancel_registration)]
    )
