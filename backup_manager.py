import os
import json
from telegram import Update, InlineKeyboardMarkup, InputFile
from telegram.ext import CallbackContext, ConversationHandler
import keyboards
import database as db
from utils_validators import is_admin
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Conversation states
WAIT_RESTORE_FILE = 0

@is_admin
async def show_backup_menu(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    backup_status = await context.application.run_in_executor(None, db.get_bot_setting, 'backp', '❌')
    
    text = "• قسم النسخه الاحتياطيه ♻️\n\n- يمكنك من هنا جلب نسخه احتياطيه\n- واستعاده النسخه الاحتياطيه\n\n~~~~~~~~~~~~~~~~~"
    
    js_data = {'bot': {'backp': backup_status}}
    keyboard = keyboards.get_backup_menu_keyboard(js_data)
    
    await query.answer()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')

@is_admin
async def get_backup(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer("⏳ جارٍ إنشاء النسخة الاحتياطية...")
    
    try:
        backup_data = await context.application.run_in_executor(None, db.get_full_backup_data)
        if backup_data is None:
            await query.edit_message_text("❌ فشل إنشاء النسخة الاحتياطية.")
            return

        backup_filename = f"contentgenbot_backup_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.json"
        
        def write_backup_file():
            with open(backup_filename, 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, ensure_ascii=False, indent=4, default=str)
        
        await context.application.run_in_executor(None, write_backup_file)

        await query.message.reply_document(
            document=open(backup_filename, 'rb'),
            caption="✅ تم إنشاء النسخة الاحتياطية بنجاح."
        )
        os.remove(backup_filename)

    except Exception as e:
        logger.error(f"Backup failed: {e}")
        await query.edit_message_text(f"❌ فشل إنشاء النسخة الاحتياطية: {e}")

@is_admin
async def restore_backup_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "⚠️ **تحذير:** استعادة نسخة احتياطية سيؤدي إلى الكتابة فوق جميع البيانات الحالية.\n\n"
        "هل أنت متأكد أنك تريد المتابعة؟",
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ نعم، متأكد", callback_data="confirm_restore"),
                InlineKeyboardButton("❌ إلغاء", callback_data="cancel_restore")
            ]
        ])
    )
    return WAIT_RESTORE_FILE

@is_admin
async def confirm_restore_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("تمام، الآن أرسل ملف النسخة الاحتياطية (ملف JSON).")
    return WAIT_RESTORE_FILE

@is_admin
async def restore_backup(update: Update, context: CallbackContext) -> int:
    """Handles the backup file and restores the data."""
    document = update.message.document
    if not document or not document.file_name.endswith('.json'):
        await update.message.reply_text("❌ يرجى إرسال ملف بصيغة JSON.")
        return WAIT_RESTORE_FILE

    await update.message.reply_text("⏳ جارٍ استعادة النسخة الاحتياطية...")
    
    file = await context.bot.get_file(document.file_id)
    file_path = f"restore_{document.file_name}"
    await file.download_to_drive(file_path)

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            backup_data = json.load(f)

        # This is a simplified restore. A real-world scenario would need more robust error handling,
        # transaction management, and validation.
        # For now, we clear tables and insert new data.

        tables_in_order = [
            'user_subscriptions', 'mandatory_subscriptions', 'broadcast_messages',
            'published_content', 'approval_requests', 'channels', 'admins', 'users', 'bot_settings'
        ]

        with db.sqlite3.connect(db.db_instance.db_path) as conn:
            cursor = conn.cursor()
            for table in tables_in_order:
                cursor.execute(f"DELETE FROM {table};")
                if table in backup_data:
                    for row in backup_data[table]:
                        columns = ', '.join(row.keys())
                        placeholders = ', '.join(['?'] * len(row))
                        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
                        cursor.execute(sql, list(row.values()))
            conn.commit()

        await update.message.reply_text("✅ تم استعادة النسخة الاحتياطية بنجاح!")

    except Exception as e:
        logger.error(f"Restore failed: {e}")
        await update.message.reply_text(f"❌ فشلت عملية الاستعادة: {e}")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
            
    return ConversationHandler.END

async def cancel_restore(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("تم إلغاء عملية الاستعادة.")
    return ConversationHandler.END


def upload_members_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    query.answer()
    query.edit_message_text("• ارسل الان ملف الاعضاء (member.txt)", reply_markup=keyboards.get_back_button())
    return UPLOAD_MEMBERS

def upload_groups_prompt(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    query.answer()
    query.edit_message_text("• ارسل الان ملف الكروبات (chat.txt)", reply_markup=keyboards.get_back_button())
    return UPLOAD_GROUPS

def run_daily_backup_job(context: CallbackContext) -> None:
    # التحقق من تفعيل النسخ الاحتياطي التلقائي
    auto_backup = db.get_bot_setting('backp', '❌')
    
    if auto_backup == '✅':
        try:
            # إنشاء نسخة احتياطية يومية
            backup_data = {
                'bot_settings': db.get_all_bot_settings(),
                'users_count': len(db.get_all_users()),
                'approved_users_count': len(db.get_approved_users()),
                'timestamp': datetime.now().isoformat()
            }
            
            # حفظ النسخة الاحتياطية
            with open(f'backup_daily_{datetime.now().strftime("%Y%m%d")}.json', 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, ensure_ascii=False, indent=4)
                
            logger.info("✅ تم إنشاء النسخة الاحتياطية اليومية")
            
        except Exception as e:
            logger.error(f"❌ فشل النسخ الاحتياطي اليومي: {e}")