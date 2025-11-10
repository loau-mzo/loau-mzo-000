import schedule
import time
import threading
import logging
import json
import asyncio
from telegram.ext import Application
from telegram.error import TelegramError

import database as db
import config
from utils_ai import generate_content
from utils_subscription import check_subscriptions_job

logger = logging.getLogger(__name__)

async def post_scheduled_content(bot, channel_id: str, content_type: str, custom_signature: str, custom_topic=None):
    """
    مهمة متكاملة لتوليد ونشر المحتوى لجدولة معينة.
    """
    logger.info(f"بدء مهمة مجدولة للقناة {channel_id} من نوع {content_type}")
    try:
        # 1. التحقق من وجود القناة وصلاحيات البوت
        try:
            chat = await bot.get_chat(channel_id)
            logger.info(f"✅ القناة موجودة: {chat.title}")
            
            # التحقق من صلاحيات البوت
            bot_member = await bot.get_chat_member(channel_id, bot.id)
            if bot_member.status not in ['administrator', 'creator']:
                logger.error("❌ البوت ليس أدمن في القناة")
                return
            if not bot_member.can_post_messages:
                logger.error("❌ البوت لا يملك صلاحية النشر")
                return
                
        except Exception as e:
            logger.error(f"❌ خطأ في الوصول للقناة: {e}")
            return

        # 2. توليد المحتوى
        if content_type == "custom" and custom_topic:
            # استخدام المحتوى المخصص
            content = await generate_content("custom", custom_topic)
        else:
            # استخدام نوع المحتوى المحدد
            topic = f"آخر التطورات في مجال {content_type}"
            content = await generate_content(content_type, topic)

        if "خطأ:" in content or "عذراً" in content:
            logger.error(f"فشل توليد المحتوى للقناة {channel_id}: {content}")
            return

        # 3. إضافة التوقيع
        signature = custom_signature or config.DEFAULT_POST_SIGNATURE
        full_post = f"{content}\n\n{signature}"

        # 4. إرسال المنشور
        await bot.send_message(chat_id=channel_id, text=full_post)
        logger.info(f"✅ تم نشر محتوى مجدول بنجاح في القناة {channel_id}")

        # 5. تسجيل المنشور في قاعدة البيانات
        db.log_published_post(channel_id, content)

    except TelegramError as e:
        logger.error(f"خطأ Telegram أثناء النشر في القناة {channel_id}: {e}")
        if "bot is not a member" in str(e) or "chat not found" in str(e):
            logger.warning(f"البوت ليس عضواً في القناة {channel_id}. سيتم تعطيل القناة.")
            db.update_channel_active_status(channel_id, False)
            return "reload_schedule"

    except Exception as e:
        logger.error(f"خطأ غير متوقع في المهمة المجدولة للقناة {channel_id}: {e}")

