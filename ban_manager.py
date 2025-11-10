from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import CallbackContext, ConversationHandler
import keyboards
import database as db
from main_admin import BAN_USER
from utils_validators import is_admin
import logging

logger = logging.getLogger(__name__)

@is_admin
async def show_ban_menu(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    text = "• قسم حظر الاعضاء 🚫\n\n- يمكنك من هنا حظر اي عضو من استخدام البوت\n- وعرض قائمه المحظورين\n\n~~~~~~~~~~~~~~~~~"
    keyboard = keyboards.get_ban_menu_keyboard()
    
    await query.answer()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')

@is_admin
async def ban_user_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("• ارسل الان ايدي العضو الذي تريد حظره", reply_markup=keyboards.get_back_button())
    return BAN_USER

@is_admin
async def ban_user(update: Update, context: CallbackContext) -> int:
    """Bans a user."""
    try:
        user_id_to_ban = int(update.message.text)

        if user_id_to_ban == update.effective_user.id:
            await update.message.reply_text("❌ لا يمكنك حظر نفسك.")
            return ConversationHandler.END

        success = await context.application.run_in_executor(None, db.ban_user, user_id_to_ban)
        if success:
            await update.message.reply_text(f"✅ تم حظر المستخدم {user_id_to_ban} بنجاح.")
            # Terminate any active conversations for the banned user might be complex, skipping for now.
        else:
            await update.message.reply_text(f"❌ فشل حظر المستخدم {user_id_to_ban}. قد يكون المستخدم غير موجود.")

    except (ValueError, TypeError):
        await update.message.reply_text("❌ الايدي المدخل غير صحيح. يرجى إرسال أيدي عددي.")
        return BAN_USER
    except Exception as e:
        logger.error(f"Error banning user: {e}")
        await update.message.reply_text("❌ حدث خطأ أثناء حظر المستخدم.")

    return ConversationHandler.END

@is_admin
async def view_banned_users(update: Update, context: CallbackContext) -> None:
    """Displays all banned users."""
    query = update.callback_query
    banned_users = await context.application.run_in_executor(None, db.get_banned_users)

    if not banned_users:
        text = "لا يوجد مستخدمين محظورين حاليًا."
        keyboard = [[InlineKeyboardButton("🔙 رجوع", callback_data="ban_menu")]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    text = "قائمة المستخدمين المحظورين:\n\n"
    keyboard = []
    for user in banned_users:
        text += f"• المستخدم: {user['username'] or 'N/A'} (ID: `{user['user_id']}`)\n"
        keyboard.append([InlineKeyboardButton(f"✅ رفع الحظر عن {user['username'] or user['user_id']}", callback_data=f"unban_user_{user['user_id']}")])

    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="ban_menu")])

    await query.answer()
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

@is_admin
async def unban_user(update: Update, context: CallbackContext) -> None:
    """Unbans a user."""
    query = update.callback_query
    user_id_to_unban = int(query.data.split('_')[2])

    success = await context.application.run_in_executor(None, db.unban_user, user_id_to_unban)
    if success:
        await query.answer("✅ تم رفع الحظر عن المستخدم بنجاح.", show_alert=True)
        await view_banned_users(update, context)
    else:
        await query.answer("❌ فشل رفع الحظر.", show_alert=True)