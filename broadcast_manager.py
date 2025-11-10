from telegram import Update, InlineKeyboardMarkup
from telegram.ext import CallbackContext, ConversationHandler
import keyboards
import database as db
from utils_validators import is_admin
import logging
import asyncio

logger = logging.getLogger(__name__)

# Conversation states
WAIT_BROADCAST_MESSAGE, WAIT_FORWARD_MESSAGE = range(2)

@is_admin
async def show_broadcast_menu(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    
    # الحصول على الإعدادات من SQLite مباشرة
    tbr_status = db.get_bot_setting('TBr', '❌')
    start_b = db.get_bot_setting('startB', 0)
    
    text = "• قسم الاذاعه 📢\n\n- يمكنك من هنا ارسال رسائل للاعضاء\n- وارسال رسائل للكروبات\n- وارسال رسائل للكل\n\n~~~~~~~~~~~~~~~~~"
    
    # إنشاء هيكل البيانات المتوقع
    js_data = {
        'bot': {
            'TBr': tbr_status,
            'startB': start_b
        }
    }
    
    keyboard = keyboards.get_broadcast_menu_keyboard(js_data)
    
    await query.answer()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')

async def _start_broadcast(update: Update, context: CallbackContext, broadcast_type: str, forward: bool = False) -> int:
    """Starts the broadcast conversation."""
    query = update.callback_query
    context.user_data['broadcast_type'] = broadcast_type
    
    action_text = "للتوجيه" if forward else "للإرسال"
    await query.answer()
    await query.edit_message_text(f"الآن قم بإرسال الرسالة التي تريدها {action_text}.", reply_markup=keyboards.get_back_button("cancel_broadcast"))
    
    return WAIT_BROADCAST_MESSAGE if not forward else WAIT_FORWARD_MESSAGE

@is_admin
async def broadcast_to_private(update: Update, context: CallbackContext) -> int:
    return await _start_broadcast(update, context, 'private')

@is_admin
async def broadcast_to_all(update: Update, context: CallbackContext) -> int:
    return await _start_broadcast(update, context, 'all')

@is_admin
async def forward_to_private(update: Update, context: CallbackContext) -> int:
    return await _start_broadcast(update, context, 'private', forward=True)

@is_admin
async def forward_to_all(update: Update, context: CallbackContext) -> int:
    return await _start_broadcast(update, context, 'all', forward=True)


async def _execute_broadcast(update: Update, context: CallbackContext, forward: bool):
    """Executes the actual broadcast or forward."""
    admin_id = update.effective_user.id
    broadcast_type = context.user_data.get('broadcast_type')
    message_to_send = update.message
    
    if not broadcast_type or not message_to_send:
        await update.message.reply_text("حدث خطأ، يرجى المحاولة مرة أخرى.")
        return ConversationHandler.END

    await update.message.reply_text("⏳ جارٍ بدء الإذاعة...")

    if broadcast_type == 'private':
        users = await context.application.run_in_executor(None, db.get_approved_users)
    elif broadcast_type == 'all':
        users = await context.application.run_in_executor(None, db.get_all_users)
    else:
        users = []

    sent_count = 0
    failed_count = 0

    for user_id in users:
        try:
            if forward:
                await context.bot.forward_message(chat_id=user_id, from_chat_id=message_to_send.chat_id, message_id=message_to_send.message_id)
            else:
                await context.bot.copy_message(chat_id=user_id, from_chat_id=message_to_send.chat_id, message_id=message_to_send.message_id)
            sent_count += 1
        except Exception as e:
            logger.warning(f"Failed to send broadcast to {user_id}: {e}")
            failed_count += 1
        await asyncio.sleep(0.1) # Rate limiting

    # Log the broadcast
    log_text = f"Forwarded message" if forward else message_to_send.text or f"Media message"
    await context.application.run_in_executor(None, db.log_broadcast_message, admin_id, log_text, broadcast_type, sent_count, failed_count)

    await update.message.reply_text(
        f"✅ انتهت الإذاعة.\n\n"
        f"📬 الرسائل المرسلة: {sent_count}\n"
        f"❌ الرسائل الفاشلة: {failed_count}"
    )
    context.user_data.clear()
    return ConversationHandler.END

async def do_broadcast(update: Update, context: CallbackContext) -> int:
    return await _execute_broadcast(update, context, forward=False)

async def do_forward(update: Update, context: CallbackContext) -> int:
    return await _execute_broadcast(update, context, forward=True)

async def cancel_broadcast(update: Update, context: CallbackContext) -> int:
    """Cancels the broadcast conversation."""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("تم إلغاء الإذاعة.")
    context.user_data.clear()
    return ConversationHandler.END


@is_admin
async def show_statistics(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer()
    
    # الحصول على الإحصائيات من SQLite
    user_stats = db.get_user_stats()
    sub_stats = db.get_subscription_stats()
    
    text = f"""
📊 إحصائيات البوت:

👥 المستخدمين:
• الإجمالي: {user_stats['total']}
• الموافق عليهم: {user_stats['approved']}
• في الانتظار: {user_stats['pending']}

📺 الاشتراكات الإجبارية:
• عدد القنوات: {sub_stats['total_subscriptions']}
• المستخدمين المكتملين: {sub_stats['completed_users']}

📨 آخر عملية بث: غير متاحة
"""
    
    query.edit_message_text(text, reply_markup=keyboards.get_back_button(), parse_mode='Markdown')

def set_start_count(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    
    # الحصول على القيمة الحالية
    current_count = db.get_bot_setting('startB', 0)
    
    query.edit_message_text(
        f"• عدد البدأ الحالي: {current_count}\n\n"
        "• ارسل الرقم الجديد لعدد البدأ:",
        reply_markup=keyboards.get_back_button()
    )
    
    # يمكن إضافة حالة محادثة لاستقبال الرقم الجديد