from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import config

def get_content_type_keyboard():
    """إنشاء لوحة مفاتيح لأنواع المحتوى مع إضافة خيار مخصص"""
    keyboard = [
        [InlineKeyboardButton("📱 تكنولوجيا", callback_data="type_technology")],
        [InlineKeyboardButton("📰 أخبار", callback_data="type_news")],
        [InlineKeyboardButton("🌐 عام", callback_data="type_general")],
        [InlineKeyboardButton("⚽ رياضة", callback_data="type_sports")],
        [InlineKeyboardButton("🎬 ترفيه", callback_data="type_entertainment")],
        [InlineKeyboardButton("📝 مخصص - أدخل موضوعك", callback_data="type_custom")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="cancel_setup")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_schedule_days_keyboard(selected_days=None):
    """إنشاء لوحة مفاتيح لأيام الأسبوع"""
    if selected_days is None:
        selected_days = set()
    
    keyboard = []
    days_mapping = {
        "Monday": "الاثنين",
        "Tuesday": "الثلاثاء", 
        "Wednesday": "الأربعاء",
        "Thursday": "الخميس",
        "Friday": "الجمعة",
        "Saturday": "السبت",
        "Sunday": "الأحد"
    }
    
    for eng_day, ar_day in days_mapping.items():
        emoji = "✅" if eng_day in selected_days else "◻️"
        keyboard.append([InlineKeyboardButton(f"{emoji} {ar_day}", callback_data=f"day_{eng_day}")])
    
    keyboard.append([InlineKeyboardButton("✅ تم الاختيار", callback_data="days_done")])
    return InlineKeyboardMarkup(keyboard)

def get_schedule_times_keyboard(selected_times=None):
    """إنشاء لوحة مفاتيح لأوقات النشر"""
    if selected_times is None:
        selected_times = set()
    
    keyboard = []
    for time in config.SCHEDULE_TIMES_12H:
        emoji = "✅" if time in selected_times else "◻️"
        keyboard.append([InlineKeyboardButton(f"{emoji} {time}", callback_data=f"time_{time}")])
    
    # إضافة زر الحفظ وعدد الأوقات المختارة
    selected_count = len(selected_times)
    keyboard.append([InlineKeyboardButton(f"💾 حفظ الأوقات ({selected_count}/3)", callback_data=config.CALLBACK_SAVE_CHANNEL)])
    
    return InlineKeyboardMarkup(keyboard)

def get_my_channels_keyboard(channels):
    """إنشاء لوحة مفاتيح لعرض قنوات المستخدم"""
    keyboard = []
    for channel in channels:
        status = "✅" if channel['active'] else "❌"
        keyboard.append([InlineKeyboardButton(
            f"{status} {channel['channel_username']}", 
            callback_data=f"{config.CALLBACK_VIEW_CHANNEL}{channel['channel_id']}"
        )])
    
    keyboard.append([InlineKeyboardButton("➕ إضافة قناة جديدة", callback_data=config.CALLBACK_ADD_CHANNEL)])
    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data=config.CALLBACK_BACK_TO_MAIN)])
    
    return InlineKeyboardMarkup(keyboard)

def get_edit_channel_keyboard(channel_id, is_active):
    """إنشاء لوحة مفاتيح لتعديل القناة"""
    status_text = "❌ تعطيل" if is_active else "✅ تفعيل"
    status_data = f"{config.CALLBACK_TOGGLE_ACTIVE}{channel_id}"
    
    keyboard = [
        [InlineKeyboardButton("🎨 تغيير نوع المحتوى", callback_data=f"{config.CALLBACK_EDIT_TYPE}{channel_id}")],
        [InlineKeyboardButton("⏰ تعديل الجدولة", callback_data=f"{config.CALLBACK_EDIT_SCHEDULE}{channel_id}")],
        [InlineKeyboardButton(status_text, callback_data=status_data)],
        [InlineKeyboardButton("🗑️ حذف القناة", callback_data=f"{config.CALLBACK_DELETE_CHANNEL}{channel_id}")],
        [InlineKeyboardButton("🔙 رجوع للقنوات", callback_data=config.CALLBACK_BACK_TO_CHANNELS)]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def get_channel_saved_keyboard():
    """إنشاء لوحة مفاتيح بعد حفظ القناة"""
    keyboard = [
        [InlineKeyboardButton("✨ إنشاء منشور الآن", callback_data="create_post_now")],
        [InlineKeyboardButton("➕ إضافة قناة أخرى", callback_data=config.CALLBACK_ADD_CHANNEL)],
        [InlineKeyboardButton("📺 عرض قنواتي", callback_data=config.CALLBACK_MY_CHANNELS)],
        [InlineKeyboardButton("🏠 الرئيسية", callback_data=config.CALLBACK_BACK_TO_MAIN)]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def get_confirm_delete_keyboard(channel_id):
    """إنشاء لوحة مفاتيح للتأكيد على حذف القناة"""
    keyboard = [
        [InlineKeyboardButton("✅ نعم، تأكيد الحذف", callback_data=f"{config.CALLBACK_CONFIRM_DELETE_CHANNEL}{channel_id}")],
        [InlineKeyboardButton("❌ إلغاء", callback_data=f"{config.CALLBACK_EDIT_CHANNEL}{channel_id}")]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def get_select_channel_keyboard(channels, callback_prefix):
    """إنشاء لوحة مفاتيح لاختيار قناة"""
    keyboard = []
    for channel in channels:
        keyboard.append([InlineKeyboardButton(
            channel['channel_username'], 
            callback_data=f"{callback_prefix}{channel['channel_id']}"
        )])
    
    keyboard.append([InlineKeyboardButton("❌ إلغاء", callback_data="cancel_action")])
    return InlineKeyboardMarkup(keyboard)

def get_confirm_post_keyboard():
    """إنشاء لوحة مفاتيح لتأكيد النشر"""
    keyboard = [
        [InlineKeyboardButton("✅ نعم، انشر الآن", callback_data="post_confirm")],
        [InlineKeyboardButton("✏️ تعديل الموضوع", callback_data="post_edit")],
        [InlineKeyboardButton("❌ إلغاء", callback_data="post_cancel")]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def get_back_button(callback_data="cancel_action"):
    """إنشاء زر الرجوع"""
    keyboard = [[InlineKeyboardButton("🔙 رجوع", callback_data=callback_data)]]
    return InlineKeyboardMarkup(keyboard)