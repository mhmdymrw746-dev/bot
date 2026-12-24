
import os
import re
import time
import json
import asyncio
import sqlite3
import tempfile
import threading
import requests
import telebot
import edge_tts

from flask import Flask, jsonify
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ==================================================
# ODAI AI V5.1.0
# ==================================================

BOT_NAME = "ODAI AI"
VERSION = "5.1.0"

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
OWNER_ID = int(os.getenv("OWNER_ID", "8188263997"))

DB_PATH = os.getenv("DB_PATH", "odai_ai.db")
UPDATE_URL = os.getenv("UPDATE_URL", "").strip()
PORT = int(os.getenv("PORT", "10000"))

VOICE_NAME = "ar-EG-SalmaNeural"
GROQ_URL = "https://api.groq.com/openai/v1"

if not TOKEN:
    raise RuntimeError("TOKEN is missing")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

db_lock = threading.RLock()
pending_actions = {}
update_lock = threading.Lock()

# ==================================================
# DATABASE
# ==================================================

def connect_db():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    return con


def init_db():
    with db_lock:
        con = connect_db()
        cur = con.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            first_name TEXT DEFAULT '',
            username TEXT DEFAULT '',
            voice INTEGER DEFAULT 0,
            blocked INTEGER DEFAULT 0,
            joined INTEGER,
            last_seen INTEGER
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            content TEXT,
            created INTEGER
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS settings(
            key TEXT PRIMARY KEY,
            value TEXT
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS updates(
            version TEXT PRIMARY KEY,
            notes TEXT,
            created INTEGER
        )
        """)

        con.commit()
        con.close()


def save_user(user):
    now = int(time.time())

    with db_lock:
        con = connect_db()
        con.execute("""
        INSERT INTO users(
            user_id, first_name, username, joined, last_seen
        )
        VALUES(?,?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            first_name=excluded.first_name,
            username=excluded.username,
            last_seen=excluded.last_seen
        """, (
            user.id,
            user.first_name or "",
            user.username or "",
            now,
            now
        ))
        con.commit()
        con.close()


def get_user(user_id):
    with db_lock:
        con = connect_db()
        row = con.execute(
            "SELECT user_id, first_name, username, voice, blocked "
            "FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()
        con.close()
    return row


def is_blocked(user_id):
    row = get_user(user_id)
    return bool(row and row[4])


def set_blocked(user_id, value):
    with db_lock:
        con = connect_db()
        con.execute(
            "UPDATE users SET blocked=? WHERE user_id=?",
            (int(value), user_id)
        )
        con.commit()
        con.close()


def get_voice(user_id):
    row = get_user(user_id)
    return bool(row and row[3])


def set_voice(user_id, value):
    with db_lock:
        con = connect_db()
        con.execute(
            "UPDATE users SET voice=? WHERE user_id=?",
            (int(value), user_id)
        )
        con.commit()
        con.close()


def save_message(user_id, role, content):
    with db_lock:
        con = connect_db()

        con.execute("""
        INSERT INTO messages(user_id, role, content, created)
        VALUES(?,?,?,?)
        """, (
            user_id,
            role,
            content[:12000],
            int(time.time())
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
    with db_lock:
        con = connect_db()
        rows = con.execute("""
        SELECT role, content FROM messages
        WHERE user_id=?
        ORDER BY id DESC LIMIT 20
        """, (user_id,)).fetchall()
        con.close()

    rows.reverse()

    return [
        {"role": role, "content": content}
        for role, content in rows
    ]


def clear_history(user_id):
    with db_lock:
        con = connect_db()
        con.execute(
            "DELETE FROM messages WHERE user_id=?",
            (user_id,)
        )
        con.commit()
        con.close()


def get_all_users(include_blocked=False):
    with db_lock:
        con = connect_db()

        if include_blocked:
            rows = con.execute(
                "SELECT user_id FROM users"
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT user_id FROM users WHERE blocked=0"
            ).fetchall()

        con.close()

    return [row[0] for row in rows]


def get_setting(key, default=""):
    with db_lock:
        con = connect_db()
        row = con.execute(
            "SELECT value FROM settings WHERE key=?",
            (key,)
        ).fetchone()
        con.close()

    return row[0] if row else default


def set_setting(key, value):
    with db_lock:
        con = connect_db()
        con.execute("""
        INSERT INTO settings(key,value)
        VALUES(?,?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """, (key, str(value)))
        con.commit()
        con.close()


def get_stats():
    with db_lock:
        con = connect_db()

        total = con.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        active = con.execute(
            "SELECT COUNT(*) FROM users WHERE blocked=0"
        ).fetchone()[0]

        blocked = con.execute(
            "SELECT COUNT(*) FROM users WHERE blocked=1"
        ).fetchone()[0]

        messages = con.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

        con.close()

    return total, active, blocked, messages


def save_update(version, notes):
    with db_lock:
        con = connect_db()

        con.execute("""
        INSERT OR REPLACE INTO updates(version, notes, created)
        VALUES(?,?,?)
        """, (version, notes, int(time.time())))

        con.commit()
        con.close()

    set_setting("latest_version", version)
    set_setting("latest_notes", notes)


init_db()

# ==================================================
# UPDATE ROADMAP: TWO MONTHS
# ==================================================

ROADMAP = [
    ("5.1.0", "النسخة الأساسية: المالك، الذاكرة، الصوت، الإعلانات."),
    ("5.2.0", "تحسين الصوت، اختيار أسلوب الرد، وإعادة تشغيل الردود."),
    ("5.3.0", "مساعد برمجة، تنسيق الأكواد، وتصحيح الأخطاء."),
    ("5.4.0", "دعم ملفات النصوص وPDF وتلخيص المحتوى."),
    ("5.5.0", "تحليل الصور واستخراج النصوص باستخدام نموذج يدعم الصور."),
    ("5.6.0", "تخصيص الشخصية واللغة وإعدادات المحادثة."),
    ("5.7.0", "تطوير لوحة المالك وإدارة المستخدمين والتقارير."),
    ("5.8.0", "تحسين الأداء والحماية والنسخ الاحتياطي والاختبارات.")
]

# ==================================================
# KEYBOARDS
# ==================================================

def button(text, data):
    return InlineKeyboardButton(text, callback_data=data)


def main_keyboard(user_id):
    kb = InlineKeyboardMarkup(row_width=2)

    kb.add(
        button("💬 محادثة جديدة", "new_chat"),
        button("🎙️ إعدادات الصوت", "voice")
    )

    kb.add(
        button("🧠 مسح الذاكرة", "clear_memory"),
        button("🚀 آخر تحديث", "latest")
    )

    kb.add(
        button("📅 تحديثات الشهرين", "roadmap"),
        button("ℹ️ المساعدة", "help")
    )

    if user_id == OWNER_ID:
        kb.add(button("👑 لوحة المالك", "owner"))

    return kb


def owner_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)

    kb.add(
        button("📊 الإحصائيات", "stats"),
        button("👥 إدارة المستخدمين", "user_management")
    )

    kb.add(
        button("📢 إعلان للجميع", "broadcast"),
        button("🚀 نشر تحديث", "publish")
    )

    kb.add(
        button("🔄 فحص تحديث", "check_update"),
        button("🩺 حالة البوت", "health")
    )

    kb.add(button("📅 خطة الشهرين", "roadmap"))
    kb.add(button("🏠 الرئيسية", "home"))

    return kb


def user_management_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)

    kb.add(
        button("🚫 حظر مستخدم", "ban"),
        button("✅ فك حظر", "unban")
    )

    kb.add(
        button("📊 إحصائيات", "stats"),
        button("🔙 رجوع", "owner")
    )

    return kb


# ==================================================
# MESSAGE HELPERS
# ==================================================

def safe_edit(call, text, markup=None):
    try:
        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )
    except Exception:
        bot.send_message(
            call.message.chat.id,
            text,
            reply_markup=markup
        )


def send_long(chat_id, text):
    text = str(text)

    for start in range(0, len(text), 3900):
        bot.send_message(
            chat_id,
            text[start:start + 3900],
            disable_web_page_preview=True
        )


def owner_check(user_id):
    return user_id == OWNER_ID


def set_pending(user_id, action):
    pending_actions[user_id] = action


# ==================================================
# GROQ AI
# ==================================================

def ask_ai(user_id, prompt):
    history = get_history(user_id)

    system_prompt = """
أنت ODAI AI.
تحدث باللهجة المصرية الطبيعية والمحترمة.
كن مباشرًا وواضحًا ومفيدًا.
إذا طلب المستخدم لغة أخرى، استخدم اللغة المطلوبة.
ساعد في التعليم والبرمجة والكتابة والأفكار.
لا تدّع تنفيذ شيء لم تنفذه.
لا تخترع معلومات أو نتائج.
"""

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    messages.extend(history)
    messages.append({
        "role": "user",
        "content": prompt
    })

    response = requests.post(
        GROQ_URL + "/chat/completions",
        headers={
            "Authorization": "Bearer " + GROQ_API_KEY,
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

    response.raise_for_status()

    data = response.json()
    answer = data["choices"][0]["message"]["content"].strip()

    save_message(user_id, "user", prompt)
    save_message(user_id, "assistant", answer)

    return answer


# ==================================================
# VOICE INPUT
# ==================================================

def transcribe_voice(path):
    with open(path, "rb") as audio:
        response = requests.post(
            GROQ_URL + "/audio/transcriptions",
            headers={
                "Authorization": "Bearer " + GROQ_API_KEY
            },
            data={
                "model": "whisper-large-v3-turbo",
                "language": "ar"
            },
            files={
                "file": ("voice.ogg", audio, "audio/ogg")
            },
            timeout=120
        )

    response.raise_for_status()
    return response.json().get("text", "").strip()


# ==================================================
# VOICE OUTPUT
# ==================================================

async def create_tts(text, path):
    speech = edge_tts.Communicate(
        text[:2500],
        VOICE_NAME
    )
    await speech.save(path)


def make_voice(text, path):
    asyncio.run(create_tts(text, path))


def send_answer(message, answer):
    user_id = message.from_user.id

    if not get_voice(user_id):
        send_long(message.chat.id, answer)
        return

    path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".mp3",
            delete=False
        ) as file:
            path = file.name

        make_voice(answer, path)

        with open(path, "rb") as audio:
            bot.send_voice(
                message.chat.id,
                audio,
                caption="🔊 رد ODAI AI"
            )

    except Exception as error:
        print("TTS error:", error)
        send_long(message.chat.id, answer)

    finally:
        if path and os.path.exists(path):
            os.remove(path)


# ==================================================
# START AND COMMANDS
# ==================================================

@bot.message_handler(commands=["start", "help"])
def start(message):
    save_user(message.from_user)

    bot.send_message(
        message.chat.id,
        f"""✨ أهلاً بيك في {BOT_NAME}

🤖 مساعدك الذكي باللهجة المصرية.

💬 اسألني أي سؤال.
🎙️ ابعت رسالة صوتية.
🔊 فعّل الرد الصوتي.
🧠 محادثاتك محفوظة.
💻 اسألني في البرمجة والتعليم.

الإصدار الحالي: v{VERSION}""",
        reply_markup=main_keyboard(message.from_user.id)
    )


@bot.message_handler(commands=["owner"])
def owner_command(message):
    save_user(message.from_user)

    if not owner_check(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "👑 لوحة تحكم ODAI AI",
        reply_markup=owner_keyboard()
    )


@bot.message_handler(commands=["new"])
def new_command(message):
    clear_history(message.from_user.id)
    bot.reply_to(message, "🆕 بدأت محادثة جديدة.")


# ==================================================
# UPDATE NOTIFICATIONS
# ==================================================

def notify_users(version, notes):
    users = get_all_users()
    sent = 0
    failed = 0

    for user_id in users:
        try:
            bot.send_message(
                user_id,
                f"""🚀 تحديث جديد من ODAI AI!

📦 الإصدار: v{version}

✨ المميزات:
{notes}

شكرًا لاستخدامك ODAI AI ❤️"""
            )
            sent += 1
        except Exception:
            failed += 1

        time.sleep(0.05)

    return sent, failed


def valid_version(version):
    return bool(
        re.fullmatch(r"\d+\.\d+\.\d+", version)
    )


def version_tuple(version):
    return tuple(int(x) for x in version.split("."))


def check_remote_update(force=False):
    if not UPDATE_URL:
        return "لم يتم ضبط UPDATE_URL."

    with update_lock:
        try:
            response = requests.get(
                UPDATE_URL,
                timeout=20
            )
            response.raise_for_status()

            manifest = response.json()

            remote_version = str(
                manifest.get("version", "")
            ).strip()

            notes = str(
                manifest.get("notes", "")
            ).strip()

            if not valid_version(remote_version):
                return "ملف التحديث غير صالح."

            current = get_setting(
                "latest_version",
                VERSION
            )

            if version_tuple(remote_version) <= version_tuple(current):
                return "أنت على آخر إصدار مسجل."

            save_update(remote_version, notes)

            already_notified = get_setting(
                "notified_version",
                ""
            )

            if already_notified != remote_version:
                sent, failed = notify_users(
                    remote_version,
                    notes
                )

                set_setting(
                    "notified_version",
                    remote_version
                )

                return (
                    f"تم اكتشاف إصدار {remote_version}.\n"
                    f"وصل الإشعار إلى {sent} مستخدم.\n"
                    f"تعذر الإرسال إلى {failed}."
                )

            return "تم تسجيل الإصدار بالفعل."

        except Exception as error:
            print("Update checker:", error)
            return "تعذر فحص التحديث حاليًا."


def update_loop():
    while True:
        check_remote_update()
        time.sleep(3600)


# ==================================================
# CALLBACKS: ALL BUTTONS
# ==================================================

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    data = call.data

    save_user(call.from_user)

    if is_blocked(user_id):
        bot.answer_callback_query(
            call.id,
            "حسابك غير متاح حاليًا."
        )
        return

    bot.answer_callback_query(call.id)

    # ---------- USER BUTTONS ----------

    if data == "home":
        safe_edit(
            call,
            "🏠 القائمة الرئيسية",
            main_keyboard(user_id)
        )

    elif data == "new_chat":
        clear_history(user_id)
        safe_edit(
            call,
            "🆕 بدأت محادثة جديدة. ابعت سؤالك!",
            main_keyboard(user_id)
        )

    elif data == "clear_memory":
        clear_history(user_id)
        safe_edit(
            call,
            "🧠 تم مسح سجل المحادثة المحفوظ.",
            main_keyboard(user_id)
        )

    elif data == "voice":
        current = get_voice(user_id)
        set_voice(user_id, not current)

        state = "مفعّل 🔊" if not current else "متوقف 🔇"

        safe_edit(
            call,
            f"🎙️ إعدادات الصوت\n\nالرد الصوتي الآن: {state}",
            main_keyboard(user_id)
        )

    elif data == "latest":
        version = get_setting(
            "latest_version",
            VERSION
        )
        notes = get_setting(
            "latest_notes",
            "النسخة الأساسية من ODAI AI."
        )

        safe_edit(
            call,
            f"🚀 آخر إصدار مسجل: {version}\n\n{notes}",
            main_keyboard(user_id)
        )

    elif data == "help":
        safe_edit(
            call,
            """ℹ️ مساعدة ODAI AI

• ابعت رسالة نصية للمحادثة.
• ابعت تسجيل صوتي عشان أحوله لنص.
• فعّل الرد الصوتي من زر إعدادات الصوت.
• استخدم محادثة جديدة لمسح سياق المحادثة.
• استخدم تحديثات الشهرين لمشاهدة الخطة.""",
            main_keyboard(user_id)
        )

    elif data == "roadmap":
        lines = ["📅 خطة تحديثات الشهرين:\n"]

        for version, description in ROADMAP:
            lines.append(
                f"• v{version}: {description}"
            )

        safe_edit(
            call,
            "\n".join(lines),
            main_keyboard(user_id)
        )

    # ---------- OWNER SECURITY ----------

    elif data in (
        "owner", "stats", "user_management",
        "broadcast", "publish", "check_update",
        "ban", "unban", "health"
    ):
        if not owner_check(user_id):
            bot.answer_callback_query(
                call.id,
                "الزر ده للمالك فقط.",
                show_alert=True
            )
            return

        # ---------- OWNER HOME ----------

        if data == "owner":
            safe_edit(
                call,
                "👑 لوحة تحكم المالك",
                owner_keyboard()
            )

        # ---------- STATS ----------

        elif data == "stats":
            total, active, blocked, messages = get_stats()

            safe_edit(
                call,
                f"""📊 إحصائيات ODAI AI

👥 إجمالي المستخدمين: {total}
🟢 المستخدمون النشطون: {active}
🚫 المحظورون: {blocked}
💬 الرسائل المحفوظة: {messages}

📦 الإصدار: {VERSION}""",
                owner_keyboard()
            )

        # ---------- USER MANAGEMENT ----------

        elif data == "user_management":
            safe_edit(
                call,
                "👥 إدارة المستخدمين",
                user_management_keyboard()
            )

        elif data == "ban":
            set_pending(user_id, "ban")
            bot.send_message(
                call.message.chat.id,
                "🚫 ابعت Telegram ID للمستخدم المراد حظره."
            )

        elif data == "unban":
            set_pending(user_id, "unban")
            bot.send_message(
                call.message.chat.id,
                "✅ ابعت Telegram ID للمستخدم المراد فك حظره."
            )

        # ---------- BROADCAST ----------

        elif data == "broadcast":
            set_pending(user_id, "broadcast")
            bot.send_message(
                call.message.chat.id,
                "📢 ابعت نص الإعلان اللي عايز توصله لكل المستخدمين."
            )

        # ---------- PUBLISH UPDATE ----------

        elif data == "publish":
            set_pending(user_id, "publish")
            bot.send_message(
                call.message.chat.id,
                "🚀 ابعت التحديث بالشكل ده:\n\n"
                "5.2.0 | تحسين الصوت والذاكرة"
            )

        # ---------- CHECK UPDATE ----------

        elif data == "check_update":
            bot.send_message(
                call.message.chat.id,
                "🔄 " + check_remote_update(force=True)
            )

        # ---------- HEALTH ----------

        elif data == "health":
            total, active, blocked, messages = get_stats()

            bot.send_message(
                call.message.chat.id,
                f"""🩺 حالة ODAI AI

الحالة: يعمل
الإصدار: {VERSION}
قاعدة البيانات: متصلة
عدد المستخدمين: {total}
عدد الرسائل: {messages}"""
            )


# ==================================================
# OWNER PENDING ACTIONS
# ==================================================

def do_broadcast(message, content):
    users = get_all_users()
    sent = 0
    failed = 0

    status = bot.reply_to(
        message,
        "📢 جاري إرسال الإعلان..."
    )

    for user_id in users:
        try:
            bot.send_message(
                user_id,
                "📢 رسالة من إدارة ODAI AI\n\n" + content
            )
            sent += 1
        except Exception:
            failed += 1

        time.sleep(0.05)

    bot.edit_message_text(
        f"""✅ انتهى الإعلان.

وصل: {sent}
تعذر الإرسال: {failed}""",
        message.chat.id,
        status.message_id
    )


def do_publish(message, raw):
    if "|" not in raw:
        bot.reply_to(
            message,
            "الصيغة المطلوبة:\n5.2.0 | وصف التحديث"
        )
        return

    version, notes = raw.split("|", 1)
    version = version.strip()
    notes = notes.strip()

    if not valid_version(version):
        bot.reply_to(
            message,
            "رقم الإصدار غير صحيح. مثال: 5.2.0"
        )
        return

    current = get_setting(
        "latest_version",
        VERSION
    )

    if version_tuple(version) <= version_tuple(current):
        bot.reply_to(
            message,
            "الإصدار لازم يكون أحدث من الإصدار المسجل."
        )
        return

    if not notes:
        bot.reply_to(
            message,
            "اكتب وصف المميزات."
        )
        return

    save_update(version, notes)

    sent, failed = notify_users(version, notes)

    set_setting("notified_version", version)

    bot.reply_to(
        message,
        f"""🚀 تم نشر إشعار التحديث.

الإصدار: {version}
وصل إلى: {sent}
تعذر الإرسال: {failed}

ملحوظة: ده إشعار إصدار، مش نشر تلقائي لكود جديد."""
    )


# ==================================================
# VOICE MESSAGE HANDLER
# ==================================================

@bot.message_handler(content_types=["voice"])
def voice_handler(message):
    save_user(message.from_user)

    if is_blocked(message.from_user.id):
        return

    status = bot.reply_to(
        message,
        "🎙️ بسمع التسجيل..."
    )

    path = None

    try:
        file_info = bot.get_file(
            message.voice.file_id
        )

        downloaded = bot.download_file(
            file_info.file_path
        )

        with tempfile.NamedTemporaryFile(
            suffix=".ogg",
            delete=False
        ) as file:
            file.write(downloaded)
            path = file.name

        transcript = transcribe_voice(path)

        if not transcript:
            bot.edit_message_text(
                "مش قادر أتعرف على الكلام في التسجيل.",
                message.chat.id,
                status.message_id
            )
            return

        bot.edit_message_text(
            "🧠 فهمت التسجيل، بجهز الرد...",
            message.chat.id,
            status.message_id
        )

        answer = ask_ai(
            message.from_user.id,
            transcript
        )

        try:
            bot.delete_message(
                message.chat.id,
                status.message_id
            )
        except Exception:
            pass

        bot.send_message(
            message.chat.id,
            "📝 فهمت منك:\n" + transcript[:3000]
        )

        send_answer(message, answer)

    except Exception as error:
        print("Voice error:", error)

        try:
            bot.edit_message_text(
                "⚠️ حصلت مشكلة في معالجة الصوت. جرب تاني.",
                message.chat.id,
                status.message_id
            )
        except Exception:
            bot.send_message(
                message.chat.id,
                "⚠️ حصلت مشكلة في معالجة الصوت."
            )

    finally:
        if path and os.path.exists(path):
            os.remove(path)


# ==================================================
# TEXT HANDLER
# ==================================================

@bot.message_handler(content_types=["text"])
def text_handler(message):
    save_user(message.from_user)

    user_id = message.from_user.id
    text = message.text.strip()

    if is_blocked(user_id):
        return

    # ---------- OWNER PENDING ACTIONS ----------

    if owner_check(user_id) and user_id in pending_actions:
        action = pending_actions.pop(user_id)

        if action == "broadcast":
            if text:
                do_broadcast(message, text)
            return

        if action == "publish":
            do_publish(message, text)
            return

        if action in ("ban", "unban"):
            if not text.isdigit():
                bot.reply_to(
                    message,
                    "ابعت رقم Telegram ID صحيح."
                )
                return

            target_id = int(text)

            if target_id == OWNER_ID:
                bot.reply_to(
                    message,
                    "مينفعش تحظر حساب المالك."
                )
                return

            if action == "ban":
                set_blocked(target_id, True)
                bot.reply_to(
                    message,
                    f"🚫 تم حظر المستخدم {target_id} إذا كان مسجلًا."
                )
            else:
                set_blocked(target_id, False)
                bot.reply_to(
                    message,
                    f"✅ تم فك حظر المستخدم {target_id} إذا كان مسجلًا."
                )
            return

    # ---------- NORMAL CHAT ----------

    if text.startswith("/"):
        return

    if not text:
        return

    status = bot.reply_to(
        message,
        "🤖 جاري التفكير..."
    )

    try:
        answer = ask_ai(user_id, text)

        try:
            bot.delete_message(
                message.chat.id,
                status.message_id
            )
        except Exception:
            pass

        send_answer(message, answer)

    except requests.HTTPError as error:
        print("Groq HTTP error:", error)

        try:
            bot.edit_message_text(
                "⚠️ خدمة الذكاء الاصطناعي رجعت خطأ. حاول بعد شوية.",
                message.chat.id,
                status.message_id
            )
        except Exception:
            pass

    except Exception as error:
        print("AI error:", error)

        try:
            bot.edit_message_text(
                "⚠️ حصل خطأ مؤقت. حاول تاني.",
                message.chat.id,
                status.message_id
            )
        except Exception:
            pass


# ==================================================
# FLASK HEALTH SERVER
# ==================================================

@app.route("/")
def index():
    return jsonify({
        "name": BOT_NAME,
        "version": VERSION,
        "status": "online"
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "version": VERSION
    })


@app.route("/version")
def version():
    return jsonify({
        "current": VERSION,
        "latest": get_setting(
            "latest_version",
            VERSION
        )
    })


def run_flask():
    app.run(
        host="0.0.0.0",
        port=PORT,
        use_reloader=False
    )


# ==================================================
# RUN
# ==================================================

if __name__ == "__main__":
    print(f"{BOT_NAME} v{VERSION} starting...")

    threading.Thread(
        target=run_flask,
        daemon=True
    ).start()

    threading.Thread(
        target=update_loop,
        daemon=True
    ).start()

    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30
    )
