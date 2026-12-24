# -*- coding: utf-8 -*-
import os
import time
import json
import uuid
import asyncio
import logging
import tempfile
import threading
from datetime import datetime

import requests
import telebot
from telebot import types
from flask import Flask, jsonify

# =========================
# الإعدادات
# =========================

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
PORT = int(os.getenv("PORT", "10000"))

# Render Persistent Disk يفضّل أن يكون مركبًا على /var/data
REQUESTED_DB_PATH = os.getenv("DB_PATH", "/var/data/odai_ai.db")

VERSION = "5.1.1"
BOT_NAME = "ODAI AI"

if not TOKEN:
    raise RuntimeError("متغير TOKEN غير موجود في Environment Variables")

if not GROQ_API_KEY:
    raise RuntimeError("متغير GROQ_API_KEY غير موجود في Environment Variables")

# =========================
# التسجيل والأخطاء
# =========================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("ODAI")

bot = telebot.TeleBot(TOKEN, threaded=True)
app = Flask(__name__)

# =========================
# قاعدة البيانات
# =========================

DB_PATH = None
DB_LOCK = threading.RLock()


def choose_database():
    """
    يجرب المسار المحدد أولًا.
    لو Render غير قادر على فتحه، يستخدم /tmp حتى لا يتوقف البوت.
    """

    candidates = [
        REQUESTED_DB_PATH,
        "/tmp/odai_ai.db"
    ]

    for path in candidates:
        try:
            folder = os.path.dirname(path)

            if folder:
                os.makedirs(folder, exist_ok=True)

            con = sqlite3_connect_test(path)
            con.close()

            logger.info("Database selected: %s", path)
            return path

        except Exception as error:
            logger.error(
                "Cannot open database %s: %s",
                path,
                error
            )

    raise RuntimeError("تعذر إنشاء قاعدة البيانات في جميع المسارات")


def sqlite3_connect_test(path):
    import sqlite3
    return sqlite3.connect(path, timeout=30)


def connect_db():
    import sqlite3

    con = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )

    con.row_factory = sqlite3.Row
    return con


def init_db():
    global DB_PATH

    DB_PATH = choose_database()

    with DB_LOCK:
        con = connect_db()

        try:
            con.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    blocked INTEGER DEFAULT 0,
                    voice_mode INTEGER DEFAULT 0,
                    joined_at TEXT
                )
            """)

            con.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            con.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_user
                ON messages(user_id, id)
            """)

            con.commit()

        finally:
            con.close()


def register_user(user):
    with DB_LOCK:
        con = connect_db()

        try:
            con.execute("""
                INSERT INTO users (
                    user_id, username, first_name, joined_at
                )
                VALUES (?, ?, ?, ?)

                ON CONFLICT(user_id) DO UPDATE SET
                    username=excluded.username,
                    first_name=excluded.first_name
            """, (
                user.id,
                user.username or "",
                user.first_name or "",
                datetime.now().isoformat()
            ))

            con.commit()

        finally:
            con.close()


