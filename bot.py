
import os
import time
import sqlite3
import logging
import threading
from datetime import datetime, timezone

import requests
import telebot
from telebot import types
from flask import Flask, jsonify

# =========================
# ODAI AI CONFIG
# =========================

APP_NAME = "ODAI AI"
CURRENT_VERSION = "0.1.0"

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)

OWNER_ID_RAW = os.getenv("OWNER_ID", "").strip()
OWNER_ID = int(OWNER_ID_RAW) if OWNER_ID_RAW.isdigit() else None

GITHUB_REPO = os.getenv(
    "GITHUB_REPO",
    "mhmdymrw746-dev/bot"
)

DB_PATH = os.getenv("DB_PATH", "odai_data.sqlite3")

if not TOKEN:
    raise RuntimeError("Missing TOKEN")

if not GROQ_API_KEY:
    raise RuntimeError("Missing GROQ_API_KEY")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

log = logging.getLogger("odai")

bot = telebot.TeleBot(
    TOKEN,
    threaded=True
)

app = Flask(__name__)
db_lock = threading.RLock()

SYSTEM_PROMPT = """
أنت ODAI AI، مساعد ذكي بيتكلم باللهجة المصرية.

قواعدك:
- اتكلم مصري طبيعي.
- ادخل في الموضوع دغري.
- اختصر من غير حشو.
- استخدم أسلوب واضح ومحترم.
- لو المستخدم طلب شرح بالتفصيل، اشرح.
- لو السؤال محتاج خطوات، رتبها.
- لا تخترع معلومات.
- لا تطلب كلمات سر أو مفاتيح API.
"""

# =========================
# ROADMAP - 15 RELEASES
# =========================

