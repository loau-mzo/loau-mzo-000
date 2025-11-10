from telegram import Update, InlineKeyboardMarkup
from telegram.ext import CallbackContext, ConversationHandler
import keyboards
import database as db
from main_admin import ADD_AD
from utils_validators import is_admin
import logging
import json

logger = logging.getLogger(__name__)

@is_admin
async def show_ads_menu(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    text = "• قسم الاعلانات 📢\n\n- يمكنك من هنا وضع اعلان للبوت\n- وعرض الاعلان الحالي\n- وحذف الاعلان\n\n~~~~~~~~~~~~~~~~~"
    keyboard = keyboards.get_ads_menu_keyboard()
    
    await query.answer()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')

@is_admin
async def view_ad(update: Update, context: CallbackContext) -> None:
    """Displays the current advertisement."""
    query = update.callback_query
    ad_data_json = await context.application.run_in_executor(None, db.get_bot_setting, 'current_ad')

    if not ad_data_json:
        await query.answer("ℹ️ لا يوجد إعلان حالي.", show_alert=True)
        return

    ad_data = json.loads(ad_data_json)
    message_type = ad_data.get('type')

    await query.answer()
    await query.message.reply_text("الإعلان الحالي:")

    try:
        if message_type == 'text':
            await context.bot.send_message(chat_id=query.from_user.id, text=ad_data['text'], parse_mode=ad_data.get('parse_mode'))
        elif message_type == 'photo':
            await context.bot.send_photo(chat_id=query.from_user.id, photo=ad_data['file_id'], caption=ad_data.get('caption'), parse_mode=ad_data.get('parse_mode'))
        elif message_type == 'video':
            await context.bot.send_video(chat_id=query.from_user.id, video=ad_data['file_id'], caption=ad_data.get('caption'), parse_mode=ad_data.get('parse_mode'))
        else:
            await query.message.reply_text("نوع الإعلان غير معروف.")
    except Exception as e:
        logger.error(f"Failed to show ad: {e}")
        await query.message.reply_text("❌ فشل عرض الإعلان. قد تكون الوسائط منتهية الصلاحية.")


@is_admin
async def add_ad_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("• ارسل الان الاعلان الجديد (نص، صورة، أو فيديو)", reply_markup=keyboards.get_back_button())
    return ADD_AD

@is_admin
async def add_ad(update: Update, context: CallbackContext) -> int:
    """Creates a new advertisement."""
    message = update.message
    ad_data = {}

    if message.text:
        ad_data = {'type': 'text', 'text': message.text, 'parse_mode': 'Markdown'}
    elif message.photo:
        ad_data = {'type': 'photo', 'file_id': message.photo[-1].file_id, 'caption': message.caption, 'parse_mode': 'Markdown'}
    elif message.video:
        ad_data = {'type': 'video', 'file_id': message.video.file_id, 'caption': message.caption, 'parse_mode': 'Markdown'}
    else:
        await message.reply_text("❌ نوع الرسالة غير مدعوم للإعلانات.")
        return ConversationHandler.END

    ad_data_json = json.dumps(ad_data)
    await context.application.run_in_executor(None, db.set_bot_setting, 'current_ad', ad_data_json)

    await message.reply_text("✅ تم حفظ الإعلان بنجاح.")
    return ConversationHandler.END

@is_admin
async def delete_ad(update: Update, context: CallbackContext) -> None:
    """Removes the current advertisement."""
    query = update.callback_query
    await context.application.run_in_executor(None, db.set_bot_setting, 'current_ad', '')
    await query.answer("✅ تم حذف الإعلان بنجاح.", show_alert=True)