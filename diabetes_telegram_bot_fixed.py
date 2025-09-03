# -*- coding: utf-8 -*-
"""
ربات تلگرام برای مدیریت گزارش‌های دیابت و چاقی (نسخه نهایی)
- این ربات به گوگل ترندز متصل شده و گزارش روزانه تولید می‌کند.
- برای اجرا، نیاز به نصب کتابخانه‌های pytrends و pandas دارد.
  (pip install pytrends pandas python-telegram-bot)
"""

import logging
import asyncio
import functools
from telegram import Update, Bot, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext
from pytrends.request import TrendReq
import pandas as pd
from datetime import datetime

# --- بخش تعریف متغیرها و توابع ---

# توکن ربات و آیدی چت
TG_BOT_TOKEN = "8122694426:AAEAWXFfRoYaKHMZw1K6bgfC-l3nDBFE7F0"
CHAT_ID = "104246994" # این آیدی باید با آیدی چت شما جایگزین شود

# راه‌اندازی لاگر (Logger)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

# --- توابع اصلی ربات ---

async def send_telegram_message(bot: Bot, message: str, chat_id: str):
    """یک پیام متنی به چت تلگرام مشخص شده ارسال می‌کند."""
    try:
        log.info(f"در حال ارسال پیام به چت آیدی: {chat_id}")
        await bot.send_message(
            chat_id=chat_id,
            text=message,
            parse_mode='HTML'
        )
        log.info("پیام با موفقیت ارسال شد.")
    except Exception as e:
        log.error(f"ارسال پیام به تلگرام با خطا مواجه شد: {e}", exc_info=True)

async def get_trends_data(pytrends, loop, keywords, timeframe, geo=''):
    """اطلاعات ترندها را از Google Trends دریافت می‌کند."""
    try:
        build_payload_func = functools.partial(pytrends.build_payload, keywords, cat=0, timeframe=timeframe, geo=geo, gprop='')
        await loop.run_in_executor(None, build_payload_func)
        
        log.info(f"در حال دریافت داده برای {keywords} (بازه زمانی: {timeframe}, منطقه: {geo})...")
        await asyncio.sleep(2)  # تاخیر برای جلوگیری از بلاک شدن توسط گوگل
        
        related_queries_data = await loop.run_in_executor(None, pytrends.related_queries)
        return related_queries_data
    except Exception as e:
        log.warning(f"دریافت ترند برای {keywords} با خطا مواجه شد: {e}")
        return None

def format_trends_section(keywords, related_queries_data):
    """یک بخش از گزارش ترندها را فرمت‌بندی می‌کند."""
    parts = []
    number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
    
    for kw in keywords:
        parts.append(f"\n⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯\n")
        top_queries = related_queries_data.get(kw, {}).get('top')
        rising_queries = related_queries_data.get(kw, {}).get('rising')

        parts.append(f"\n🔑 <b>کلمه کلیدی: {kw}</b>\n")
        
        if top_queries is not None and not top_queries.empty:
            parts.append("\n<b>📈 موضوعات داغ (بیشترین جستجو):</b>\n")
            for i, row in top_queries.head(5).iterrows():
                emoji = number_emojis[i] if i < len(number_emojis) else "🔹"
                parts.append(f"{emoji} {row['query']}\n")
        else:
            parts.append("\n<i>(موضوع داغی یافت نشد)</i>\n")

        if rising_queries is not None and not rising_queries.empty:
            parts.append("\n<b>🚀 موضوعات پرطرفدار (در حال رشد):</b>\n")
            for i, row in rising_queries.head(5).iterrows():
                emoji = number_emojis[i] if i < len(number_emojis) else "🔹"
                parts.append(f"{emoji} {row['query']} (رشد: +{row['value']}%)\n")
        else:
            parts.append("\n<i>(موضوع در حال رشدی یافت نشد)</i>\n")
            
    return "".join(parts)

