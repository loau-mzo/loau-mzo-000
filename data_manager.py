import logging
import json
import os
import database as db

logger = logging.getLogger(__name__)

class DataManager:
    def __init__(self, file_path='Js.json'):
        self.file_path = file_path
        # لا نحتاج لتحميل البيانات من JSON بعد الآن
        # البيانات ستأتي من SQLite مباشرة

    def _load_data(self):
        """تحميل البيانات من SQLite بدلاً من JSON"""
        return self._create_default_data()

    def _save_data(self):
        """حفظ البيانات في SQLite بدلاً من JSON"""
        # لن نحتاج لحفظ في JSON بعد الآن
        pass

    def _create_default_data(self):
        """إنشاء هيكل بيانات افتراضي"""
        return {
            "bot": {
                "SubC": "✅",
                "TBr": "✅",
                "backp": "✅",
                "Notices": "❌",
                "Forward": "❌",
                "BotS": "✅",
                "TSF": "❌",
                "MNT": "❌",
                "startB": 0
            },
            "sub": {
                "ch": [],
                "subK": "اشترك في قنواتنا أولاً"
            },
            "banlist": [],
            "ads": {},
            "admins": []
        }

    def get(self, key):
        """الحصول على البيانات من SQLite"""
        if key == 'js':
            return self._get_js_data_from_sqlite()
        return None

    def _get_js_data_from_sqlite(self):
        """الحصول على بيانات JS من SQLite"""
        try:
            # الحصول على إعدادات البوت من SQLite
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

            # الحصول على بيانات الاشتراك الإجباري
            subscriptions = db.get_mandatory_subscriptions()
            sub_data = {
                'ch': [sub['channel_id'] for sub in subscriptions],
                'subK': db.get_bot_setting('subK', 'اشترك في قنواتنا أولاً')
            }

            return {
                "bot": bot_settings,
                "sub": sub_data,
                "banlist": [],
                "ads": {},
                "admins": []
            }

        except Exception as e:
            logger.error(f"Error getting data from SQLite: {e}")
            return self._create_default_data()

    def set(self, key, value):
        """حفظ البيانات في SQLite"""
        if key == 'js' and isinstance(value, dict):
            try:
                # حفظ إعدادات البوت
                bot_settings = value.get('bot', {})
                for setting_key, setting_value in bot_settings.items():
                    db.set_bot_setting(setting_key, setting_value)

                # حفظ بيانات الاشتراك الإجباري إذا كانت موجودة
                sub_data = value.get('sub', {})
                if 'subK' in sub_data:
                    db.set_bot_setting('subK', sub_data['subK'])

                logger.info("Data saved to SQLite successfully")
                
            except Exception as e:
                logger.error(f"Error saving data to SQLite: {e}")

    def reload(self):
        """إعادة تحميل البيانات"""
        # لا حاجة له في النظام الجديد
        pass

    def _migrate_from_json(self):
        """ترحيل البيانات من JSON إلى SQLite (إذا لزم الأمر)"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    json_data = json.load(f)
                
                # ترحيل إعدادات البوت
                bot_settings = json_data.get('bot', {})
                for key, value in bot_settings.items():
                    db.set_bot_setting(key, value)
                
                # ترحيل بيانات الاشتراك الإجباري
                sub_data = json_data.get('sub', {})
                if 'subK' in sub_data:
                    db.set_bot_setting('subK', sub_data['subK'])
                
                logger.info("Data migrated from JSON to SQLite successfully")
                
            except Exception as e:
                logger.error(f"Error migrating data from JSON: {e}")