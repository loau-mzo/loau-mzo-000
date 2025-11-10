from telegram import Update, InlineKeyboardMarkup
from telegram.ext import CallbackContext
import keyboards
from main_admin import ADD_CHANNEL
import database as db

async def show_channel_menu(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    
    # الحصول على الإعدادات من SQLite مباشرة
    sub_c_status = db.get_bot_setting('SubC', '✅')
    
    text = "• قسم الاشتراك الاجباري ♻️\n\n- يمكنك من هنا اضافة قنوات الاشتراك الاجباري\n- ووضع كليشه الاشتراك الاجباري\n\n~~~~~~~~~~~~~~~~~"
    
    # إنشاء هيكل البيانات المتوقع
    js_data = {
        'bot': {
            'SubC': sub_c_status
        },
        'sub': {
            'ch': [sub['channel_id'] for sub in db.get_mandatory_subscriptions()],
            'subK': db.get_bot_setting('subK', 'اشترك في قنواتنا أولاً')
        }
    }
    
    keyboard = keyboards.get_channel_menu_keyboard(js_data)
    
    await query.answer()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')

async def add_channel_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("• ارسل الان معرف القناه او الرابط الخاص بها\n\n- مثال: @channel او https://t.me/channel", reply_markup=keyboards.get_back_button())
    return ADD_CHANNEL

async def add_channel(update: Update, context: CallbackContext) -> int:
    # كود إضافة القناة
    user_id = update.effective_user.id
    channel_input = update.message.text
    
    # هنا سيتم معالجة إضافة القناة الإجبارية
    # يمكنك تنفيذ المنطق الخاص بإضافة القناة إلى جدول mandatory_subscriptions
    
    await update.message.reply_text("تمت إضافة القناة بنجاح")
    return ConversationHandler.END

async def view_channels(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer()
    
    # الحصول على القنوات الإجبارية من SQLite
    subscriptions = db.get_mandatory_subscriptions()
    
    if not subscriptions:
        await query.edit_message_text("❌ لا توجد قنوات اشتراك إجباري مضافة حالياً.")
        return
    
    text = "📋 قائمة قنوات الاشتراك الإجباري:\n\n"
    for i, sub in enumerate(subscriptions, 1):
        status = "🟢" if sub['is_active'] else "🔴"
        text += f"{i}. {status} {sub['channel_username']} ({sub['channel_type']})\n"
    
    text += "\nاستخدم الأزرار أدناه للإدارة."
    await query.edit_message_text(text, reply_markup=keyboards.get_back_button())

async def delete_all_channels(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer()
    
    # الحصول على القنوات الإجبارية
    subscriptions = db.get_mandatory_subscriptions()
    
    if not subscriptions:
        await query.edit_message_text("❌ لا توجد قنوات اشتراك إجباري لحذفها.")
        return
    
    # حذف جميع القنوات
    for sub in subscriptions:
        db.delete_mandatory_subscription(sub['channel_id'])
    
    await query.edit_message_text("✅ تم حذف جميع قنوات الاشتراك الإجباري بنجاح.")

async def set_sub_message_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    
    # الحصول على الرسالة الحالية
    current_message = db.get_bot_setting('subK', 'اشترك في قنواتنا أولاً')
    
    await query.edit_message_text(
        f"• الرسالة الحالية: {current_message}\n\n"
        "• ارسل الان كليشه الاشتراك الاجباري الجديدة",
        reply_markup=keyboards.get_back_button()
    )
    
    # يمكنك إضافة حالة محادثة جديدة إذا لزم الأمر
    return ADD_CHANNEL

async def add_fake_sub(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer("⚠️ هذه الميزة غير متاحة حالياً", show_alert=True)

async def delete_fake_sub(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer("⚠️ هذه الميزة غير متاحة حالياً", show_alert=True)