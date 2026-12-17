import os
import random
from datetime import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from supabase import create_client, Client

# ============ الإعدادات ============
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")
PORT = int(os.environ.get("PORT", 5000))
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ============ مكونات توليد النصائح ============
SUBJECTS = [
    "النوم المبكر", "شرب الماء", "المشي اليومي", "التنفس العميق",
    "الابتعاد عن السكريات", "تناول الطعام الصحي", "الامتنان",
    "الجلوس مع النفس", "الضحك", "الاستماع للقرآن", "الرياضة الخفيفة",
    "التعرض للشمس", "النوم بدون هاتف", "التوقف عن المقارنة",
    "التواصل مع الأحباب", "قراءة صفحة واحدة", "الاسترخاء قبل النوم",
    "تقليل القهوة", "أخذ قسط من الراحة", "التخطيط لليوم التالي",
]

ACTIONS = [
    "حاول أن", "لا تنسَ أن", "اجعل من عادتك أن",
    "ابدأ يومك بأن", "خصص وقتاً لـ", "قل لنفسك:",
    "تعلم أن", "ذكّر نفسك أن", "خصص 5 دقائق لـ", "حافظ على",
]

RESULTS = [
    "ستشعر بتحسن في مزاجك.", "ستقلق أقل.", "ستنام أفضل.",
    "سيرتاح عقلك.", "ستزداد طاقتك.", "ستشعر بسلام داخلي.",
    "ستتحسن صحتك النفسية.", "ستبتعد عن التوتر.", "ستقوى مناعتك.",
    "ستشعر بالسعادة الحقيقية.",
]

def generate_tip():
    s = random.choice(SUBJECTS)
    a = random.choice(ACTIONS)
    r = random.choice(RESULTS)
    return f"نصيحة اليوم: {a} {s}، {r}"

# ============ حفظ المستخدمين في Supabase ============
def add_user(chat_id: int):
    try:
        supabase.table("subscribers").upsert(
            {"chat_id": chat_id}, on_conflict="chat_id"
        ).execute()
    except Exception as e:
        print(f"خطأ حفظ المستخدم: {e}")

def get_all_users():
    try:
        res = supabase.table("subscribers").select("chat_id").execute()
        return [row["chat_id"] for row in res.data]
    except Exception as e:
        print(f"خطأ قراءة المستخدمين: {e}")
        return []

# ============ الأزرار ============
def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💡 نصيحة اليوم", callback_data="tip")],
        [InlineKeyboardButton("ℹ️ حول البوت", callback_data="about")],
        [InlineKeyboardButton("🔄 بدء من جديد", callback_data="restart")],
    ])

async def send_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    add_user(update.effective_chat.id)
    await update.message.reply_text(
        "مرحباً بك في بوت نصائح صحية يومية! 🌿\n"
        "تم تسجيلك، وستصلك نصيحة جديدة كل يوم تلقائياً.\n"
        "اضغط على الأزرار أدناه:",
        reply_markup=main_keyboard(),
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "tip":
        await query.message.reply_text(generate_tip(), reply_markup=main_keyboard())
    elif query.data == "about":
        await query.message.reply_text(
            "هذا البوت يقدم نصائح يومية للصحة النفسية والجسدية.",
            reply_markup=main_keyboard(),
        )
    elif query.data == "restart":
        await query.message.reply_text(
            "مرحباً بك مجدداً! 🌿",
            reply_markup=main_keyboard(),
        )

# ============ الإرسال اليومي التلقائي ============
async def send_daily_tip(context: ContextTypes.DEFAULT_TYPE):
    tip = generate_tip()
    for chat_id in get_all_users():
        try:
            await context.bot.send_message(chat_id=chat_id, text=tip)
        except Exception:
            try:
                supabase.table("subscribers").delete().eq("chat_id", chat_id).execute()
            except Exception:
                pass

# ============ التشغيل ============
if __name__ == "__main__":
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", send_welcome))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, send_welcome))
    app.add_handler(CallbackQueryHandler(button_handler))

    app.job_queue.run_daily(
        send_daily_tip,
        time=time(hour=6, minute=0, second=0),
        days=(0, 1, 2, 3, 4, 5, 6),
    )

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=BOT_TOKEN,
        webhook_url=f"{WEBHOOK_URL}/{BOT_TOKEN}" if WEBHOOK_URL else None,
        drop_pending_updates=True,
    )
