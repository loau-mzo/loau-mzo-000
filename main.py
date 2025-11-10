import logging
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

import config
import database as db
from data_manager import DataManager
from handlers_commands import start, admin_panel, my_channels, add_channel_start, add_channel_start_callback, cancel, help_command, check_my_subscriptions
from handlers_callbacks import handle_callback_query
from handlers_messages import (
    handle_text_buttons,
    handle_channel_username,
    handle_content_type,
    handle_schedule_days,
    handle_schedule_time,
    save_channel,
    edit_content_type_start,
    edit_content_type_select,
    edit_schedule_start,
    edit_schedule_days,
    edit_schedule_times,
    signature_start,
    signature_channel_selected,
    signature_receive,
    cancel_action,
    post_start,
    post_select_channel,
    post_receive_topic,
    post_confirm_action,
    handle_custom_content,
    back_to_content_types
)
from ads_manager import add_ad, add_ad_prompt, view_ad, delete_ad
from backup_manager import (
    get_backup,
    restore_backup_prompt,
    confirm_restore_prompt,
    restore_backup,
    cancel_restore,
    WAIT_RESTORE_FILE,
)
from broadcast_manager import (
    broadcast_to_private,
    broadcast_to_all,
    forward_to_private,
    forward_to_all,
    do_broadcast,
    do_forward,
    cancel_broadcast,
    WAIT_BROADCAST_MESSAGE,
    WAIT_FORWARD_MESSAGE,
)
from subscription_manager import (
    show_channel_menu, add_channel_prompt, add_channel, 
    view_channels, delete_subscription, set_sub_message_prompt, set_sub_message
)
from utils_schedule import start_scheduler_thread

# إعداد اللوجر
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)