def job_wrapper(bot, channel_id, content_type, signature, custom_topic=None):
    """
    غلاف لتشغيل الدالة غير المتزامنة في حلقة حدث جديدة
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(
            post_scheduled_content(bot, channel_id, content_type, signature, custom_topic)
        )
    except Exception as e:
        logger.error(f"❌ فشل في تنفيذ المهمة المجدولة: {e}")
    finally:
        loop.close()

def setup_scheduler(bot):
    """
    إعداد جميع المهام المجدولة بناءً على القنوات النشطة في قاعدة البيانات.
    """
    try:
        schedule.clear() # مسح الجدولة القديمة قبل إضافة الجديدة
        logger.info("بدء إعداد جدولة النشر...")

        active_channels = db.get_all_active_channels()
        logger.info(f"📊 عدد القنوات النشطة: {len(active_channels)}")

        if not active_channels:
            logger.info("لا توجد قنوات نشطة لجدولتها.")
            return

        job_count = 0
        for channel in active_channels:
            channel_id = channel['channel_id']
            content_type = channel['content_type']
            signature = channel['custom_signature']
            custom_topic = channel.get('custom_topic')

            try:
                schedule_data = json.loads(channel['posting_schedule'])
                days = schedule_data.get('days', [])
                times = schedule_data.get('times', [])
            except (json.JSONDecodeError, TypeError) as e:
                logger.error(f"فشل في تحليل جدول النشر للقناة {channel_id}: {e}")
                continue

            for day in days:
                for post_time in times:
                    job = schedule.every()

                    # ربط اليوم بالدالة المناسبة في مكتبة schedule
                    day_attr = day.lower()
                    if hasattr(job, day_attr):
                        job = getattr(job, day_attr)
                    else:
                        logger.error(f"اسم يوم غير صالح '{day}' للقناة {channel_id}")
                        continue

                    # إعداد المهمة
                    job.at(post_time).do(
                        job_wrapper, bot, channel_id, content_type, signature, custom_topic
                    )
                    job_count += 1
                    logger.info(f"⏰ تمت جدولة مهمة للقناة {channel_id} في يوم {day} الساعة {post_time}")

        # إضافة المهمة الدورية للاشتراكات (كل 6 ساعات)
        schedule.every(6).hours.do(
            lambda: asyncio.run(check_subscriptions_job(bot))
        )
        logger.info("تمت جدولة مهمة التحقق من الاشتراكات كل 6 ساعات")

        # إضافة مهمة تنظيف قاعدة البيانات (يومياً)
        schedule.every().day.at("02:00").do(
            lambda: asyncio.run(cleanup_database_tasks(bot))
        )
        logger.info("تمت جدولة مهمة تنظيف قاعدة البيانات يومياً الساعة 2:00")

        logger.info(f"✅ تم الانتهاء من إعداد الجدولة. إجمالي المهام المجدولة: {job_count}")

    except Exception as e:
        logger.error(f"❌ فشل إعداد الجدولة: {e}")

def run_pending_jobs():
    """
    تشغيل المهام المعلقة في حلقة لا نهائية.
    يجب تشغيل هذه الدالة في thread منفصل.
    """
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)  # التحقق كل دقيقة بدلاً من كل ثانية لتقليل الحمل
        except Exception as e:
            logger.error(f"خطأ في تشغيل المهام المجدولة: {e}")
            time.sleep(300)  # الانتظار 5 دقائق قبل إعادة المحاولة عند الخطأ

async def cleanup_database_tasks(bot):
    """
    مهمة تنظيف قاعدة البيانات وإصلاح المشاكل
    """
    logger.info("بدء مهمة تنظيف قاعدة البيانات...")
    
    try:
        # 1. إصلاح القنوات المعطلة
        active_channels = db.get_all_active_channels()
        for channel in active_channels:
            channel_id = channel['channel_id']
            try:
                # التحقق من أن البوت لا يزال مشرفاً في القناة
                bot_member = await bot.get_chat_member(chat_id=channel_id, user_id=bot.id)
                if bot_member.status not in ['administrator', 'creator']:
                    logger.warning(f"البوت لم يعد مشرفاً في القناة {channel_id}. سيتم تعطيلها.")
                    db.update_channel_active_status(channel_id, False)
                elif not bot_member.can_post_messages:
                    logger.warning(f"البوت فقد صلاحية النشر في القناة {channel_id}. سيتم تعطيلها.")
                    db.update_channel_active_status(channel_id, False)
                    
            except Exception as e:
                logger.warning(f"فشل التحقق من القناة {channel_id}: {e}. سيتم تعطيلها.")
                db.update_channel_active_status(channel_id, False)
        
        logger.info("✅ تم الانتهاء من تنظيف قاعدة البيانات.")
        
    except Exception as e:
        logger.error(f"❌ خطأ في مهمة تنظيف قاعدة البيانات: {e}")

def reload_scheduler(bot):
    """
    إعادة تحميل الجدولة (مفيدة بعد إضافة/حذف قنوات)
    """
    logger.info("🔄 إعادة تحميل الجدولة...")
    setup_scheduler(bot)

def start_scheduler_thread(application: Application):
    """
    إعداد وبدء thread الجدولة.
    """
    bot = application.bot
    setup_scheduler(bot)

    scheduler_thread = threading.Thread(target=run_pending_jobs, daemon=True)
    scheduler_thread.start()
    logger.info("✅ تم بدء thread الجدولة في الخلفية.")

def debug_scheduler():
    """
    عرض معلومات عن المهام المجدولة للتشخيص
    """
    jobs = schedule.get_jobs()
    logger.info(f"📋 عدد المهام المجدولة: {len(jobs)}")
    for i, job in enumerate(jobs):
        logger.info(f"⏰ المهمة {i+1}: {job.job_func.__name__} - التالي: {job.next_run}")