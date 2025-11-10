import json
import logging
import os
from dotenv import load_dotenv

# تحميل متغيرات البيئة من ملف .env
load_dotenv()

# إعداد اللوجر
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def load_config(filename="config.json"):
    """تحميل الإعدادات من ملف JSON."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"ملف الإعدادات '{filename}' غير موجود.")
        return None
    except json.JSONDecodeError:
        logger.error(f"خطأ في تحليل ملف JSON '{filename}'.")
        return None

# تحميل الإعدادات عند بدء تشغيل الوحدة
config_data = load_config()

if config_data:
    # --- الإعدادات العامة ---
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    GROQ_API_KEY = os.getenv('GROQ_API_KEY')

    if not BOT_TOKEN or not GROQ_API_KEY:
        logger.critical("BOT_TOKEN and GROQ_API_KEY must be set as environment variables.")
        exit()

    BOT_USERNAME = config_data.get('configuration', {}).get('bot_username')
    ADMIN_ID = config_data.get('configuration', {}).get('admin_id')
    OFFICIAL_CHANNEL = config_data.get('configuration', {}).get('official_channel')
    WELCOME_MESSAGE = config_data.get('configuration', {}).get('welcome_message')
    MAX_CHANNELS_PER_USER = config_data.get('configuration', {}).get('max_channels_per_user', 3)
    DEFAULT_POST_SIGNATURE = config_data.get('configuration', {}).get('default_post_signature')

    # --- إعدادات الذكاء الاصطناعي ---
    AI_PROVIDER = config_data.get('ai_settings', {}).get('provider')
    GROQ_MODEL = config_data.get('ai_settings', {}).get('groq_model', 'mixtral-8x7b-32768')
    TEXT_GEN_PARAMS = config_data.get('ai_settings', {}).get('text_generation_parameters', {})
    CONTENT_PROMPTS = config_data.get('ai_settings', {}).get('content_types_and_prompts', {})

    # --- أزرار واجهة المستخدم ---
    UI_BUTTONS = config_data.get('ui_elements', {}).get('buttons', {})

    # --- أنواع المحتوى ---
    CONTENT_TYPES = list(CONTENT_PROMPTS.keys())

    # --- بنية البيانات ---
    DATABASE_SCHEMA = config_data.get('database_schema', {})

else:
    logger.critical("فشل تحميل ملف الإعدادات. سيتم استخدام قيم فارغة، وقد لا يعمل البوت بشكل صحيح.")
    BOT_TOKEN = None
    ADMIN_ID = None
    GROQ_API_KEY = None
    GROQ_MODEL = 'mixtral-8x7b-32768'
    TEXT_GEN_PARAMS = {}
    CONTENT_PROMPTS = {}
    UI_BUTTONS = {}
    CONTENT_TYPES = []
    DATABASE_SCHEMA = {}

# --- ثوابت المحادثة ---
(SELECTING_ACTION, ADDING_CHANNEL, SETTING_CONTENT_TYPE,
 SETTING_SCHEDULE_DAYS, SETTING_SCHEDULE_TIME,
 WAITING_FOR_CHANNEL_USERNAME, WAITING_FOR_CUSTOM_TIME,
 POST_TOPIC, POST_CONFIRM, EDITING_CHANNEL_TYPE,
 EDITING_SCHEDULE_DAYS, EDITING_SCHEDULE_TIME,
 SELECTING_CHANNEL_FOR_SIGNATURE, WAITING_FOR_SIGNATURE,
 SELECTING_CHANNEL_FOR_POST, WAITING_FOR_TOPIC, CONFIRMING_POST,
 BROADCAST_SELECT_TYPE, BROADCAST_WAIT_MESSAGE, BROADCAST_CONFIRM,
 SUBSCRIPTION_ADD_CHANNEL, SUBSCRIPTION_CONFIRM, 
 SUBSCRIPTION_MANAGE, SUBSCRIPTION_CHECK,
 ADD_AD, WAITING_FOR_CUSTOM_CONTENT) = range(26)

# --- تعريفات الكولباك ---
CALLBACK_ADMIN_PANEL = "admin_panel"
CALLBACK_ADD_CHANNEL = "add_channel"
CALLBACK_MY_CHANNELS = "my_channels"
CALLBACK_VIEW_CHANNEL = "view_channel_"
CALLBACK_EDIT_CHANNEL = "edit_"
CALLBACK_DELETE_CHANNEL = "delete_"
CALLBACK_CONFIRM_DELETE_CHANNEL = "confirm_delete_"
CALLBACK_TOGGLE_ACTIVE = "toggle_active_"
CALLBACK_EDIT_TYPE = "edit_type_"
CALLBACK_SAVE_TYPE = "save_type_"
CALLBACK_EDIT_SCHEDULE = "edit_schedule_"
CALLBACK_BACK_TO_CHANNELS = "back_to_channels"
CALLBACK_BACK_TO_MAIN = "back_to_main"
CALLBACK_CANCEL_SETUP = "cancel_setup"
CALLBACK_SAVE_CHANNEL = "save_channel"
CALLBACK_BROADCAST = "broadcast"
CALLBACK_BROADCAST_HISTORY = "broadcast_history"

# --- ثوابت الاشتراك الإجباري ---
CALLBACK_ADD_SUBSCRIPTION = "add_subscription"
CALLBACK_MANAGE_SUBSCRIPTIONS = "manage_subscriptions"
CALLBACK_TOGGLE_SUBSCRIPTION = "toggle_sub_"
CALLBACK_DELETE_SUBSCRIPTION = "delete_sub_"
CALLBACK_CONFIRM_DELETE_SUBSCRIPTION = "confirm_delete_sub_"

# --- أيام الأسبوع ---
DAYS_OF_WEEK = {
    "Monday": "الاثنين",
    "Tuesday": "الثلاثاء",
    "Wednesday": "الأربعاء",
    "Thursday": "الخميس",
    "Friday": "الجمعة",
    "Saturday": "السبت",
    "Sunday": "الأحد"
}

# --- أوقات الجدولة (12 ساعة) ---
SCHEDULE_TIMES_12H = [
    "10ص", "11ص", "12م", "1م", "2م", "3م", "4م", "5م", 
    "6م", "7م", "8م", "9م", "10م", "11م", "12ص", "1ص", "2ص"
]