def main() -> None:
    """بدء تشغيل البوت."""
    if not config.BOT_TOKEN:
        logger.critical("خطأ فادح: توكن البوت غير موجود. يرجى إضافته إلى config.json")
        return

    db.init_db()
    data_manager = DataManager()

    application = Application.builder().token(config.BOT_TOKEN).build()
    application.bot_data['data_manager'] = data_manager

    # --- إعداد محادثة إضافة القناة ---
    add_channel_conv = ConversationHandler(
        entry_points=[
            CommandHandler("add_channel", add_channel_start),
            CallbackQueryHandler(add_channel_start_callback, pattern=f"^{config.CALLBACK_ADD_CHANNEL}$")
        ],
        states={
            config.WAITING_FOR_CHANNEL_USERNAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_channel_username)
            ],
            config.SETTING_CONTENT_TYPE: [
                CallbackQueryHandler(handle_content_type, pattern="^type_"),
                CallbackQueryHandler(back_to_content_types, pattern="^back_to_types$")
            ],
            config.WAITING_FOR_CUSTOM_CONTENT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_custom_content)
            ],
            config.SETTING_SCHEDULE_DAYS: [
                CallbackQueryHandler(handle_schedule_days, pattern="^day_"),
                CallbackQueryHandler(handle_schedule_days, pattern="^days_done$")
            ],
            config.SETTING_SCHEDULE_TIME: [
                CallbackQueryHandler(handle_schedule_time, pattern="^time_"),
                CallbackQueryHandler(save_channel, pattern=f"^{config.CALLBACK_SAVE_CHANNEL}$")
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )

    # --- إعداد محادثة تعديل نوع المحتوى ---
    edit_type_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(edit_content_type_start, pattern=f"^{config.CALLBACK_EDIT_TYPE}")],
        states={
            config.EDITING_CHANNEL_TYPE: [
                CallbackQueryHandler(edit_content_type_select, pattern="^type_")
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )

    # --- إعداد محادثة تعديل جدول النشر ---
    edit_schedule_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(edit_schedule_start, pattern=f"^{config.CALLBACK_EDIT_SCHEDULE}")],
        states={
            config.EDITING_SCHEDULE_DAYS: [
                CallbackQueryHandler(edit_schedule_days, pattern="^day_"),
                CallbackQueryHandler(edit_schedule_days, pattern="^days_done$")
            ],
            config.EDITING_SCHEDULE_TIME: [
                CallbackQueryHandler(edit_schedule_times, pattern="^time_"),
                CallbackQueryHandler(edit_schedule_times, pattern=f"^{config.CALLBACK_SAVE_CHANNEL}$")
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )

    # --- إعداد محادثة تعديل التوقيع ---
    edit_sig_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(f"^{config.UI_BUTTONS['set_signature']}$"), signature_start)],
        states={
            config.SELECTING_CHANNEL_FOR_SIGNATURE: [
                CallbackQueryHandler(signature_channel_selected, pattern="^sig_channel_")
            ],
            config.WAITING_FOR_SIGNATURE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, signature_receive)
            ]
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(cancel_action, pattern="^cancel_action$")
        ],
        allow_reentry=True
    )

    # --- إعداد محادثة إنشاء منشور فوري ---
    post_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(f"^{config.UI_BUTTONS['generate_post']}$"), post_start)],
        states={
            config.SELECTING_CHANNEL_FOR_POST: [
                CallbackQueryHandler(post_select_channel, pattern="^post_channel_")
            ],
            config.WAITING_FOR_TOPIC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, post_receive_topic)
            ],
            config.CONFIRMING_POST: [
                CallbackQueryHandler(post_confirm_action, pattern="^post_")
            ]
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(cancel_action, pattern="^cancel_action$")
        ],
        allow_reentry=True
    )

    # --- إعداد محادثة إضافة إعلان ---
    add_ad_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_ad_prompt, pattern="^add_ad$")],
        states={
            config.ADD_AD: [MessageHandler(filters.ALL & ~filters.COMMAND, add_ad)]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    # --- إعداد محادثة الاشتراك الإجباري ---
    subscription_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(add_channel_prompt, pattern="^add_subscription$"),
            CallbackQueryHandler(set_sub_message_prompt, pattern="^set_sub_message$")
        ],
        states={
            config.ADD_SUB_CHANNEL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_channel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, set_sub_message)
            ]
        },
        fallbacks=[
            CallbackQueryHandler(show_channel_menu, pattern="^channel_menu$"),
            CommandHandler("cancel", cancel)
        ],
        allow_reentry=True
    )

    # --- إعداد محادثة استعادة نسخة احتياطية ---
    restore_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(restore_backup_prompt, pattern="^restore_backup$")],
        states={
            WAIT_RESTORE_FILE: [
                CallbackQueryHandler(confirm_restore_prompt, pattern="^confirm_restore$"),
                MessageHandler(filters.Document.ALL, restore_backup),
            ]
        },
        fallbacks=[CallbackQueryHandler(cancel_restore, pattern="^cancel_restore$")],
    )

    # --- إعداد محادثة الإذاعة ---
    broadcast_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(broadcast_to_private, pattern="^broadcast_private$"),
            CallbackQueryHandler(broadcast_to_all, pattern="^broadcast_all$"),
        ],
        states={
            WAIT_BROADCAST_MESSAGE: [MessageHandler(filters.ALL & ~filters.COMMAND, do_broadcast)]
        },
        fallbacks=[CallbackQueryHandler(cancel_broadcast, pattern="^cancel_broadcast$")],
    )

    # --- إعداد محادثة التوجيه ---
    forward_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(forward_to_private, pattern="^forward_private$"),
            CallbackQueryHandler(forward_to_all, pattern="^forward_all$"),
        ],
        states={
            WAIT_FORWARD_MESSAGE: [MessageHandler(filters.ALL & ~filters.COMMAND, do_forward)]
        },
        fallbacks=[CallbackQueryHandler(cancel_broadcast, pattern="^cancel_broadcast$")],
    )

    # --- تسجيل المعالجات ---
    application.add_handler(add_channel_conv)
    application.add_handler(edit_type_conv)
    application.add_handler(edit_schedule_conv)
    application.add_handler(edit_sig_conv)
    application.add_handler(post_conv)
    application.add_handler(add_ad_conv)
    application.add_handler(subscription_conv)
    application.add_handler(broadcast_conv)
    application.add_handler(forward_conv)
    application.add_handler(restore_conv)

    # الكولباكات الخاصة بالإعلانات
    application.add_handler(CallbackQueryHandler(view_ad, pattern="^view_ad$"))
    application.add_handler(CallbackQueryHandler(delete_ad, pattern="^delete_ad$"))

    # الكولباكات الخاصة بالنسخ الاحتياطي
    application.add_handler(CallbackQueryHandler(get_backup, pattern="^get_backup$"))

    # الكولباكات الخاصة بالاشتراك الإجباري
    application.add_handler(CallbackQueryHandler(show_channel_menu, pattern="^channel_menu$"))
    application.add_handler(CallbackQueryHandler(view_channels, pattern="^view_subscriptions$"))
    application.add_handler(CallbackQueryHandler(delete_subscription, pattern="^delete_sub_"))

    # الأوامر
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("my_channels", my_channels))
    application.add_handler(CommandHandler("check_subs", check_my_subscriptions))

    # الكولباكات العامة
    application.add_handler(CallbackQueryHandler(handle_callback_query))

    # معالج الرسائل النصية
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_buttons))

    logger.info("Starting scheduler thread...")
    start_scheduler_thread(application)

    logger.info("Starting bot polling...")
    application.run_polling()


if __name__ == "__main__":
    main()