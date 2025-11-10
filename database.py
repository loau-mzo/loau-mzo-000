import sqlite3
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path='bot_database.db'):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """تهيئة جداول قاعدة البيانات"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # جدول إعدادات البوت
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bot_settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT,
                    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول المستخدمين (تم إزالة حقلي is_approved و approval_date)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    is_banned BOOLEAN DEFAULT FALSE,
                    ban_date TIMESTAMP,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول الأدمنية
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS admins (
                    user_id INTEGER PRIMARY KEY,
                    adder_id INTEGER,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (adder_id) REFERENCES users (user_id)
                )
            ''')

            # جدول القنوات
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS channels (
                    channel_id TEXT PRIMARY KEY,
                    channel_username TEXT,
                    owner_id INTEGER,
                    content_type TEXT,
                    posting_schedule TEXT,
                    custom_signature TEXT,
                    sources_mention BOOLEAN DEFAULT TRUE,
                    active BOOLEAN DEFAULT TRUE,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (owner_id) REFERENCES users (user_id)
                )
            ''')
            
            # جدول المحتوى المنشور
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS published_content (
                    content_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id TEXT,
                    content_text TEXT,
                    content_image BLOB,
                    signature TEXT,
                    post_date TIMESTAMP,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (channel_id) REFERENCES channels (channel_id)
                )
            ''')
            
            # جدول البث الشامل
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS broadcast_messages (
                    broadcast_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id INTEGER,
                    message_text TEXT,
                    target_type TEXT,
                    sent_count INTEGER,
                    failed_count INTEGER,
                    broadcast_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (sender_id) REFERENCES users (user_id)
                )
            ''')
            
            # جدول الاشتراكات الإجبارية
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mandatory_subscriptions (
                    channel_id TEXT PRIMARY KEY,
                    channel_username TEXT,
                    channel_type TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    added_by INTEGER,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (added_by) REFERENCES users (user_id)
                )
            ''')
            
            # جدول تتبع اشتراكات المستخدمين
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_subscriptions (
                    user_id INTEGER,
                    channel_id TEXT,
                    is_subscribed BOOLEAN DEFAULT FALSE,
                    last_check_date TIMESTAMP,
                    PRIMARY KEY (user_id, channel_id),
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (channel_id) REFERENCES mandatory_subscriptions (channel_id)
                )
            ''')
            
            # إضافة الإعدادات الافتراضية
            default_settings = [
                ('SubC', '✅'),
                ('TBr', '✅'),
                ('backp', '✅'),
                ('Notices', '❌'),
                ('Forward', '❌'),
                ('BotS', '✅'),
                ('TSF', '❌'),
                ('MNT', '❌'),
                ('startB', '0'),
                ('subK', 'اشترك في قنواتنا أولاً')
            ]
            
            cursor.executemany('''
                INSERT OR IGNORE INTO bot_settings (setting_key, setting_value)
                VALUES (?, ?)
            ''', default_settings)
            
            conn.commit()

    # دوال إعدادات البوت
    def get_bot_setting(self, setting_key, default=None):
        """الحصول على إعداد معين"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT setting_value FROM bot_settings WHERE setting_key = ?', (setting_key,))
                result = cursor.fetchone()
                return result[0] if result else default
        except sqlite3.Error as e:
            logger.error(f"Error getting bot setting {setting_key}: {e}")
            return default

    def set_bot_setting(self, setting_key, setting_value):
        """تعيين إعداد معين"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO bot_settings (setting_key, setting_value)
                    VALUES (?, ?)
                ''', (setting_key, setting_value))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error setting bot setting {setting_key}: {e}")
            return False

    def get_all_bot_settings(self):
        """الحصول على جميع إعدادات البوت"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('SELECT setting_key, setting_value FROM bot_settings')
                return {row['setting_key']: row['setting_value'] for row in cursor.fetchall()}
        except sqlite3.Error as e:
            logger.error(f"Error getting all bot settings: {e}")
            return {}

    # دوال المستخدمين (تم إزالة دوال الموافقة)
    def add_or_update_user(self, user_id, username, first_name, last_name):
        """إضافة أو تحديث مستخدم في قاعدة البيانات"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO users (user_id, username, first_name, last_name)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, username, first_name, last_name))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error adding/updating user: {e}")
            return False

    def is_user_approved(self, user_id):
        """جميع المستخدمين معتبرون موافق عليهم الآن"""
        return not self.is_user_banned(user_id)

    def is_user_banned(self, user_id):
        """التحقق إذا كان المستخدم محظوراً"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT is_banned FROM users WHERE user_id = ?', (user_id,))
                result = cursor.fetchone()
                return result and result[0] == 1
        except sqlite3.Error as e:
            logger.error(f"Error checking if user is banned: {e}")
            return False

    def ban_user(self, user_id):
        """حظر مستخدم"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE users
                    SET is_banned = 1, ban_date = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                ''', (user_id,))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error banning user: {e}")
            return False

    def unban_user(self, user_id):
        """رفع الحظر عن مستخدم"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE users
                    SET is_banned = 0, ban_date = NULL
                    WHERE user_id = ?
                ''', (user_id,))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error unbanning user: {e}")
            return False

    def get_banned_users(self):
        """الحصول على قائمة المستخدمين المحظورين"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT user_id, username, ban_date
                    FROM users
                    WHERE is_banned = 1
                ''')
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting banned users: {e}")
            return []

    def get_user_stats(self):
        """الحصول على إحصائيات المستخدمين"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM users')
                total = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM users WHERE is_banned = 0')
                active = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM users WHERE is_banned = 1')
                banned = cursor.fetchone()[0]
                
                return {
                    'total': total,
                    'active': active,
                    'banned': banned
                }
                
        except sqlite3.Error as e:
            logger.error(f"Error getting user stats: {e}")
            return {'total': 0, 'active': 0, 'banned': 0}

    # دوال الأدمنية
    def add_admin(self, user_id, adder_id):
        """إضافة أدمن جديد"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR IGNORE INTO admins (user_id, adder_id)
                    VALUES (?, ?)
                ''', (user_id, adder_id))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error adding admin: {e}")
            return False

    def remove_admin(self, user_id):
        """إزالة أدمن"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM admins WHERE user_id = ?', (user_id,))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error removing admin: {e}")
            return False

    def get_admins(self):
        """الحصول على قائمة الأدمنية"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT a.user_id, u.username, a.added_date
                    FROM admins a
                    JOIN users u ON a.user_id = u.user_id
                ''')
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting admins: {e}")
            return []

    def is_admin(self, user_id):
        """التحقق إذا كان المستخدم أدمن"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT 1 FROM admins WHERE user_id = ?', (user_id,))
                return cursor.fetchone() is not None
        except sqlite3.Error as e:
            logger.error(f"Error checking if user is admin: {e}")
            return False

    # دوال القنوات
    def get_user_channels(self, user_id):
        """الحصول على قنوات المستخدم"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM channels 
                    WHERE owner_id = ?
                    ORDER BY created_date DESC
                ''', (user_id,))
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting user channels: {e}")
            return []

    def get_channel_count(self, user_id):
        """الحصول على عدد قنوات المستخدم"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT COUNT(*) FROM channels WHERE owner_id = ?', (user_id,))
                return cursor.fetchone()[0]
        except sqlite3.Error as e:
            logger.error(f"Error getting channel count: {e}")
            return 0

    def add_channel(self, channel_id, channel_username, owner_id, content_type, posting_schedule, custom_signature):
        """إضافة قناة جديدة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO channels 
                    (channel_id, channel_username, owner_id, content_type, posting_schedule, custom_signature)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (channel_id, channel_username, owner_id, content_type, 
                      json.dumps(posting_schedule), custom_signature))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error adding channel: {e}")
            return False

    def get_channel(self, channel_id):
        """الحصول على معلومات قناة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM channels WHERE channel_id = ?', (channel_id,))
                result = cursor.fetchone()
                return dict(result) if result else None
        except sqlite3.Error as e:
            logger.error(f"Error getting channel: {e}")
            return None

    def update_channel_active_status(self, channel_id, active):
        """تحديث حالة نشاط القناة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE channels 
                    SET active = ?
                    WHERE channel_id = ?
                ''', (active, channel_id))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error updating channel status: {e}")
            return False

    def delete_channel(self, channel_id):
        """حذف قناة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM channels WHERE channel_id = ?', (channel_id,))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error deleting channel: {e}")
            return False

    def update_channel_content_type(self, channel_id, content_type):
        """تحديث نوع محتوى القناة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE channels 
                    SET content_type = ?
                    WHERE channel_id = ?
                ''', (content_type, channel_id))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error updating channel content type: {e}")
            return False

    def update_channel_schedule(self, channel_id, schedule):
        """تحديث جدول النشر للقناة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE channels 
                    SET posting_schedule = ?
                    WHERE channel_id = ?
                ''', (json.dumps(schedule), channel_id))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error updating channel schedule: {e}")
            return False

    def update_channel_signature(self, channel_id, signature):
        """تحديث توقيع القناة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE channels 
                    SET custom_signature = ?
                    WHERE channel_id = ?
                ''', (signature, channel_id))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error updating channel signature: {e}")
            return False

    def get_all_active_channels(self):
        """الحصول على جميع القنوات النشطة"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM channels WHERE active = 1')
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting active channels: {e}")
            return []

    def log_published_post(self, channel_id, content_text):
        """تسجيل منشور تم نشره"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO published_content 
                    (channel_id, content_text, post_date)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                ''', (channel_id, content_text))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error logging published post: {e}")
            return False

    def log_broadcast_message(self, sender_id, message_text, target_type, sent_count, failed_count):
        """تسجيل رسالة بث"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO broadcast_messages 
                    (sender_id, message_text, target_type, sent_count, failed_count)
                    VALUES (?, ?, ?, ?, ?)
                ''', (sender_id, message_text, target_type, sent_count, failed_count))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error logging broadcast: {e}")
            return False

    def get_broadcast_history(self, limit=10):
        """الحصول على سجل البث"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT bm.*, u.first_name
                    FROM broadcast_messages bm
                    LEFT JOIN users u ON bm.sender_id = u.user_id
                    ORDER BY bm.broadcast_date DESC
                    LIMIT ?
                ''', (limit,))
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting broadcast history: {e}")
            return []

    def get_all_users(self):
        """الحصول على جميع المستخدمين"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT user_id FROM users')
                return [row[0] for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting all users: {e}")
            return []

    # دوال الاشتراك الإجباري
    def add_mandatory_subscription(self, channel_id, channel_username, channel_type, added_by):
        """إضافة اشتراك إجباري جديد"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO mandatory_subscriptions 
                    (channel_id, channel_username, channel_type, added_by)
                    VALUES (?, ?, ?, ?)
                ''', (channel_id, channel_username, channel_type, added_by))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error adding mandatory subscription: {e}")
            return False

    def get_mandatory_subscriptions(self, active_only=True):
        """الحصول على قائمة الاشتراكات الإجبارية"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                if active_only:
                    cursor.execute('''
                        SELECT * FROM mandatory_subscriptions 
                        WHERE is_active = 1
                        ORDER BY added_date DESC
                    ''')
                else:
                    cursor.execute('''
                        SELECT * FROM mandatory_subscriptions 
                        ORDER BY added_date DESC
                    ''')
                
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting mandatory subscriptions: {e}")
            return []

    def update_subscription_status(self, channel_id, is_active):
        """تحديث حالة الاشتراك الإجباري"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE mandatory_subscriptions 
                    SET is_active = ?
                    WHERE channel_id = ?
                ''', (is_active, channel_id))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error updating subscription status: {e}")
            return False

    def delete_mandatory_subscription(self, channel_id):
        """حذف اشتراك إجباري"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    DELETE FROM mandatory_subscriptions 
                    WHERE channel_id = ?
                ''', (channel_id,))
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error deleting subscription: {e}")
            return False

    def update_user_subscription_status(self, user_id, channel_id, is_subscribed):
        """تحديث حالة اشتراك المستخدم في قناة إجبارية"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO user_subscriptions 
                    (user_id, channel_id, is_subscribed, last_check_date)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ''', (user_id, channel_id, is_subscribed))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error updating user subscription: {e}")
            return False

    def get_user_subscription_status(self, user_id):
        """الحصول على حالة اشتراكات المستخدم"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT ms.channel_id, ms.channel_username, us.is_subscribed, us.last_check_date
                    FROM mandatory_subscriptions ms
                    LEFT JOIN user_subscriptions us ON ms.channel_id = us.channel_id AND us.user_id = ?
                    WHERE ms.is_active = 1
                ''', (user_id,))
                
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting user subscription status: {e}")
            return []

    def get_subscription_stats(self):
        """الحصول على إحصائيات الاشتراكات"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM mandatory_subscriptions WHERE is_active = 1')
                total_subscriptions = cursor.fetchone()[0]
                
                if total_subscriptions > 0:
                    cursor.execute('''
                        SELECT COUNT(DISTINCT us.user_id) 
                        FROM user_subscriptions us
                        WHERE us.is_subscribed = 1
                        AND us.user_id IN (
                            SELECT user_id 
                            FROM user_subscriptions 
                            WHERE is_subscribed = 1
                            GROUP BY user_id 
                            HAVING COUNT(*) = ?
                        )
                    ''', (total_subscriptions,))
                    completed_users = cursor.fetchone()[0]
                else:
                    completed_users = 0
                
                return {
                    'total_subscriptions': total_subscriptions,
                    'completed_users': completed_users
                }
                
        except sqlite3.Error as e:
            logger.error(f"Error getting subscription stats: {e}")
            return {'total_subscriptions': 0, 'completed_users': 0}

    def get_full_backup_data(self):
        """الحصول على جميع البيانات من جميع الجداول للنسخ الاحتياطي"""
        tables = [
            'bot_settings', 'users', 'admins', 'channels',
            'published_content', 'broadcast_messages', 'mandatory_subscriptions',
            'user_subscriptions'
        ]
        backup_data = {}
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                for table in tables:
                    cursor.execute(f"SELECT * FROM {table}")
                    backup_data[table] = [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error getting full backup data: {e}")
            return None
        return backup_data

# إنشاء كائن قاعدة البيانات العالمي
db_instance = Database()

# تعريف دوال واجهة البرمجة للوصول إلى دوال الكلاس
def init_db():
    return db_instance.init_db()

def get_bot_setting(setting_key, default=None):
    return db_instance.get_bot_setting(setting_key, default)

def set_bot_setting(setting_key, setting_value):
    return db_instance.set_bot_setting(setting_key, setting_value)

def get_all_bot_settings():
    return db_instance.get_all_bot_settings()

def add_or_update_user(user_id, username, first_name, last_name):
    return db_instance.add_or_update_user(user_id, username, first_name, last_name)

def is_user_approved(user_id):
    return db_instance.is_user_approved(user_id)

def is_user_banned(user_id):
    return db_instance.is_user_banned(user_id)

def ban_user(user_id):
    return db_instance.ban_user(user_id)

def unban_user(user_id):
    return db_instance.unban_user(user_id)

def get_banned_users():
    return db_instance.get_banned_users()

def get_user_stats():
    return db_instance.get_user_stats()

def add_admin(user_id, adder_id):
    return db_instance.add_admin(user_id, adder_id)

def remove_admin(user_id):
    return db_instance.remove_admin(user_id)

def get_admins():
    return db_instance.get_admins()

def is_admin(user_id):
    return db_instance.is_admin(user_id)

def get_user_channels(user_id):
    return db_instance.get_user_channels(user_id)

def get_channel_count(user_id):
    return db_instance.get_channel_count(user_id)

def add_channel(channel_id, channel_username, owner_id, content_type, posting_schedule, custom_signature):
    return db_instance.add_channel(channel_id, channel_username, owner_id, content_type, posting_schedule, custom_signature)

def get_channel(channel_id):
    return db_instance.get_channel(channel_id)

def update_channel_active_status(channel_id, active):
    return db_instance.update_channel_active_status(channel_id, active)

def delete_channel(channel_id):
    return db_instance.delete_channel(channel_id)

def update_channel_content_type(channel_id, content_type):
    return db_instance.update_channel_content_type(channel_id, content_type)

def update_channel_schedule(channel_id, schedule):
    return db_instance.update_channel_schedule(channel_id, schedule)

def update_channel_signature(channel_id, signature):
    return db_instance.update_channel_signature(channel_id, signature)

def get_all_active_channels():
    return db_instance.get_all_active_channels()

def log_published_post(channel_id, content_text):
    return db_instance.log_published_post(channel_id, content_text)

def log_broadcast_message(sender_id, message_text, target_type, sent_count, failed_count):
    return db_instance.log_broadcast_message(sender_id, message_text, target_type, sent_count, failed_count)

def get_broadcast_history(limit=10):
    return db_instance.get_broadcast_history(limit)

def get_all_users():
    return db_instance.get_all_users()

def add_mandatory_subscription(channel_id, channel_username, channel_type, added_by):
    return db_instance.add_mandatory_subscription(channel_id, channel_username, channel_type, added_by)

def get_mandatory_subscriptions(active_only=True):
    return db_instance.get_mandatory_subscriptions(active_only)

def update_subscription_status(channel_id, is_active):
    return db_instance.update_subscription_status(channel_id, is_active)

def delete_mandatory_subscription(channel_id):
    return db_instance.delete_mandatory_subscription(channel_id)

def update_user_subscription_status(user_id, channel_id, is_subscribed):
    return db_instance.update_user_subscription_status(user_id, channel_id, is_subscribed)

def get_user_subscription_status(user_id):
    return db_instance.get_user_subscription_status(user_id)

def get_subscription_stats():
    return db_instance.get_subscription_stats()

def get_full_backup_data():
    return db_instance.get_full_backup_data()