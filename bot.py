
import os
import threading
import telebot
from flask import Flask
from google import genai

TOKEN = os.getenv("TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not TOKEN:
    raise ValueError("TOKEN is missing")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

client = genai.Client(api_key=GEMINI_API_KEY)

MODEL = "gemini-3.8-flash"

@app.route("/")
def home():
    return "ODAI AI is running!", 200

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "🤖 أهلاً بك في ODAI AI!\n\n"
        "أنا مساعدك الذكي، ابعتلي أي سؤال وهرد عليك."
    )

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        text = message.text

        if not text:
            return

        bot.send_chat_action(message.chat.id, "typing")

        response = client.models.generate_content(
            model=MODEL,
            contents=text
        )

        answer = response.text

        if not answer:
            bot.reply_to(message, "لم يصلني رد من Gemini، حاول مرة أخرى.")
            return

        for i in range(0, len(answer), 4000):
            bot.send_message(
                message.chat.id,
                answer[i:i + 4000]
            )

    except Exception as e:
        print("Gemini Error:", repr(e))
        bot.reply_to(
            message,
            "⚠️ حصل خطأ أثناء الاتصال بـ Gemini.\n"
            "راجع المفتاح أو حدود الاستخدام وحاول تاني."
        )

def run_bot():
    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30
    )

if __name__ == "__main__":
    threading.Thread(
        target=run_bot,
        daemon=True
    ).start()

    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
