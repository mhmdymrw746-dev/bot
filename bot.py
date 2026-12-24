
# -*- coding: utf-8 -*-
import os
import time
import uuid
import sqlite3
import asyncio
import logging
import tempfile
import threading
from datetime import datetime

import requests
import telebot
from telebot import types
from flask import Flask, jsonify

# ==================================================
# ODAI AI V2 - V6 ULTIMATE
# ==================================================

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
PORT = int(os.getenv("PORT", "10000"))
DB_REQUESTED = os.getenv("DB_PATH", "/var/data/odai_ai.db")
UPDATE_IMAGE_URL = os.getenv("UPDATE_IMAGE_URL", "").strip()

BOT_NAME = "ODAI AI V2"
VERSION = "6.0.0"

if not TOKEN:
    raise RuntimeError("TOKEN is missing")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing")
if not OWNER_ID:
    raise RuntimeError("OWNER_ID is missing")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
log = logging.getLogger("odai")

bot = telebot.TeleBot(TOKEN, threaded=True)
app = Flask(__name__)

DB_PATH = None
DB_LOCK = threading.RLock()
BROADCAST_WAITING = set()

# ==================================================
# ASSISTANT MODES
# ==================================================

MODES = {
    "general": (
        "🧠 المساعد الذكي",
        "ساعد المستخدم في أي موضوع بإجابة دقيقة ومفيدة."
    ),
    "study": (
        "📚 وضع الدراسة",
        "ساعد في الدراسة والواجبات واشرح ببساطة وبأمثلة مناسبة."
    ),
    "code": (
        "💻 وضع البرمجة",
        "ساعد في كتابة الأكواد وتصحيحها وشرح الأخطاء."
    ),
    "writer": (
        "✍️ وضع الكتابة",
        "اكتب وحرر الرسائل والمقالات والتلخيصات."
    ),
    "translate": (
        "🌍 وضع الترجمة",
        "ترجم بدقة مع الحفاظ على المعنى والنبرة."
    ),
    "creative": (
        "🎨 الوضع الإبداعي",
        "اقترح أفكارًا متنوعة وساعد في الكتابة الإبداعية."
    )
}

# الإصدارات المنشورة والمخطط لها
RELEASES = [
    {
        "version": "6.0.0",
        "title": "الإصدار الأساسي",
        "status": "الحالي",
        "features": [
            "أوضاع المساعد الستة",
            "ذاكرة المحادثات",
            "الفويس وتحويله لنص",
            "الرد الصوتي الاختياري",
            "لوحة المالك",
            "مركز التحديثات"
        ]
    },
    {
        "version": "6.1.0",
        "title": "تطوير الصوت",
        "status": "مخطط",
        "features": [
            "تحسين معالجة التسجيلات",
            "تطوير خيارات الصوت",
            "تحسين تجربة الرد الصوتي"
        ]
    },
    {
        "version": "6.2.0",
        "title": "مختبر البرمجة",
        "status": "مخطط",
        "features": [
            "أدوات برمجية إضافية",
            "تحسين تحليل الأخطاء",
            "تنسيق الأكواد"
        ]
    },
    {
        "version": "6.3.0",
        "title": "مركز الملفات",
        "status": "مخطط",
        "features": [
            "دعم صيغ ملفات جديدة",
            "تلخيص المستندات",
            "استخراج المعلومات"
        ]
    },
    {
        "version": "6.4.0",
        "title": "الذكاء البصري",
        "status": "مخطط",
        "features": [
            "دعم نموذج تحليل الصور",
            "وصف الصور",
            "استخراج النصوص"
        ]
    },
    {
        "version": "6.5.0",
        "title": "الذاكرة الذكية",
        "status": "مخطط",
        "features": [
            "تحسين السياق",
            "تخصيص المساعد",
            "تطوير سجل المحادثات"
        ]
    },
    {
        "version": "6.6.0",
        "title": "لوحة الإدارة",
        "status": "مخطط",
        "features": [
            "إحصائيات موسعة",
            "أدوات إدارة جديدة",
            "سجل العمليات"
        ]
    },
    {
        "version": "6.7.0",
        "title": "التجربة الشاملة",
        "status": "مخطط",
        "features": [
            "تصميم جديد",
            "تحسين الأداء",
            "تحسين الحماية والاختبارات"
        ]
    }
]

