from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
import logging
from database import Database
from utils.helpers import calculate_compatibility_score

logger = logging.getLogger(__name__)

db = Database()

async def match_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start matching process"""
    user_id = update.effective_user.id
    
    # Check if user is registered
    user = db.get_user(user_id)
    if not user:
        await update.message.reply_text(
            "❌ You're not registered yet! Use /start to create your profile."
        )
        return
    
    # Get potential matches
    potential_matches = db.get_potential_matches(user_id)
    
    if not potential_matches:
        await update.message.reply_text(
            "😔 No new matches found at the moment.\n"
            "Check back later or use /search to find people manually."
        )
        return
    
    # Store matches in context for this user
    context.user_data['current_matches'] = potential_matches
    context.user_data['current_match_index'] = 0
    
    # Show first match
    await show_next_match(update, context)

async def show_next_match(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show next potential match"""
    user_id = update.effective_user.id
    matches = context.user_data.get('current_matches', [])
    current_index = context.user_data.get('current_match_index', 0)
    
    if current_index >= len(matches):
        await update.callback_query.edit_message_text(
            "🎉 You've seen all potential matches for now!\n"
            "Check back later for new profiles. 💕"
        )
        return
    
    match_user = matches[current_index]
    current_user = db.get_user(user_id)
    
    # Calculate compatibility score
    compatibility = calculate_compatibility_score(current_user, match_user)
    
    # Prepare profile text
    profile_text = (
        f"💕 Potential Match ({current_index + 1}/{len(matches)})\n\n"
        f"👤 Name: {match_user['full_name']}\n"
        f"🎂 Age: {match_user['age']}\n"
        f"⚧ Gender: {match_user['gender']}\n"
        f"💬 Bio: {match_user['bio'] or 'Not provided'}\n"
        f"💝 Compatibility: {compatibility}%\n\n"
        "What would you like to do?"
    )
    
    # Create action buttons
    keyboard = [
        [
            InlineKeyboardButton("❤️ Like", callback_data=f"like_{match_user['user_id']}"),
            InlineKeyboardButton("❌ Skip", callback_data="skip"),
            InlineKeyboardButton("🚪 Exit", callback_data="exit_match")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        if match_user.get('profile_photo'):
            await update.callback_query.edit_message_media(
                media=InputMediaPhoto(
                    media=match_user['profile_photo'],
                    caption=profile_text
                ),
                reply_markup=reply_markup
            )
        else:
            await update.callback_query.edit_message_text(
                profile_text,
                reply_markup=reply_markup
            )
    else:
        if match_user.get('profile_photo'):
            await update.message.reply_photo(
                photo=match_user['profile_photo'],
                caption=profile_text,
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                profile_text,
                reply_markup=reply_markup
            )

async def handle_match_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle like/skip actions"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    action_data = query.data
    
    if action_data == "skip":
        # Move to next match
        context.user_data['current_match_index'] += 1
        await show_next_match(update, context)
        
    elif action_data == "exit_match":
        await query.edit_message_text("👋 Match session ended. Use /match anytime to find more matches!")
        # Clear match data
        context.user_data.pop('current_matches', None)
        context.user_data.pop('current_match_index', None)
        
    elif action_data.startswith("like_"):
        liked_user_id = int(action_data.split("_")[1])
        
        # Add like to database
        db.add_like(user_id, liked_user_id)
        
        # Check if it's a match
        if db.check_match(user_id, liked_user_id):
            # It's a match!
            db.create_match(user_id, liked_user_id)
            liked_user = db.get_user(liked_user_id)
            
            await query.edit_message_text(
                f"💞 IT'S A MATCH!\n\n"
                f"You and {liked_user['full_name']} liked each other!\n\n"
                f"Use /chat to start a conversation with your match! 💬"
            )
            
            # Notify the other user (if they're currently using the bot)
            # In production, you might want to implement proper notification system
        else:
            await query.edit_message_text(
                f"❤️ You liked this profile!\n"
                f"We'll notify you if they like you back. 🔔"
            )
        
        # Clear match data
        context.user_data.pop('current_matches', None)
        context.user_data.pop('current_match_index', None)

async def compatibility_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Calculate compatibility with a user"""
    user_id = update.effective_user.id
    
    if not context.args:
        await update.message.reply_text(
            "Usage: /compatibility <user_id>\n"
            "Get user_id from /search or your matches."
        )
        return
    
    try:
        target_user_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Please provide a valid user ID.")
        return
    
    current_user = db.get_user(user_id)
    target_user = db.get_user(target_user_id)
    
    if not current_user or not target_user:
        await update.message.reply_text("❌ User not found.")
        return
    
    compatibility = calculate_compatibility_score(current_user, target_user)
    
    await update.message.reply_text(
        f"💝 Compatibility Analysis\n\n"
        f"👤 {current_user['full_name']} & {target_user['full_name']}\n"
        f"💖 Compatibility Score: {compatibility}%\n\n"
        f"🎂 Age Compatibility: {'High' if abs(current_user['age'] - target_user['age']) <= 5 else 'Medium'}\n"
        f"✨ Zodiac Match: Good (Placeholder)\n"
        f"🌟 Overall: {'Excellent match! 💕' if compatibility >= 80 else 'Good potential! 😊' if compatibility >= 60 else 'Might work! 🤔'}"
    )

async def ai_intro_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate AI-crafted bio"""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        await update.message.reply_text("❌ You're not registered yet!")
        return
    
    from utils.helpers import generate_ai_bio
    ai_bio = generate_ai_bio(user)
    
    keyboard = [
        [InlineKeyboardButton("🔄 Generate Another", callback_data="regenerate_bio")],
        [InlineKeyboardButton("✅ Use This Bio", callback_data="use_bio")],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel_bio")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    context.user_data['generated_bio'] = ai_bio
    
    await update.message.reply_text(
        f"🤖 AI-Generated Bio:\n\n{ai_bio}\n\n"
        "What would you like to do with this bio?",
        reply_markup=reply_markup
    )

async def handle_bio_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle AI bio actions"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    action = query.data
    
    if action == "regenerate_bio":
        user = db.get_user(user_id)
        from utils.helpers import generate_ai_bio
        new_bio = generate_ai_bio(user)
        
        context.user_data['generated_bio'] = new_bio
        
        keyboard = [
            [InlineKeyboardButton("🔄 Generate Another", callback_data="regenerate_bio")],
            [InlineKeyboardButton("✅ Use This Bio", callback_data="use_bio")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel_bio")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            f"🤖 AI-Generated Bio:\n\n{new_bio}\n\n"
            "What would you like to do with this bio?",
            reply_markup=reply_markup
        )
        
    elif action == "use_bio":
        generated_bio = context.user_data.get('generated_bio')
        if generated_bio:
            # Update user bio in database
            user_data = db.get_user(user_id)
            user_data['bio'] = generated_bio
            db.add_user(user_data)
            
            await query.edit_message_text(
                "✅ Your bio has been updated with the AI-generated text!\n"
                "Use /profile to see your updated profile."
            )
        else:
            await query.edit_message_text("❌ No bio generated. Please try again.")
            
    elif action == "cancel_bio":
        await query.edit_message_text("❌ Bio generation cancelled.")

def get_matching_handlers():
    return [
        CommandHandler("match", match_command),
        CommandHandler("compatibility", compatibility_command),
        CommandHandler("aiintro", ai_intro_command),
        CallbackQueryHandler(handle_match_action, pattern="^(like_|skip|exit_match)"),
        CallbackQueryHandler(handle_bio_actions, pattern="^(regenerate_bio|use_bio|cancel_bio)")
    ]
