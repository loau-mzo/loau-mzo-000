from functools import wraps
import asyncio
import config
import database as db
import logging

logger = logging.getLogger(__name__)

def is_admin(func):
    """
    Decorator to check if a user is an admin.
    Admins are defined in the database or as the main admin in the config.
    """
    @wraps(func)
    async def wrapped(update, context, *args, **kwargs):
        user_id = update.effective_user.id
        # Check if the user is the main admin or in the admins table
        is_main_admin = user_id == config.ADMIN_ID
        is_db_admin = await asyncio.to_thread(db.is_admin, user_id)

        if not is_main_admin and not is_db_admin:
            logger.warning(f"Unauthorized access attempt to an admin command by user {user_id}.")

            if update.callback_query:
                await update.callback_query.answer("ليس لديك الصلاحية للقيام بهذا الإجراء.", show_alert=True)
            elif update.message:
                await update.message.reply_text("ليس لديك الصلاحية لاستخدام هذا الأمر.")
            return

        return await func(update, context, *args, **kwargs)
    return wrapped