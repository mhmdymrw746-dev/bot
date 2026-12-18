
import os
import time
import threading
import telebot
from flask import Flask
from groq import Groq
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# ========== SETTINGS ==========
TOKEN = os.getenv("TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

OWNER_ID = "8188263997"
WHATSAPP = "201118093542"
MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

if not TOKEN:
    raise ValueError("TOKEN is missing")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing")

bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=8)
client = Groq(api_key=GROQ_API_KEY, timeout=35, max_retries=2)
app = Flask(__name__)

# حفظ آخر رسائل المحادثة لكل مستخدم
histories = {}
history_lock = threading.Lock()

SYSTEM_PROMPT = """
أنت ODAI AI، مساعد ذكاء اصطناعي عربي.
تحدث مع المستخدم بأسلوب ودود وواضح.
افهم اللهجة المصرية والعربية.
ساعد في الأسئلة والبرمجة والكتابة والتعلم.
لا تدّعِ أنك المطور أو أنك شخص حقيقي.
"""

# ========== KEYBOARD ==========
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
    keyboard.add(
        KeyboardButton("🧹 مسح المحادثة")
    )
    return keyboard


# ========== FLASK ==========
@app.route("/")
def home():
    return "ODAI AI is ONLINE", 200

@app.route("/health")
def health():
    return {"status": "online", "bot": "ODAI AI"}, 200


# ========== START ==========
@bot.message_handler(commands=["start", "menu"])
def start(message):
    bot.send_message(
        message.chat.id,
        "🤖 أهلاً بك في ODAI AI!\n\n"
        "⚡ مساعدك الذكي متاح لمساعدتك.\n"
        "💬 اسأل أي سؤال وابدأ المحادثة.\n\n"
        "اختار من الأزرار الموجودة بالأسفل 👇",
        reply_markup=main_keyboard()
    )


# ========== BUTTONS ==========
@bot.message_handler(func=lambda m: m.text == "🚀 بدء المحادثة")
def begin(message):
    bot.reply_to(
        message,
        "🚀 المحادثة بدأت!\nابعت سؤالك وأنا معاك.",
        reply_markup=main_keyboard()
    )


@bot.message_handler(func=lambda m: m.text == "👑 المطور")
def developer(message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(
        InlineKeyboardButton(
            "📱 تواصل عبر واتساب",
            url="https://wa.me/" + WHATSAPP
        )
    )

    bot.send_message(
        message.chat.id,
        "👑 مطور ODAI AI\n\n"
        "🆔 Owner ID: " + OWNER_ID + "\n"
        "📞 واتساب: 01118093542",
        reply_markup=keyboard
    )


@bot.message_handler(func=lambda m: m.text == "📱 واتساب")
def whatsapp(message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(
        InlineKeyboardButton(
            "فتح واتساب",
            url="https://wa.me/" + WHATSAPP
        )
    )
    bot.send_message(
        message.chat.id,
        "📱 اضغط للتواصل مع المطور:",
        reply_markup=keyboard
    )


@bot.message_handler(func=lambda m: m.text == "ℹ️ معلومات البوت")
def info(message):
    bot.send_message(
        message.chat.id,
        "🤖 ODAI AI\n\n"
        "⚡ يعمل بواسطة Groq AI\n"
        "💬 محادثة ذكية\n"
        "🚀 استجابة سريعة\n"
        "🧠 يتذكر سياق آخر الرسائل\n"
        "👑 المطور: ODAI"
    )


@bot.message_handler(func=lambda m: m.text == "🧹 مسح المحادثة")
def clear_history(message):
    with history_lock:
        histories.pop(message.chat.id, None)

    bot.reply_to(message, "🧹 تم مسح سياق المحادثة!")


# ========== AI CHAT ==========
@bot.message_handler(content_types=["text"])
def chat(message):
    question = (message.text or "").strip()

    if not question:
        return

    chat_id = message.chat.id

    try:
        bot.send_chat_action(chat_id, "typing")

        with history_lock:
            history = histories.get(chat_id, []).copy()

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ] + history + [
            {"role": "user", "content": question}
        ]

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_completion_tokens=1500
        )

        answer = response.choices[0].message.content

        if not answer:
            bot.reply_to(message, "لم يصل رد، حاول مرة أخرى.")
            return

        with history_lock:
            new_history = history + [
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer}
            ]
            histories[chat_id] = new_history[-12:]

        for index in range(0, len(answer), 4000):
            bot.send_message(
                chat_id,
                answer[index:index + 4000]
            )

    except Exception as error:
        print("GROQ ERROR:", type(error).__name__, str(error))

        bot.reply_to(
            message,
            "⚠️ حصل خطأ مؤقت في الاتصال.\n"
            "حاول مرة أخرى بعد قليل."
        )


# ========== RUN ==========
def run_bot():
    print("ODAI AI started successfully!")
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
