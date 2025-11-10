import logging
import json
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

import config
import database as db
from admin_manager import remove_admin
from ban_manager import unban_user
from keyboards_main import get_main_keyboard
from keyboards_channel import (
    get_my_channels_keyboard, get_edit_channel_keyboard, get_content_type_keyboard,
    get_schedule_days_keyboard, get_schedule_times_keyboard, get_channel_saved_keyboard,
    get_confirm_delete_keyboard
)
from utils_helpers import get_user_data_from_update
from utils_validators import is_admin

logger = logging.getLogger(__name__)

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """المعالج الرئيسي لجميع استعلامات الكولباك."""
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    logger.info(f"Received callback query from user {user_id} with data: {data}")

    # --- معالجة أزرار لوحة الأدمن ---
    if data.startswith("toggle_"):
        await handle_admin_toggle(update, context)
    elif data == "broDa":
        await handle_admin_broadcast(update, context)
    elif data == "ChaneLL":
        await handle_admin_channels(update, context)

    # --- إدارة الأدمن ---
    elif data.startswith("remove_admin_"):
        return await remove_admin(update, context)

    # --- إدارة الحظر ---
    elif data.startswith("unban_user_"):
        return await unban_user(update, context)

    # --- إدارة القنوات ---
    elif data == config.CALLBACK_MY_CHANNELS:
        channels = db.get_user_channels(user_id)
        await query.edit_message_text("📺 قنواتك المضافة:", reply_markup=get_my_channels_keyboard(channels))
    elif data.startswith(config.CALLBACK_EDIT_CHANNEL):
        channel_id = data.replace(config.CALLBACK_EDIT_CHANNEL, "")
        channel = db.get_channel(channel_id)
        if channel:
            await query.edit_message_text(f"📺 إدارة القناة: {channel['channel_username']}", reply_markup=get_edit_channel_keyboard(channel_id, channel['active']))
    elif data.startswith(config.CALLBACK_TOGGLE_ACTIVE):
        channel_id = data.replace(config.CALLBACK_TOGGLE_ACTIVE, "")
        channel = db.get_channel(channel_id)
        if channel:
            new_status = not channel['active']
            db.update_channel_active_status(channel_id, new_status)
            status_text = "نشطة" if new_status else "غير نشطة"
            await query.edit_message_text(f"✅ تم تغيير حالة القناة {channel['channel_username']} إلى {status_text}.", reply_markup=get_edit_channel_keyboard(channel_id, new_status))
    elif data.startswith(config.CALLBACK_DELETE_CHANNEL):
        channel_id = data.replace(config.CALLBACK_DELETE_CHANNEL, "")
        channel = db.get_channel(channel_id)
        if channel:
            await query.edit_message_text(
                f"⚠️ **هل أنت متأكد من أنك تريد حذف القناة {channel['channel_username']}؟**\n\n"
                "سيتم حذف جميع البيانات المتعلقة بها ولا يمكن التراجع عن هذا الإجراء.",
                reply_markup=get_confirm_delete_keyboard(channel_id)
            )
    elif data.startswith(config.CALLBACK_CONFIRM_DELETE_CHANNEL):
        channel_id = data.replace(config.CALLBACK_CONFIRM_DELETE_CHANNEL, "")
        channel = db.get_channel(channel_id)
        if channel:
            if db.delete_channel(channel_id):
                # Reload scheduler after deleting a channel
                from utils_schedule import setup_scheduler
                setup_scheduler(context.bot)
                await query.edit_message_text(f"🗑️ تم حذف القناة {channel['channel_username']} بنجاح.")
                # Go back to channels list
                channels = db.get_user_channels(user_id)
                await query.message.reply_text("📺 قنواتك المضافة:", reply_markup=get_my_channels_keyboard(channels))
            else:
                await query.edit_message_text("❌ حدث خطأ أثناء حذف القناة.", reply_markup=get_edit_channel_keyboard(channel_id, channel['active']))

    elif data == config.CALLBACK_BACK_TO_CHANNELS:
        channels = db.get_user_channels(user_id)
        await query.edit_message_text("📺 قنواتك المضافة:", reply_markup=get_my_channels_keyboard(channels))
    elif data == config.CALLBACK_BACK_TO_MAIN:
         await query.edit_message_text("🏠 تم العودة للقائمة الرئيسية. استخدم الأزرار بالأسفل.", reply_markup=None)
         await context.bot.send_message(chat_id=user_id, text="🏠 القائمة الرئيسية:", reply_markup=get_main_keyboard())

    # --- إدارة الاشتراكات الإجبارية ---
    elif data == "list_subscriptions":
        from handlers_subscription import list_subscriptions
        return await list_subscriptions(update, context)
    elif data.startswith("sub_details_"):
        from handlers_subscription import subscription_details
        return await subscription_details(update, context)
    elif data.startswith(config.CALLBACK_TOGGLE_SUBSCRIPTION):
        from handlers_subscription import toggle_subscription
        return await toggle_subscription(update, context)
    elif data.startswith(config.CALLBACK_DELETE_SUBSCRIPTION):
        from handlers_subscription import delete_subscription
        return await delete_subscription(update, context)
    elif data.startswith(config.CALLBACK_CONFIRM_DELETE_SUBSCRIPTION):
        from handlers_subscription import confirm_delete_subscription
        return await confirm_delete_subscription(update, context)
    elif data == "subscription_stats":
        from handlers_subscription import subscription_stats
        return await subscription_stats(update, context)
    elif data == "check_subscriptions":
        from handlers_subscription import check_user_subscriptions
        return await check_user_subscriptions(update, context)

    # --- التعامل مع أزرار المعلومات (لا تفعل شيئاً عند النقر) ---
    elif data in ["max_limit_reached", "time_count"]:
        # تجاهل النقر على أزرار المعلومات (الحد الأقصى وعدد الأوقات)
        pass

    # --- أزرار ما بعد حفظ القناة ---
    elif data == "create_post_now":
        from handlers_messages import post_start
        return await post_start(update, context)
    elif data == config.CALLBACK_ADD_CHANNEL:
        from handlers_commands import add_channel_start_callback
        return await add_channel_start_callback(update, context)
    elif data == config.CALLBACK_MY_CHANNELS:
        channels = db.get_user_channels(user_id)
        await query.edit_message_text("📺 قنواتك المضافة:", reply_markup=get_my_channels_keyboard(channels))

    # --- إلغاء الإعداد ---
    elif data == config.CALLBACK_CANCEL_SETUP:
        await query.edit_message_text("❌ تم إلغاء عملية الإعداد.")
        context.user_data.clear()
        # No return state needed as this is not in a conversation

# --- دوال مساعدة للكولباك ---

# --- دوال مساعدة للوحة الأدمن ---

async def handle_admin_toggle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة أزرار التبديل في لوحة الأدمن."""
    query = update.callback_query
    toggle_key = query.data.replace("toggle_", "")
    
    # الحصول على القيمة الحالية من قاعدة البيانات
    current_value = db.get_bot_setting(toggle_key, '❌')
    new_status = "✅" if current_value == "❌" else "❌"
    
    # حفظ القيمة الجديدة
    db.set_bot_setting(toggle_key, new_status)
    
    await query.answer(f"تم التغيير الى {new_status}")
    
    # تحديث القائمة
    from main_admin import admin_panel
    await admin_panel(update, context)

async def handle_admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة زر البث في لوحة الأدمن."""
    query = update.callback_query
    await query.answer()
    
    from broadcast_manager import show_broadcast_menu
    await show_broadcast_menu(update, context)

async def handle_admin_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة زر القنوات في لوحة الأدمن."""
    query = update.callback_query
    await query.answer()
    
    from subscription_manager import show_channel_menu
    await show_channel_menu(update, context)