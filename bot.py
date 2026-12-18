
import os
import time
import threading
import requests
from flask import Flask

app = Flask(__name__)

TOKEN = os.getenv("TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

TG = f"https://api.telegram.org/bot{TOKEN}"

GEMINI = (
    "https://generativelanguage.googleapis.com/v1beta/"
    "models/gemini-2.5-flash:generateContent"
)

@app.route("/")
def home():
    return "ODAI AI is Running!"

@app.route("/health")
def health():
    return {"status": "online"}


def send(chat_id, text):
    try:
        requests.post(
            f"{TG}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text[:4000]
            },
            timeout=30
        )
    except Exception as e:
        print("Telegram Error:", e)


def ask_gemini(text):
    try:
        response = requests.post(
            GEMINI,
            params={"key": GEMINI_API_KEY},
            json={
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": text}]
                    }
                ]
            },
            timeout=60
        )

        data = response.json()

        if response.status_code != 200:
            print("Gemini Error:", data)
            return "حصل خطأ في Gemini، حاول تاني."

        return data["candidates"][0]["content"]["parts"][0]["text"]

    except Exception as e:
        print("Gemini Error:", e)
        return "تعذر الحصول على الرد، حاول مرة أخرى."


def telegram_bot():
    if not TOKEN or not GEMINI_API_KEY:
        print("TOKEN or GEMINI_API_KEY is missing!")
        return

    try:
        requests.post(
            f"{TG}/deleteWebhook",
            json={"drop_pending_updates": True},
            timeout=20
        )
    except Exception as e:
        print("Webhook Error:", e)

    offset = None
    print("ODAI AI Telegram Bot Started!")

    while True:
        try:
            response = requests.get(
                f"{TG}/getUpdates",
                params={
                    "timeout": 30,
                    "offset": offset
                },
                timeout=40
            )

            data = response.json()

            if not data.get("ok"):
                time.sleep(3)
                continue

            for update in data.get("result", []):
                offset = update["update_id"] + 1

                msg = update.get("message", {})
                chat_id = msg.get("chat", {}).get("id")
                text = msg.get("text", "")

                if not chat_id or not text:
                    continue

                if text == "/start":
                    send(chat_id, "أهلاً بك في ODAI AI 🤖")
                elif text == "/reset":
                    send(chat_id, "تم بدء محادثة جديدة!")
                else:
                    answer = ask_gemini(text)
                    send(chat_id, answer)

        except Exception as e:
            print("Polling Error:", e)
            time.sleep(3)


if __name__ == "__main__":
    threading.Thread(
        target=telegram_bot,
        daemon=True
    ).start()

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000))
    )