ROADMAP = [
    {
        "version": "0.1.0",
        "date": "2026-12-23",
        "features": [
            "اللهجة المصرية",
            "الرد المباشر",
            "الردود المختصرة",
            "القائمة الرئيسية",
            "محادثة جديدة",
            "حفظ المحادثات",
            "استرجاع المحادثات",
            "مسح المحادثة",
            "أمر المساعدة",
            "معالجة أخطاء الاتصال"
        ]
    },
    {
        "version": "0.2.0",
        "date": "2026-12-26",
        "features": [
            "تلخيص المحادثات",
            "اختيار طول الرد",
            "عداد الرسائل",
            "عرض الإصدار",
            "زر المطور",
            "رسالة ترحيب جديدة",
            "حفظ تفضيلات المستخدم",
            "منع الرسائل الفارغة",
            "تقسيم الردود الطويلة",
            "تحسين التنسيق"
        ]
    },
    {
        "version": "0.3.0",
        "date": "2026-12-29",
        "features": [
            "البحث في المحادثات",
            "تصدير المحادثات",
            "حذف المحادثات",
            "تسمية المحادثات",
            "عرض آخر نشاط",
            "إحصائيات المستخدم",
            "اختيار أسلوب الرد",
            "إعادة المحاولة",
            "ضبط مهلة الاتصال",
            "رسائل حالة واضحة"
        ]
    },
    {
        "version": "0.4.0",
        "date": "2027-01-01",
        "features": [
            "وضع البرمجة",
            "شرح أخطاء الأكواد",
            "تنسيق الأكواد",
            "أمثلة تعليمية",
            "وضع الدراسة",
            "تلخيص الدروس",
            "أسئلة تدريبية",
            "ترجمة النصوص",
            "تصحيح الكتابة",
            "اختصارات الأوامر"
        ]
    },
    {
        "version": "0.5.0",
        "date": "2027-01-04",
        "features": [
            "إعدادات شخصية",
            "التحكم في حفظ السياق",
            "اختيار الرد المختصر",
            "اختيار الرد المفصل",
            "إعادة ضبط الإعدادات",
            "رسالة الخصوصية",
            "تحديد حجم السياق",
            "حماية المدخلات الكبيرة",
            "تسجيل الأخطاء",
            "تحسين قاعدة البيانات"
        ]
    },
    {
        "version": "0.6.0",
        "date": "2027-01-07",
        "features": [
            "لوحة إحصائيات المطور",
            "عدد المستخدمين",
            "عدد الرسائل",
            "عدد المحادثات",
            "فحص Groq",
            "فحص Telegram",
            "سجل الأخطاء",
            "وقت تشغيل الخدمة",
            "حالة قاعدة البيانات",
            "أمر الصيانة"
        ]
    },
    {
        "version": "0.7.0",
        "date": "2027-01-10",
        "features": [
            "أزرار تنقل محسنة",
            "قائمة إعدادات تفاعلية",
            "تأكيد قبل الحذف",
            "زر الرجوع",
            "رسائل أخطاء مفهومة",
            "تحسين أول استخدام",
            "تلميحات الأوامر",
            "قياس زمن الاستجابة",
            "قياس زمن Groq",
            "تحسين التعامل مع الضغط"
        ]
    },
    {
        "version": "0.8.0",
        "date": "2027-01-13",
        "features": [
            "العصف الذهني",
            "توليد أفكار المشاريع",
            "مساعد الكتابة",
            "تحسين الصياغة",
            "إنشاء قوائم المهام",
            "تقسيم الأهداف",
            "مساعد التخطيط",
            "تلخيص النصوص الطويلة",
            "استخراج المهام",
            "قوالب جاهزة"
        ]
    },
    {
        "version": "0.9.0",
        "date": "2027-01-16",
        "features": [
            "إدارة الجلسات",
            "أرشفة المحادثات",
            "استعادة الأرشيف",
            "تسمية المحادثات",
            "عرض المحادثات بالتاريخ",
            "تنظيف المحادثات القديمة",
            "نسخ الردود",
            "تنسيق النصوص",
            "حماية تنسيق HTML",
            "تحسين حدود Telegram"
        ]
    },
    {
        "version": "0.10.0",
        "date": "2027-01-19",
        "features": [
            "وضع الأسئلة والأجوبة",
            "شرح خطوة بخطوة",
            "مقارنة الأفكار",
            "تحليل النصوص",
            "ملخص تنفيذي",
            "تحويل النقاط إلى فقرات",
            "اقتراح العناوين",
            "كتابة الرسائل",
            "وصف المنتجات",
            "مراجعة لغوية"
        ]
    },
    {
        "version": "0.11.0",
        "date": "2027-01-22",
        "features": [
            "إدارة صلاحيات المطور",
            "المستخدمون النشطون",
            "إدارة الحظر",
            "إلغاء الحظر",
            "حدود الاستخدام",
            "إحصائيات يومية",
            "إحصائيات أسبوعية",
            "سجل الأحداث",
            "نسخ احتياطي",
            "فحص النسخة الاحتياطية"
        ]
    },
    {
        "version": "0.12.0",
        "date": "2027-01-25",
        "features": [
            "مساعدة موسعة",
            "شرح الأزرار",
            "أمثلة الاستخدام",
            "اختصارات المطور",
            "تحسين رسائل الانتظار",
            "إعادة المحاولة الذكية",
            "معالجة انقطاع الشبكة",
            "تسجيل أخطاء API",
            "تقليل استهلاك السياق",
            "تحسين سرعة الرد"
        ]
    },
    {
        "version": "0.13.0",
        "date": "2027-01-28",
        "features": [
            "تصدير بيانات المستخدم",
            "حذف بيانات المستخدم",
            "أمر الخصوصية",
            "توضيح البيانات المحفوظة",
            "تأكيد العمليات الحساسة",
            "تحديد حجم السجل",
            "تنظيف السجلات",
            "استعادة البيانات",
            "ترحيل قاعدة البيانات",
            "اختبارات التشغيل"
        ]
    },
    {
        "version": "0.14.0",
        "date": "2027-01-31",
        "features": [
            "لوحة حالة شاملة",
            "فحص إصدار GitHub",
            "مقارنة الإصدارات",
            "سجل التغييرات",
            "تنبيه الإصدار الجديد",
            "موافقة قبل التحديث",
            "تسجيل نتيجة الفحص",
            "موعد التحديث القادم",
            "عرض الميزات المخططة",
            "تقارير المطور"
        ]
    },
    {
        "version": "1.0.0",
        "date": "2027-02-03",
        "features": [
            "الإصدار المستقر",
            "تحسين الاستقرار",
            "تحسين سرعة الرد",
            "تحسين اللهجة المصرية",
            "مراجعة الأمان",
            "مراجعة الخصوصية",
            "اختبار قاعدة البيانات",
            "اختبار أوامر البوت",
            "توثيق التشغيل",
            "تجهيز الإصدار النهائي"
        ]
    }
]

