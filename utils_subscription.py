import logging
from telegram import Update
from telegram.ext import ContextTypes
import database as db

logger = logging.getLogger(__name__)

async def check_user_subscription(bot, user_id, channel_id):
    """
    التحقق من اشتراك المستخدم في قناة معينة
    """
    try:
        member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
        is_subscribed = member.status in ['member', 'administrator', 'creator']
        
        # تحديث حالة الاشتراك في قاعدة البيانات
        db.update_user_subscription_status(user_id, channel_id, is_subscribed)
        
        return is_subscribed
    except Exception as e:
        logger.error(f"Error checking subscription for user {user_id} in channel {channel_id}: {e}")
        # في حالة الخطأ، نفترض أن المستخدم غير مشترك
        db.update_user_subscription_status(user_id, channel_id, False)
        return False

async def check_all_subscriptions(bot, user_id):
    """
    التحقق من جميع اشتراكات المستخدم وإرسال تنبيه إذا كان ناقصاً
    """
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    
    if not mandatory_subs:
        return True, []  # إرجاع قيمتين: حالة الاشتراك + قائمة فارغة

    missing_subs = []
    for subscription in mandatory_subs:
        is_subscribed = await check_user_subscription(bot, user_id, subscription['channel_id'])
        if not is_subscribed:
            missing_subs.append(subscription)

    return len(missing_subs) == 0, missing_subs  # إرجاع قيمتين: حالة الاشتراك + القنوات الناقصة

async def check_mandatory_subscriptions(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
    """
    التحقق من جميع الاشتراكات الإجبارية للمستخدم
    """
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    
    if not mandatory_subs:
        return None

    missing_subscriptions = []
    
    for subscription in mandatory_subs:
        is_subscribed = await check_user_subscription(context.bot, user_id, subscription['channel_id'])
        if not is_subscribed:
            missing_subscriptions.append(subscription)

    if missing_subscriptions:
        await send_subscription_required_message(update, context, missing_subscriptions)
        return True
    
    return None

async def send_subscription_required_message(update: Update, context: ContextTypes.DEFAULT_TYPE, subscriptions: list):
    """
    إرسال رسالة المطالبة بالاشتراك في القنوات الإجبارية
    """
    message = "📋 **للاستمرار في استخدام البوت، يرجى الانضمام إلى القنوات التالية:**\n\n"
    
    for sub in subscriptions:
        channel_type = "قناة" if sub['channel_type'] == 'channel' else "مجموعة"
        message += f"🔗 {sub['channel_username']} ({channel_type})\n"
    
    message += "\n📌 بعد الانضمام إلى جميع القنوات أعلاه، أرسل /start مرة أخرى للتحقق."
    
    if update.message:
        await update.message.reply_text(message, parse_mode='Markdown')
    elif update.callback_query:
        await update.callback_query.edit_message_text(message, parse_mode='Markdown')

async def check_subscriptions_job(bot):
    """
    مهمة دورية للتحقق من اشتراكات جميع المستخدمين
    """
    logger.info("بدء المهمة الدورية للتحقق من الاشتراكات...")
    
    approved_users = db.get_approved_users()
    mandatory_subs = db.get_mandatory_subscriptions(active_only=True)
    
    if not mandatory_subs:
        return

    for user_id in approved_users:
        try:
            all_subscribed = True
            missing_subs = []
            
            for sub in mandatory_subs:
                is_subscribed = await check_user_subscription(bot, user_id, sub['channel_id'])
                if not is_subscribed:
                    all_subscribed = False
                    missing_subs.append(sub)
            
            if not all_subscribed:
                # إرسال تنبيه للمستخدم
                message = "⚠️ **تنبيه مهم:**\n\n"
                message += "يجب عليك الانضمام إلى القنوات التالية للاستمرار في استخدام البوت:\n\n"
                
                for sub in missing_subs:
                    channel_type = "قناة" if sub['channel_type'] == 'channel' else "مجموعة"
                    message += f"• {sub['channel_username']} ({channel_type})\n"
                
                message += "\n📌 بعد الانضمام، أرسل /check_subs للتحقق من الاشتراك."
                
                await bot.send_message(chat_id=user_id, text=message, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"خطأ في التحقق من اشتراكات المستخدم {user_id}: {e}")