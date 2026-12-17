import json
import os
import asyncio
from datetime import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)

# ============ الإعدادات ============
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9075153673:AAGyoURsS7x-1LaA6mu0P3QRTxHaBjzWFhw")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")  # سيتم ملؤه لاحقاً بعنوان Render
PORT = int(os.environ.get("PORT", 5000))
USERS_FILE = "users.json"

# ============ حفظ المستخدمين ============
def load_users():
    if not os.path.exists(USERS_FILE):
        return set()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))

def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(users), f)

users = load_users()

def add_user(chat_id):
    if chat_id not in users:
        users.add(chat_id)
        save_users(users)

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
        await query.edit_message_text("نصيحة اليوم: خذ نفساً عميقاً، وابتسم، ولا تترك أحداً يسرق سلامك الداخلي. 💙")
    elif query.data == "about":
        await query.edit_message_text("هذا البوت يقدم نصائح يومية للصحة النفسية والجسدية.")
    elif query.data == "restart":
        await query.edit_message_text("مرحباً بك مجدداً! 🌿", reply_markup=main_keyboard())

# ============ الإرسال اليومي (اختياري، يعمل فقط عندما تكون الخدمة مستيقظة) ============
async def send_daily_tip(context: ContextTypes.DEFAULT_TYPE):
    tip = "نصيحة اليوم: اشرب الماء قبل أن تشعر بالعطش. 💧"
    for chat_id in list(users):
        try:
            await context.bot.send_message(chat_id=chat_id, text=tip)
        except Exception:
            users.discard(chat_id)
            save_users(users)

# ============ التشغيل الرئيسي ============
if __name__ == "__main__":
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", send_welcome))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, send_welcome))
    app.add_handler(CallbackQueryHandler(button_handler))

    # مهم: استخدام run_webhook بدلاً من run_polling
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=BOT_TOKEN,          # مسار فريد
        webhook_url=f"{WEBHOOK_URL}/{BOT_TOKEN}" if WEBHOOK_URL else None,
        drop_pending_updates=True,
    )