# =========================
# DATABASE
# =========================

def db():
    conn = sqlite3.connect(
        DB_PATH,
        timeout=20,
        check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    return conn


def now():
    return datetime.now(timezone.utc).isoformat()


def init_db():
    with db_lock, db() as c:

        c.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            reply_style TEXT DEFAULT 'short',
            created_at TEXT,
            last_seen TEXT,
            blocked INTEGER DEFAULT 0
        )
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS chats(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT,
            created_at TEXT,
            updated_at TEXT,
            archived INTEGER DEFAULT 0
        )
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            chat_id INTEGER,
            role TEXT,
            content TEXT,
            created_at TEXT
        )
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event TEXT,
            details TEXT,
            created_at TEXT
        )
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS stats(
            key TEXT PRIMARY KEY,
            value INTEGER DEFAULT 0
        )
        """)

        # Migration for an older database
        columns = [
            row["name"]
            for row in c.execute(
                "PRAGMA table_info(messages)"
            ).fetchall()
        ]

        if "chat_id" not in columns:
            c.execute(
                "ALTER TABLE messages ADD COLUMN chat_id INTEGER"
            )

        c.execute("""
        UPDATE messages
        SET chat_id = (
            SELECT id FROM chats
            WHERE chats.user_id = messages.user_id
            ORDER BY id DESC LIMIT 1
        )
        WHERE chat_id IS NULL
        """)

        c.commit()


def event(user_id, name, details=""):
    try:
        with db_lock, db() as c:
            c.execute("""
            INSERT INTO events(user_id,event,details,created_at)
            VALUES(?,?,?,?)
            """, (user_id, name, details[:400], now()))
            c.commit()
    except Exception:
        log.exception("Event error")


def touch_user(message):
    u = message.from_user

    with db_lock, db() as c:
        c.execute("""
        INSERT INTO users(
            user_id,username,first_name,created_at,last_seen
        )
        VALUES(?,?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            username=excluded.username,
            first_name=excluded.first_name,
            last_seen=excluded.last_seen
        """, (
            u.id,
            u.username or "",
            u.first_name or "",
            now(),
            now()
        ))
        c.commit()


def get_style(user_id):
    with db_lock, db() as c:
        row = c.execute(
            "SELECT reply_style FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()

    return row["reply_style"] if row else "short"


def set_style(user_id, style):
    with db_lock, db() as c:
        c.execute(
            "UPDATE users SET reply_style=? WHERE user_id=?",
            (style, user_id)
        )
        c.commit()


def current_chat(user_id):
    with db_lock, db() as c:
        row = c.execute("""
        SELECT id FROM chats
        WHERE user_id=? AND archived=0
        ORDER BY id DESC LIMIT 1
        """, (user_id,)).fetchone()

        if row:
            return row["id"]

        cur = c.execute("""
        INSERT INTO chats(user_id,title,created_at,updated_at)
        VALUES(?,?,?,?)
        """, (user_id, "محادثة جديدة", now(), now()))

        c.commit()
        return cur.lastrowid


def new_chat(user_id):
    with db_lock, db() as c:
        cur = c.execute("""
        INSERT INTO chats(user_id,title,created_at,updated_at)
        VALUES(?,?,?,?)
        """, (user_id, "محادثة جديدة", now(), now()))

        c.commit()
        return cur.lastrowid


def save_message(user_id, chat_id, role, content):
    with db_lock, db() as c:
        c.execute("""
        INSERT INTO messages(
            user_id,chat_id,role,content,created_at
        )
        VALUES(?,?,?,?,?)
        """, (
            user_id,
            chat_id,
            role,
            content[:12000],
            now()
        ))

        c.execute(
            "UPDATE chats SET updated_at=? WHERE id=?",
            (now(), chat_id)
        )

        c.commit()


def history(user_id, chat_id, limit=14):
    with db_lock, db() as c:
        rows = c.execute("""
        SELECT role,content
        FROM messages
        WHERE user_id=? AND chat_id=?
        ORDER BY id DESC LIMIT ?
        """, (user_id, chat_id, limit)).fetchall()

    return [
        {
            "role": row["role"],
            "content": row["content"]
        }
        for row in reversed(rows)
    ]


# =========================
# GROQ AI
# =========================

def groq_chat(user_id, chat_id, prompt):
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history(user_id, chat_id))

    if get_style(user_id) == "detailed":
        messages[0]["content"] += (
            "\nاشرح بشكل مفصل ومنظم عند الإجابة."
        )

    messages.append({
        "role": "user",
        "content": prompt
    })

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_completion_tokens": 1200
    }

    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=(10, 55)
    )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Groq HTTP {response.status_code}: "
            f"{response.text[:300]}"
        )

    data = response.json()

    return data["choices"][0]["message"]["content"].strip()


# =========================
# KEYBOARDS
# =========================

def main_keyboard():
    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    kb.row(
        "💬 محادثة جديدة",
        "🧠 محادثاتي"
    )

    kb.row(
        "🚀 التحديثات",
        "⚙️ الإعدادات"
    )

    kb.row(
        "📝 تلخيص المحادثة",
        "🗑️ مسح المحادثة"
    )

    kb.row(
        "👑 المطور",
        "ℹ️ مساعدة"
    )

    return kb


def send_long(chat_id, text):
    text = text or "ماقدرتش أطلع رد."

    for i in range(0, len(text), 3900):
        bot.send_message(
            chat_id,
            text[i:i + 3900],
            reply_markup=main_keyboard(),
            parse_mode=None
        )


# =========================
# UPDATES SYSTEM
# =========================

def roadmap_text():
    lines = [
        f"{APP_NAME} - سجل التحديثات",
        f"الإصدار الحالي: {CURRENT_VERSION}",
        "",
        "ملاحظة: المواعيد مخططة وليست تحديثات تلقائية."
    ]

    for item in ROADMAP:
        lines.append("")
        lines.append(
            f"الإصدار {item['version']} - {item['date']}"
        )

        for feature in item["features"]:
            lines.append("• " + feature)

    return "\n".join(lines)


def github_latest():
    url = (
        f"https://api.github.com/repos/"
        f"{GITHUB_REPO}/releases/latest"
    )

    try:
        response = requests.get(
            url,
            timeout=8,
            headers={
                "Accept": "application/vnd.github+json"
            }
        )

        if response.status_code == 404:
            return "لا يوجد إصدار منشور رسميًا حتى الآن."

        response.raise_for_status()
        data = response.json()

        return (
            f"أحدث إصدار منشور: "
            f"{data.get('tag_name', 'غير معروف')}\n"
            f"{data.get('html_url', '')}"
        )

    except Exception as e:
        log.warning("GitHub check failed: %s", e)
        return "تعذر فحص GitHub حاليًا."


# =========================
# OWNER CHECK
# =========================

def owner_only(message):
    if OWNER_ID is None:
        bot.reply_to(
            message,
            "حدد OWNER_ID في إعدادات Render أولًا."
        )
        return False

    if message.from_user.id != OWNER_ID:
        bot.reply_to(
            message,
            "الأمر ده للمطور فقط."
        )
        return False

    return True


# =========================
# TELEGRAM COMMANDS
# =========================

@bot.message_handler(commands=["start", "help"])
def start(message):
    touch_user(message)

    bot.send_message(
        message.chat.id,
        "أهلاً بيك في ODAI AI 👋\n"
        "أنا مساعدك الذكي، بتكلم مصري وبخش في الموضوع دغري.\n"
        "ابعت سؤالك أو اختار من الأزرار.",
        reply_markup=main_keyboard()
    )


@bot.message_handler(commands=["status"])
def status(message):
    touch_user(message)

    bot.reply_to(
        message,
        f"ODAI AI v{CURRENT_VERSION}\n"
        f"الموديل: {GROQ_MODEL}\n"
        "قاعدة البيانات: جاهزة"
    )


@bot.message_handler(commands=["stats"])
def stats(message):
    touch_user(message)

    if not owner_only(message):
        return

    with db_lock, db() as c:
        users = c.execute(
            "SELECT COUNT(*) n FROM users"
        ).fetchone()["n"]

        messages = c.execute(
            "SELECT COUNT(*) n FROM messages"
        ).fetchone()["n"]

        chats = c.execute(
            "SELECT COUNT(*) n FROM chats"
        ).fetchone()["n"]

    bot.reply_to(
        message,
        "📊 إحصائيات ODAI AI\n"
        f"المستخدمين: {users}\n"
        f"الرسائل: {messages}\n"
        f"المحادثات: {chats}"
    )


# =========================
# MENU BUTTONS
# =========================

@bot.message_handler(
    func=lambda m: m.text == "💬 محادثة جديدة"
)
def new_chat_button(message):
    touch_user(message)

    new_chat(message.from_user.id)

    bot.send_message(
        message.chat.id,
        "بدأنا محادثة جديدة ✅",
        reply_markup=main_keyboard()
    )


@bot.message_handler(
    func=lambda m: m.text == "🧠 محادثاتي"
)
def chats_button(message):
    touch_user(message)

    with db_lock, db() as c:
        rows = c.execute("""
        SELECT id,title,updated_at
        FROM chats
        WHERE user_id=?
        ORDER BY updated_at DESC
        LIMIT 10
        """, (message.from_user.id,)).fetchall()

    if not rows:
        bot.reply_to(
            message,
            "لسه مفيش محادثات محفوظة."
        )
        return

    lines = ["🧠 آخر محادثاتك:"]

    for row in rows:
        lines.append(
            f"#{row['id']} - {row['title']} - "
            f"{row['updated_at'][:10]}"
        )

    bot.send_message(
        message.chat.id,
        "\n".join(lines),
        reply_markup=main_keyboard()
    )


@bot.message_handler(
    func=lambda m: m.text == "🚀 التحديثات"
)
def updates_button(message):
    touch_user(message)

    send_long(
        message.chat.id,
        roadmap_text()
    )

    bot.send_message(
        message.chat.id,
        "🔎 فحص GitHub:\n" + github_latest(),
        reply_markup=main_keyboard()
    )


@bot.message_handler(
    func=lambda m: m.text == "⚙️ الإعدادات"
)
def settings_button(message):
    touch_user(message)

    kb = types.InlineKeyboardMarkup()

    kb.row(
        types.InlineKeyboardButton(
            "⚡ رد مختصر",
            callback_data="style_short"
        ),
        types.InlineKeyboardButton(
            "📚 رد مفصل",
            callback_data="style_detailed"
        )
    )

    bot.send_message(
        message.chat.id,
        "اختار أسلوب الرد:",
        reply_markup=kb
    )


@bot.callback_query_handler(
    func=lambda c: c.data in (
        "style_short",
        "style_detailed"
    )
)
def style_callback(call):
    style = (
        "short"
        if call.data == "style_short"
        else "detailed"
    )

    with db_lock, db() as c:
        c.execute("""
        UPDATE users
        SET reply_style=?
        WHERE user_id=?
        """, (style, call.from_user.id))
        c.commit()

    bot.answer_callback_query(
        call.id,
        "تم حفظ الإعداد"
    )

    bot.edit_message_text(
        "تم حفظ اختيارك ✅",
        call.message.chat.id,
        call.message.message_id
    )


@bot.message_handler(
    func=lambda m: m.text == "📝 تلخيص المحادثة"
)
def summarize_button(message):
    touch_user(message)

    chat_id = current_chat(message.from_user.id)
    rows = history(
        message.from_user.id,
        chat_id,
        18
    )

    if not rows:
        bot.reply_to(
            message,
            "مفيش كلام ألخصه لسه."
        )
        return

    conversation = "\n".join(
        (
            "المستخدم: "
            if row["role"] == "user"
            else "ODAI: "
        ) + row["content"]
        for row in rows
    )

    waiting = bot.reply_to(
        message,
        "ثواني بلخص المحادثة..."
    )

    try:
        answer = groq_chat(
            message.from_user.id,
            chat_id,
            "لخص المحادثة دي في نقاط واضحة:\n"
            + conversation[-7000:]
        )

        bot.delete_message(
            message.chat.id,
            waiting.message_id
        )

        send_long(message.chat.id, answer)

    except Exception:
        log.exception("Summary failed")

        bot.reply_to(
            message,
            "حصل خطأ أثناء التلخيص. حاول تاني."
        )


@bot.message_handler(
    func=lambda m: m.text == "🗑️ مسح المحادثة"
)
def clear_button(message):
    touch_user(message)

    chat_id = current_chat(message.from_user.id)

    with db_lock, db() as c:
        c.execute("""
        DELETE FROM messages
        WHERE user_id=? AND chat_id=?
        """, (
            message.from_user.id,
            chat_id
        ))

        c.commit()

    bot.reply_to(
        message,
        "تم مسح المحادثة الحالية ✅"
    )


@bot.message_handler(
    func=lambda m: m.text == "👑 المطور"
)
def developer_button(message):
    touch_user(message)

    bot.send_message(
        message.chat.id,
        "👑 ODAI AI\n"
        "الإصدار: " + CURRENT_VERSION
    )


@bot.message_handler(
    func=lambda m: m.text == "ℹ️ مساعدة"
)
def help_button(message):
    touch_user(message)

    bot.send_message(
        message.chat.id,
        "ابعت سؤالك مباشرة.\n\n"
        "💬 محادثة جديدة\n"
        "🧠 محادثاتي\n"
        "🚀 التحديثات\n"
        "⚙️ الإعدادات\n"
        "📝 تلخيص المحادثة\n"
        "🗑️ مسح المحادثة\n\n"
        "للمطور: /stats",
        reply_markup=main_keyboard()
    )


# =========================
# AI MESSAGE HANDLER
# =========================

@bot.message_handler(content_types=["text"])
def handle_text(message):
    touch_user(message)

    prompt = (message.text or "").strip()

    if not prompt:
        return

    if prompt.startswith("/"):
        return

    with db_lock, db() as c:
        row = c.execute(
            "SELECT blocked FROM users WHERE user_id=?",
            (message.from_user.id,)
        ).fetchone()

    if row and row["blocked"]:
        bot.reply_to(
            message,
            "استخدام البوت متوقف لهذا الحساب."
        )
        return

    chat_id = current_chat(message.from_user.id)

    waiting = bot.reply_to(
        message,
        "ثواني وبجهزلك الرد..."
    )

    started = time.time()

    try:
        answer = groq_chat(
            message.from_user.id,
            chat_id,
            prompt
        )

        save_message(
            message.from_user.id,
            chat_id,
            "user",
            prompt
        )

        save_message(
            message.from_user.id,
            chat_id,
            "assistant",
            answer
        )

        elapsed = time.time() - started

        event(
            message.from_user.id,
            "ai_reply",
            f"{elapsed:.2f}s"
        )

        try:
            bot.delete_message(
                message.chat.id,
                waiting.message_id
            )
        except Exception:
            pass

        send_long(
            message.chat.id,
            answer
        )

    except Exception as e:
        log.exception("AI request failed")

        event(
            message.from_user.id,
            "ai_error",
            str(e)[:300]
        )

        try:
            bot.edit_message_text(
                "⚠️ حصلت مشكلة في الاتصال بالذكاء الاصطناعي.\n"
                "راجع GROQ_API_KEY وGROQ_MODEL في Render.",
                message.chat.id,
                waiting.message_id
            )
        except Exception:
            bot.reply_to(
                message,
                "حصل خطأ مؤقت. حاول تاني بعد شوية."
            )


# =========================
# FLASK SERVER
# =========================

@app.route("/")
def home():
    return jsonify({
        "app": APP_NAME,
        "version": CURRENT_VERSION,
        "status": "online"
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "version": CURRENT_VERSION,
        "database": os.path.exists(DB_PATH)
    })


def run_flask():
    port = int(
        os.getenv("PORT", "10000")
    )

    app.run(
        host="0.0.0.0",
        port=port,
        threaded=True,
        use_reloader=False
    )


# =========================
# TELEGRAM POLLING
# =========================

def run_bot():
    while True:
        try:
            log.info("Starting Telegram polling")

            bot.infinity_polling(
                timeout=25,
                long_polling_timeout=20,
                skip_pending=True
            )

        except Exception:
            log.exception(
                "Telegram polling stopped. Retrying..."
            )

            time.sleep(5)


# =========================
# START
# =========================

if __name__ == "__main__":
    init_db()

    threading.Thread(
        target=run_bot,
        daemon=True
    ).start()

    run_flask()
