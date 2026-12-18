
import os
import threading
import telebot
from flask import Flask
from google import genai
from telebot.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

TOKEN = os.getenv("TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

OWNER_ID = "8188263997"
WHATSAPP = "201118093542"
MODEL = "gemini-3.5-flash-lite"
if not TOKEN or not GEMINI_API_KEY:
    raise ValueError("TOKEN or GEMINI_API_KEY is missing")

bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=8)
client = genai.Client(api_key=GEMINI_API_KEY)

app = Flask(__name__)

def main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )
    keyboard.add(
        KeyboardButton("🚀 بدء المحادثة"),
        KeyboardButton("👑 المطور")
    )
    keyboard.add(
        KeyboardButton("ℹ️ معلومات البوت"),
        KeyboardButton("📱 واتساب")
    )
    return keyboard


@app.route("/")
def home():
    return "ODAI AI is running!", 200


@app.route("/health")
def health():
    return {"status": "online"}, 200


@bot.message_handler(commands=["start", "menu"])
def start(message):
    bot.send_message(
        message.chat.id,
        "🤖 أهلاً بك في ODAI AI\n\n"
        "أنا مساعدك الذكي، أقدر أساعدك في الأسئلة "
        "والبرمجة والكتابة والمعلومات العامة.\n\n"
        "👇 اختار من الأزرار وابدأ!",
        reply_markup=main_keyboard()
    )


@bot.message_handler(func=lambda m: m.text == "🚀 بدء المحادثة")
def begin(message):
    bot.reply_to(
        message,
        "🚀 المحادثة بدأت!\nابعت سؤالك وأنا هساعدك."
    )


@bot.message_handler(func=lambda m: m.text == "👑 المطور")
def developer(message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(
        InlineKeyboardButton(
            "📱 تواصل عبر واتساب",
            url=f"https://wa.me/{WHATSAPP}"
        )
    )

    bot.send_message(
        message.chat.id,
        "👑 معلومات المطور\n\n"
        f"🆔 Owner ID: {OWNER_ID}\n"
        "📞 واتساب: 01118093542\n"
        "🤖 المطور الرسمي لبوت ODAI AI",
        reply_markup=keyboard
    )


@bot.message_handler(func=lambda m: m.text == "📱 واتساب")
def whatsapp(message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(
        InlineKeyboardButton(
            "فتح واتساب",
            url=f"https://wa.me/{WHATSAPP}"
        )
    )
    bot.send_message(
        message.chat.id,
        "📱 للتواصل مع المطور اضغط هنا:",
        reply_markup=keyboard
    )


@bot.message_handler(func=lambda m: m.text == "ℹ️ معلومات البوت")
def information(message):
    bot.send_message(
        message.chat.id,
        "🤖 ODAI AI\n\n"
        "⚡ مدعوم بالذكاء الاصطناعي Gemini\n"
        "💬 محادثة ذكية\n"
        "🚀 ردود سريعة\n"
        "👑 المطور: ODAI"
    )


@bot.message_handler(content_types=["text"])
def chat(message):
    try:
        question = message.text.strip()

        if not question:
            return

        bot.send_chat_action(message.chat.id, "typing")

        response = client.models.generate_content(
            model=MODEL,
            contents=question
        )

        answer = response.text

        if not answer:
            bot.reply_to(message, "لم يصل رد، حاول مرة أخرى.")
            return

        for start_index in range(0, len(answer), 4000):
            bot.send_message(
                message.chat.id,
                answer[start_index:start_index + 4000]
            )

    except Exception as error:
        print("AI ERROR:", repr(error))
        bot.reply_to(
            message,
            "⚠️ حصل خطأ في الاتصال بالذكاء الاصطناعي.\n"
            "حاول مرة أخرى بعد قليل."
        )


def run_bot():
    print("ODAI AI Telegram Bot Started!")
    bot.infinity_polling(
        skip_pending=True,
        timeout=20,
        long_polling_timeout=20
    )


if __name__ == "__main__":
    threading.Thread(
        target=run_bot,
        daemon=True
    ).start()

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