def is_blocked(user_id):
    with DB_LOCK:
        con = connect_db()

        try:
            row = con.execute(
                "SELECT blocked FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            return bool(row["blocked"]) if row else False

        finally:
            con.close()


def set_block(user_id, blocked):
    with DB_LOCK:
        con = connect_db()

        try:
            con.execute("""
                INSERT INTO users (
                    user_id, blocked, joined_at
                )
                VALUES (?, ?, ?)

                ON CONFLICT(user_id) DO UPDATE SET
                    blocked=excluded.blocked
            """, (
                user_id,
                int(blocked),
                datetime.now().isoformat()
            ))

            con.commit()

        finally:
            con.close()


def set_voice_mode(user_id, enabled):
    with DB_LOCK:
        con = connect_db()

        try:
            con.execute(
                "UPDATE users SET voice_mode=? WHERE user_id=?",
                (int(enabled), user_id)
            )

            con.commit()

        finally:
            con.close()


def get_voice_mode(user_id):
    with DB_LOCK:
        con = connect_db()

        try:
            row = con.execute(
                "SELECT voice_mode FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            return bool(row["voice_mode"]) if row else False

        finally:
            con.close()


def save_message(user_id, role, content):
    with DB_LOCK:
        con = connect_db()

        try:
            con.execute("""
                INSERT INTO messages (
                    user_id, role, content, created_at
                )
                VALUES (?, ?, ?, ?)
            """, (
                user_id,
                role,
                content,
                datetime.now().isoformat()
            ))

            # الاحتفاظ بآخر 40 رسالة لكل مستخدم
            con.execute("""
                DELETE FROM messages
                WHERE user_id=?
                AND id NOT IN (
                    SELECT id FROM messages
                    WHERE user_id=?
                    ORDER BY id DESC
                    LIMIT 40
                )
            """, (user_id, user_id))

            con.commit()

        finally:
            con.close()


def get_history(user_id):
    with DB_LOCK:
        con = connect_db()

        try:
            rows = con.execute("""
                SELECT role, content
                FROM messages
                WHERE user_id=?
                ORDER BY id DESC
                LIMIT 12
            """, (user_id,)).fetchall()

            rows = list(reversed(rows))

            return [
                {
                    "role": row["role"],
                    "content": row["content"]
                }
                for row in rows
            ]

        finally:
            con.close()


def clear_history(user_id):
    with DB_LOCK:
        con = connect_db()

        try:
            con.execute(
                "DELETE FROM messages WHERE user_id=?",
                (user_id,)
            )
            con.commit()

        finally:
            con.close()


def get_statistics():
    with DB_LOCK:
        con = connect_db()

        try:
            users = con.execute(
                "SELECT COUNT(*) AS n FROM users"
            ).fetchone()["n"]

            blocked = con.execute(
                "SELECT COUNT(*) AS n FROM users WHERE blocked=1"
            ).fetchone()["n"]

            messages = con.execute(
                "SELECT COUNT(*) AS n FROM messages"
            ).fetchone()["n"]

            return users, blocked, messages

        finally:
            con.close()


def get_all_user_ids():
    with DB_LOCK:
        con = connect_db()

        try:
            rows = con.execute(
                "SELECT user_id FROM users WHERE blocked=0"
            ).fetchall()

            return [row["user_id"] for row in rows]

        finally:
            con.close()


# =========================
# واجهة المستخدم
# =========================

def main_keyboard(user_id):
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    keyboard.add(
        types.KeyboardButton("💬 محادثة جديدة"),
        types.KeyboardButton("🎙️ إعدادات الصوت")
    )

    keyboard.add(
        types.KeyboardButton("ℹ️ عن البوت"),
        types.KeyboardButton("🚀 التحديثات")
    )

    if user_id == OWNER_ID:
        keyboard.add(
            types.KeyboardButton("👑 لوحة المالك")
        )

    return keyboard


def owner_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    keyboard.add(
        types.InlineKeyboardButton(
            "📊 الإحصائيات",
            callback_data="owner_stats"
        ),
        types.InlineKeyboardButton(
            "👥 المستخدمون",
            callback_data="owner_users"
        )
    )

    keyboard.add(
        types.InlineKeyboardButton(
            "📢 إرسال إعلان",
            callback_data="owner_broadcast"
        ),
        types.InlineKeyboardButton(
            "🧾 الإصدار",
            callback_data="owner_version"
        )
    )

    return keyboard


def voice_keyboard(user_id):
    enabled = get_voice_mode(user_id)

    keyboard = types.InlineKeyboardMarkup()

    if enabled:
        keyboard.add(
            types.InlineKeyboardButton(
                "🔕 إيقاف الرد الصوتي",
                callback_data="voice_off"
            )
        )
    else:
        keyboard.add(
            types.InlineKeyboardButton(
                "🔊 تشغيل الرد الصوتي",
                callback_data="voice_on"
            )
        )

    return keyboard


def send_long(chat_id, text):
    """
    تقسيم الردود الطويلة لتجنب حد تيليجرام.
    """

    text = str(text or "")

    if not text:
        text = "حصل خطأ، جرب تاني."

    limit = 4000

    while text:
        part = text[:limit]
        text = text[limit:]

        bot.send_message(
            chat_id,
            part,
            reply_markup=main_keyboard(chat_id)
        )


# =========================
# الذكاء الاصطناعي - GROQ
# =========================

SYSTEM_PROMPT = """
أنت ODAI AI، مساعد ذكاء اصطناعي ذكي.

أسلوبك:
- اتكلم بالمصري بطريقة طبيعية ومحترمة.
- خليك واضح ومباشر ومختصر.
- لو المستخدم طلب شرح، اشرح بالتدريج.
- لو طلب كود، قدم كود كامل قدر الإمكان.
- ساعد في البرمجة وتصحيح الأخطاء والدراسة والكتابة.
- لو المستخدم طلب لغة معينة، استخدم اللغة المطلوبة.
- لا تدّعي أنك نفذت شيئًا خارج المحادثة.
"""


def ask_ai(user_id, prompt):
    history = get_history(user_id)

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history)

    messages.append({
        "role": "user",
        "content": prompt
    })

    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1800
        },
        timeout=90
    )

    if response.status_code != 200:
        logger.error(
            "Groq error %s: %s",
            response.status_code,
            response.text[:1000]
        )

        raise RuntimeError(
            f"خدمة الذكاء الاصطناعي رجعت خطأ ({response.status_code})"
        )

    data = response.json()

    answer = data["choices"][0]["message"]["content"]

    if not answer:
        raise RuntimeError("الذكاء الاصطناعي رجع ردًا فارغًا")

    save_message(user_id, "user", prompt)
    save_message(user_id, "assistant", answer)

    return answer