async def generate_and_send_report(bot: Bot, chat_id: str, topic: str, keywords_fa: list, keywords_en: list):
    """گزارش ترندها را بر اساس موضوع و کلمات کلیدی تولید و ارسال می‌کند."""
    log.info(f"شروع فرآیند تولید گزارش برای موضوع: {topic}")
    
    try:
        pytrends = TrendReq(hl='fa-IR', tz=210)
        loop = asyncio.get_running_loop()
        today = datetime.now().strftime('%Y-%m-%d')
        
        report_parts = [
            f"📊 <b>گزارش جامع ترندهای {topic}</b>",
            f"📅 {today}",
            "\nایده‌های محتوا بر اساس جستجوهای هفتگی و ماهانه کاربران در ایران و جهان.\n"
        ]

        # --- گزارش ایران ---
        report_parts.append("\n- - - - - - 🇮🇷 ایران 🇮🇷 - - - - - -")
        
        # هفتگی ایران
        report_parts.append("\n<b>🗓️ هفتگی (7 روز اخیر)</b>")
        trends_weekly_fa = await get_trends_data(pytrends, loop, keywords_fa, 'now 7-d', 'IR')
        if trends_weekly_fa and any(trends_weekly_fa.values()):
            report_parts.append(format_trends_section(keywords_fa, trends_weekly_fa))
        else:
            report_parts.append("\n\n<i>(داده‌ای یافت نشد)</i>\n")

        # ماهانه ایران
        report_parts.append("\n\n<b>🗓️ ماهانه (30 روز اخیر)</b>")
        trends_monthly_fa = await get_trends_data(pytrends, loop, keywords_fa, 'today 1-m', 'IR')
        if trends_monthly_fa and any(trends_monthly_fa.values()):
            report_parts.append(format_trends_section(keywords_fa, trends_monthly_fa))
        else:
            report_parts.append("\n\n<i>(داده‌ای یافت نشد)</i>\n")

        # --- گزارش جهانی ---
        pytrends_en = TrendReq(hl='en-US', tz=0)
        report_parts.append("\n\n- - - - - - 🌍 جهانی 🌍 - - - - - -")
        report_parts.append("\n<b>🗓️ ماهانه (30 روز اخیر)</b>\n(با کلمات کلیدی انگلیسی)")
        
        trends_monthly_en = await get_trends_data(pytrends_en, loop, keywords_en, 'today 1-m')
        if trends_monthly_en and any(trends_monthly_en.values()):
            report_parts.append(format_trends_section(keywords_en, trends_monthly_en))
        else:
            report_parts.append("\n\n<i>(داده‌ای یافت نشد)</i>\n")
            
        report_parts.append("\n\n- - - - - - 💡 - - - - - -\nاز این موضوعات برای تولید محتوای جدید استفاده کنید.")
        
        final_report = "\n".join(report_parts)
        await send_telegram_message(bot, final_report, chat_id)

    except Exception as e:
        log.error(f"خطا در تولید گزارش جامع {topic}: {e}", exc_info=True)
        error_message = f"❌ ربات در تولید گزارش {topic} با خطا مواجه شد:\n<pre>{e}</pre>"
        await send_telegram_message(bot, error_message, chat_id)

# --- تعریف کلمات کلیدی ---
DIABETES_KEYWORDS_FA = ["دیابت", "انسولین", "مقاومت به انسولین"]
DIABETES_KEYWORDS_EN = ["Diabetes", "Insulin", "Insulin Resistance"]

OBESITY_KEYWORDS_FA = ["چاقی", "اضافه وزن", "کاهش وزن"]
OBESITY_KEYWORDS_EN = ["Obesity", "Overweight", "Weight loss"]

PCOS_KEYWORDS_FA = ["تخمدان پلی کیستیک", "PCOS", "تنبلی تخمدان"]
PCOS_KEYWORDS_EN = ["PCOS", "Polycystic Ovary Syndrome"]

# --- توابع کنترل‌کننده تلگرام ---

async def start(update: Update, context: CallbackContext) -> None:
    """دستور /start را مدیریت کرده و کیبورد اصلی را نمایش می‌دهد."""
    user = update.effective_user
    log.info(f"دستور /start از طرف کاربر {user.username} (ID: {user.id}) دریافت شد.")
    
    keyboard = [
        ["گزارش ترندهای دیابت"],
        ["گزارش ترندهای چاقی"],
        ["گزارش ترندهای PCOS"],
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    
    await update.message.reply_text(
        "سلام! لطفاً یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=reply_markup
    )

async def handle_message(update: Update, context: CallbackContext) -> None:
    """پیام‌های ورودی (کلیک دکمه‌ها) را مدیریت می‌کند."""
    user_input = update.message.text
    user = update.effective_user
    chat_id = update.effective_chat.id
    log.info(f"پیام '{user_input}' از کاربر {user.username} (ID: {user.id}) دریافت شد.")

    await update.message.reply_text("✅ دستور شما دریافت شد. در حال اجرای گزارش... این فرآیند ممکن است کمی طول بکشد.")

    if user_input == "گزارش ترندهای دیابت":
        asyncio.create_task(generate_and_send_report(
            context.bot, str(chat_id), "دیابت", DIABETES_KEYWORDS_FA, DIABETES_KEYWORDS_EN
        ))
    elif user_input == "گزارش ترندهای چاقی":
        asyncio.create_task(generate_and_send_report(
            context.bot, str(chat_id), "چاقی", OBESITY_KEYWORDS_FA, OBESITY_KEYWORDS_EN
        ))
    elif user_input == "گزارش ترندهای PCOS":
        asyncio.create_task(generate_and_send_report(
            context.bot, str(chat_id), "PCOS", PCOS_KEYWORDS_FA, PCOS_KEYWORDS_EN
        ))
    else:
        await update.message.reply_text("لطفاً از دکمه‌های زیر برای انتخاب گزارش استفاده کنید.")

async def get_chat_id(update: Update, context: CallbackContext) -> None:
    """چت آیدی فعلی را برمی‌گرداند."""
    chat_id = update.effective_chat.id
    log.info(f"دستور /chatid در چت {chat_id} دریافت شد.")
    await update.message.reply_text(f"<code>{chat_id}</code>", parse_mode='HTML')

def main() -> None:
    """راه‌اندازی و شروع به کار ربات تلگرام."""
    log.info("شروع به کار ربات...")
    
    application = Application.builder().token(TG_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("chatid", get_chat_id))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    log.info("ربات در حال شروع به کار (polling)...")
    application.run_polling()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("ربات با دستور کاربر متوقف شد.")