# ==================================================
# DATABASE
# ==================================================

def test_database(path):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    con = sqlite3.connect(path, timeout=30)
    con.execute("CREATE TABLE IF NOT EXISTS startup_test(id INTEGER)")
    con.close()


def select_database():
    for path in (DB_REQUESTED, "/tmp/odai_ai.db"):
        try:
            test_database(path)
            log.info("Database selected: %s", path)
            return path
        except Exception as exc:
            log.error("Database path failed: %s | %s", path, exc)

    raise RuntimeError("Cannot create database")


def db():
    con = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )
    con.row_factory = sqlite3.Row
    return con


def init_database():
    global DB_PATH
    DB_PATH = select_database()

    with DB_LOCK:
        con = db()

        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            mode TEXT DEFAULT 'general',
            voice INTEGER DEFAULT 0,
            blocked INTEGER DEFAULT 0,
            joined_at TEXT
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_messages_user
        ON messages(user_id, id);

        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)

        con.commit()
        con.close()


def register_user(user):
    with DB_LOCK:
        con = db()

        con.execute("""
            INSERT INTO users(
                user_id, username, first_name, joined_at
            )
            VALUES(?, ?, ?, ?)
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
        con.close()


def get_user(user_id):
    with DB_LOCK:
        con = db()
        row = con.execute(
            "SELECT * FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()
        con.close()
        return row


def is_blocked(user_id):
    row = get_user(user_id)
    return bool(row["blocked"]) if row else False


def set_user_value(user_id, field, value):
    if field not in ("mode", "voice", "blocked"):
        return

    with DB_LOCK:
        con = db()
        con.execute(
            f"UPDATE users SET {field}=? WHERE user_id=?",
            (value, user_id)
        )
        con.commit()
        con.close()


def save_message(user_id, role, content):
    with DB_LOCK:
        con = db()

        con.execute("""
            INSERT INTO messages(
                user_id, role, content, created_at
            )
            VALUES(?, ?, ?, ?)
        """, (
            user_id,
            role,
            content,
            datetime.now().isoformat()
        ))

        con.execute("""
            DELETE FROM messages
            WHERE user_id=?
            AND id NOT IN (
                SELECT id FROM messages
                WHERE user_id=?
                ORDER BY id DESC LIMIT 30
            )
        """, (user_id, user_id))

        con.commit()
        con.close()


def get_history(user_id):
    with DB_LOCK:
        con = db()

        rows = con.execute("""
            SELECT role, content FROM messages
            WHERE user_id=?
            ORDER BY id DESC LIMIT 16
        """, (user_id,)).fetchall()

        con.close()

    return [
        {"role": row["role"], "content": row["content"]}
        for row in reversed(rows)
    ]


def clear_history(user_id):
    with DB_LOCK:
        con = db()
        con.execute(
            "DELETE FROM messages WHERE user_id=?",
            (user_id,)
        )
        con.commit()
        con.close()


def save_favorite(user_id, content):
    with DB_LOCK:
        con = db()
        con.execute("""
            INSERT INTO favorites(user_id, content, created_at)
            VALUES(?, ?, ?)
        """, (
            user_id,
            content[:3500],
            datetime.now().isoformat()
        ))
        con.commit()
        con.close()


def get_favorites(user_id):
    with DB_LOCK:
        con = db()
        rows = con.execute("""
            SELECT content FROM favorites
            WHERE user_id=?
            ORDER BY id DESC LIMIT 10
        """, (user_id,)).fetchall()
        con.close()

    return [row["content"] for row in rows]


def get_stats():
    with DB_LOCK:
        con = db()

        users = con.execute(
            "SELECT COUNT(*) n FROM users"
        ).fetchone()["n"]

        banned = con.execute(
            "SELECT COUNT(*) n FROM users WHERE blocked=1"
        ).fetchone()["n"]

        messages = con.execute(
            "SELECT COUNT(*) n FROM messages"
        ).fetchone()["n"]

        con.close()

    return users, banned, messages


def get_all_users():
    with DB_LOCK:
        con = db()
        rows = con.execute(
            "SELECT user_id FROM users WHERE blocked=0"
        ).fetchall()
        con.close()

    return [row["user_id"] for row in rows]


def set_block(user_id, value):
    with DB_LOCK:
        con = db()
        con.execute("""
            INSERT INTO users(user_id, blocked, joined_at)
            VALUES(?, ?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET blocked=excluded.blocked
        """, (
            user_id,
            int(value),
            datetime.now().isoformat()
        ))
        con.commit()
        con.close()


# ==================================================
# KEYBOARDS
# ==================================================

def home_keyboard(uid):
    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    kb.row("🧠 محادثة جديدة", "🎛️ أوضاع المساعد")
    kb.row("🎙️ مركز الصوت", "📚 سجل المحادثات")
    kb.row("⭐ المحفوظات", "🚀 تحديث البوت")
    kb.row("ℹ️ عن ODAI AI")

    if uid == OWNER_ID:
        kb.row("👑 لوحة المالك")

    return kb


def mode_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)

    for key, value in MODES.items():
        kb.add(types.InlineKeyboardButton(
            value[0],
            callback_data=f"mode:{key}"
        ))

    return kb


def voice_keyboard(uid):
    row = get_user(uid)
    enabled = bool(row["voice"]) if row else False

    kb = types.InlineKeyboardMarkup()

    kb.add(types.InlineKeyboardButton(
        "🔕 إيقاف الرد الصوتي" if enabled
        else "🔊 تشغيل الرد الصوتي",
        callback_data="voice:off" if enabled else "voice:on"
    ))

    return kb


def owner_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)

    kb.add(
        types.InlineKeyboardButton(
            "📊 الإحصائيات",
            callback_data="owner:stats"
        ),
        types.InlineKeyboardButton(
            "👥 المستخدمون",
            callback_data="owner:users"
        )
    )

    kb.add(
        types.InlineKeyboardButton(
            "📢 إعلان جماعي",
            callback_data="owner:broadcast"
        ),
        types.InlineKeyboardButton(
            "🛠 حالة النظام",
            callback_data="owner:health"
        )
    )

    kb.add(types.InlineKeyboardButton(
        "📦 سجل الإصدارات",
        callback_data="releases"
    ))

    return kb


# ==================================================
# AI ENGINE
# ==================================================

def ask_ai(user_id, prompt):
    user = get_user(user_id)
    mode = user["mode"] if user else "general"

    mode_name, mode_prompt = MODES.get(
        mode, MODES["general"]
    )

    system_prompt = f"""
أنت ODAI AI V2، مساعد ذكاء اصطناعي متطور.

أسلوبك:
- تحدث بالمصرية الطبيعية والمحترمة.
- كن واضحًا ومباشرًا.
- استخدم لغة المستخدم إذا طلب لغة أخرى.
- ساعد في الدراسة والبرمجة والكتابة والترجمة.
- لا تدّع أنك نفذت شيئًا خارج المحادثة.
- لا تخترع نتائج اختبار الأكواد.

الوضع الحالي: {mode_name}
تعليمات الوضع: {mode_prompt}
"""

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    messages.extend(get_history(user_id))
    messages.append({"role": "user", "content": prompt})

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
            "max_tokens": 2000
        },
        timeout=90
    )

    if response.status_code != 200:
        log.error(
            "Groq error %s: %s",
            response.status_code,
            response.text[:800]
        )
        raise RuntimeError(
            f"Groq HTTP {response.status_code}"
        )

    answer = response.json()["choices"][0]["message"]["content"]

    if not answer:
        raise RuntimeError("Empty AI response")

    save_message(user_id, "user", prompt)
    save_message(user_id, "assistant", answer)

    return answer.strip()


def send_long(chat_id, text, markup=None):
    text = str(text or "مفيش رد متاح.")

    chunks = [
        text[i:i + 3900]
        for i in range(0, len(text), 3900)
    ]

    for index, chunk in enumerate(chunks):
        bot.send_message(
            chat_id,
            chunk,
            reply_markup=(
                markup if index == len(chunks) - 1 else None
            )
        )


def answer_prompt(message, prompt):
    uid = message.from_user.id
    chat_id = message.chat.id

    if is_blocked(uid):
        bot.reply_to(message, "حسابك موقوف عن استخدام البوت.")
        return

    waiting = bot.reply_to(
        message,
        "⚡ ODAI AI بيجهز إجابتك..."
    )

    try:
        bot.send_chat_action(chat_id, "typing")

        answer = ask_ai(uid, prompt)

        try:
            bot.delete_message(chat_id, waiting.message_id)
        except Exception:
            pass

        user = get_user(uid)

        if user and user["voice"]:
            send_long(chat_id, answer)
            send_tts(chat_id, answer)
        else:
            send_long(
                chat_id,
                answer,
                home_keyboard(uid)
            )

    except Exception:
        log.exception("AI processing error")

        try:
            bot.edit_message_text(
                "⚠️ حصل خطأ مؤقت في خدمة الذكاء الاصطناعي. جرب تاني.",
                chat_id,
                waiting.message_id
            )
        except Exception:
            pass


# ==================================================
# VOICE SYSTEM
# ==================================================

def transcribe_voice(path):
    with open(path, "rb") as audio:
        response = requests.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}"
            },
            files={
                "file": ("voice.ogg", audio, "audio/ogg")
            },
            data={
                "model": "whisper-large-v3-turbo",
                "language": "ar"
            },
            timeout=120
        )

    if response.status_code != 200:
        raise RuntimeError("Voice transcription failed")

    return response.json().get("text", "").strip()


async def make_tts(text, path):
    import edge_tts

    communicate = edge_tts.Communicate(
        text=text[:2800],
        voice="ar-EG-SalmaNeural",
        rate="+3%"
    )

    await communicate.save(path)


def send_tts(chat_id, text):
    path = os.path.join(
        tempfile.gettempdir(),
        f"odai_{uuid.uuid4().hex}.mp3"
    )

    try:
        asyncio.run(make_tts(text, path))

        with open(path, "rb") as audio:
            bot.send_voice(
                chat_id,
                audio,
                caption="🔊 رد ODAI AI"
            )

    except Exception:
        log.exception("TTS failed")
        bot.send_message(
            chat_id,
            "تعذر إنشاء الرد الصوتي حاليًا."
        )

    finally:
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


# ==================================================
# UPDATE CENTER
# ==================================================

def release_text():
    output = [
        f"🚀 {BOT_NAME}",
        f"الإصدار الحالي: V{VERSION}",
        ""
    ]

    for release in RELEASES:
        output.append(
            f"📦 V{release['version']} — {release['title']}"
        )
        output.append(f"الحالة: {release['status']}")

        for feature in release["features"]:
            output.append(f"• {feature}")

        output.append("")

    return "\n".join(output)


def update_keyboard():
    kb = types.InlineKeyboardMarkup()

    kb.add(types.InlineKeyboardButton(
        "⬇️ عرض تجربة التحديث",
        callback_data="update:demo"
    ))

    kb.add(types.InlineKeyboardButton(
        "📦 سجل الإصدارات",
        callback_data="releases"
    ))

    return kb


def show_update(chat_id):
    caption = (
        "🚀 ODAI AI V2\n"
        f"الإصدار V{VERSION}\n\n"
        "✨ أوضاع ذكاء اصطناعي متعددة\n"
        "🎙️ نظام صوت\n"
        "💻 أدوات برمجة\n"
        "🧠 ذاكرة محادثات\n"
        "🎨 تجربة واجهة جديدة\n\n"
        "عداد 500 MB عرض توضيحي وليس تنزيلًا فعليًا."
    )

    if UPDATE_IMAGE_URL:
        try:
            bot.send_photo(
                chat_id,
                UPDATE_IMAGE_URL,
                caption=caption,
                reply_markup=update_keyboard()
            )
            return
        except Exception:
            log.exception("Update image failed")

    bot.send_message(
        chat_id,
        caption,
        reply_markup=update_keyboard()
    )


def run_update_demo(chat_id, message_id):
    duration = 20

    for step in range(duration + 1):
        percent = int(step * 100 / duration)
        amount = int(step * 500 / duration)

        filled = percent // 5
        bar = "█" * filled + "░" * (20 - filled)

        text = (
            "🔄 تجربة تحديث ODAI AI\n\n"
            f"[{bar}]\n"
            f"{percent}%\n"
            f"{amount} / 500 MB\n\n"
            "⚠️ عداد محاكاة فقط، لا يتم تنزيل بيانات فعلية."
        )

        try:
            bot.edit_message_text(
                text,
                chat_id,
                message_id
            )
        except Exception:
            pass

        time.sleep(1)

    try:
        bot.edit_message_text(
            f"✅ انتهت تجربة العرض.\n"
            f"الإصدار المثبت: V{VERSION}\n\n"
            "التحديث البرمجي الحقيقي يحتاج نشر إصدار جديد على Render.",
            chat_id,
            message_id
        )
    except Exception:
        pass


# ==================================================
# OWNER BROADCAST
# ==================================================

def broadcast(message):
    if message.from_user.id != OWNER_ID:
        return

    content = (message.text or "").strip()

    if not content:
        bot.reply_to(message, "اكتب نص الإعلان.")
        return

    users = get_all_users()

    status = bot.reply_to(
        message,
        f"⏳ جاري إرسال الإعلان إلى {len(users)} مستخدم..."
    )

    sent = 0
    failed = 0

    for uid in users:
        try:
            bot.send_message(uid, content[:4000])
            sent += 1
        except Exception:
            failed += 1

        time.sleep(0.05)

    bot.edit_message_text(
        f"✅ انتهى الإعلان\nتم: {sent}\nفشل: {failed}",
        message.chat.id,
        status.message_id
    )


# ==================================================
# CALLBACKS
# ==================================================

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    uid = call.from_user.id
    data = call.data or ""

    if data.startswith("owner:") and uid != OWNER_ID:
        bot.answer_callback_query(
            call.id,
            "القائمة للمالك فقط.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    if data.startswith("mode:"):
        mode = data.split(":", 1)[1]

        if mode in MODES:
            set_user_value(uid, "mode", mode)

            bot.send_message(
                call.message.chat.id,
                f"تم تشغيل {MODES[mode][0]}",
                reply_markup=home_keyboard(uid)
            )

    elif data == "voice:on":
        set_user_value(uid, "voice", 1)

        bot.edit_message_text(
            "🔊 تم تشغيل الرد الصوتي.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=voice_keyboard(uid)
        )

    elif data == "voice:off":
        set_user_value(uid, "voice", 0)

        bot.edit_message_text(
            "🔕 تم إيقاف الرد الصوتي.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=voice_keyboard(uid)
        )

    elif data == "releases":
        send_long(
            call.message.chat.id,
            release_text()
        )

    elif data == "update:demo":
        msg = bot.send_message(
            call.message.chat.id,
            "بدء تجربة التحديث..."
        )

        threading.Thread(
            target=run_update_demo,
            args=(
                call.message.chat.id,
                msg.message_id
            ),
            daemon=True
        ).start()

    elif data == "owner:stats":
        users, banned, messages = get_stats()

        bot.send_message(
            call.message.chat.id,
            "📊 إحصائيات ODAI AI\n\n"
            f"👥 المستخدمون: {users}\n"
            f"🚫 المحظورون: {banned}\n"
            f"💬 الرسائل: {messages}\n"
            f"📦 الإصدار: {VERSION}"
        )

    elif data == "owner:users":
        users, banned, messages = get_stats()

        bot.send_message(
            call.message.chat.id,
            f"👥 المستخدمون: {users}\n"
            f"🚫 المحظورون: {banned}\n\n"
            "للحظر استخدم /ban USER_ID\n"
            "لفك الحظر استخدم /unban USER_ID"
        )

    elif data == "owner:health":
        bot.send_message(
            call.message.chat.id,
            f"🛠 النظام يعمل\n"
            f"الإصدار: {VERSION}\n"
            f"قاعدة البيانات: {DB_PATH}"
        )

    elif data == "owner:broadcast":
        BROADCAST_WAITING.add(uid)

        bot.send_message(
            call.message.chat.id,
            "📢 ابعت نص الإعلان الآن."
        )


# ==================================================
# COMMANDS
# ==================================================

@bot.message_handler(commands=["start"])
def start_command(message):
    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        "أهلاً بيك في ODAI AI V2 🚀\n\n"
        "مساعدك الذكي للدراسة والبرمجة والكتابة والصوت.\n"
        "اختار خدمة من القائمة أو ابعت رسالتك.",
        reply_markup=home_keyboard(message.from_user.id)
    )


@bot.message_handler(commands=["version"])
def version_command(message):
    bot.reply_to(
        message,
        f"{BOT_NAME}\nالإصدار V{VERSION}"
    )


@bot.message_handler(commands=["owner"])
def owner_command(message):
    if message.from_user.id != OWNER_ID:
        return

    bot.send_message(
        message.chat.id,
        "👑 لوحة المالك",
        reply_markup=owner_keyboard()
    )


@bot.message_handler(commands=["ban", "unban"])
def ban_command(message):
    if message.from_user.id != OWNER_ID:
        return

    parts = message.text.split()

    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(
            message,
            "استخدم /ban USER_ID أو /unban USER_ID"
        )
        return

    target = int(parts[1])
    should_block = message.text.startswith("/ban")

    set_block(target, should_block)

    bot.reply_to(
        message,
        "تم تنفيذ العملية."
    )


@bot.message_handler(commands=["save"])
def save_command(message):
    uid = message.from_user.id
    items = get_history(uid)

    last_answer = next(
        (
            item["content"]
            for item in reversed(items)
            if item["role"] == "assistant"
        ),
        None
    )

    if not last_answer:
        bot.reply_to(
            message,
            "مفيش إجابة سابقة أحفظها."
        )
        return

    save_favorite(uid, last_answer)

    bot.reply_to(
        message,
        "⭐ تم حفظ آخر إجابة."
    )


@bot.message_handler(commands=["clear"])
def clear_command(message):
    clear_history(message.from_user.id)

    bot.reply_to(
        message,
        "تم مسح سجل رسائلك المحفوظة في المحادثة."
    )


# ==================================================
# TEXT HANDLER
# ==================================================

@bot.message_handler(content_types=["text"])
def text_handler(message):
    uid = message.from_user.id
    text = (message.text or "").strip()

    register_user(message.from_user)

    if is_blocked(uid):
        bot.reply_to(
            message,
            "حسابك موقوف عن استخدام البوت."
        )
        return

    if uid in BROADCAST_WAITING:
        BROADCAST_WAITING.discard(uid)

        if uid == OWNER_ID:
            broadcast(message)
        return

    if text == "🧠 محادثة جديدة":
        clear_history(uid)

        bot.send_message(
            message.chat.id,
            "بدأنا محادثة جديدة 🧠",
            reply_markup=home_keyboard(uid)
        )

    elif text == "🎛️ أوضاع المساعد":
        bot.send_message(
            message.chat.id,
            "اختار وضع المساعد:",
            reply_markup=mode_keyboard()
        )

    elif text == "🎙️ مركز الصوت":
        bot.send_message(
            message.chat.id,
            "إعدادات الرد الصوتي:",
            reply_markup=voice_keyboard(uid)
        )

    elif text == "📚 سجل المحادثات":
        items = get_history(uid)

        if not items:
            bot.send_message(
                message.chat.id,
                "لسه مفيش محادثات محفوظة."
            )
        else:
            output = []

            for item in items[-10:]:
                label = (
                    "أنت" if item["role"] == "user"
                    else "ODAI AI"
                )

                output.append(
                    f"{label}:\n{item['content'][:500]}"
                )

            send_long(
                message.chat.id,
                "\n\n".join(output)
            )

    elif text == "⭐ المحفوظات":
        items = get_favorites(uid)

        if not items:
            bot.send_message(
                message.chat.id,
                "مفيش إجابات محفوظة.\nاستخدم /save بعد الإجابة."
            )
        else:
            send_long(
                message.chat.id,
                "\n\n".join(
                    f"⭐ {item}" for item in items
                )
            )

    elif text == "🚀 تحديث البوت":
        show_update(message.chat.id)

    elif text == "ℹ️ عن ODAI AI":
        bot.send_message(
            message.chat.id,
            f"🤖 {BOT_NAME}\n"
            f"الإصدار V{VERSION}\n\n"
            "مساعد ذكاء اصطناعي للمحادثة والبرمجة والدراسة "
            "والكتابة والترجمة والصوت.",
            reply_markup=home_keyboard(uid)
        )

    elif text == "👑 لوحة المالك":
        if uid == OWNER_ID:
            bot.send_message(
                message.chat.id,
                "👑 لوحة المالك",
                reply_markup=owner_keyboard()
            )

    else:
        answer_prompt(message, text)


# ==================================================
# VOICE HANDLER
# ==================================================

@bot.message_handler(content_types=["voice"])
def voice_handler(message):
    uid = message.from_user.id
    register_user(message.from_user)

    if is_blocked(uid):
        bot.reply_to(
            message,
            "حسابك موقوف عن استخدام البوت."
        )
        return

    status = bot.reply_to(
        message,
        "🎧 جاري تحويل الفويس إلى نص..."
    )

    path = os.path.join(
        tempfile.gettempdir(),
        f"odai_{uuid.uuid4().hex}.ogg"
    )

    try:
        info = bot.get_file(message.voice.file_id)
        audio = bot.download_file(info.file_path)

        with open(path, "wb") as file:
            file.write(audio)

        prompt = transcribe_voice(path)

        if not prompt:
            bot.edit_message_text(
                "مش قادر أفهم التسجيل.",
                message.chat.id,
                status.message_id
            )
            return

        bot.edit_message_text(
            f"📝 فهمت منك:\n{prompt}\n\n"
            "⏳ جاري تجهيز الرد...",
            message.chat.id,
            status.message_id
        )

        answer_prompt(message, prompt)

    except Exception:
        log.exception("Voice handler error")

        try:
            bot.edit_message_text(
                "⚠️ حصل خطأ في معالجة الفويس. جرب تاني.",
                message.chat.id,
                status.message_id
            )
        except Exception:
            pass

    finally:
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


# ==================================================
# FLASK / RENDER
# ==================================================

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
        "database": DB_PATH
    })


@app.route("/version")
def version_route():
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


# ==================================================
# MAIN
# ==================================================

def main():
    init_database()

    log.info("Database ready: %s", DB_PATH)

    threading.Thread(
        target=run_flask,
        daemon=True
    ).start()

    log.info(
        "%s version %s starting",
        BOT_NAME,
        VERSION
    )

    bot.infinity_polling(
        timeout=30,
        long_polling_timeout=30,
        skip_pending=True
    )


if __name__ == "__main__":
    main()
