import logging
import aiohttp
import asyncio
import config
from typing import Dict, Any

logger = logging.getLogger(__name__)

async def generate_groq_content(content_type: str, topic: str) -> str:
    """
    توليد محتوى باستخدام Groq API لأنواع المحتوى المحددة مسبقاً
    """
    if not config.GROQ_API_KEY:
        return "خطأ: مفتاح Groq API غير مهيأ."

    prompt_template = config.CONTENT_PROMPTS.get(content_type)
    if not prompt_template:
        logger.error(f"لم يتم العثور على قالب للمحتوى من نوع '{content_type}'")
        return f"خطأ: نوع المحتوى '{content_type}' غير مدعوم."

    final_prompt = prompt_template.format(topic=topic)
    
    headers = {
        "Authorization": f"Bearer {config.GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": config.GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "أنت مساعد مفيد متخصص في إنشاء محتوى عالي الجودة باللغة العربية. يجب أن تكون الإجابة باللغة العربية فقط."
            },
            {
                "role": "user",
                "content": final_prompt
            }
        ],
        "temperature": config.TEXT_GEN_PARAMS.get('temperature', 0.7),
        "max_tokens": config.TEXT_GEN_PARAMS.get('max_tokens', 500),
        "top_p": config.TEXT_GEN_PARAMS.get('top_p', 0.8)
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    content = result['choices'][0]['message']['content']
                    logger.info(f"تم توليد المحتوى بنجاح باستخدام Groq API للنموذج {config.GROQ_MODEL}")
                    return content
                elif response.status == 401:
                    logger.error("خطأ في المصادقة (401): مفتاح Groq API غير صالح أو منتهي الصلاحية.")
                    return "خطأ في المصادقة: لا يمكن الوصول إلى الخدمة. يرجى مراجعة الأدمن."
                elif response.status == 429:
                    logger.warning("تم تجاوز حد الطلبات (429) من Groq API. سيتم المحاولة مرة أخرى بعد فترة.")
                    return "تم تجاوز حد الطلبات. يرجى المحاولة مرة أخرى بعد قليل."
                elif response.status >= 500:
                    logger.error(f"خطأ في خادم Groq ( {response.status} ).")
                    return "يوجد خطأ في خدمة توليد المحتوى حاليًا. يرجى المحاولة مرة أخرى لاحقًا."
                else:
                    error_text = await response.text()
                    logger.error(f"خطأ في استجابة Groq API: {response.status} - {error_text}")
                    return f"خطأ في توليد المحتوى: {response.status}"
                    
    except aiohttp.ClientError as e:
        logger.error(f"خطأ في الاتصال بـ Groq API: {e}")
        return f"خطأ في الاتصال: {e}"
    except asyncio.TimeoutError:
        logger.error("انتهت مهلة الاتصال بـ Groq API")
        return "انتهت مهلة الاتصال. يرجى المحاولة مرة أخرى."
    except Exception as e:
        logger.error(f"خطأ غير متوقع في Groq API: {e}")
        return f"خطأ غير متوقع: {e}"

async def generate_custom_content(topic: str) -> str:
    """
    توليد محتوى مخصص باستخدام Groq API بناء على موضوع مخصص
    """
    if not config.GROQ_API_KEY:
        return "خطأ: مفتاح Groq API غير مهيأ."

    # إنشاء موجه مخصص بناء على الموضوع
    custom_prompt = f"اكتب محتوى عربي مفصل وجذاب حول: {topic}. يجب أن يكون المحتوى أصلياً ومفيداً للقارئ."
    
    headers = {
        "Authorization": f"Bearer {config.GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": config.GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "أنت مساعد مفيد متخصص في إنشاء محتوى عالي الجودة باللغة العربية. يجب أن تكون الإجابة باللغة العربية فقط."
            },
            {
                "role": "user",
                "content": custom_prompt
            }
        ],
        "temperature": config.TEXT_GEN_PARAMS.get('temperature', 0.7),
        "max_tokens": config.TEXT_GEN_PARAMS.get('max_tokens', 500),
        "top_p": config.TEXT_GEN_PARAMS.get('top_p', 0.8)
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    content = result['choices'][0]['message']['content']
                    logger.info(f"تم توليد المحتوى المخصص بنجاح باستخدام Groq API")
                    return content
                elif response.status == 401:
                    logger.error("خطأ في المصادقة (401): مفتاح Groq API غير صالح أو منتهي الصلاحية.")
                    return "خطأ في المصادقة: لا يمكن الوصول إلى الخدمة. يرجى مراجعة الأدمن."
                elif response.status == 429:
                    logger.warning("تم تجاوز حد الطلبات (429) من Groq API. سيتم المحاولة مرة أخرى بعد فترة.")
                    return "تم تجاوز حد الطلبات. يرجى المحاولة مرة أخرى بعد قليل."
                elif response.status >= 500:
                    logger.error(f"خطأ في خادم Groq ( {response.status} ).")
                    return "يوجد خطأ في خدمة توليد المحتوى حاليًا. يرجى المحاولة مرة أخرى لاحقًا."
                else:
                    error_text = await response.text()
                    logger.error(f"خطأ في استجابة Groq API: {response.status} - {error_text}")
                    return f"خطأ في توليد المحتوى: {response.status}"
                    
    except aiohttp.ClientError as e:
        logger.error(f"خطأ في الاتصال بـ Groq API: {e}")
        return f"خطأ في الاتصال: {e}"
    except asyncio.TimeoutError:
        logger.error("انتهت مهلة الاتصال بـ Groq API")
        return "انتهت مهلة الاتصال. يرجى المحاولة مرة أخرى."
    except Exception as e:
        logger.error(f"خطأ غير متوقع في Groq API: {e}")
        return f"خطأ غير متوقع: {e}"

async def generate_content(content_type: str, topic: str = None) -> str:
    """
    الواجهة الرئيسية لتوليد المحتوى باستخدام Groq API
    تدعم كلاً من أنواع المحتوى المحددة مسبقاً والمحتوى المخصص
    """
    if content_type == "custom" and topic:
        # استخدام المحتوى المخصص
        return await generate_custom_content(topic)
    else:
        # استخدام نوع المحتوى المحدد مسبقاً
        if not topic:
            # إذا لم يتم تقديم موضوع، استخدم نوع المحتوى كموضوع
            topic = f"آخر التطورات في مجال {content_type}"
        return await generate_groq_content(content_type, topic)