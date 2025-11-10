import logging
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

import config
import database as db
from keyboards_main import get_main_keyboard
from keyboards_channel import get_my_channels_keyboard, get_content_type_keyboard
from utils_helpers import get_user_data_from_update
from utils_validators import is_admin
from utils_subscription import check_all_subscriptions, send_subscription_required_message

logger = logging.getLogger(__name__)

# --- Command Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    يبدأ المحادثة عند إرسال /start.
    يسجل المستخدم ويعرض الرسالة المناسبة.
    """
    user_data = get_user_data_from_update(update)
    if not user_data:
        return ConversationHandler.END

    user_id = user_data['user_id']

    # إضافة أو تحديث المستخدم في قاعدة البيانات
    db.add_or_update_user(user_id, user_data['username'], user_data['first_name'], user_data['last_name'])

    # التحقق إذا كان الأدمن
    if user_id == config.ADMIN_ID:
        logger.info(f"Admin {user_id} started the bot.")
        await update.message.reply_text("👑 أهلاً بك أيها الأدمن!", reply_markup=get_main_keyboard())
        return ConversationHandler.END

    logger.info(f"User {user_id} started the bot.")
    
    # التحقق من الاشتراكات الإجبارية
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    if mandatory_subs:
        all_subscribed, missing_subs = await check_all_subscriptions(context.bot, user_id)
        if not all_subscribed:
            await send_subscription_required_message(update, context, missing_subs)
            return ConversationHandler.END
    
    await update.message.reply_text(config.WELCOME_MESSAGE, reply_markup=get_main_keyboard())
    return ConversationHandler.END


@is_admin
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """يعرض لوحة تحكم الأدمن الجديدة."""
    from main_admin import admin_panel as admin_panel_handler
    return await admin_panel_handler(update, context)


async def my_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """يعرض قنوات المستخدم."""
    user_id = update.effective_user.id
    
    # التحقق من الاشتراكات الإجبارية أولاً
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    if mandatory_subs:
        all_subscribed, missing_subs = await check_all_subscriptions(context.bot, user_id)
        if not all_subscribed:
            await send_subscription_required_message(update, context, missing_subs)
            return

    channels = db.get_user_channels(user_id)
    await update.message.reply_text(
        "📺 قنواتك المضافة:",
        reply_markup=get_my_channels_keyboard(channels)
    )

async def add_channel_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """يبدأ عملية إضافة قناة جديدة عبر أمر."""
    user_id = update.effective_user.id

    # التحقق من الاشتراكات الإجبارية أولاً
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    if mandatory_subs:
        all_subscribed, missing_subs = await check_all_subscriptions(context.bot, user_id)
        if not all_subscribed:
            await send_subscription_required_message(update, context, missing_subs)
            return ConversationHandler.END

    # التحقق من الحد الأقصى للقنوات
    if db.get_channel_count(user_id) >= config.MAX_CHANNELS_PER_USER:
        await update.message.reply_text("❌ لقد وصلت إلى الحد الأقصى لعدد القنوات المسموح به (3 قنوات).")
        return ConversationHandler.END

    # بدء محادثة جديدة لإضافة القناة
    context.user_data['new_channel'] = {}
    await update.message.reply_text(
        "📺 **مرحباً بك في إعداد القناة الجديدة!**\n\n"
        "سنقوم بإعداد قناتك خطوة بخطوة:\n"
        "1. 📋 التحقق من الصلاحيات\n"
        "2. 🎨 اختيار نوع المحتوى\n"
        "3. ⏰ تحديد جدول النشر\n\n"
        "🔍 **الخطوة 1:** أرسل معرف القناة الآن (مثال: @my_channel)",
        reply_markup=ReplyKeyboardRemove()
    )
    return config.WAITING_FOR_CHANNEL_USERNAME


async def add_channel_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """يبدأ عملية إضافة قناة جديدة عبر كولباك."""
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id

    # التحقق من الاشتراكات الإجبارية أولاً
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    if mandatory_subs:
        all_subscribed, missing_subs = await check_all_subscriptions(context.bot, user_id)
        if not all_subscribed:
            await query.edit_message_text("🔔 يجب الاشتراك في القنوات المطلوبة أولاً.")
            await send_subscription_required_message(update, context, missing_subs)
            return ConversationHandler.END

    if db.get_channel_count(user_id) >= config.MAX_CHANNELS_PER_USER:
        await query.edit_message_text("❌ لقد وصلت إلى الحد الأقصى لعدد القنوات المسموح به (3 قنوات).")
        return ConversationHandler.END

    context.user_data['new_channel'] = {}
    await query.edit_message_text(
        "📺 **مرحباً بك في إعداد القناة الجديدة!**\n\n"
        "سنقوم بإعداد قناتك خطوة بخطوة:\n"
        "1. 📋 التحقق من الصلاحيات\n"
        "2. 🎨 اختيار نوع المحتوى\n"
        "3. ⏰ تحديد جدول النشر\n\n"
        "🔍 **الخطوة 1:** أرسل معرف القناة الآن (مثال: @my_channel)"
    )
    return config.WAITING_FOR_CHANNEL_USERNAME


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """يلغي العملية الحالية ويعود للقائمة الرئيسية."""
    user_data = context.user_data
    if 'new_channel' in user_data:
        user_data.clear()

    await update.message.reply_text(
        "❌ تم إلغاء العملية.",
        reply_markup=get_main_keyboard()
    )
    return ConversationHandler.END

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """يعرض رسالة المساعدة."""
    help_text = """
📚 **مركز المساعدة - أوامر البوت**

🔹 **الأوامر الأساسية:**
/start - بدء استخدام البوت
/my_channels - عرض وإدارة قنواتك
/add_channel - إضافة قناة جديدة
/check_subs - التحقق من اشتراكاتك
/help - عرض هذه الرسالة

🔹 **للأدمن فقط:**
/admin - عرض لوحة التحكم

🔹 **إدارة المحادثات:**
/cancel - إلغاء أي عملية جارية

💡 **نصائح سريعة:**
• يمكنك إضافة حتى 3 قنوات مختلفة
• استخدم التوقيعات لجعل المحتوى فريداً
• يمكنك جدولة منشورات مسبقاً
"""
    await update.message.reply_text(help_text)

async def check_my_subscriptions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """فحص اشتراكات المستخدم الحالي."""
    user_id = update.effective_user.id
    
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    
    if not mandatory_subs:
        await update.message.reply_text("✅ لا توجد قنوات اشتراك إجباري مطلوبة حالياً.")
        return
    
    all_subscribed, missing_subs = await check_all_subscriptions(context.bot, user_id)
    
    if all_subscribed:
        await update.message.reply_text("🎉 أنت مشترك في جميع القنوات المطلوبة!")
    else:
        await send_subscription_required_message(update, context, missing_subs)