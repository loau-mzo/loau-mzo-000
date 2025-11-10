import logging
import json
from telegram import Update

logger = logging.getLogger(__name__)

def get_user_data_from_update(update: Update):
    """استخلاص بيانات المستخدم من كائن التحديث."""
    if update.callback_query:
        user = update.callback_query.from_user
    elif update.message:
        user = update.message.from_user
    else:
        return None

    return {
        "user_id": user.id,
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name
    }

def clean_channel_id(channel_input: str) -> str:
    """
    تنظيف معرف القناة أو الرابط المدخل من قبل المستخدم.
    يحول t.me/channelname أو @channelname إلى channelname.
    """
    if not channel_input:
        return ""

    if "t.me/" in channel_input:
        channel_input = channel_input.split("t.me/")[1]

    if channel_input.startswith("@"):
        return channel_input

    return f"@{channel_input}"


def parse_schedule_from_db(schedule_json: str):
    """
    تحويل سلسلة JSON الخاصة بالجدولة من قاعدة البيانات إلى كائن Python.
    """
    try:
        return json.loads(schedule_json)
    except (json.JSONDecodeError, TypeError):
        # إرجاع قيمة افتراضية في حالة الخطأ أو إذا كانت القيمة فارغة
        return {"days": [], "times": []}

def convert_12h_to_24h(time_12h: str) -> str:
    """تحويل الوقت من تنسيق 12ساعة إلى 24ساعة"""
    if time_12h.endswith('ص'):
        hour = time_12h.replace('ص', '')
        if len(hour) == 1:
            hour = '0' + hour
        return f"{hour}:00"
    elif time_12h.endswith('م'):
        hour = time_12h.replace('م', '')
        if hour == '12':
            return '12:00'
        else:
            return f"{int(hour) + 12}:00"
    return time_12h

def convert_24h_to_12h(time_24h: str) -> str:
    """تحويل الوقت من تنسيق 24ساعة إلى 12ساعة"""
    try:
        hour = int(time_24h.split(':')[0])
        if hour == 0:
            return "12ص"
        elif hour < 12:
            return f"{hour}ص"
        elif hour == 12:
            return "12م"
        else:
            return f"{hour-12}م"
    except:
        return time_24h