# =========================
# استقبال الفويس وتحويله لنص
# =========================

def transcribe_voice(file_path):
    url = "https://api.groq.com/openai/v1/audio/transcriptions"

    with open(file_path, "rb") as audio_file:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}"
            },
            files={
                "file": (
                    "voice.ogg",
                    audio_file,
                    "audio/ogg"
                )
            },
            data={
                "model": "whisper-large-v3-turbo",
                "language": "ar",
                "response_format": "json"
            },
            timeout=120
        )

    if response.status_code != 200:
        logger.error(
            "Transcription error: %s",
            response.text[:1000]
        )
        raise RuntimeError("مش قادر أحول الفويس لنص دلوقتي.")

    return response.json().get("text", "").strip()


# =========================
# تحويل الرد إلى صوت
# =========================

async def create_voice(text, output_path):
    import edge_tts

    communicate = edge_tts.Communicate(
        text=text[:3000],
        voice="ar-EG-SalmaNeural",
        rate="+5%"
    )

    await communicate.save(output_path)


def send_voice_reply(chat_id, text):
    output_path = os.path.join(
        tempfile.gettempdir(),
        f"odai_{uuid.uuid4().hex}.mp3"
    )

    try:
        asyncio.run(create_voice(text, output_path))

        with open(output_path, "rb") as audio:
            bot.send_voice(
                chat_id,
                audio,
                caption="🔊 رد ODAI AI"
            )

    except Exception as error:
        logger.error("TTS error: %s", error)
        bot.send_message(
            chat_id,
            "تعذر إنشاء الرد الصوتي حاليًا، وده الرد كتابة."
        )
        send_long(chat_id, text)

    finally:
        try:
            if os.path.exists(output_path):
                os.remove(output_path)
        except Exception:
            pass


# =========================
# معالجة رسائل المستخدم
# =========================

def process_prompt(message, prompt):
    user_id = message.from_user.id
    chat_id = message.chat.id

    if is_blocked(user_id):
        bot.reply_to(
            message,
            "تم إيقاف استخدامك للبوت."
        )
        return

    if not prompt.strip():
        bot.reply_to(message, "اكتب رسالتك الأول.")
        return

    waiting = bot.reply_to(
        message,
        "⏳ ODAI AI بيفكر في الرد..."
    )

    try:
        bot.send_chat_action(chat_id, "typing")

        answer = ask_ai(user_id, prompt)

        try:
            bot.delete_message(chat_id, waiting.message_id)
        except Exception:
            pass

        if get_voice_mode(user_id):
            send_long(chat_id, answer)
            send_voice_reply(chat_id, answer)
        else:
            send_long(chat_id, answer)

    except Exception as error:
        logger.exception("AI processing error")

        try:
            bot.edit_message_text(
                "⚠️ حصل خطأ مؤقت في الاتصال بالذكاء الاصطناعي. "
                "جرب بعد شوية.",
                chat_id,
                waiting.message_id
            )
        except Exception:
            bot.send_message(
                chat_id,
                "⚠️ حصل خطأ مؤقت. جرب تاني بعد شوية."
            )


# =========================
# أوامر البداية
# =========================

@bot.message_handler(commands=["start"])
def start_command(message):
    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        (
            "أهلاً بيك في ODAI AI 🚀\n\n"
            "أنا مساعدك الذكي.\n"
            "ابعتلي سؤالك كتابة أو فويس، وهساعدك."
        ),
        reply_markup=main_keyboard(message.from_user.id)
    )


