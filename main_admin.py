import logging
from telegram import Update, InlineKeyboardMarkup
from telegram.ext import CallbackContext, ConversationHandler
import keyboards
from helpers import read_lines, get_chat_link, write_text, append_line
import database as db

logger = logging.getLogger(__name__)

# Conversation states
ADD_CHANNEL, BAN_USER, ADD_ADMIN, ADD_AD, BROADCAST_MESSAGE = range(5)
UPLOAD_MEMBERS, UPLOAD_GROUPS = range(5, 7)

async def admin_panel(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    text = "• اهلا بك في لوحه الأدمن الخاصه بالبوت 🤖\n\n- يمكنك التحكم في البوت الخاص بك من هنا\n\n~~~~~~~~~~~~~~~~~"
    
    # الحصول على الإعدادات من SQLite مباشرة
    bot_settings = {
        'SubC': db.get_bot_setting('SubC', '✅'),
        'TBr': db.get_bot_setting('TBr', '✅'),
        'backp': db.get_bot_setting('backp', '✅'),
        'Notices': db.get_bot_setting('Notices', '❌'),
        'Forward': db.get_bot_setting('Forward', '❌'),
        'BotS': db.get_bot_setting('BotS', '✅'),
        'TSF': db.get_bot_setting('TSF', '❌'),
        'MNT': db.get_bot_setting('MNT', '❌'),
        'startB': db.get_bot_setting('startB', 0)
    }
    
    # إنشاء هيكل البيانات المتوقع
    js_data = {
        'bot': bot_settings,
        'sub': {
            'ch': [sub['channel_id'] for sub in db.get_mandatory_subscriptions()],
            'subK': db.get_bot_setting('subK', 'اشترك في قنواتنا أولاً')
        },
        'banlist': [],
        'ads': {},
        'admins': []
    }
    
    keyboard = keyboards.get_main_admin_keyboard(js_data)
    
    if query:
        await query.answer()
        await query.edit_message_text(text=text, reply_markup=keyboard, parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=keyboard, parse_mode='Markdown')
    
    # تنظيف بيانات المستخدم إذا كانت موجودة
    user_id_str = str(update.effective_user.id)
    if hasattr(context, 'user_data') and user_id_str in context.user_data.get('type', {}):
        del context.user_data['type'][user_id_str]
    
    return None

async def toggle_handler(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    toggle_key = query.data.replace("toggle_", "")
    
    # الحصول على القيمة الحالية من SQLite
    current_value = db.get_bot_setting(toggle_key, '❌')
    new_status = "✅" if current_value == "❌" else "❌"
    
    # حفظ القيمة الجديدة في SQLite
    db.set_bot_setting(toggle_key, new_status)
    
    await query.answer(f"تم التغيير الى {new_status}")
    
    # التوجيه إلى القوائم المناسبة
    if toggle_key == "SubC":
        from subscription_manager import show_channel_menu
        await show_channel_menu(update, context)
    elif toggle_key == "TBr":
        from broadcast_manager import show_broadcast_menu
        await show_broadcast_menu(update, context)
    elif toggle_key == "backp":
        from backup_manager import show_backup_menu
        await show_backup_menu(update, context)
    else:
        await admin_panel(update, context)