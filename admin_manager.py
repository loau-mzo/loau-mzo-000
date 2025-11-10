from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import CallbackContext, ConversationHandler
import keyboards
import database as db
from main_admin import ADD_ADMIN
from utils_validators import is_admin
import logging

logger = logging.getLogger(__name__)

@is_admin
async def show_admin_menu(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    text = "• قسم الادمنيه 👮\n\n- يمكنك من هنا رفع ادمن جديد للبوت\n- وعرض قائمه الادمنيه\n\n~~~~~~~~~~~~~~~~~"
    keyboard = keyboards.get_admin_menu_keyboard()
    
    await query.answer()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')

@is_admin
async def add_admin_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("• ارسل الان ايدي الادمن الجديد", reply_markup=keyboards.get_back_button())
    return ADD_ADMIN

@is_admin
async def add_admin(update: Update, context: CallbackContext) -> int:
    """Adds a new admin."""
    try:
        new_admin_id = int(update.message.text)
        adder_id = update.effective_user.id

        await context.application.run_in_executor(None, db.add_admin, new_admin_id, adder_id)
        await update.message.reply_text(f"✅ تم إضافة المستخدم {new_admin_id} كأدمن جديد بنجاح.")

    except (ValueError, TypeError):
        await update.message.reply_text("❌ الايدي المدخل غير صحيح. يرجى إرسال أيدي عددي.")
        return ADD_ADMIN
    except Exception as e:
        logger.error(f"Error adding admin: {e}")
        await update.message.reply_text("❌ حدث خطأ أثناء إضافة الأدمن.")

    # End conversation
    return ConversationHandler.END

@is_admin
async def view_admins(update: Update, context: CallbackContext) -> None:
    """Displays all admin users."""
    query = update.callback_query
    admins = await context.application.run_in_executor(None, db.get_admins)

    if not admins:
        text = "لا يوجد أدمنية حاليًا."
        keyboard = [[InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        return

    text = "قائمة الأدمنية:\n\n"
    keyboard = []
    for admin in admins:
        text += f"• المستخدم: {admin['username'] or 'N/A'} (ID: `{admin['user_id']}`)\n"
        keyboard.append([InlineKeyboardButton(f"❌ إزالة {admin['username'] or admin['user_id']}", callback_data=f"remove_admin_{admin['user_id']}")])

    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")])

    await query.answer()
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

@is_admin
async def remove_admin(update: Update, context: CallbackContext) -> None:
    """Removes an admin."""
    query = update.callback_query
    admin_id_to_remove = int(query.data.split('_')[2])

    # You can't remove yourself
    if admin_id_to_remove == update.effective_user.id:
        await query.answer("❌ لا يمكنك إزالة نفسك.", show_alert=True)
        return

    success = await context.application.run_in_executor(None, db.remove_admin, admin_id_to_remove)
    if success:
        await query.answer("✅ تم إزالة الأدمن بنجاح.", show_alert=True)
        # Refresh the list
        await view_admins(update, context)
    else:
        await query.answer("❌ فشلت إزالة الأدمن.", show_alert=True)