@bot.message_handler(commands=["version"])
def version_command(message):
    bot.reply_to(
        message,
        f"🤖 {BOT_NAME}\nالإصدار: {VERSION}"
    )


@bot.message_handler(commands=["owner"])
def owner_command(message):
    if message.from_user.id != OWNER_ID:
        return

    bot.send_message(
        message.chat.id,
        "👑 لوحة إدارة ODAI AI",
        reply_markup=owner_keyboard()
    )


# =========================
# أوامر الحظر وفك الحظر
# =========================

@bot.message_handler(commands=["ban"])
def ban_command(message):
    if message.from_user.id != OWNER_ID:
        return

    parts = message.text.split()

    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(message, "استخدم الأمر بالشكل ده:\n/ban USER_ID")
        return

    target = int(parts[1])
    set_block(target, True)

    bot.reply_to(
        message,
        f"تم حظر المستخدم: {target}"
    )


@bot.message_handler(commands=["unban"])
def unban_command(message):
    if message.from_user.id != OWNER_ID:
        return

    parts = message.text.split()

    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(message, "استخدم الأمر بالشكل ده:\n/unban USER_ID")
        return

    target = int(parts[1])
    set_block(target, False)

    bot.reply_to(
        message,
        f"تم رفع الحظر عن المستخدم: {target}"
    )


# =========================
# الأزرار
# =========================

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    data = call.data

    if data.startswith("owner_") and user_id != OWNER_ID:
        bot.answer_callback_query(
            call.id,
            "الزر ده للمالك فقط.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    if data == "voice_on":
        set_voice_mode(user_id, True)

        bot.edit_message_text(
            "🔊 تم تشغيل الرد الصوتي.\n"
            "هتوصلك الإجابة كتابة وصوت.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=voice_keyboard(user_id)
        )

    elif data == "voice_off":
        set_voice_mode(user_id, False)

        bot.edit_message_text(
            "🔕 تم إيقاف الرد الصوتي.\n"
            "هتوصلك الإجابات كتابة.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=voice_keyboard(user_id)
        )

    elif data == "owner_stats":
        users, blocked, messages = get_statistics()

        bot.send_message(
            call.message.chat.id,
            (
                "📊 إحصائيات ODAI AI\n\n"
                f"👥 إجمالي المستخدمين: {users}\n"
                f"🚫 المحظورون: {blocked}\n"
                f"💬 الرسائل المحفوظة: {messages}\n"
                f"⚙️ الإصدار: {VERSION}"
            ),
            reply_markup=owner_keyboard()
        )

    elif data == "owner_users":
        users, blocked, messages = get_statistics()

        bot.send_message(
            call.message.chat.id,
            (
                f"👥 عدد المستخدمين: {users}\n"
                f"🚫 عدد المحظورين: {blocked}\n\n"
                "للحظر استخدم:\n"
                "/ban USER_ID\n\n"
                "لفك الحظر استخدم:\n"
                "/unban USER_ID"
            ),
            reply_markup=owner_keyboard()
        )

    elif data == "owner_broadcast":
        msg = bot.send_message(
            call.message.chat.id,
            "📢 ابعت نص الإعلان اللي عايز توصله للمستخدمين."
        )

        bot.register_next_step_handler(
            msg,
            broadcast_message
        )

    elif data == "owner_version":
        bot.send_message(
            call.message.chat.id,
            (
                f"🤖 {BOT_NAME}\n"
                f"الإصدار الحالي: {VERSION}\n\n"
                "التحديثات البرمجية الجديدة تحتاج نشر نسخة جديدة "
                "على Render."
            ),
            reply_markup=owner_keyboard()
        )


# =========================
# الإعلانات الجماعية
# =========================

def broadcast_message(message):
    if message.from_user.id != OWNER_ID:
        return

    text = (message.text or "").strip()

    if not text:
        bot.reply_to(message, "الإعلان لازم يكون نص.")
        return

    user_ids = get_all_user_ids()

    sent = 0
    failed = 0

    status = bot.reply_to(
        message,
        f"⏳ جاري إرسال الإعلان إلى {len(user_ids)} مستخدم..."
    )

    for user_id in user_ids:
        try:
            bot.send_message(user_id, text)
            sent += 1
        except Exception as error:
            failed += 1
            logger.warning(
                "Broadcast failed for %s: %s",
                user_id,
                error
            )

        time.sleep(0.05)

    bot.edit_message_text(
        (
            "✅ انتهى إرسال الإعلان.\n\n"
            f"تم الإرسال: {sent}\n"
            f"فشل الإرسال: {failed}"
        ),
        message.chat.id,
        status.message_id
    )


# =========================
# رسائل المستخدم العادية
# =========================

@bot.message_handler(
    content_types=["text"],
    func=lambda message: True
)
def text_handler(message):
    user = message.from_user
    text = (message.text or "").strip()

    register_user(user)

    if is_blocked(user.id):
        bot.reply_to(message, "تم إيقاف استخدامك للبوت.")
        return

    if text == "👑 لوحة المالك":
        if user.id == OWNER_ID:
            bot.send_message(
                message.chat.id,
                "👑 لوحة إدارة ODAI AI",
                reply_markup=owner_keyboard()
            )
        return

    if text == "💬 محادثة جديدة":
        clear_history(user.id)

        bot.reply_to(
            message,
            "بدأنا محادثة جديدة 🧠",
            reply_markup=main_keyboard(user.id)
        )
        return

    if text == "🎙️ إعدادات الصوت":
        bot.send_message(
            message.chat.id,
            "اختار إعداد الصوت:",
            reply_markup=voice_keyboard(user.id)
        )
        return

    if text == "ℹ️ عن البوت":
        bot.send_message(
            message.chat.id,
            (
                "🤖 ODAI AI\n\n"
                "مساعد ذكاء اصطناعي للمحادثة والبرمجة والدراسة.\n"
                "يدعم الرسائل النصية والفويس."
            ),
            reply_markup=main_keyboard(user.id)
        )
        return

    if text == "🚀 التحديثات":
        bot.send_message(
            message.chat.id,
            (
                f"🚀 إصدار ODAI AI الحالي: {VERSION}\n\n"
                "تظهر هنا معلومات الإصدار المنشور حاليًا.\n"
                "التحديث البرمجي لا يتم بمجرد مرور الوقت؛ "
                "لازم يتم تجهيز الكود واختباره ثم نشره."
            ),
            reply_markup=main_keyboard(user.id)
        )
        return

    process_prompt(message, text)


# =========================
# استقبال الفويس
# =========================

@bot.message_handler(content_types=["voice"])
def voice_handler(message):
    register_user(message.from_user)

    user_id = message.from_user.id

    if is_blocked(user_id):
        bot.reply_to(message, "تم إيقاف استخدامك للبوت.")
        return

    status = bot.reply_to(
        message,
        "🎧 استلمت الفويس، جاري تحويله لنص..."
    )

    file_path = os.path.join(
        tempfile.gettempdir(),
        f"odai_voice_{uuid.uuid4().hex}.ogg"
    )

    try:
        file_info = bot.get_file(message.voice.file_id)
        downloaded = bot.download_file(file_info.file_path)

        with open(file_path, "wb") as file:
            file.write(downloaded)

        prompt = transcribe_voice(file_path)

        if not prompt:
            bot.edit_message_text(
                "ملقتش كلام واضح في التسجيل. جرب تبعته تاني.",
                message.chat.id,
                status.message_id
            )
            return

        bot.edit_message_text(
            f"📝 فهمت منك:\n{prompt}\n\n⏳ جاري تجهيز الرد...",
            message.chat.id,
            status.message_id
        )

        process_prompt(message, prompt)

    except Exception as error:
        logger.exception("Voice handling error")

        try:
            bot.edit_message_text(
                "⚠️ مقدرتش أعالج الفويس دلوقتي. جرب تاني.",
                message.chat.id,
                status.message_id
            )
        except Exception:
            pass

    finally:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass


# =========================
# Flask - Render Health Check
# =========================

@app.route("/")
def home():
    return jsonify({
        "name": BOT_NAME,
        "version": VERSION,
        "status": "running"
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "version": VERSION,
        "database": bool(DB_PATH)
    })


@app.route("/version")
def version():
    return jsonify({
        "version": VERSION
    })


def run_flask():
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=False,
        use_reloader=False
    )


# =========================
# تشغيل البوت
# =========================

def main():
    init_db()

    logger.info("Database ready: %s", DB_PATH)

    flask_thread = threading.Thread(
        target=run_flask,
        daemon=True
    )
    flask_thread.start()

    logger.info("%s version %s starting...", BOT_NAME, VERSION)

    bot.infinity_polling(
        timeout=30,
        long_polling_timeout=30,
        skip_pending=True
    )


if __name__ == "__main__":
    main()
